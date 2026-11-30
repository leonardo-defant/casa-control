"""R33, análise: censo dos títulos de mesário repetidos e testes M1 a M9 do Adendo 33.

Registro: Adendo 33, commit 26e8b09 (30/11/2026 00:35:06 UTC). Leitor e decisões D1 a D7: analisar_R33_mesarios.py.
Este arquivo foi escrito enquanto os pacotes eram lidos, ANTES de qualquer contagem de título repetido.

Uso:
  python3 -I scripts/analisar_R33_censo.py m1site      casos citados pelos logs baixados do site (segundo caminho)
  python3 -I scripts/analisar_R33_censo.py censo        tudo o que já foi lido dos pacotes; grava o json de trabalho
  python3 -I scripts/analisar_R33_censo.py relatorio    grava resultados/R33_mesarios_repetidos.json

DECISÕES ACRESCENTADAS AQUI (antes de contar)
E1. Unidade = (turno, seção, título) com pelo menos uma linha "registrado" ou "já registrado" no dia (D2). Hora = o
    primeiro "Pedido de leitura" do título na seção no dia. "Eleitor da seção" = alguma linha diz que é; "conferida" =
    alguma linha "Realizada a conferência" no registro desse título na seção.
E2. Classes de um título repetido no turno, pelo par mais distante entre as seções em que aparece: mesmo local de
    votação (pela base secoes2026), mesmo município, municípios diferentes da mesma UF, UFs diferentes.
E3. M3 usa só títulos presentes em exatamente duas seções no turno, de municípios diferentes da mesma UF. O sorteio
    da régua é de pares de unidades de seções de municípios diferentes da mesma UF e turno, na proporção das UFs dos
    pares observados. Semente 20261130.
E4. M4(b): S calculado com vetores de presença por segundo; d inteiro de -900 a +900. Se o número de pares passar de
    2.000, sorteio 2.000 (semente 20261130) e digo.
E5. M6: seção tratada = tem título repetido entre municípios em algum dos dois turnos. Regressão por seção com efeito
    fixo de local e erro agrupado por local; só locais com seção tratada e não tratada. Sem peso.
E6. M9: distância entre títulos = número de posições diferentes com os dois números alinhados em 12 dígitos; conta
    também a troca de dois dígitos vizinhos (que dá distância 2) e, à parte, distância 3.
E7. "Número de preenchimento" (M2 e M4): título presente em 5 ou mais seções no mesmo turno. É relatado à parte e
    fica fora de M3; em M4(a) pares que só compartilham números de preenchimento não contam como sinal.
E8. M9b, acrescentado antes de contar (não está no registro; sai como exploratório): quantas repetições o acaso
    daria se a explicação do TSE valesse. T = unidades com erro de digitação identificado pela regra (ii) de M9, em
    qualquer seção. q = parcela dos números a 2 dígitos de distância de um título real de mesário, com dígito
    verificador válido, que estão registrados como mesário em outra seção no mesmo turno (medida em 5.000 títulos
    sorteados, semente 20261130). Esperado pelo acaso = T x q. Comparo com o número observado de títulos repetidos em
    que um dos lados é erro identificado. A conta supõe erro uniforme entre os vizinhos válidos; é ordem de grandeza.
E9. Cobertura: enquanto nem todos os pacotes foram lidos, toda contagem vale para as UFs e turnos lidos e isso é
    dito no resultado. Repetição entre UFs só é contada entre UFs lidas no mesmo turno.
"""
import array, collections, glob, gzip, hashlib, io, json, math, os, random, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analisar_R33_mesarios as A

TRAB = A.TRAB
EXT = A.EXT
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARGEM = 4430191
FUSO = {'AC': -2, 'AM': -1, 'RR': -1, 'RO': -1, 'MT': -1, 'MS': -1}
SEMENTE = 20261130


def sal():
    f = TRAB + '/sal.txt'
    if not os.path.exists(f):
        open(f, 'w').write(hashlib.sha256(os.urandom(32)).hexdigest())
    return open(f).read().strip()


_SAL = None


def pseud(tit):
    global _SAL
    if _SAL is None:
        _SAL = sal()
    return hashlib.sha256((_SAL + tit).encode()).hexdigest()[:10]


def dv_ok(tit):
    """Dígitos verificadores do título (D6)."""
    t = tit.zfill(12)
    if len(t) != 12 or not t.isdigit():
        return False
    n = [int(c) for c in t]
    uf = t[8:10]
    r1 = sum(n[i] * (i + 2) for i in range(8)) % 11
    if r1 == 10:
        d1 = 0
    elif r1 == 0 and uf in ('01', '02'):
        d1 = 1
    else:
        d1 = r1
    r2 = (n[8] * 7 + n[9] * 8 + d1 * 9) % 11
    if r2 == 10:
        d2 = 0
    elif r2 == 0 and uf in ('01', '02'):
        d2 = 1
    else:
        d2 = r2
    return n[10] == d1 and n[11] == d2


def unidades_de(r):
    """Do extrato de uma seção devolve {titulo: unidade} (E1) e contagens à parte."""
    u = {}
    for g in r.get('reg', []):
        t, tit, fase, es, conf, rg, t_rg, bi = g
        x = u.get(tit)
        if x is None:
            x = u[tit] = {'t': t, 'es': None, 'conf': None, 'rg': 0, 'fases': set(), 'n': 0}
        x['t'] = min(x['t'], t)
        if es == 1:
            x['es'] = 1
        elif es == 0 and x['es'] is None:
            x['es'] = 0
        if conf == 1:
            x['conf'] = 1
        elif conf == 0 and x['conf'] is None:
            x['conf'] = 0
        if rg:
            x['rg'] += 1
            if fase:
                x['fases'].add(fase)
        x['n'] += 1
    hb = r.get('hb', {})
    out = {}
    for tit, x in u.items():
        if x['rg']:
            h = hb.get(tit)
            x['hb'] = h[0] if h else 0
            x['hb_t'] = h[1:] if h else None
            x['fases'] = ''.join(sorted(x['fases']))
            out[tit] = x
    return out


def partes(turno, uf):
    return sorted(glob.glob(f'{EXT}/{turno}_{uf}.p*.jsonl.gz'))


def pacotes_prontos():
    out = []
    for turno in ('1t', '2t'):
        for uf in A.UFS:
            if A._estado_pacote(turno, uf).get('fim'):
                out.append((turno, uf))
    return out


def ler_extrato(turno, uf):
    for p in partes(turno, uf):
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            for ln in f:
                yield p, json.loads(ln)


# ---------------------------------------------------------------- logs baixados do site (segundo caminho)
def ler_site(turno, ufmun):
    """ufmun = lista de (uf, municipio). Devolve {chave: (extrato, votos)} dos logs em TRAB/site."""
    dia = A.DIA[turno]
    rx = A._rx(dia)
    out = {}
    for uf, mun in ufmun:
        base = f'{TRAB}/site/{"t1" if turno == "1t" else "t2"}/{uf.lower()}/{mun:05d}'
        for f in sorted(glob.glob(base + '/*/*/*-log.jez')):
            pz, ps = f.split('/')[-3], f.split('/')[-2]
            zona, sec = int(pz), int(ps)
            try:
                r, v = A.ler_log(open(f, 'rb').read(), dia, rx, (mun, zona, sec))
            except Exception as ex:
                r, v = {'erro': repr(ex)[:200]}, []
            out[f'{uf}|{mun}|{zona}|{sec}'] = (r, v)
    return out


def hms(t):
    return f'{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}'


def pares_entre(mesa_a, mesa_b):
    """mesa = {chave: {titulo: unidade}}. Títulos registrados nos dois conjuntos de seções."""
    ia = collections.defaultdict(list)
    for k, u in mesa_a.items():
        for tit in u:
            ia[tit].append(k)
    out = []
    for k, u in mesa_b.items():
        for tit, xb in u.items():
            for ka in ia.get(tit, []):
                if ka != k:
                    xa = mesa_a[ka][tit]
                    out.append({'pseud': pseud(tit), 'dv_ok': dv_ok(tit), 'a': ka, 'b': k, 'hora_a': hms(xa['t']), 'hora_b': hms(xb['t']),
                                'dif_s': xb['t'] - xa['t'], 'es_a': xa['es'], 'es_b': xb['es'], 'conf_a': xa['conf'], 'conf_b': xb['conf'],
                                'fases_a': xa['fases'], 'fases_b': xb['fases'], 'liberou_a': xa['hb'], 'liberou_b': xb['hb'],
                                'mesa_a': len(mesa_a[ka]), 'mesa_b': len(u), 'titulos_em_comum': len(set(mesa_a[ka]) & set(u))})
    return out


def m1site():
    mc = json.load(open(TRAB + '/municipios_citados.json'))
    casos = [('1t', 'PA|BRAGANCA', 'PA|RIO MARIA'), ('2t', 'BA|PORTO SEGURO', 'BA|CASA NOVA')]
    for turno, a, b in casos:
        ua, ub = a.split('|')[0], b.split('|')[0]
        sa = ler_site(turno, [(ua, mc[a]['cd'])])
        sb = ler_site(turno, [(ub, mc[b]['cd'])])
        ma = {k: unidades_de(r) for k, (r, v) in sa.items()}
        mb = {k: unidades_de(r) for k, (r, v) in sb.items()}
        print(turno, a, len(sa), 'logs,', sum(len(x) for x in ma.values()), 'unidades;', b, len(sb), 'logs,', sum(len(x) for x in mb.values()), 'unidades')
        for p in pares_entre(ma, mb):
            print('  ', json.dumps(p, ensure_ascii=False))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'm1site':
        m1site()
    else:
        raise SystemExit('comando ainda não escrito: ' + cmd)
