"""Nivelador de timbre ao longo do tempo, depois de corrigir_eq_por_cena.py. A voz gerada oscila de brilho dentro da
mesma fala (frases inteiras saem abafadas). Separa a fala em três faixas (corpo até 1,2 kHz, clareza de 1,2 a 4,5 kHz,
ar acima de 4,5 kHz), acompanha a energia de cada uma numa janela lenta (só onde há voz) e leva a relação
clareza/corpo e ar/corpo até a do alvo de estúdio (alvo_voz_estudio.json), com ganho limitado (-3 a +7 dB) e suave,
para não bombear com cada sílaba. Mantém a duração e -16 LUFS. Originais em <pasta>/antes_do_nivelador.
Uso: python3 -I nivelar_timbre.py <pasta_do_plano> [--janela 2.0]
"""
import json, os, re, shutil, subprocess, sys, wave
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__)); SR = 48000; N = 2048; H = N // 4
CORTES = (1200.0, 4500.0)


def ler(a):
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', a, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def lufs(f):
    err = subprocess.run(['ffmpeg', '-nostdin', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', err)[-1])


def alvo_razoes():
    al = json.load(open(os.path.join(AQUI, 'alvo_voz_estudio.json')))
    c = np.array(al['centros_hz'], float); p = 10 ** (np.array(al['alvo_db']) / 10)
    corpo = p[(c >= 100) & (c < CORTES[0])].sum(); clar = p[(c >= CORTES[0]) & (c < CORTES[1])].sum(); ar = p[(c >= CORTES[1]) & (c <= 10000)].sum()
    return 10 * np.log10(clar / corpo), 10 * np.log10(ar / corpo)


def nivelar(x, jan_s, alvo):
    jan = np.hanning(N + 1)[:N]; n = len(x)
    xp = np.concatenate([np.zeros(N), x, np.zeros(N)])
    nq = 1 + (len(xp) - N) // H
    S = np.stack([np.fft.rfft(xp[i * H:i * H + N] * jan) for i in range(nq)])
    f = np.fft.rfftfreq(N, 1 / SR); P = np.abs(S) ** 2
    m = [(f >= 100) & (f < CORTES[0]), (f >= CORTES[0]) & (f < CORTES[1]), (f >= CORTES[1]) & (f <= 10000)]
    E = np.stack([P[:, k].sum(1) for k in m], 1); tot = E.sum(1)
    voz = tot > np.percentile(tot, 95) * 10 ** (-25 / 10)
    k = max(3, int(jan_s * SR / H)) | 1; nuc = np.hanning(k); nuc /= nuc.sum()
    w = np.convolve(voz.astype(float), nuc, 'same') + 1e-9
    env = np.stack([np.convolve(E[:, j] * voz, nuc, 'same') / w for j in range(3)], 1) + 1e-20
    g = np.zeros((nq, 2))
    for j in (1, 2):
        g[:, j - 1] = np.clip(alvo[j - 1] - 10 * np.log10(env[:, j] / env[:, 0]), -3.0, 7.0)
    G = np.ones((nq, len(f)))
    # transição suave entre as faixas (meia oitava) para não criar degrau no espectro
    def rampa(fc): return np.clip((np.log2(np.maximum(f, 1) / fc) + 0.25) / 0.5, 0, 1)
    r1, r2 = rampa(CORTES[0]), rampa(CORTES[1])
    gdb = g[:, :1] * (r1 * (1 - r2))[None, :] + g[:, 1:2] * r2[None, :]
    S2 = S * 10 ** (gdb / 20)
    y = np.zeros(len(xp)); norm = np.zeros(len(xp))
    for i in range(nq):
        y[i * H:i * H + N] += np.fft.irfft(S2[i], N) * jan; norm[i * H:i * H + N] += jan ** 2
    y = (y / np.maximum(norm, 1e-9))[N:N + n]
    return y, g[voz]


def main():
    pasta = sys.argv[1]; jan_s = float(sys.argv[sys.argv.index('--janela') + 1]) if '--janela' in sys.argv else 2.0
    plano = json.load(open(os.path.join(pasta, 'plano.json'))); alvo = alvo_razoes()
    antes = os.path.join(pasta, 'antes_do_nivelador'); os.makedirs(antes, exist_ok=True)
    print('alvo: clareza/corpo %.1f dB, ar/corpo %.1f dB' % alvo)
    for i, c in enumerate(plano['cenas']):
        nome = f'cena{i:02d}.wav'; dst = os.path.join(pasta, nome); src = os.path.join(antes, nome)
        if not os.path.exists(src):
            shutil.copy(dst, src)
        x = ler(src); y, g = nivelar(x, jan_s, alvo)
        y = y / max(1.0, np.abs(y).max() / 0.98)
        tmp = dst + '.tmp.wav'
        w = wave.open(tmp, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype(np.int16).tobytes()); w.close()
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'volume={-16.0 - lufs(tmp):.2f}dB,alimiter=limit=0.84:level=disabled', '-c:a', 'pcm_s16le', dst], check=True)
        os.remove(tmp)
        print(f'{nome} {c["tipo"]:14s} ganho de clareza {g[:, 0].min():+.1f} a {g[:, 0].max():+.1f} dB (médio {g[:, 0].mean():+.1f}); de ar {g[:, 1].min():+.1f} a {g[:, 1].max():+.1f} (médio {g[:, 1].mean():+.1f})')


if __name__ == '__main__':
    main()
