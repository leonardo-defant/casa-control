"""R35: mapa dos controles da urna pelos logs (Adendo 35, commit 690546f, 30/11/2026 12:03:31 UTC). Descritivo.

Uso:
  python3 -I scripts/analisar_R35_mapa_controles.py amostra   V1 a V6 nos logs inteiros das 400 seções da amostra do Adendo 34
  python3 -I scripts/analisar_R35_mapa_controles.py pais      V5 no país: votos por faixa de hora da urna (extrato do Adendo 33)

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


if __name__ == '__main__':
    {'amostra': amostra, 'pais': pais}[sys.argv[1]]()
