"""R36: como votaram as urnas onde estão os votos que entraram pela palavra da mesa (Adendo 36).

O voto é secreto: o log diz por qual canal cada eleitor foi liberado e nada público liga isso ao voto dele. Esta
conta dá o resultado das urnas onde esses votos estão, pesado pela quantidade deles em cada urna. Descritivo.

Uso: python3 -I scripts/analisar_R36_voto_das_urnas.py

DECISÕES QUE O REGISTRO NÃO FIXA (escritas antes de rodar)
K1. Seção entra se tem log lido e 2º turno na base com comparecimento maior que zero. Peso do canal = votos do canal
    no log da seção. Resultado da urna = L, R (Flávio), B e N do 2º turno na base, divididos pelo comparecimento.
K2. W4: a seção entra se tem 1º turno na base com L + R maior que zero; fatia do 1º turno = L sobre (L + R) do 1º
    turno, a do 2º turno = L sobre (L + R) do 2º. As médias pesadas de W4 usam só essas seções, com o mesmo peso.
    Aqui a fatia pesada é a média das fatias da seção com peso do canal (não a razão de somas de W3).
K3. W5: projeção de cada canal = (votos do canal na amostra sobre votos da amostra) vezes o comparecimento do 2º
    turno no país. Na reamostragem a parcela do canal e o resultado pesado variam juntos.
K4. W6: terços por posição depois de ordenar pela parcela de palavra da mesa (empate desfeito pela chave da seção).
    Fatia do terço = razão de somas de L e de L + R das seções do terço.
K5. Resultado oficial do país = soma da base inteira (2º turno).
"""
import collections, glob, json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analisar_R33_mesarios as A
import analisar_R33_censo as C
import analisar_R34_seguranca as S
import lib

TRAB = A.TRAB
RAIZ = C.RAIZ
SAIDA = TRAB + '/saida/r36.json'
CANAIS = ['palavra da mesa', 'S', 'MI não conferido', 'DG', 'OR', 'MI conferido', 'B', 'todos']


def canais_por_secao():
    """Refaz a classificação voto a voto do R34 e devolve {seção: contagem por canal}."""
    lista = [l.strip() for l in open(RAIZ + '/reproducao/R34_amostra_400_secoes_2t.txt') if l.strip()]
    rx = A._rx(A.DIA['2t'])
    out = {}
    for k in lista:
        uf, mun, zona, sec = k.split('|')
        fs = glob.glob(f'{TRAB}/amostra34/{uf.lower()}/{int(mun):05d}/{int(zona):04d}/{int(sec):04d}/*-log.jez')
        if not fs:
            continue
        b = open(fs[0], 'rb').read()
        linhas = []
        for txt in C.textos_do_log(b):
            for ln in txt.split('\n'):
                p = ln.split('\t')
                if len(p) >= 5 and p[0].startswith(S.DIA2):
                    linhas.append(p[4])
        ats, _ = S.atendimentos(linhas)
        r, _ = A.ler_log(b, A.DIA['2t'], rx, (int(mun), int(zona), int(sec)))
        u = C.unidades_de(r)
        c = collections.Counter()
        for a in ats:
            if not a['voto']:
                continue
            cl = S.classe(a)
            if cl == 'MI':
                x = u.get(a['mi'])
                cl = 'MI conferido' if (x is not None and x['es'] == 1 and x['conf'] == 1) else 'MI não conferido'
            c[cl] += 1
            c['todos'] += 1
        c['palavra da mesa'] = c['todos'] - c['B'] - c['MI conferido']
        out[k] = c
    return out


def contas(secs, comp_pais):
    """secs = lista de dicts por seção. Devolve as medidas de W3, W4 e W5 para cada canal."""
    R = {}
    tv = sum(s['c']['todos'] for s in secs)
    for cn in CANAIS:
        w = [s['c'][cn] for s in secs]
        sw = sum(w)
        if not sw:
            R[cn] = None
            continue
        ag = {x: sum(wi * s['r2'][x] / s['r2']['comp'] for wi, s in zip(w, secs)) / sw for x in ('L', 'R', 'B', 'N')}
        fat = ag['L'] / (ag['L'] + ag['R'])
        par = [(wi, s) for wi, s in zip(w, secs) if s['f1'] is not None]
        sp = sum(wi for wi, _ in par)
        f2 = sum(wi * s['f2'] for wi, s in par) / sp if sp else None
        f1 = sum(wi * s['f1'] for wi, s in par) / sp if sp else None
        proj = sw / tv * comp_pais
        R[cn] = {'votos_na_amostra': sw, 'parcela_dos_votos_pct': 100 * sw / tv, 'projecao_no_pais': proj,
                 'lula_pct_do_comparecimento': 100 * ag['L'], 'flavio_pct_do_comparecimento': 100 * ag['R'],
                 'brancos_pct': 100 * ag['B'], 'nulos_pct': 100 * ag['N'], 'fatia_de_lula_pct': 100 * fat,
                 'fatia_2t_media_pesada_pct': 100 * f2 if f2 is not None else None,
                 'fatia_1t_media_pesada_pct': 100 * f1 if f1 is not None else None,
                 'virada_pontos': 100 * (f2 - f1) if f1 is not None else None,
                 'se_votaram_como_a_urna': {'lula': proj * ag['L'], 'flavio': proj * ag['R'], 'brancos': proj * ag['B'],
                                            'nulos': proj * ag['N'], 'margem_de_lula': proj * (ag['L'] - ag['R'])}}
    for cn in CANAIS:
        if R[cn] and R['B']:
            R[cn]['fatia_menos_a_do_peso_B_pontos'] = R[cn]['fatia_de_lula_pct'] - R['B']['fatia_de_lula_pct']
            if R[cn]['virada_pontos'] is not None:
                R[cn]['virada_menos_a_do_peso_B_pontos'] = R[cn]['virada_pontos'] - R['B']['virada_pontos']
    return R


def folhas(d, pre=''):
    for k, v in d.items():
        if isinstance(v, dict):
            yield from folhas(v, pre + k + '/')
        elif isinstance(v, (int, float)):
            yield pre + k, v


def main():
    base = lib.carregar(RAIZ + '/dados/secoes2026.json.gz')
    cps = canais_por_secao()
    secs = []
    for k, c in sorted(cps.items()):
        s2 = base.get(k, {}).get('2')
        if not s2 or not s2.get('comp'):
            continue
        s1 = base[k].get('1')
        f1 = s1['L'] / (s1['L'] + s1['R']) if s1 and (s1['L'] + s1['R']) > 0 else None
        f2 = s2['L'] / (s2['L'] + s2['R']) if (s2['L'] + s2['R']) > 0 else None
        secs.append({'k': k, 'c': c, 'r2': s2, 'r1': s1, 'f1': f1 if f2 is not None else None, 'f2': f2})
    comp_pais = sum(s['2']['comp'] for s in base.values() if '2' in s)
    L = sum(s['2']['L'] for s in base.values() if '2' in s); Rv = sum(s['2']['R'] for s in base.values() if '2' in s)
    R = {'secoes_na_conta': len(secs), 'votos_no_log': sum(s['c']['todos'] for s in secs),
         'comparecimento_na_base_dessas_secoes': sum(s['r2']['comp'] for s in secs),
         'pais_oficial': {'comparecimento': comp_pais, 'lula': L, 'flavio': Rv, 'fatia_de_lula_pct': 100 * L / (L + Rv), 'margem_de_lula': L - Rv},
         'amostra_inteira': {'lula': sum(s['r2']['L'] for s in secs), 'flavio': sum(s['r2']['R'] for s in secs)}}
    R['amostra_inteira']['fatia_de_lula_pct'] = 100 * R['amostra_inteira']['lula'] / (R['amostra_inteira']['lula'] + R['amostra_inteira']['flavio'])
    # W2
    par = sorted(s['c']['palavra da mesa'] / s['c']['todos'] for s in secs if s['c']['todos'])
    q = lambda p: par[min(len(par) - 1, int(p * len(par)))]
    por_votos = sorted((s['c']['palavra da mesa'] for s in secs), reverse=True)
    R['W2_onde_estao'] = {'secoes_com_ao_menos_um': sum(1 for x in por_votos if x > 0), 'secoes': len(secs),
                          'parcela_por_secao_pct': {'minimo': 100 * par[0], 'q25': 100 * q(.25), 'mediana': 100 * q(.5), 'q75': 100 * q(.75), 'maximo': 100 * par[-1]},
                          'parcela_do_total_nos_10pct_de_secoes_com_mais': 100 * sum(por_votos[:len(secs) // 10]) / sum(por_votos)}
    # W3, W4, W5
    R['W3_W4_W5_por_canal'] = contas(secs, comp_pais)
    # W7
    rnd = random.Random(20261130)
    dist = collections.defaultdict(list)
    for _ in range(2000):
        am = [secs[rnd.randrange(len(secs))] for _ in secs]
        for nome, v in folhas(contas(am, comp_pais)):
            dist[nome].append(v)
    ic = {}
    for nome, vs in dist.items():
        vs.sort()
        ic[nome] = [vs[int(.025 * len(vs))], vs[int(.975 * len(vs)) - 1]]
    R['W7_intervalos_95'] = ic
    # W6
    ordem = sorted(secs, key=lambda s: (s['c']['palavra da mesa'] / s['c']['todos'], s['k']))
    n = len(ordem); tercos = []
    for i in range(3):
        g = ordem[i * n // 3:(i + 1) * n // 3]
        l2 = sum(s['r2']['L'] for s in g); r2 = sum(s['r2']['R'] for s in g)
        g1 = [s for s in g if s['f1'] is not None]
        l1 = sum(s['r1']['L'] for s in g1); r1 = sum(s['r1']['R'] for s in g1)
        l2b = sum(s['r2']['L'] for s in g1); r2b = sum(s['r2']['R'] for s in g1)
        tercos.append({'secoes': len(g), 'votos': sum(s['c']['todos'] for s in g), 'votos_palavra_da_mesa': sum(s['c']['palavra da mesa'] for s in g),
                       'parcela_de_palavra_da_mesa_de_ate_pct': [100 * g[0]['c']['palavra da mesa'] / g[0]['c']['todos'], 100 * g[-1]['c']['palavra da mesa'] / g[-1]['c']['todos']],
                       'fatia_de_lula_2t_pct': 100 * l2 / (l2 + r2), 'fatia_de_lula_1t_pct': 100 * l1 / (l1 + r1),
                       'virada_pontos': 100 * (l2b / (l2b + r2b) - l1 / (l1 + r1)), 'margem_de_lula_2t': l2 - r2})
    R['W6_tercos'] = tercos
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, 'w') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print(json.dumps(R, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
