"""Correção de timbre cena por cena, depois de montar_plano.py: cada fala gerada sai com um timbre um pouco diferente,
e a curva única de eq_voz_estudio.txt não cai igual em todas. Mede o espectro (espectro.py) de cada cenaNN.wav do
plano contra alvo_voz_estudio.json e aplica por cima o ganho que falta, suavizado entre bandas vizinhas e limitado
(padrão 5 dB até 4 kHz e 8 dB acima, onde a voz gerada costuma perder ar). Mantém a duração em amostras e -16 LUFS.
Guarda os originais em <pasta>/antes_da_correcao. Uso: python3 -I corrigir_eq_por_cena.py <pasta_do_plano> [--cenas 0,5]
"""
import json, os, re, shutil, subprocess, sys
import numpy as np

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import espectro


def lufs(f):
    err = subprocess.run(['ffmpeg', '-nostdin', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', err)[-1])


def main():
    pasta = sys.argv[1]
    plano = json.load(open(os.path.join(pasta, 'plano.json')))
    quais = [int(x) for x in sys.argv[sys.argv.index('--cenas') + 1].split(',')] if '--cenas' in sys.argv else range(len(plano['cenas']))
    al = json.load(open(os.path.join(AQUI, 'alvo_voz_estudio.json')))
    antes = os.path.join(pasta, 'antes_da_correcao'); os.makedirs(antes, exist_ok=True)
    def medir(arqs):
        tmp = os.path.join(pasta, '_esp.json')
        subprocess.run([sys.executable, '-I', os.path.join(AQUI, 'espectro.py'), '--json', tmp] + arqs, capture_output=True, check=True)
        e = json.load(open(tmp)); os.remove(tmp)
        c = np.array(e['centros_hz'], float); a = np.interp(np.log(c), np.log(al['centros_hz']), al['alvo_db'])
        return c, {os.path.basename(k): np.array(v['bandas_db']) - a for k, v in e['curvas'].items()}
    for i in quais:
        nome = f'cena{i:02d}.wav'; dst = os.path.join(pasta, nome); src = os.path.join(antes, nome)
        if not os.path.exists(src):
            shutil.copy(dst, src)
        c, d = medir([src]); d = d[nome]
        g = np.where((c >= 100) & (c <= 10000), -d, 0.0)
        gs = g.copy(); gs[1:-1] = 0.25 * g[:-2] + 0.5 * g[1:-1] + 0.25 * g[2:]
        gs = np.where(c <= 4000, np.clip(gs, -5, 5), np.clip(gs, -8, 8))
        ent = ';'.join(f'entry({int(f)},{x:.2f})' for f, x in zip(c, gs))
        n = int(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=duration_ts', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout.strip())
        tmp = dst + '.tmp.wav'
        af = f"firequalizer=gain_entry='entry(20,0);{ent};entry(20000,0)':delay=0.05:wfunc=hann,atrim=start_sample=2400,asetpts=N/SR/TB,apad=whole_len={n},atrim=end_sample={n}"
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', src, '-af', af, '-c:a', 'pcm_s16le', tmp], check=True)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-af', f'volume={-16.0 - lufs(tmp):.2f}dB,alimiter=limit=0.84:level=disabled', '-c:a', 'pcm_s16le', dst], check=True)
        os.remove(tmp)
        _, d2 = medir([dst]); d2 = d2[nome]; u = (c >= 100) & (c <= 10000)
        print(f'{nome} {plano["cenas"][i]["tipo"]:14s} desvio médio {np.abs(d[u]).mean():.1f} -> {np.abs(d2[u]).mean():.1f} dB, maior {np.abs(d[u]).max():.1f} -> {np.abs(d2[u]).max():.1f}')


if __name__ == '__main__':
    main()
