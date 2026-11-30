"""R35: mapa dos controles da urna pelos logs (Adendo 35, commit 690546f, 30/11/2026 12:03:31 UTC). Descritivo.

Uso:
  python3 -I scripts/analisar_R35_mapa_controles.py amostra   V1 a V6 nos logs inteiros das 400 seções da amostra do Adendo 34
  python3 -I scripts/analisar_R35_mapa_controles.py pais      V5 no país: votos por faixa de hora da urna (extrato do Adendo 33)
  python3 -I scripts/analisar_R35_mapa_controles.py v7        V7: seções com voto sem mesário registrado contra as vizinhas

Decisões que o registro não fixa (escritas antes de rodar):
H1. Modelo de mensagem = a mensagem com toda sequência de dígitos trocada por N, cortada em 150 caracteres.
H2. "Qualquer dia" = todas as linhas do arquivo de log; "dia da eleição" = 25/10/2026.
H3. V5 no país: hora da própria urna, sem correção de fuso (17:00 é a hora local de encerramento em toda UF).
H4. Números de título não aparecem em nenhuma saída: os dígitos são mascarados antes de contar.
"""
import array, collections, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analisar_R33_mesarios as A
import analisar_R33_censo as C

TRAB = A.TRAB
SAIDA = TRAB + '/saida/r35.json'
DIA2 = '25/10/2026'
RX_V1 = re.compile(r'só pode|não pode|inválid|impedid|não confere|diferente do cadastro|já votou|incompleto|não permit|recus|bloque|excedid|não autoriz|negad', re.I)
RX_V2 = re.compile(r'assinatura|hash|resumo|integridade|lacre|certificad|verifica', re.I)
RX_V3 = re.compile(r'^Operador |selecionou', re.I)
RX_V4 = re.compile(r'data e hora|data/hora|relógio|ajust|horário', re.I)
RX_NUM = re.compile(r'\d+')


def grava(chave, valor):
    R = json.load(open(SAIDA)) if os.path.exists(SAIDA) else {}
    R[chave] = valor
    with open(SAIDA, 'w') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)


def tabela(cont, secs, n=60):
    return [{'ocorrencias': v, 'secoes': secs[m], 'modelo': m} for m, v in cont.most_common(n)]


def amostra():
    arqs = sorted(glob.glob(TRAB + '/amostra34/*/*/*/*/*-log.jez'))
    c = {k: collections.Counter() for k in ('V1', 'V2', 'V3', 'V4', 'modo')}
    s = {k: collections.Counter() for k in c}
    votos_por_data = collections.Counter(); secoes_por_data = collections.Counter()
    v5 = collections.Counter(); datas_v4 = collections.Counter()
    apps = collections.Counter()
    for f in arqs:
        vistos = {k: set() for k in c}
        datas = set()
        dia = []  # mensagens do dia da eleição, em ordem
        for txt in C.textos_do_log(open(f, 'rb').read()):
            for ln in txt.split('\n'):
                p = ln.split('\t')
                if len(p) < 5:
                    continue
                data, msg = p[0][:10], p[4]
                m = RX_NUM.sub('N', msg)[:150]
                if msg == 'O voto do eleitor foi computado':
                    votos_por_data[data] += 1; datas.add(data)
                if data == DIA2:
                    dia.append((p[0][11:], msg))
                    apps[p[3]] += 1
                    if RX_V1.search(msg):
                        c['V1'][m] += 1; vistos['V1'].add(m)
                for k, rx in (('V2', RX_V2), ('V3', RX_V3), ('V4', RX_V4)):
                    if rx.search(msg):
                        c[k][m] += 1; vistos[k].add(m)
                        if k == 'V4' and re.search(r'alterad|ajustad|Ajuste|atualizad', msg):
                            datas_v4[data] += 1
                if msg.startswith('Modo de carga'):
                    c['modo'][m] += 1; vistos['modo'].add(m)
        for k in c:
            for m in vistos[k]:
                s[k][m] += 1
        for d_ in datas:
            secoes_por_data[d_] += 1
        # V5
        ienc = [i for i, (h, m) in enumerate(dia) if m == 'Procedimento de encerramento confirmado']
        ican = [i for i, (h, m) in enumerate(dia) if m == 'Operador cancelou o encerramento da votação']
        if ienc:
            v5['secoes com encerramento confirmado'] += 1
            va = sum(1 for h, m in dia[ienc[-1]:] if m == 'O voto do eleitor foi computado')
            v5['votos depois do encerramento confirmado'] += va
            v5['secoes com voto depois do encerramento confirmado'] += 1 if va else 0
        if ican:
            v5['secoes com encerramento cancelado'] += 1
            vc = sum(1 for h, m in dia[ican[0]:] if m == 'O voto do eleitor foi computado')
            v5['votos depois de um encerramento cancelado'] += vc
            v5['secoes com voto depois de encerramento cancelado'] += 1 if vc else 0
        tot = sum(1 for h, m in dia if m == 'O voto do eleitor foi computado')
        v5['votos'] += tot
        for lim in ('17:00:00', '17:30:00', '18:00:00'):
            v5[f'votos de {lim[:5]} em diante'] += sum(1 for h, m in dia if m == 'O voto do eleitor foi computado' and h >= lim)
    R = {'logs': len(arqs),
         'V1_o_que_a_urna_recusa (dia da eleicao)': tabela(c['V1'], s['V1']),
         'V2_o_que_a_urna_confere_em_si_mesma (qualquer dia)': tabela(c['V2'], s['V2']),
         'V3_o_que_o_operador_pode_fazer (qualquer dia)': tabela(c['V3'], s['V3']),
         'V4_relogio (qualquer dia)': tabela(c['V4'], s['V4']), 'V4_alteracoes_por_data': dict(sorted(datas_v4.items(), key=lambda x: -x[1])[:20]),
         'V5_encerramento': dict(v5),
         'V6_votos_por_data': dict(sorted(votos_por_data.items(), key=lambda x: (x[0][6:], x[0][3:5], x[0][:2]))),
         'V6_secoes_com_voto_por_data': dict(secoes_por_data), 'V6_modo_de_carga': tabela(c['modo'], s['modo'])}
    grava('amostra', R)
    for k, v in R.items():
        if isinstance(v, list):
            print('=====', k)
            for l in v:
                print(f"{l['ocorrencias']:8d} em {l['secoes']:3d}  {l['modelo']}")
        else:
            print('=====', k, json.dumps(v, ensure_ascii=False))


def pais():
    out = {}
    for tn in ('1t', '2t'):
        c = collections.Counter(); sec = collections.Counter()
        for uf in A.UFS:
            for parte in C.partes(tn, uf):
                a = array.array('I')
                with open(parte.replace('.jsonl.gz', '.votos.bin'), 'rb') as g:
                    a.frombytes(g.read())
                import gzip
                with gzip.open(parte, 'rt', encoding='utf-8') as f:
                    for ln in f:
                        r = json.loads(ln)
                        if 'erro' in r or not r.get('nv'):
                            continue
                        v = a[r['vo']:r['vo'] + r['nv']]
                        n17 = sum(1 for t in v if t >= 61200); n1730 = sum(1 for t in v if t >= 63000); n18 = sum(1 for t in v if t >= 64800)
                        c['votos'] += len(v); c['17:00 em diante'] += n17; c['17:30 em diante'] += n1730; c['18:00 em diante'] += n18
                        sec['secoes'] += 1
                        sec['com voto de 17:00 em diante'] += 1 if n17 else 0
                        sec['com 20 votos ou mais de 17:30 em diante'] += 1 if n1730 >= 20 else 0
                        sec['com voto de 18:00 em diante'] += 1 if n18 else 0
        out[tn] = {'votos': dict(c), 'secoes': dict(sec)}
    grava('pais_V5', out)
    print(json.dumps(out, ensure_ascii=False, indent=1))


def v7():
    """V7: seções do 2º turno que receberam voto sem mesário registrado, contra as vizinhas de prédio."""
    import lib
    mesa, onde, desc, outros = C.carrega([(t, uf) for t, uf in C.pacotes_prontos() if t == '2t'])
    base = lib.carregar(C.RAIZ + '/dados/secoes2026.json.gz')
    antes = {}
    por_parte = collections.defaultdict(list)
    for k, (parte, vo, nv) in onde['2t'].items():
        por_parte[parte].append((k, vo, nv))
    for parte, itens in por_parte.items():
        a = array.array('I')
        with open(parte.replace('.jsonl.gz', '.votos.bin'), 'rb') as g:
            a.frombytes(g.read())
        for k, vo, nv in itens:
            u = mesa['2t'][k]
            if not u:
                antes[k] = (nv, nv, True)
                continue
            t0 = min(p[0] for x in u.values() for p in x[6])
            antes[k] = (sum(1 for t in a[vo:vo + nv] if t < t0), nv, False)
    linhas = []
    for k, s in base.items():
        if '1' not in s or '2' not in s or k not in antes:
            continue
        a_, b_ = s['1'], s['2']
        if a_['L'] + a_['R'] < 20 or b_['L'] + b_['R'] < 20 or not a_.get('apt') or not b_.get('apt'):
            continue
        na, nv, sem = antes[k]
        f2 = 100 * b_['L'] / (b_['L'] + b_['R']); f1 = 100 * a_['L'] / (a_['L'] + a_['R'])
        c2 = 100 * b_['comp'] / b_['apt']; c1 = 100 * a_['comp'] / a_['apt']
        linhas.append((lib.chave_local(k, b_), bool(sem and nv >= 20), bool(na >= 10), f2, c2, f2 - f1, c2 - c1))
    out = {}
    for nome, col in (('A: nenhum mesário registrado no dia', 1), ('B: 10 votos ou mais antes do primeiro registro', 2)):
        cnt = collections.Counter(l[0] for l in linhas); cnt_t = collections.Counter(l[0] for l in linhas if l[col])
        sub = [l for l in linhas if 0 < cnt_t[l[0]] < cnt[l[0]]]
        res = {'secoes_tratadas_no_total': sum(1 for l in linhas if l[col]), 'secoes_tratadas': sum(1 for l in sub if l[col]),
               'secoes_de_controle': sum(1 for l in sub if not l[col]), 'locais': len({l[0] for l in sub})}
        if res['secoes_tratadas'] >= 5:
            for nm, ci in (('fatia_de_Lula_no_2t_pontos', 3), ('comparecimento_no_2t_pontos', 4), ('mudanca_da_fatia_de_Lula_pontos', 5), ('mudanca_do_comparecimento_pontos', 6)):
                f = lib.fe_ols([l[ci] for l in sub], [1.0 if l[col] else 0.0 for l in sub], [l[0] for l in sub], nomes=['tratada'])
                b, ep = f['coef']['tratada'], f['ep']['tratada']
                lei = 'SINAL' if (b >= 1.0 and b >= 3 * ep) else ('SEM PODER' if 2.8 * ep > 1.0 else ('SEM SINAL' if abs(b) < 0.5 else 'INCONCLUSIVO'))
                res[nm] = {'diferenca': b, 'ep': ep, 'emd_2,8ep': 2.8 * ep, 'leitura': lei}
        out[nome] = res
    grava('V7', out)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    {'amostra': amostra, 'pais': pais, 'v7': v7}[sys.argv[1]]()
