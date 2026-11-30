"""R33, análise: censo dos títulos de mesário repetidos e testes M1 a M9 do Adendo 33.

Registro: Adendo 33, commit 26e8b09 (30/11/2026 00:35:06 UTC). Leitor e decisões D1 a D7: analisar_R33_mesarios.py.
Este arquivo foi escrito enquanto os pacotes eram lidos, ANTES de qualquer contagem de título repetido.

Uso:
  python3 -I scripts/analisar_R33_censo.py m1site      casos citados pelos logs baixados do site (segundo caminho)
  python3 -I scripts/analisar_R33_censo.py censo        tudo o que já foi lido dos pacotes; grava o json de trabalho
  python3 -I scripts/analisar_R33_censo.py fichas       fichas dos casos citados e conferência site x pacote
  python3 -I scripts/analisar_R33_censo.py casos        E11, E12, E13, E15 e E16 (exploratório); grava a lista de seções a baixar do site
  python3 -I scripts/analisar_R33_censo.py m5site       E11: mensagens de eleitor impedido nos logs inteiros dos casos de M5
  python3 -I scripts/analisar_R33_censo.py e12b         E14: esperado pelo acaso casado com o tipo de erro
  python3 -I scripts/analisar_R33_censo.py e18          E18: distância e velocidade necessária (tese de segurança)
  python3 -I scripts/analisar_R33_censo.py relatorio    grava resultados/R33_mesarios_repetidos.json (sem números de título)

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
E10. ESCRITO DEPOIS DE VER O PRIMEIRO CASO (Bragança e Rio Maria, pelos logs do site; 30/11, antes do censo). O caso
    mostrou duas coisas que o registro não previa. (a) A diferença de 2 segundos é entre os registros do ENCERRAMENTO
    nas duas seções, não entre os primeiros registros do dia. Por isso M1 passa a usar a menor diferença entre
    quaisquer linhas de registro do título nas duas seções (a leitura mais favorável à alegação), e M3 ganha uma
    leitura secundária com a mesma medida, no observado e no sorteio. A leitura registrada de M3 (primeiros
    registros) continua sendo a principal. (b) Em Rio Maria o número repetido só aparece no encerramento, e o
    mesário que tinha se registrado de manhã com outro número some: os dois números diferem em 6 posições, mas por
    2 erros de tecla (distância de edição 2: um dígito a menos e um a mais, que deslocam os do meio). A regra (ii)
    de M9, com posições diferentes e só contra o outro turno, não acharia esse caso. M9 é aplicado como registrado e,
    à parte, com a REGRA AJUSTADA: X na seção Y é erro identificado se existe na mesa de Y, em qualquer fase dos dois
    turnos, um título d com distância de edição até 2 de X, e X e d nunca foram registrados na mesma fase do mesmo
    turno. Calibração da regra ajustada por placebo: a mesma regra com um título sorteado de outra seção da mesma UF
    no lugar de X (200 mil sorteios); a taxa do placebo é o falso positivo. A regra ajustada é pós-resultado e sai
    marcada como exploratória. M9b usa T pelas duas regras e q por dois tipos de vizinho (2 posições trocadas; um
    dígito tirado e outro posto entre os 8 primeiros).
E9. Cobertura: enquanto nem todos os pacotes foram lidos, toda contagem vale para as UFs e turnos lidos e isso é
    dito no resultado. Repetição entre UFs só é contada entre UFs lidas no mesmo turno.

DECISÕES E11 A E13: ESCRITAS DEPOIS DO CENSO PARCIAL (14 UFs nos dois turnos, 30/11, por volta de 04:40 UTC) E ANTES DE ABRIR OS
LOGS DOS CASOS DE M5 E DE RODAR AS CONTAS NOVAS. São pós-resultado e saem marcadas como exploratórias.
E11. M5 pela letra deu SINAL DURO no parcial: 6 títulos aparecem como "eleitor da seção" em duas seções no mesmo
    turno, todos dentro de um município. O critério supunha que um título só está no cadastro de uma urna. As
    mensagens da própria urna põem a suposição em dúvida: existem "Eleitor impedido - eleitor convocado pela Justiça
    Eleitoral" e "Eleitor impedido - solicitou voto em trânsito", ou seja, a urna de origem continua com o eleitor
    que foi deslocado. M5 continua relatado pela letra. À parte, cada caso é aberto (log inteiro das duas seções nos
    dois turnos, pelo site) e classificado pelo que o log mostra:
    (a) mesma pessoa nas duas, pela digital: "Realizada a conferência da biometria" nas duas seções;
    (b) compatível com uma pessoa só: não é (a), as duas seções são do mesmo município e os registros não coincidem
        no tempo (menor diferença entre linhas de registro de 60 s ou mais no mesmo local; 600 s ou mais em locais
        diferentes);
    (c) não explicado: o resto.
    Relato também as fases em cada seção, se o título volta no outro turno e se a mensagem "Eleitor impedido -
    eleitor convocado pela Justiça Eleitoral" aparece no log de alguma das duas seções no dia.
E12. M9b por classe. O q (parcela dos vizinhos válidos de um título real que são título de mesário registrado no
    mesmo turno) é separado por onde está o vizinho achado em relação à seção do título sorteado: mesmo local, mesmo
    município, outro município da mesma UF, outra UF. Esperado entre municípios = erros de tecla identificados
    (T2/2) x q entre municípios; comparo com os pares entre municípios em que um lado é erro identificado. Conto
    também, em todas as classes, os títulos repetidos em que um lado é erro identificado.
E13. Tabela dos pares entre municípios (todos, um por linha, sem número de título): mesma zona eleitoral ou não;
    de cada lado, fases registradas nos dois turnos, eleitor da seção, digital, liberações, e a distância de edição
    até o título mais próximo da mesa da seção que nunca foi registrado na mesma fase (até 4). Tipos:
    (1) mesma zona eleitoral; (2) erro de tecla identificado (regra ajustada, distância até 2) em um lado;
    (3) um lado da casa (eleitor da seção ou 3 fases ou mais) e o outro avulso (1 ou 2 fases, sem par);
    (4) os dois avulsos; (5) os dois da casa. Um par entra no primeiro tipo que servir, nesta ordem: 2, 1, 5, 3, 4.
    Números de preenchimento (E7): descrevo um a um por seção, fase e hora, sem o número.
E14. ESCRITA DEPOIS DA PRIMEIRA RODADA DE E12 (parcial, 14 UFs). E12 deu esperado de 28 coincidências entre
    municípios por turno contra 6 e 4 observadas com erro identificado. Abrindo os pares de uma UF (RS, 431 pares)
    vi que o erro de tecla real não é uniforme entre os vizinhos: quase sempre começa no segundo dígito (zero à
    esquerda a mais ou a menos) e joga o número para outra faixa da numeração, onde há menos mesários. E12 fica
    relatado como rodou. E12b refaz a conta casada com o tipo de erro: (1) erro = par de títulos da mesma seção, a
    até 2 erros de tecla, nunca registrados na mesma fase do mesmo turno; lado errado = o que tem menos fases nos
    dois turnos (empate fica fora); (2) de cada erro tiro a operação (tirar o dígito da posição i e pôr o dígito v
    na posição j; ou trocar os dígitos das posições i e j pelos digitados); (3) aplico a mesma operação a 300
    títulos reais sorteados da mesma UF do número (semente 20261130) e meço, entre os resultados com dígito
    verificador válido, a parcela que é título de mesário registrado em outra seção no mesmo turno; (4) esperado =
    soma dessas parcelas sobre os erros do turno; observado = lados errados que estão registrados em outra seção no
    mesmo turno. Por classe (mesmo local, mesmo município, entre municípios). Exploratório.
E15. Escrita depois de abrir as fichas dos pares (parcial): um dos pares entre UFs usa um número com a sequência
    toda em zeros, que passa no dígito verificador sem ser título de ninguém. Conto, por turno, as unidades cujo
    número tem os 8 dígitos da sequência iguais a zero ou no máximo 2 dígitos distintos nos 12, com seções, fases e
    liberações. Descritivo.
E16. Escrita antes de rodar. M6 (registrado) mede a mudança entre os turnos nas seções com repetição entre
    municípios. Uma seção fantasma nos dois turnos não apareceria na mudança, e a repetição dentro do mesmo
    município (locais diferentes) ficou fora. Por isso repito a comparação, com efeito fixo de local e erro agrupado
    por local, para dois tratamentos (repetição entre municípios; repetição no mesmo município em locais
    diferentes; números de preenchimento fora) e quatro medidas: mudança da fatia de Lula, mudança do
    comparecimento, fatia de Lula no 2º turno e comparecimento no 2º turno (níveis). Mesmos limiares de M6.
    Exploratório.
E17. Escrita antes de rodar. Pergunta do vídeo: "o que mais o sistema aceita sem conferir?". Hipótese: se houvesse
    voto lançado pela mesa onde ninguém da mesa foi conferido, as seções com mesa sem nenhum membro conferido
    teriam mais comparecimento e mais voto em Lula que as vizinhas de prédio. Tratada = seção do 2º turno em que
    nenhum mesário registrado é eleitor da seção com a digital conferida ("Realizada a conferência"). Controle =
    seções do mesmo local com pelo menos um membro conferido. Efeito fixo de local, erro agrupado por local.
    Medidas: fatia de Lula e comparecimento no 2º turno e as mudanças entre os turnos. SINAL se a fatia de Lula ou
    o comparecimento for 1,0 ponto ou mais maior nas tratadas, com 3 erros-padrão; SEM SINAL se a diferença for
    menor que 0,5 em módulo com efeito mínimo detectável até 1,0. Relato também as liberações por mesário por 100
    votos nos dois grupos. Exploratório.
E18. ESCRITA DEPOIS DA OBSERVAÇÃO DO LÉO (30/11, 05:35 UTC) E ANTES DE ABRIR AS COORDENADAS. A tese do vídeo é
    também de segurança: mesma hora e centenas de km provam que pelo menos um dos dois registros não é do dono do
    número, logo a urna aceita como mesário quem digita um número que não é seu. M3 (os segundos são anormais?)
    responde a outra pergunta; fica como rodou, com essa ressalva. Medida nova, para cada título registrado em
    seções de LOCAIS diferentes no mesmo turno (mesmo município em locais diferentes, entre municípios e entre UFs;
    números de preenchimento à parte):
    - distância em linha reta entre os dois locais, pelas coordenadas do arquivo de locais de votação do TSE
      (eleitorado_local_votacao_2026). Local sem coordenada: uso a mediana das coordenadas dos locais do município
      e marco o par como aproximado;
    - presença do título numa seção = cada linha de pedido de leitura e a primeira e a última liberação de eleitor
      atribuída ao título, em hora de Brasília (D4);
    - velocidade necessária = distância / menor diferença entre presenças nas duas seções.
    Classes: IMPOSSÍVEL PARA UMA PESSOA se a distância é de 2 km ou mais e a velocidade passa de 150 km/h (ou a
    diferença é zero); dentro dela, IMPOSSÍVEL ATÉ DE AVIÃO acima de 900 km/h; POSSÍVEL até 60 km/h ou distância
    menor que 2 km; DUVIDOSO entre 60 e 150. Relógio de urna pode estar errado: refaço somando 10 minutos à menor
    diferença e relato as duas contas. Leitura: cada caso impossível é um registro em que a urna aceitou, com
    certeza, um número que não é de quem digitou, de pelo menos um dos dois lados. É a contagem dura da tese de
    segurança e não é teste de fraude. Relato junto o piso de números aceitos sem ser do dono: casos impossíveis,
    erros de tecla identificados (E14) e números com a sequência em zeros (E15).
E19. Escrita depois de ver, na saída parcial de E18, duas duplas de seções do mesmo município, em prédios a 12 km
    e 23 km, com TRÊS números de mesário em comum. M4(a) só tinha contado títulos em comum entre municípios. Conto
    agora todas as duplas de seções de locais diferentes (qualquer classe) pelo número de títulos em comum no
    turno; para as que têm 2 ou mais, relato distância, menor diferença de hora, a medida S de log copiado (E4) e
    a composição das duas mesas. Limiar de M4 mantido: S de 0,5 ou mais seria marca de log copiado.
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
            x.setdefault('ts', []).append((t, fase))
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
    if A._estado_pacote(turno, uf).get('fim'):
        return sorted(glob.glob(f'{EXT}/{turno}_{uf}.p*.jsonl.gz'))
    return sorted(glob.glob(f'{EXT}/{turno}_{uf}.s*of*.p*.jsonl.gz'))


def pacotes_prontos():
    out = []
    for turno in ('1t', '2t'):
        for uf in A.UFS:
            if A.pacote_pronto(turno, uf):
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
                    dm, ha, hb_ = min((abs(p[0] - q[0]), p, q) for p in xa['ts'] for q in xb['ts'])
                    out.append({'pseud': pseud(tit), 'dv_ok': dv_ok(tit), 'a': ka, 'b': k, 'hora_a': hms(xa['t']), 'hora_b': hms(xb['t']),
                                'dif_s': xb['t'] - xa['t'], 'menor_dif_s': dm, 'linhas_mais_proximas': [hms(ha[0]) + ' ' + str(ha[1]), hms(hb_[0]) + ' ' + str(hb_[1])], 'es_a': xa['es'], 'es_b': xb['es'], 'conf_a': xa['conf'], 'conf_b': xb['conf'],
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


# ---------------------------------------------------------------- censo
def carrega(prontos):
    """mesa[turno][chave] = {tit: (t, es, conf, fases, hb, nrg)}; onde[turno][chave] = (parte, vo, nv)."""
    mesa = {'1t': {}, '2t': {}}
    onde = {'1t': {}, '2t': {}}
    desc = {'1t': collections.Counter(), '2t': collections.Counter()}
    outros = collections.Counter()
    for turno, uf in prontos:
        for parte, r in ler_extrato(turno, uf):
            k = r['k']
            c = desc[turno]
            c['logs'] += 1
            if 'erro' in r:
                c['logs_ilegiveis'] += 1
                continue
            u = unidades_de(r)
            mesa[turno][k] = {tit: (x['t'], x['es'], x['conf'], x['fases'], x['hb'], x['rg'], tuple(x['ts']), tuple(x['hb_t']) if x['hb_t'] else ()) for tit, x in u.items()}
            onde[turno][k] = (parte, r['vo'], r['nv'])
            c['unidades'] += len(u)
            c['secoes_sem_mesario_registrado'] += (0 if u else 1)
            c['linhas_registrado'] += sum(1 for g in r['reg'] if g[5] == 1)
            c['linhas_ja_registrado'] += sum(1 for g in r['reg'] if g[5] == 2)
            c['pedido_sem_registro'] += sum(1 for g in r['reg'] if g[5] == 0)
            c['titulo_invalido_digitado'] += len(r['inv'])
            c['registros_de_bloco_de_outra_secao'] += len(r['fora'])
            c['blocos_aninhados'] += r['nb'] - 1
            c['votos'] += r['nv']
            for tit, x in u.items():
                c['es_' + {1: 'sim', 0: 'nao', None: 'sem_linha'}[x['es']]] += 1
                if x['es'] == 1:
                    c['es_sim_conf_' + {1: 'bateu', 0: 'nao_bateu', None: 'sem_linha'}[x['conf']]] += 1
                if not dv_ok(tit):
                    c['dv_invalido'] += 1
                if len(tit) != 12:
                    c['titulo_fora_de_12_digitos'] += 1
                c['liberacoes_por_mesario_registrado'] += x['hb']
            c['liberacoes_total'] += sum(v[0] for v in r['hb'].values())
            c['liberacoes_por_titulo_nao_registrado'] += sum(v[0] for tit, v in r['hb'].items() if tit not in u)
            for kk, q in r.get('outros', {}).items():
                outros[kk] += q
    return mesa, onde, desc, outros


def classe_de(chaves, base, tn):
    ufs = {k.split('|')[0] for k in chaves}
    if len(ufs) > 1:
        return 'UFs diferentes'
    muns = {tuple(k.split('|')[:2]) for k in chaves}
    if len(muns) > 1:
        return 'municipios diferentes, mesma UF'
    locs = set()
    for k in chaves:
        s = base.get(k, {}).get(tn)
        locs.add((k.split('|')[2], s['loc']) if s else ('?', k))
    return 'mesmo municipio, locais diferentes' if len(locs) > 1 else 'mesmo local'


def dist(a, b):
    a, b = a.zfill(12), b.zfill(12)
    return sum(1 for x, y in zip(a, b) if x != y)


def vizinha(a, b):
    """Troca de dois dígitos vizinhos."""
    a, b = a.zfill(12), b.zfill(12)
    d = [i for i in range(12) if a[i] != b[i]]
    return len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]]


def lev(a, b, teto=3):
    """Distância de edição (inserir, tirar ou trocar um dígito). Para cedo se passar do teto."""
    if abs(len(a) - len(b)) > teto:
        return teto + 1
    p = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        c = [i]
        for j, y in enumerate(b, 1):
            c.append(min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (x != y)))
        if min(c) > teto:
            return teto + 1
        p = c
    return p[-1]


def votos_de(onde, turno, k, cache={}):
    parte, vo, nv = onde[turno][k]
    f = parte.replace('.jsonl.gz', '.votos.bin')
    a = array.array('I')
    with open(f, 'rb') as g:
        g.seek(vo * 4)
        a.fromfile(g, nv)
    return a


def S_par(va, vb, desloc=0):
    import numpy as np
    a = np.unique(np.asarray(va, dtype=np.int64))
    b = np.unique(np.asarray(vb, dtype=np.int64)) + desloc
    if len(a) < 20 or len(b) < 20:
        return None
    d = (b[None, :] - a[:, None]).ravel()
    d = d[(d >= -900) & (d <= 900)]
    if len(d) == 0:
        return 0.0
    c = np.bincount(d + 900, minlength=1801)
    return float(c.max()) / min(len(a), len(b))


def binom_cauda(x, n, p):
    """P(X >= x) para Binomial(n, p)."""
    if x <= 0:
        return 1.0
    if p <= 0:
        return 0.0
    tot = 0.0
    for i in range(x, n + 1):
        tot += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(p) + (n - i) * math.log1p(-p))
    return min(1.0, tot)


def censo():
    import numpy as np
    sys.path.insert(0, RAIZ + '/scripts')
    import lib
    rnd = random.Random(SEMENTE)
    prontos = pacotes_prontos()
    cob = {tn: sorted(uf for t, uf in prontos if t == tn) for tn in ('1t', '2t')}
    A.P('pacotes prontos:', cob)
    mesa, onde, desc, outros = carrega(prontos)
    base = lib.carregar(RAIZ + '/dados/secoes2026.json.gz')
    TN = {'1t': '1', '2t': '2'}
    R = {'cobertura': cob, 'descritivo_M7': {tn: dict(desc[tn]) for tn in desc}, 'modelos_de_mensagem_nao_previstos': dict(outros)}
    # secoes da base nas UFs lidas
    for tn in ('1t', '2t'):
        nb = sum(1 for k, s in base.items() if k.split('|')[0] in cob[tn] and TN[tn] in s)
        R['descritivo_M7'][tn]['secoes_na_base_nas_UFs_lidas'] = nb
        R['descritivo_M7'][tn]['secoes_lidas'] = len(mesa[tn])
        R['descritivo_M7'][tn]['secoes_lidas_fora_da_base'] = sum(1 for k in mesa[tn] if TN[tn] not in base.get(k, {}))
    # indice
    idx = {}
    for tn in ('1t', '2t'):
        d = collections.defaultdict(list)
        for k, u in mesa[tn].items():
            for tit in u:
                d[tit].append(k)
        idx[tn] = d
    # ---------------- M2
    M2 = {}
    rep = {}
    for tn in ('1t', '2t'):
        r = {t: ks for t, ks in idx[tn].items() if len(ks) >= 2}
        rep[tn] = r
        cl = collections.Counter(); mult = collections.Counter(); sec_env = collections.defaultdict(set)
        cl_sem_preench = collections.Counter()
        for tit, ks in r.items():
            c = classe_de(ks, base, TN[tn])
            cl[c] += 1
            mult[min(len(ks), 20)] += 1
            if len(ks) < 5:
                cl_sem_preench[c] += 1
            for k in ks:
                sec_env[c].add(k)
        preench = sorted(((len(ks), tit) for tit, ks in r.items() if len(ks) >= 5), reverse=True)
        entre = set(); entre_sp = set()
        for tit, ks in r.items():
            c = classe_de(ks, base, TN[tn])
            if c in ('UFs diferentes', 'municipios diferentes, mesma UF'):
                entre.update(ks)
                if len(ks) < 5:
                    entre_sp.update(ks)
        M2[tn] = {'unidades': desc[tn]['unidades'], 'titulos_distintos': len(idx[tn]), 'titulos_repetidos': len(r),
                  'por_classe': dict(cl), 'por_classe_sem_numeros_de_preenchimento': dict(cl_sem_preench),
                  'por_numero_de_secoes (20 = 20 ou mais)': {str(k): v for k, v in sorted(mult.items())},
                  'secoes_envolvidas_por_classe': {c: len(s) for c, s in sec_env.items()},
                  'secoes_com_repeticao_entre_municipios': len(entre),
                  'secoes_com_repeticao_entre_municipios_sem_preenchimento': len(entre_sp),
                  'numeros_de_preenchimento (5 ou mais secoes)': [
                      {'pseud': pseud(tit), 'secoes': n, 'ufs': len({k.split('|')[0] for k in r[tit]}),
                       'municipios': len({tuple(k.split('|')[:2]) for k in r[tit]}), 'dv_ok': dv_ok(tit),
                       'digitos_distintos': len(set(tit)), 'uf_do_numero': tit.zfill(12)[8:10],
                       'eleitor_da_secao_em': sum(1 for k in r[tit] if mesa[tn][k][tit][1] == 1)} for n, tit in preench[:60]]}
        M2[tn]['_entre'] = entre; M2[tn]['_entre_sp'] = entre_sp
    R['M2'] = {tn: {k: v for k, v in M2[tn].items() if not k.startswith('_')} for tn in M2}
    # ---------------- M1
    mc = json.load(open(TRAB + '/municipios_citados.json'))
    casos = [('PA|BRAGANCA', 'PA|RIO MARIA', 2), ('SP|LIMEIRA', 'SP|SAO PAULO', 23), ('BA|PORTO SEGURO', 'BA|CASA NOVA', 22),
             ('BA|RIBEIRA DO POMBAL', 'RJ|RIO DE JANEIRO', 120)]
    M1 = []
    for a, b, citado in casos:
        for tn in ('1t', '2t'):
            ua, ub = a.split('|')[0], b.split('|')[0]
            if ua not in cob[tn] or ub not in cob[tn]:
                M1.append({'caso': f'{a} x {b}', 'turno': tn, 'estado': 'pacote ainda não lido'})
                continue
            pa = f'{ua}|{mc[a]["cd"]}|'; pb = f'{ub}|{mc[b]["cd"]}|'
            ma = {k: {t: {'t': x[0], 'es': x[1], 'conf': x[2], 'fases': x[3], 'hb': x[4], 'ts': x[6]} for t, x in u.items()} for k, u in mesa[tn].items() if k.startswith(pa)}
            mb = {k: {t: {'t': x[0], 'es': x[1], 'conf': x[2], 'fases': x[3], 'hb': x[4], 'ts': x[6]} for t, x in u.items()} for k, u in mesa[tn].items() if k.startswith(pb)}
            ps = pares_entre(ma, mb)
            for p_ in ps:
                tit = None
            if not ps:
                leitura = 'NÃO ACHADO'
            elif any(abs(p_['menor_dif_s'] - citado) <= 5 for p_ in ps):
                leitura = 'CONFIRMADO'
            else:
                leitura = 'PARCIAL'
            M1.append({'caso': f'{a} x {b}', 'turno': tn, 'diferenca_citada_s': citado, 'secoes_a': len(ma), 'secoes_b': len(mb),
                       'leitura': leitura, 'pares': ps})
    R['M1'] = M1
    # ---------------- M3
    M3 = {}
    for tn in ('1t', '2t'):
        obs = []
        for tit, ks in rep[tn].items():
            if len(ks) == 2 and classe_de(ks, base, TN[tn]) == 'municipios diferentes, mesma UF':
                ta = mesa[tn][ks[0]][tit][0]; tb = mesa[tn][ks[1]][tit][0]
                dm = min(abs(p_[0] - q_[0]) for p_ in mesa[tn][ks[0]][tit][6] for q_ in mesa[tn][ks[1]][tit][6])
                obs.append((ks[0].split('|')[0], abs(tb - ta), dm))
        # regua
        por_uf = collections.defaultdict(list)
        for k, u in mesa[tn].items():
            uf, mun = k.split('|')[:2]
            for tit, x in u.items():
                por_uf[uf].append((x[0], mun, x[6]))
        p0 = {}
        p0m = {}
        faixas = (5, 30, 120, 600)
        for uf in {o[0] for o in obs}:
            L = por_uf[uf]
            cont = collections.Counter(); contm = collections.Counter(); n = 0
            alvo = 200000
            tent = 0
            while n < alvo and tent < alvo * 20:
                tent += 1
                a = L[rnd.randrange(len(L))]; b = L[rnd.randrange(len(L))]
                if a[1] == b[1]:
                    continue
                n += 1
                d = abs(a[0] - b[0])
                dmin = min(abs(p_[0] - q_[0]) for p_ in a[2] for q_ in b[2])
                for f in faixas:
                    if d <= f:
                        cont[f] += 1
                    if dmin <= f:
                        contm[f] += 1
            p0[uf] = {f: cont[f] / n for f in faixas} if n else None
            p0m[uf] = {f: contm[f] / n for f in faixas} if n else None
        n = len(obs)
        res = {'pares_observados (titulo em exatamente 2 secoes, municipios diferentes, mesma UF)': n}
        if n:
            for f in faixas:
                x = sum(1 for o in obs if o[1] <= f)
                pe = sum(p0[o[0]][f] for o in obs) / n
                res[f'ate_{f}s'] = {'observado': x, 'parcela_observada': x / n, 'parcela_do_sorteio': pe, 'esperado': pe * n,
                                    'binomial_P(X>=x)': binom_cauda(x, n, pe)}
            x30 = res['ate_30s']
            if x30['parcela_do_sorteio'] > 0 and x30['parcela_observada'] >= 3 * x30['parcela_do_sorteio'] and x30['binomial_P(X>=x)'] < 0.001:
                res['leitura'] = 'SINAL'
            elif x30['binomial_P(X>=x)'] >= 0.05:
                res['leitura'] = 'SEM SINAL'
            else:
                res['leitura'] = 'INCONCLUSIVO'
            ds = sorted(o[1] for o in obs)
            res['diferencas_observadas_quantis_s'] = {q: ds[min(n - 1, int(q * n))] for q in (0.05, 0.25, 0.5, 0.75, 0.95)}
            res['menores_diferencas_s'] = ds[:15]
            sec = {}
            for f in faixas:
                x = sum(1 for o in obs if o[2] <= f)
                pe = sum(p0m[o[0]][f] for o in obs) / n
                sec[f'ate_{f}s'] = {'observado': x, 'parcela_observada': x / n, 'parcela_do_sorteio': pe, 'esperado': pe * n,
                                    'binomial_P(X>=x)': binom_cauda(x, n, pe)}
            dsm = sorted(o[2] for o in obs)
            sec['menores_diferencas_s'] = dsm[:15]
            x30 = sec['ate_30s']
            if x30['parcela_do_sorteio'] > 0 and x30['parcela_observada'] >= 3 * x30['parcela_do_sorteio'] and x30['binomial_P(X>=x)'] < 0.001:
                sec['leitura'] = 'SINAL'
            elif x30['binomial_P(X>=x)'] >= 0.05:
                sec['leitura'] = 'SEM SINAL'
            else:
                sec['leitura'] = 'INCONCLUSIVO'
            res['secundaria_E10_menor_diferenca_entre_quaisquer_registros'] = sec
        M3[tn] = res
    R['M3'] = M3
    # ---------------- pares de secoes entre municipios (sem preenchimento) para M4, M5, M9
    pares = {}
    for tn in ('1t', '2t'):
        ps = collections.defaultdict(list)
        for tit, ks in rep[tn].items():
            if len(ks) >= 5:
                continue
            for i in range(len(ks)):
                for j in range(i + 1, len(ks)):
                    a, b = sorted((ks[i], ks[j]))
                    if a.split('|')[:2] != b.split('|')[:2]:
                        ps[(a, b)].append(tit)
        pares[tn] = ps
    # ---------------- M4
    M4 = {}
    preench = {tn: {t for t, ks in rep[tn].items() if len(ks) >= 5} for tn in rep}
    for tn in ('1t', '2t'):
        ps = pares[tn]
        em_comum = collections.Counter()
        dois_ou_mais = []
        for (a, b), tits in ps.items():
            com = set(mesa[tn][a]) & set(mesa[tn][b])
            sp = com - preench[tn]
            em_comum[min(len(sp), 5)] += 1
            if len(sp) >= 2:
                dois_ou_mais.append({'a': a, 'b': b, 'titulos_em_comum': len(sp), 'mesa_a': len(mesa[tn][a]), 'mesa_b': len(mesa[tn][b]),
                                     'horas': [[hms(mesa[tn][a][t][0]), hms(mesa[tn][b][t][0])] for t in sorted(sp)]})
        lista = sorted(ps)
        sorteou = False
        if len(lista) > 2000:
            lista = rnd.sample(lista, 2000); sorteou = True
        Ss = []
        for a, b in lista:
            fa = FUSO.get(a.split('|')[0], 0); fb = FUSO.get(b.split('|')[0], 0)
            s = S_par(votos_de(onde, tn, a), votos_de(onde, tn, b), desloc=(fa - fb) * 3600)
            if s is not None:
                Ss.append((s, a, b))
        # regua: pares sorteados na mesma UF e turno, na proporcao das UFs dos pares observados
        ufs_obs = [a.split('|')[0] for a, b in lista]
        por_uf = collections.defaultdict(list)
        for k in mesa[tn]:
            por_uf[k.split('|')[0]].append(k)
        nulos = []
        if ufs_obs:
            while len(nulos) < 5000:
                uf = ufs_obs[rnd.randrange(len(ufs_obs))]
                a = por_uf[uf][rnd.randrange(len(por_uf[uf]))]; b = por_uf[uf][rnd.randrange(len(por_uf[uf]))]
                if a == b:
                    continue
                s = S_par(votos_de(onde, tn, a), votos_de(onde, tn, b))
                if s is not None:
                    nulos.append(s)
        res = {'pares_de_secoes_entre_municipios': len(ps), 'sorteou_2000': sorteou,
               'titulos_em_comum_sem_preenchimento (5 = 5 ou mais)': {str(k): v for k, v in sorted(em_comum.items())},
               'pares_com_2_ou_mais_titulos_em_comum': dois_ou_mais[:200], 'n_pares_com_2_ou_mais': len(dois_ou_mais)}
        if Ss and nulos:
            nulos.sort()
            p99 = nulos[int(0.99 * len(nulos))]
            acima = sum(1 for s, a, b in Ss if s > p99)
            res['S'] = {'pares_medidos': len(Ss), 'maximo_observado': max(Ss)[0], 'mediana_observada': sorted(s for s, a, b in Ss)[len(Ss) // 2],
                        'regua_mediana': nulos[len(nulos) // 2], 'regua_p99': p99, 'regua_maximo': nulos[-1],
                        'pares_acima_do_p99_da_regua': acima, 'binomial_P(X>=x) com 1%': binom_cauda(acima, len(Ss), 0.01),
                        'pares_com_S_0,5_ou_mais': [{'a': a, 'b': b, 'S': s} for s, a, b in sorted(Ss, reverse=True) if s >= 0.5],
                        'cinco_maiores': [{'a': a, 'b': b, 'S': round(s, 4)} for s, a, b in sorted(Ss, reverse=True)[:5]]}
            sinal = bool(res['S']['pares_com_S_0,5_ou_mais']) or len(dois_ou_mais) > 0
            if sinal:
                res['leitura'] = 'SINAL (examinar os pares listados)'
            elif res['S']['binomial_P(X>=x) com 1%'] >= 0.05:
                res['leitura'] = 'SEM SINAL'
            else:
                res['leitura'] = 'INCONCLUSIVO'
        M4[tn] = res
    R['M4'] = M4
    # ---------------- M5
    M5 = {}
    for tn in ('1t', '2t'):
        duro = []
        tab = collections.Counter(); lib_ = collections.Counter()
        for tit, ks in rep[tn].items():
            es = [k for k in ks if mesa[tn][k][tit][1] == 1]
            if len(es) >= 2:
                duro.append({'pseud': pseud(tit), 'secoes_em_que_e_eleitor': es, 'conferida': [mesa[tn][k][tit][2] for k in es],
                             'classe': classe_de(ks, base, TN[tn])})
            if len(ks) == 2 and classe_de(ks, base, TN[tn]) in ('municipios diferentes, mesma UF', 'UFs diferentes'):
                xa, xb = mesa[tn][ks[0]][tit], mesa[tn][ks[1]][tit]
                e = sorted([{1: 'eleitor', 0: 'nao eleitor', None: 'sem linha'}[xa[1]], {1: 'eleitor', 0: 'nao eleitor', None: 'sem linha'}[xb[1]]])
                tab[' + '.join(e)] += 1
                lib_['pares'] += 1
                lib_['liberou_nos_dois_lados'] += (1 if xa[4] and xb[4] else 0)
                lib_['liberou_em_um_lado'] += (1 if bool(xa[4]) != bool(xb[4]) else 0)
                lib_['liberacoes'] += xa[4] + xb[4]
                for x in (xa, xb):
                    if x[1] == 1:
                        lib_['lado_eleitor_conf_' + {1: 'bateu', 0: 'nao_bateu', None: 'sem_linha'}[x[2]]] += 1
        M5[tn] = {'mesmo_titulo_eleitor_da_secao_em_2_ou_mais_secoes': duro[:100], 'n_sinal_duro': len(duro),
                  'pares_entre_municipios_por_condicao': dict(tab), 'liberacoes_nos_pares': dict(lib_),
                  'leitura': 'SINAL DURO' if duro else 'SEM SINAL'}
    R['M5'] = M5
    # ---------------- M8
    M8 = {}
    for tn in ('1t', '2t'):
        def soma(secs):
            return sum(base.get(k, {}).get(TN[tn], {}).get('comp', 0) for k in secs)
        lib_rep = 0; lib_rep_sp = 0
        for tit, ks in rep[tn].items():
            if classe_de(ks, base, TN[tn]) in ('municipios diferentes, mesma UF', 'UFs diferentes'):
                h = sum(mesa[tn][k][tit][4] for k in ks)
                lib_rep += h
                if len(ks) < 5:
                    lib_rep_sp += h
        c1 = soma(M2[tn]['_entre']); c2 = soma(M2[tn]['_entre_sp'])
        M8[tn] = {'comparecimento_das_secoes_com_repeticao_entre_municipios': c1, 'pct_da_margem': 100 * c1 / MARGEM,
                  'idem_sem_numeros_de_preenchimento': c2, 'pct_da_margem_sem_preenchimento': 100 * c2 / MARGEM,
                  'eleitores_liberados_por_titulo_repetido_entre_municipios': lib_rep, 'pct_da_margem_liberados': 100 * lib_rep / MARGEM,
                  'idem_sem_preenchimento': lib_rep_sp, 'pct_da_margem_liberados_sem_preenchimento': 100 * lib_rep_sp / MARGEM}
    R['M8'] = M8
    # ---------------- M6
    ambos = sorted(set(cob['1t']) & set(cob['2t']))
    trat = (M2['1t']['_entre'] | M2['2t']['_entre'])
    trat_sp = (M2['1t']['_entre_sp'] | M2['2t']['_entre_sp'])
    M6 = {'UFs_com_os_dois_turnos_lidos': ambos}
    if ambos:
        linhas = []
        for k, s in base.items():
            if k.split('|')[0] not in ambos or '1' not in s or '2' not in s:
                continue
            a, b = s['1'], s['2']
            if a['L'] + a['R'] < 20 or b['L'] + b['R'] < 20 or not a.get('apt') or not b.get('apt'):
                continue
            sw = 100 * (b['L'] / (b['L'] + b['R']) - a['L'] / (a['L'] + a['R']))
            dc = 100 * (b['comp'] / b['apt'] - a['comp'] / a['apt'])
            linhas.append((lib.chave_local(k, b), k in trat, k in trat_sp, sw, dc))
        for nome, col in (('todas', 1), ('sem_numeros_de_preenchimento', 2)):
            locs_t = {l[0] for l in linhas if l[col]}
            sub = [l for l in linhas if l[0] in locs_t]
            cnt = collections.Counter(l[0] for l in sub)
            cnt_t = collections.Counter(l[0] for l in sub if l[col])
            sub = [l for l in sub if cnt[l[0]] > cnt_t[l[0]]]
            res = {'secoes_tratadas': sum(1 for l in sub if l[col]), 'secoes_de_controle': sum(1 for l in sub if not l[col]),
                   'locais': len({l[0] for l in sub})}
            if res['secoes_tratadas'] >= 5:
                for nm, ci in (('mudanca_da_fatia_de_Lula_pontos', 3), ('mudanca_do_comparecimento_pontos', 4)):
                    f = lib.fe_ols([l[ci] for l in sub], [1.0 if l[col] else 0.0 for l in sub], [l[0] for l in sub], nomes=['tratada'])
                    b_, ep = f['coef']['tratada'], f['ep']['tratada']
                    res[nm] = {'diferenca': b_, 'ep': ep, 'emd_2,8ep': 2.8 * ep}
                x = res['mudanca_da_fatia_de_Lula_pontos']
                if x['diferenca'] >= 1.0 and x['diferenca'] >= 3 * x['ep']:
                    res['leitura'] = 'SINAL'
                elif x['emd_2,8ep'] > 1.0:
                    res['leitura'] = 'SEM PODER'
                elif abs(x['diferenca']) < 0.5:
                    res['leitura'] = 'SEM SINAL'
                else:
                    res['leitura'] = 'INCONCLUSIVO'
            M6[nome] = res
    R['M6'] = M6
    # ---------------- M9
    M9 = {'UFs_com_os_dois_turnos_lidos': ambos}
    if ambos:
        outro = {'1t': '2t', '2t': '1t'}

        def categoria(tn, k, tit):
            mo = mesa[outro[tn]].get(k)
            if mo is None or not mo:
                return ('sem_mesa_no_outro_turno', None)
            if tit in mo:
                return ('da_casa', None)
            cand = [d for d in mo if d not in mesa[tn][k]]
            if cand:
                best = min(cand, key=lambda d: dist(tit, d))
                dd = dist(tit, best)
                if dd <= 2:
                    return ('erro_identificado', 'troca_de_vizinhos' if vizinha(tit, best) else f'distancia_{dd}')
                if dd == 3:
                    return ('distancia_3', None)
            return ('nada', None)
        def fases_de(tn, k):
            """{titulo: conjunto de (turno, fase)} da seção, nos dois turnos."""
            d = collections.defaultdict(set)
            for t2 in ('1t', '2t'):
                for tit2, x in (mesa[t2].get(k) or {}).items():
                    for f in x[3]:
                        d[tit2].add((t2, f))
            return d

        def ajustada(tn, k, tit, fd=None):
            """Regra ajustada (E10): há na mesa da seção, em qualquer fase dos dois turnos, um d a até 2 erros de tecla
            de tit, nunca registrado na mesma fase do mesmo turno que tit. Devolve None ou (distância de edição, posições)."""
            fd = fd or fases_de(tn, k)
            meu = fd.get(tit) or {(tn, f) for f in mesa[tn][k][tit][3]} if tit in mesa[tn].get(k, {}) else fd.get(tit, set())
            best = None
            for d, fs in fd.items():
                if d == tit or (meu & fs):
                    continue
                e = lev(tit, d, 2)
                if e <= 2 and (best is None or e < best[0]):
                    best = (e, dist(tit, d))
            return best

        # regua: persistencia e taxa de erro identificado em todas as unidades
        pers = collections.Counter(); tipos = collections.Counter()
        aj_tot = collections.Counter(); aj_n = collections.Counter(); aj_tipos = collections.Counter()
        aj_set = {'1t': set(), '2t': set()}
        for tn in ('1t', '2t'):
            for k, u in mesa[tn].items():
                if k.split('|')[0] not in ambos:
                    continue
                fd = fases_de(tn, k)
                for tit in u:
                    aj_n[tn] += 1
                    r_ = ajustada(tn, k, tit, fd)
                    if r_ is not None:
                        # o erro é o lado com menos aparições; no empate contam os dois
                        aj_tot[tn] += 1
                        aj_tipos[f'edicao_{r_[0]}_posicoes_{min(r_[1], 6)}'] += 1
                        aj_set[tn].add((k, tit))
        # placebo da regra ajustada: titulo de outra secao da mesma UF no lugar de X
        chaves_uf = collections.defaultdict(list)
        for k in mesa['1t']:
            if k.split('|')[0] in ambos and mesa['1t'][k]:
                chaves_uf[k.split('|')[0]].append(k)
        plac = 0; plac_n = 0
        ufs_l = [u_ for u_ in chaves_uf if len(chaves_uf[u_]) > 10]
        while plac_n < 200000 and ufs_l:
            uf_ = ufs_l[rnd.randrange(len(ufs_l))]
            k1 = chaves_uf[uf_][rnd.randrange(len(chaves_uf[uf_]))]; k2 = chaves_uf[uf_][rnd.randrange(len(chaves_uf[uf_]))]
            if k1 == k2:
                continue
            tit = rnd.choice(list(mesa['1t'][k2]))
            if tit in mesa['1t'][k1] or tit in (mesa['2t'].get(k1) or {}):
                continue
            plac_n += 1
            fd = fases_de('1t', k1)
            for d in fd:
                if lev(tit, d, 2) <= 2:
                    plac += 1
                    break
        M9['regra_ajustada_E10_exploratoria'] = {'unidades_com_par_a_ate_2_erros_de_tecla': dict(aj_tot), 'unidades': dict(aj_n),
                                                'tipos': dict(aj_tipos), 'placebo_sorteios': plac_n, 'placebo_achou': plac,
                                                'falso_positivo_do_placebo': plac / plac_n if plac_n else None}
        erros_id = {'1t': [], '2t': []}
        for tn in ('1t', '2t'):
            for k, u in mesa[tn].items():
                if k.split('|')[0] not in ambos or not mesa[outro[tn]].get(k):
                    continue
                for tit in u:
                    c, det = categoria(tn, k, tit)
                    pers[(tn, c)] += 1
                    if c == 'erro_identificado':
                        tipos[det] += 1
                        erros_id[tn].append((k, tit))
        M9['regua_todas_as_unidades'] = {tn: {c: v for (t, c), v in pers.items() if t == tn} for tn in ('1t', '2t')}
        for tn in ('1t', '2t'):
            tot = sum(M9['regua_todas_as_unidades'][tn].values())
            M9['regua_todas_as_unidades'][tn]['persistencia'] = M9['regua_todas_as_unidades'][tn].get('da_casa', 0) / tot if tot else None
            M9['regua_todas_as_unidades'][tn]['taxa_de_erro_identificado'] = M9['regua_todas_as_unidades'][tn].get('erro_identificado', 0) / tot if tot else None
        M9['tipos_de_erro_identificado'] = dict(tipos)
        # pares
        for tn in ('1t', '2t'):
            tab = collections.Counter(); n_pos = 0; n_exp = 0; exemplos = []
            n_rep_com_erro = 0
            aj_tab = collections.Counter(); n_aj = 0; n_aj_exp = 0; n_aj_dois = 0; aj_fases = collections.Counter()
            for tit, ks in rep[tn].items():
                if len(ks) != 2:
                    continue
                c0 = classe_de(ks, base, TN[tn])
                if c0 not in ('municipios diferentes, mesma UF', 'UFs diferentes'):
                    continue
                if any(k.split('|')[0] not in ambos for k in ks):
                    tab['fora das UFs com dois turnos'] += 1
                    continue
                ca = categoria(tn, ks[0], tit); cb = categoria(tn, ks[1], tit)
                ea = mesa[tn][ks[0]][tit][1] == 1; eb = mesa[tn][ks[1]][tit][1] == 1
                la = 'dono' if (ca[0] == 'da_casa' or ea) else ca[0]
                lb = 'dono' if (cb[0] == 'da_casa' or eb) else cb[0]
                ja = ajustada(tn, ks[0], tit); jb = ajustada(tn, ks[1], tit)
                # regra ajustada: dono = eleitor da seção, ou registrado ali em mais fases (dos dois turnos) que do outro lado
                na = sum(len(mesa[t2].get(ks[0], {}).get(tit, (0, 0, 0, ''))[3]) for t2 in ('1t', '2t'))
                nb_ = sum(len(mesa[t2].get(ks[1], {}).get(tit, (0, 0, 0, ''))[3]) for t2 in ('1t', '2t'))
                aj_tab[('erro' if ja else 'sem par') + (' eleitor' if ea else '') + ' | ' + ('erro' if jb else 'sem par') + (' eleitor' if eb else '')] += 1
                n_aj += 1
                if (ja is not None) != (jb is not None):
                    n_aj_exp += 1
                    lado_erro = 0 if ja else 1
                    fases_erro = sum(len(mesa[t2].get(ks[lado_erro], {}).get(tit, (0, 0, 0, ''))[3]) for t2 in ('1t', '2t'))
                    fases_dono = sum(len(mesa[t2].get(ks[1 - lado_erro], {}).get(tit, (0, 0, 0, ''))[3]) for t2 in ('1t', '2t'))
                    aj_fases[(min(fases_erro, 4), min(fases_dono, 4))] += 1
                elif ja is not None and jb is not None:
                    n_aj_dois += 1
                if len(exemplos) < 40:
                    exemplos.append({'pseud': pseud(tit), 'a': ks[0], 'b': ks[1], 'lado_a': la, 'lado_b': lb, 'detalhe_a': ca[1], 'detalhe_b': cb[1],
                                     'ajustada_a': ja, 'ajustada_b': jb, 'fases_a': na, 'fases_b': nb_,
                                     'dif_s': abs(mesa[tn][ks[0]][tit][0] - mesa[tn][ks[1]][tit][0]),
                                     'menor_dif_s': min(abs(p_[0] - q_[0]) for p_ in mesa[tn][ks[0]][tit][6] for q_ in mesa[tn][ks[1]][tit][6])})
                tab[' + '.join(sorted([la, lb]))] += 1
                if 'sem_mesa_no_outro_turno' in (ca[0], cb[0]) and 'dono' not in (la, lb):
                    continue
                n_pos += 1
                expl = (la == 'dono' and lb == 'erro_identificado') or (lb == 'dono' and la == 'erro_identificado')
                n_exp += 1 if expl else 0
                if 'erro_identificado' in (la, lb):
                    n_rep_com_erro += 1
            pe = M9['regua_todas_as_unidades'][tn]['persistencia']
            res = {'pares_por_condicao': dict(tab), 'pares_em_que_a_conta_e_possivel': n_pos, 'pares_explicados (dono + erro identificado)': n_exp,
                   'parcela_explicada': n_exp / n_pos if n_pos else None, 'persistencia_das_mesas': pe, 'limiar_metade_da_persistencia': pe / 2 if pe else None,
                   'titulos_repetidos_com_um_lado_erro_identificado': n_rep_com_erro, 'exemplos': exemplos,
                   'regra_ajustada_E10_exploratoria': {
                       'pares': n_aj, 'pares_com_erro_de_tecla_identificado_em_um_lado': n_aj_exp, 'pares_com_erro_nos_dois_lados': n_aj_dois,
                       'parcela_com_erro_identificado': (n_aj_exp + n_aj_dois) / n_aj if n_aj else None,
                       'por_condicao (lado a | lado b)': dict(aj_tab),
                       'fases_registradas (lado do erro, lado do dono), de 1 a 4': {f'{a_},{b_}': v for (a_, b_), v in sorted(aj_fases.items())}}}
            if n_pos and pe:
                f = n_exp / n_pos
                res['leitura'] = 'SE SUSTENTA' if f >= pe / 2 else ('NÃO SE SUSTENTA' if (f < 0.10 and n_pos >= 20) else 'PARCIAL')
            M9[tn] = res
        # M9b (E8)
        for tn in ('1t', '2t'):
            reg_set = set(idx[tn])
            tits = [t for t in idx[tn] if len(idx[tn][t]) == 1]
            am = rnd.sample(tits, min(5000, len(tits)))
            hits = 0; validos = 0
            for n_, tit in enumerate(am):
                tt = tit.zfill(12)
                for i in range(12):
                    for j in range(i + 1, 12):
                        for x in '0123456789':
                            if x == tt[i]:
                                continue
                            pre = tt[:i] + x + tt[i + 1:j]
                            for y in '0123456789':
                                if y == tt[j]:
                                    continue
                                c = pre + y + tt[j + 1:]
                                if c in reg_set:
                                    hits += 1
                                if n_ < 300 and dv_ok(c):
                                    validos += 1
            viz_validos = validos / min(300, len(am)) if am else 0
            q = hits / (len(am) * viz_validos) if am and viz_validos else None
            # segundo tipo de vizinho (E10): tira um dos 8 primeiros dígitos e põe outro em outra posição
            hits2 = 0; validos2 = 0; cand2 = 0
            for n_, tit in enumerate(am[:2000]):
                tt = tit.zfill(12)
                seq, resto = tt[:8], tt[8:]
                vistos = set()
                for i in range(8):
                    s7 = seq[:i] + seq[i + 1:]
                    for j in range(8):
                        for x in '0123456789':
                            c = s7[:j] + x + s7[j:] + resto
                            if c == tt or c in vistos:
                                continue
                            vistos.add(c)
                            if c in reg_set:
                                hits2 += 1
                            if dv_ok(c):
                                validos2 += 1
            n2 = min(2000, len(am))
            q2 = hits2 / validos2 if validos2 else None
            T = M9['regua_todas_as_unidades'][tn].get('erro_identificado', 0)
            T2 = M9['regra_ajustada_E10_exploratoria']['unidades_com_par_a_ate_2_erros_de_tecla'].get(tn, 0)
            # T2 conta os dois lados de cada par (o número certo e o errado); o número de erros é a metade
            esp2 = (T2 / 2) * q2 if q2 is not None else None
            obs2 = M9[tn]['regra_ajustada_E10_exploratoria']['pares_com_erro_de_tecla_identificado_em_um_lado'] + M9[tn]['regra_ajustada_E10_exploratoria']['pares_com_erro_nos_dois_lados']
            M9[tn]['M9b_exploratorio'] = {'titulos_sorteados': len(am), 'vizinhos_validos_por_titulo': viz_validos, 'vizinhos_registrados_achados': hits,
                                          'q': q, 'T_erros_identificados': T, 'esperado_pelo_acaso': T * q if q is not None else None,
                                          'observado_titulos_repetidos_com_erro_identificado': M9[tn]['titulos_repetidos_com_um_lado_erro_identificado'],
                                          'regra_ajustada': {'vizinhos_validos_por_titulo': validos2 / n2 if n2 else None, 'vizinhos_registrados_achados': hits2,
                                                             'q': q2, 'erros_de_tecla_identificados (T2/2)': T2 / 2, 'esperado_pelo_acaso': esp2,
                                                             'observado_pares_entre_municipios_com_erro_identificado': obs2}}
    R['M9'] = M9
    os.makedirs(TRAB + '/saida', exist_ok=True)
    with open(TRAB + '/saida/censo.json', 'w') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    A.P('gravado', TRAB + '/saida/censo.json')
    return R


def extrato_de(turno, chave):
    """Extrato de uma seção pelo pacote (se já lido); senão None."""
    uf = chave.split('|')[0]
    for p in partes(turno, uf):
        with gzip.open(p, 'rt', encoding='utf-8') as f:
            for ln in f:
                if f'"k":"{chave}"' in ln:
                    return json.loads(ln)
    return None


def ficha(r, X, ordem=None):
    """Linhas de registro de uma seção com os números trocados por rótulos (X = o número repetido)."""
    ordem = ordem if ordem is not None else []
    for g in r['reg']:
        if g[1] not in ordem:
            ordem.append(g[1])
    rot = {t: ('X' if t == X else f'm{i}') for i, t in enumerate(ordem)}
    linhas = [{'hora': hms(g[0]), 'fase': {'A': 'antes da votação', 'D': 'durante', 'P': 'depois da votação'}.get(g[2], '?'), 'quem': rot[g[1]],
               'eleitor_da_secao': {1: 'sim', 0: 'não', None: 'sem linha'}[g[3]], 'digital': {1: 'bateu com o cadastro', 0: 'não bateu', None: 'sem comparação'}[g[4]],
               'registro': {1: 'registrado', 2: 'já registrado', 0: 'sem registro'}[g[5]]} for g in r['reg']]
    comp = [{'quem': rot[t], 'uf_do_numero': t.zfill(12)[8:10], 'posicoes_diferentes_de_X': dist(t, X), 'erros_de_tecla_ate_X': lev(t, X, 12)} for t in ordem if t != X]
    return {'votos': r['nv'], 'titulo_invalido_digitado': [hms(a[0]) for a in r['inv']], 'linhas': linhas, 'comparacao_com_X': comp,
            'liberacoes': {rot.get(t, '?'): v[0] for t, v in r['hb'].items()}}, ordem


def fichas():
    """Fichas dos casos citados (pelo pacote; se o pacote não foi lido, pelo log do site) e conferência site x pacote."""
    R = json.load(open(TRAB + '/saida/censo.json'))
    out = []
    for c in R['M1']:
        for p_ in c.get('pares', []):
            tn = c['turno']; ot = '2t' if tn == '1t' else '1t'
            item = {'caso': c['caso'], 'turno': tn, 'pseud': p_['pseud'], 'menor_dif_s': p_['menor_dif_s'], 'secoes': {}}
            # acha X
            ra = extrato_de(tn, p_['a']); rb = extrato_de(tn, p_['b'])
            X = [t for t in unidades_de(ra) if t in unidades_de(rb) and pseud(t) == p_['pseud']][0]
            for lado, k in (('a', p_['a']), ('b', p_['b'])):
                r1 = extrato_de(tn, k); r2 = extrato_de(ot, k)
                f1, ordem = ficha(r1, X)
                item['secoes'][k] = {tn: f1}
                if r2 is not None:
                    item['secoes'][k][ot] = ficha(r2, X, ordem)[0]
            out.append(item)
    # conferência site x pacote
    conf = collections.Counter(); dif = []
    for tn, pasta in (('1t', 't1'), ('2t', 't2')):
        for f in sorted(glob.glob(f'{TRAB}/site/{pasta}/*/*/*/*/*-log.jez')):
            uf, mun, zona, sec = f.split('/')[-5].upper(), int(f.split('/')[-4]), int(f.split('/')[-3]), int(f.split('/')[-2])
            k = f'{uf}|{mun}|{zona}|{sec}'
            if not A.pacote_pronto(tn, uf):
                conf['pacote_nao_lido'] += 1
                continue
            rs, vs = A.ler_log(open(f, 'rb').read(), A.DIA[tn], A._rx(A.DIA[tn]), (mun, zona, sec))
            rp = extrato_de_rapido(tn, k)
            if rp is None:
                conf['secao_ausente_no_pacote'] += 1; dif.append(k); continue
            igual = (rs['reg'] == rp['reg'] and rs['hb'] == rp['hb'] and rs['nv'] == rp['nv'] and rs['inv'] == rp['inv'])
            conf['iguais' if igual else 'diferentes'] += 1
            if not igual:
                dif.append(k)
    res = {'fichas': out, 'conferencia_site_x_pacote': dict(conf), 'secoes_diferentes': dif[:50]}
    with open(TRAB + '/saida/fichas.json', 'w') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps(res['conferencia_site_x_pacote']), len(out), 'fichas')
    return res


# ---------------------------------------------------------------- casos (E11 a E13, exploratório)
UF_DO_NUMERO = {'01': 'SP', '02': 'MG', '03': 'RJ', '04': 'RS', '05': 'BA', '06': 'PR', '07': 'CE', '08': 'PE', '09': 'SC', '10': 'GO',
                '11': 'MA', '12': 'PB', '13': 'PA', '14': 'ES', '15': 'PI', '16': 'RN', '17': 'AL', '18': 'MT', '19': 'MS', '20': 'DF',
                '21': 'SE', '22': 'AM', '23': 'RO', '24': 'AC', '25': 'AP', '26': 'RR', '27': 'TO', '28': 'ZZ'}


def casos():
    """E11 (casos de M5), E12 (M9b por classe) e E13 (tabela dos pares entre municípios e números de preenchimento)."""
    sys.path.insert(0, RAIZ + '/scripts')
    import lib
    rnd = random.Random(SEMENTE)
    prontos = pacotes_prontos()
    cob = {tn: sorted(uf for t, uf in prontos if t == tn) for tn in ('1t', '2t')}
    mesa, onde, desc, outros = carrega(prontos)
    base = lib.carregar(RAIZ + '/dados/secoes2026.json.gz')
    TN = {'1t': '1', '2t': '2'}
    idx = {}
    for tn in ('1t', '2t'):
        d = collections.defaultdict(list)
        for k, u in mesa[tn].items():
            for tit in u:
                d[tit].append(k)
        idx[tn] = d
    ENTRE = ('municipios diferentes, mesma UF', 'UFs diferentes')

    def fases_de(k):
        d = collections.defaultdict(set)
        for t2 in ('1t', '2t'):
            for tit2, x in (mesa[t2].get(k) or {}).items():
                for f in x[3]:
                    d[tit2].add((t2, f))
        return d

    def gemeo(k, tit, teto=4):
        """Menor distância de edição de tit até um título da mesa de k (dois turnos) nunca registrado na mesma fase."""
        fd = fases_de(k)
        meu = fd.get(tit, set())
        best = None
        for d, fs in fd.items():
            if d == tit or (meu & fs):
                continue
            e = lev(tit, d, teto)
            if e <= teto and (best is None or e < best[0]):
                best = (e, dist(tit, d))
        return best

    def lado(tn, k, tit):
        x = mesa[tn][k][tit]
        nf = sum(len(mesa[t2].get(k, {}).get(tit, (0, 0, 0, ''))[3]) for t2 in ('1t', '2t'))
        g = gemeo(k, tit)
        s = base.get(k, {}).get(TN[tn]) or {}
        return {'secao': k, 'fases_no_turno': x[3], 'fases_nos_dois_turnos': nf, 'eleitor_da_secao': x[1], 'digital_bateu': x[2], 'liberou': x[4],
                'par_mais_proximo_na_mesa (erros de tecla, posicoes)': list(g) if g else None, 'votos_da_secao': onde[tn][k][2],
                'tamanho_da_mesa': len(mesa[tn][k]), 'da_casa': bool(x[1] == 1 or nf >= 3), 'erro_de_tecla': bool(g and g[0] <= 2)}

    def menor(tn, ka, kb, tit):
        return min((abs(p[0] - q[0]), hms(p[0]) + ' ' + str(p[1]), hms(q[0]) + ' ' + str(q[1])) for p in mesa[tn][ka][tit][6] for q in mesa[tn][kb][tit][6])

    R = {'cobertura': cob}
    # ---------------- E13: pares entre municípios
    tab = {}
    for tn in ('1t', '2t'):
        linhas = []; tipos = collections.Counter(); mais = []
        for tit, ks in idx[tn].items():
            if len(ks) < 2 or len(ks) >= 5:
                continue
            if classe_de(ks, base, TN[tn]) not in ENTRE:
                continue
            if len(ks) > 2:
                mais.append({'pseud': pseud(tit), 'secoes': ks})
                continue
            a, b = lado(tn, ks[0], tit), lado(tn, ks[1], tit)
            ua, za = ks[0].split('|')[0], ks[0].split('|')[2]
            ub, zb = ks[1].split('|')[0], ks[1].split('|')[2]
            mz = (ua == ub and za == zb)
            if a['erro_de_tecla'] != b['erro_de_tecla']:
                tp = '2 erro de tecla identificado em um lado'
            elif mz:
                tp = '1 mesma zona eleitoral'
            elif a['da_casa'] and b['da_casa']:
                tp = '5 os dois lados da casa'
            elif a['da_casa'] or b['da_casa']:
                tp = '3 um lado da casa, o outro avulso'
            else:
                tp = '4 os dois lados avulsos'
            dm = menor(tn, ks[0], ks[1], tit)
            tipos[tp] += 1
            linhas.append({'pseud': pseud(tit), 'tipo': tp, 'mesma_zona': mz, 'uf_do_numero': UF_DO_NUMERO.get(tit.zfill(12)[8:10], '?'),
                           'menor_diferenca_s': dm[0], 'linhas_mais_proximas': [dm[1], dm[2]], 'a': a, 'b': b})
        linhas.sort(key=lambda l: (l['tipo'], l['menor_diferenca_s']))
        tab[tn] = {'pares': len(linhas), 'por_tipo': dict(sorted(tipos.items())), 'titulos_em_3_ou_4_secoes_entre_municipios': mais, 'linhas': linhas,
                   'votos_das_secoes_do_lado_avulso_ou_errado': sum((l['b'] if (l['a']['da_casa'] and not l['a']['erro_de_tecla']) else l['a'])['votos_da_secao'] for l in linhas),
                   'liberacoes_pelo_lado_avulso_ou_errado': sum((l['b'] if (l['a']['da_casa'] and not l['a']['erro_de_tecla']) else l['a'])['liberou'] for l in linhas)}
    R['E13_pares_entre_municipios'] = tab
    # ---------------- E13: números de preenchimento
    pre = {}
    for tn in ('1t', '2t'):
        out = []
        for tit, ks in idx[tn].items():
            if len(ks) < 5:
                continue
            locs = {}
            secs = []
            for k in sorted(ks, key=lambda k: mesa[tn][k][tit][0]):
                x = mesa[tn][k][tit]
                s = base.get(k, {}).get(TN[tn]) or {}
                lc = (k.split('|')[2], s.get('loc'))
                locs.setdefault(lc, len(locs) + 1)
                g = gemeo(k, tit)
                secs.append({'secao': k, 'local': f'L{locs[lc]}', 'fases': x[3], 'horas': [hms(p[0]) + ' ' + str(p[1]) for p in x[6]], 'eleitor_da_secao': x[1],
                             'digital_bateu': x[2], 'liberou': x[4], 'fases_nos_dois_turnos': sum(len(mesa[t2].get(k, {}).get(tit, (0, 0, 0, ''))[3]) for t2 in ('1t', '2t')),
                             'par_mais_proximo_na_mesa': list(g) if g else None, 'votos_da_secao': onde[tn][k][2]})
            out.append({'pseud': pseud(tit), 'secoes': len(ks), 'locais': len(locs), 'zonas': sorted({k.split('|')[2] for k in ks}),
                        'municipios': sorted({'|'.join(k.split('|')[:2]) for k in ks}), 'uf_do_numero': UF_DO_NUMERO.get(tit.zfill(12)[8:10], '?'),
                        'tambem_no_outro_turno_em': len(idx['2t' if tn == '1t' else '1t'].get(tit, [])), 'por_secao': secs})
        pre[tn] = out
    R['E13_numeros_de_preenchimento'] = pre
    # ---------------- E15: números degenerados (sequência zero ou até 2 dígitos distintos)
    deg = {}
    for tn in ('1t', '2t'):
        lst = []
        for tit, ks in idx[tn].items():
            tt = tit.zfill(12)
            if tt[:8] == '00000000' or len(set(tt)) <= 2:
                for k in ks:
                    x = mesa[tn][k][tit]
                    lst.append({'tipo': 'sequencia zero' if tt[:8] == '00000000' else 'ate 2 digitos distintos', 'uf_do_numero': UF_DO_NUMERO.get(tt[8:10], '?'),
                                'dv_ok': dv_ok(tit), 'secao': k, 'fases': x[3], 'eleitor_da_secao': x[1], 'liberou': x[4], 'votos_da_secao': onde[tn][k][2],
                                'secoes_com_este_numero_no_turno': len(ks)})
        deg[tn] = {'unidades': len(lst), 'numeros_distintos': len({(l['tipo'], l['uf_do_numero'], l['secoes_com_este_numero_no_turno']) for l in lst}),
                   'liberacoes': sum(l['liberou'] for l in lst), 'linhas': sorted(lst, key=lambda l: l['secao'])[:200]}
    R['E15_numeros_degenerados'] = deg
    # ---------------- E16: efeito no voto, tratamentos mais largos e níveis
    ambos = sorted(set(cob['1t']) & set(cob['2t']))
    tr = {'entre municipios': set(), 'mesmo municipio, locais diferentes': set()}
    for tn in ('1t', '2t'):
        for tit, ks in idx[tn].items():
            if len(ks) < 2 or len(ks) >= 5:
                continue
            cl = classe_de(ks, base, TN[tn])
            if cl in ENTRE:
                tr['entre municipios'].update(ks)
            elif cl == 'mesmo municipio, locais diferentes':
                tr['mesmo municipio, locais diferentes'].update(ks)
    linhas = []
    for k, s in base.items():
        if k.split('|')[0] not in ambos or '1' not in s or '2' not in s:
            continue
        a, b = s['1'], s['2']
        if a['L'] + a['R'] < 20 or b['L'] + b['R'] < 20 or not a.get('apt') or not b.get('apt'):
            continue
        f2 = 100 * b['L'] / (b['L'] + b['R']); f1 = 100 * a['L'] / (a['L'] + a['R'])
        c2 = 100 * b['comp'] / b['apt']; c1 = 100 * a['comp'] / a['apt']
        linhas.append((lib.chave_local(k, b), k, f2 - f1, c2 - c1, f2, c2))
    e16 = {}
    for nome, conj in tr.items():
        locs_t = {l[0] for l in linhas if l[1] in conj}
        sub = [l for l in linhas if l[0] in locs_t]
        cnt = collections.Counter(l[0] for l in sub); cnt_t = collections.Counter(l[0] for l in sub if l[1] in conj)
        sub = [l for l in sub if cnt[l[0]] > cnt_t[l[0]]]
        res = {'secoes_tratadas': sum(1 for l in sub if l[1] in conj), 'secoes_de_controle': sum(1 for l in sub if l[1] not in conj), 'locais': len({l[0] for l in sub}),
               'votos_validos_2t_nas_tratadas': sum(base[l[1]]['2']['L'] + base[l[1]]['2']['R'] for l in sub if l[1] in conj),
               'secoes_tratadas_no_total': len(conj)}
        if res['secoes_tratadas'] >= 5:
            for nm, ci in (('mudanca_da_fatia_de_Lula_pontos', 2), ('mudanca_do_comparecimento_pontos', 3), ('fatia_de_Lula_no_2t_pontos', 4), ('comparecimento_no_2t_pontos', 5)):
                f = lib.fe_ols([l[ci] for l in sub], [1.0 if l[1] in conj else 0.0 for l in sub], [l[0] for l in sub], nomes=['tratada'])
                b_, ep = f['coef']['tratada'], f['ep']['tratada']
                lei = 'SINAL' if (b_ >= 1.0 and b_ >= 3 * ep) else ('SEM PODER' if 2.8 * ep > 1.0 else ('SEM SINAL' if abs(b_) < 0.5 else 'INCONCLUSIVO'))
                res[nm] = {'diferenca': b_, 'ep': ep, 'emd_2,8ep': 2.8 * ep, 'leitura': lei}
        e16[nome] = res
    R['E16_efeito_no_voto'] = e16
    # ---------------- E17: mesa sem nenhum membro conferido x voto
    lin17 = []
    for k, s in base.items():
        if k.split('|')[0] not in ambos or '1' not in s or '2' not in s or k not in mesa['2t'] or not mesa['2t'][k]:
            continue
        a, b = s['1'], s['2']
        if a['L'] + a['R'] < 20 or b['L'] + b['R'] < 20 or not a.get('apt') or not b.get('apt'):
            continue
        u = mesa['2t'][k]
        semconf = not any(x[1] == 1 and x[2] == 1 for x in u.values())
        f2 = 100 * b['L'] / (b['L'] + b['R']); f1 = 100 * a['L'] / (a['L'] + a['R'])
        c2 = 100 * b['comp'] / b['apt']; c1 = 100 * a['comp'] / a['apt']
        libs = 100 * sum(x[4] for x in u.values()) / max(1, onde['2t'][k][2])
        lin17.append((lib.chave_local(k, b), semconf, f2, c2, f2 - f1, c2 - c1, libs))
    cnt = collections.Counter(l[0] for l in lin17); cnt_t = collections.Counter(l[0] for l in lin17 if l[1])
    sub = [l for l in lin17 if 0 < cnt_t[l[0]] < cnt[l[0]]]
    e17 = {'secoes_no_total': len(lin17), 'sem_nenhum_membro_conferido_no_total': sum(1 for l in lin17 if l[1]),
           'secoes_tratadas': sum(1 for l in sub if l[1]), 'secoes_de_controle': sum(1 for l in sub if not l[1]), 'locais': len({l[0] for l in sub})}
    if e17['secoes_tratadas'] >= 5:
        for nm, ci in (('fatia_de_Lula_no_2t_pontos', 2), ('comparecimento_no_2t_pontos', 3), ('mudanca_da_fatia_de_Lula_pontos', 4),
                       ('mudanca_do_comparecimento_pontos', 5), ('liberacoes_por_mesario_por_100_votos', 6)):
            f = lib.fe_ols([l[ci] for l in sub], [1.0 if l[1] else 0.0 for l in sub], [l[0] for l in sub], nomes=['tratada'])
            b_, ep = f['coef']['tratada'], f['ep']['tratada']
            lei = 'SINAL' if (b_ >= 1.0 and b_ >= 3 * ep) else ('SEM PODER' if 2.8 * ep > 1.0 else ('SEM SINAL' if abs(b_) < 0.5 else 'INCONCLUSIVO'))
            e17[nm] = {'diferenca': b_, 'ep': ep, 'emd_2,8ep': 2.8 * ep, 'leitura': lei if 'liberacoes' not in nm else 'descritivo'}
        e17['media_de_liberacoes_por_100_votos'] = {'tratadas': sum(l[6] for l in sub if l[1]) / max(1, e17['secoes_tratadas']),
                                                    'controle': sum(l[6] for l in sub if not l[1]) / max(1, e17['secoes_de_controle'])}
    R['E17_mesa_sem_conferencia_x_voto'] = e17
    # ---------------- E11: casos de M5
    m5 = {}
    for tn in ('1t', '2t'):
        out = []
        for tit, ks in idx[tn].items():
            if len(ks) < 2:
                continue
            el = [k for k in ks if mesa[tn][k][tit][1] == 1]
            if len(el) < 2:
                continue
            cl = classe_de(el, base, TN[tn])
            conf = [mesa[tn][k][tit][2] for k in el]
            dm = min(menor(tn, el[i], el[j], tit) for i in range(len(el)) for j in range(i + 1, len(el)))
            if all(c == 1 for c in conf):
                letra = 'a: mesma pessoa nas duas, pela digital'
            elif cl == 'mesmo local' and dm[0] >= 60:
                letra = 'b: compatível com uma pessoa só'
            elif cl == 'mesmo municipio, locais diferentes' and dm[0] >= 600:
                letra = 'b: compatível com uma pessoa só'
            else:
                letra = 'c: não explicado'
            ot = '2t' if tn == '1t' else '1t'
            out.append({'pseud': pseud(tit), 'classe': cl, 'leitura_E11': letra, 'menor_diferenca_s': dm[0], 'linhas_mais_proximas': [dm[1], dm[2]],
                        'secoes': [{'secao': k, 'fases': mesa[tn][k][tit][3], 'digital_bateu': mesa[tn][k][tit][2], 'liberou': mesa[tn][k][tit][4],
                                    'horas': [hms(p[0]) + ' ' + str(p[1]) for p in mesa[tn][k][tit][6]],
                                    'no_outro_turno': (lambda y: None if y is None else {'fases': y[3], 'eleitor_da_secao': y[1], 'digital_bateu': y[2]})(mesa[ot].get(k, {}).get(tit))}
                                   for k in el],
                        'outras_secoes_em_que_aparece_sem_ser_eleitor': [k for k in ks if k not in el]})
        m5[tn] = {'casos': out, 'por_leitura': dict(collections.Counter(c['leitura_E11'] for c in out)),
                  'unidades_eleitor_da_secao': desc[tn]['es_sim']}
    R['E11_casos_de_M5'] = m5
    # ---------------- E12: M9b por classe
    C = json.load(open(TRAB + '/saida/censo.json'))
    e12 = {}
    for tn in ('1t', '2t'):
        tits = sorted(t for t in idx[tn] if len(idx[tn][t]) == 1 and len(t.zfill(12)) == 12)
        am = rnd.sample(tits, min(2000, len(tits)))
        res = {}
        for tipo in ('tira_e_poe', 'duas_trocas', 'uma_troca'):
            hits = collections.Counter(); validos = 0
            for tit in am:
                tt = tit.zfill(12)
                k0 = idx[tn][tit][0]
                vistos = set()
                if tipo == 'tira_e_poe':
                    seq, resto = tt[:8], tt[8:]
                    for i in range(8):
                        s7 = seq[:i] + seq[i + 1:]
                        for j in range(8):
                            for x in '0123456789':
                                vistos.add(s7[:j] + x + s7[j:] + resto)
                elif tipo == 'duas_trocas':
                    for i in range(12):
                        for j in range(i + 1, 12):
                            for x in '0123456789':
                                if x == tt[i]:
                                    continue
                                pre_ = tt[:i] + x + tt[i + 1:j]
                                for y in '0123456789':
                                    if y != tt[j]:
                                        vistos.add(pre_ + y + tt[j + 1:])
                else:
                    for i in range(12):
                        for x in '0123456789':
                            if x != tt[i]:
                                vistos.add(tt[:i] + x + tt[i + 1:])
                vistos.discard(tt)
                for c in vistos:
                    if not dv_ok(c):
                        continue
                    validos += 1
                    ks = idx[tn].get(c) or idx[tn].get(c.lstrip('0'))
                    if ks:
                        hits[classe_de([k0, ks[0]], base, TN[tn]) if ks[0] != k0 else 'mesma secao'] += 1
            res[tipo] = {'titulos_sorteados': len(am), 'vizinhos_validos': validos, 'vizinhos_validos_por_titulo': validos / len(am) if am else None,
                         'achados_por_classe': dict(hits), 'q_por_classe': {c: v / validos for c, v in hits.items()} if validos else {},
                         'q_total': sum(hits.values()) / validos if validos else None}
        # erros identificados por tipo (regra ajustada), do censo: a contagem é dos dois turnos somados e dos dois lados de cada par
        tp = C['M9']['regra_ajustada_E10_exploratoria']['tipos']
        tot_tp = sum(tp.values())
        mix = {'uma_troca': sum(v for k, v in tp.items() if k.startswith('edicao_1_')) / tot_tp,
               'duas_trocas': sum(v for k, v in tp.items() if k == 'edicao_2_posicoes_2') / tot_tp}
        mix['tira_e_poe'] = 1 - mix['uma_troca'] - mix['duas_trocas']
        T = C['M9']['regra_ajustada_E10_exploratoria']['unidades_com_par_a_ate_2_erros_de_tecla'].get(tn, 0) / 2
        esp = collections.Counter()
        for tipo, w in mix.items():
            for c, q in res[tipo]['q_por_classe'].items():
                esp[c] += T * w * q
        # observado: títulos em exatamente 2 seções com um lado erro de tecla identificado, por classe
        obs = collections.Counter(); tot_cl = collections.Counter()
        for tit, ks in idx[tn].items():
            if len(ks) != 2:
                continue
            cl = classe_de(ks, base, TN[tn])
            tot_cl[cl] += 1
            ga, gb = gemeo(ks[0], tit, 2), gemeo(ks[1], tit, 2)
            if (ga is not None) != (gb is not None):
                obs[cl] += 1
        e12[tn] = {'vizinhos': res, 'mistura_dos_erros_identificados': mix, 'erros_de_tecla_identificados': T,
                   'esperado_pelo_acaso_por_classe': dict(esp), 'esperado_entre_municipios': sum(v for c, v in esp.items() if c in ENTRE),
                   'observado_com_erro_identificado_por_classe': dict(obs), 'observado_entre_municipios': sum(v for c, v in obs.items() if c in ENTRE),
                   'titulos_em_2_secoes_por_classe': dict(tot_cl)}
    R['E12_M9b_por_classe'] = e12
    # as contas rodadas depois (m5site, e12b, e18) gravam no mesmo arquivo; não apago o que já estiver lá
    if os.path.exists(TRAB + '/saida/casos.json'):
        velho = json.load(open(TRAB + '/saida/casos.json'))
        for kk, vv in velho.items():
            R.setdefault(kk, vv)
    with open(TRAB + '/saida/casos.json', 'w') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    # lista para baixar do site os logs inteiros dos casos de M5 e dos pares entre municípios
    lst = set()
    for tn in ('1t', '2t'):
        for c in m5[tn]['casos']:
            lst.update(s['secao'] for s in c['secoes'])
        for l in tab[tn]['linhas']:
            lst.update((l['a']['secao'], l['b']['secao']))
    cit = json.load(open(TRAB + '/municipios_citados.json'))
    ja = {f"{k.split('|')[0]}|{v['cd']}" for k, v in cit.items() if k not in ('SP|SAO PAULO', 'RJ|RIO DE JANEIRO')}
    with open(TRAB + '/l5_casos.txt', 'w') as f:
        for k in sorted(lst):
            if '|'.join(k.split('|')[:2]) not in ja:
                f.write(k + '\n')
    A.P('gravado', TRAB + '/saida/casos.json;', len(lst), 'seções na lista de casos')
    return R


def textos_do_log(b):
    """Textos (latin1) de todos os blocos de um -log.jez, na ordem do arquivo."""
    z = zipfile.ZipFile(io.BytesIO(b))
    for n in z.namelist():
        if n.startswith('logd'):
            yield z.read(n).decode('latin1')
        elif n.endswith('.jez'):
            try:
                zz = zipfile.ZipFile(io.BytesIO(z.read(n)))
            except zipfile.BadZipFile:
                continue
            for mm in zz.namelist():
                if mm.startswith('logd'):
                    yield zz.read(mm).decode('latin1')


def m5site():
    """E11: nos logs inteiros (site) das seções dos casos de M5, conta no dia as mensagens de eleitor impedido."""
    R = json.load(open(TRAB + '/saida/casos.json'))
    out = []
    for tn, pasta in (('1t', 't1'), ('2t', 't2')):
        for c in R['E11_casos_de_M5'][tn]['casos']:
            item = {'pseud': c['pseud'], 'turno': tn, 'secoes': {}}
            for s in c['secoes']:
                uf, mun, zona, sec = s['secao'].split('|')
                fs = glob.glob(f'{TRAB}/site/{pasta}/{uf.lower()}/{int(mun):05d}/{int(zona):04d}/{int(sec):04d}/*-log.jez')
                if not fs:
                    item['secoes'][s['secao']] = 'log do site não baixado'
                    continue
                cnt = collections.Counter()
                for txt in textos_do_log(open(fs[0], 'rb').read()):
                    for ln in txt.split('\n'):
                        p = ln.split('\t')
                        if len(p) >= 5 and p[0].startswith(A.DIA[tn].decode()) and p[4].startswith('Eleitor impedido'):
                            cnt[p[4]] += 1
                item['secoes'][s['secao']] = dict(cnt)
            out.append(item)
    R['E11_mensagens_de_eleitor_impedido_nas_secoes_dos_casos'] = out
    with open(TRAB + '/saida/casos.json', 'w') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    for o in out:
        print(json.dumps(o, ensure_ascii=False))
    return out


def operacao(d, X):
    """Operação de tecla que leva d a X (12 dígitos): ('troca', ((i, x), ...)) ou ('tira_poe', i, j, v); None se não achar."""
    d, X = d.zfill(12), X.zfill(12)
    dif = [i for i in range(12) if d[i] != X[i]]
    if 1 <= len(dif) <= 2:
        return ('troca', tuple((i, X[i]) for i in dif))
    for i in range(12):
        s = d[:i] + d[i + 1:]
        for j in range(12):
            if s[:j] + X[j] + s[j:] == X:
                return ('tira_poe', i, j, X[j])
    return None


def aplica(op, t):
    t = t.zfill(12)
    if op[0] == 'troca':
        for i, x in op[1]:
            t = t[:i] + x + t[i + 1:]
        return t
    _, i, j, v = op
    s = t[:i] + t[i + 1:]
    return s[:j] + v + s[j:]


def e12b():
    """E14: esperado pelo acaso casado com o tipo de erro de tecla."""
    sys.path.insert(0, RAIZ + '/scripts')
    import lib
    rnd = random.Random(SEMENTE)
    prontos = pacotes_prontos()
    ambos = sorted({uf for t, uf in prontos if t == '1t'} & {uf for t, uf in prontos if t == '2t'})
    mesa, onde, desc, outros = carrega([(t, uf) for t, uf in prontos if uf in ambos])
    base = lib.carregar(RAIZ + '/dados/secoes2026.json.gz')
    TN = {'1t': '1', '2t': '2'}
    idx = {}
    for tn in ('1t', '2t'):
        d = collections.defaultdict(list)
        for k, u in mesa[tn].items():
            for tit in u:
                d[tit.zfill(12)].append(k)
        idx[tn] = d
    por_uf = {tn: collections.defaultdict(list) for tn in idx}
    for tn in idx:
        for tit in sorted(idx[tn]):
            if len(idx[tn][tit]) == 1:
                por_uf[tn][tit[8:10]].append(tit)
    erros = {'1t': [], '2t': []}
    semop = 0; empate = 0; mascaras = collections.Counter(); fases_c = collections.Counter()
    chaves = sorted(set(mesa['1t']) | set(mesa['2t']))
    for k in chaves:
        fd = collections.defaultdict(set)
        for tn in ('1t', '2t'):
            for tit, x in (mesa[tn].get(k) or {}).items():
                for f in x[3]:
                    fd[tit].add((tn, f))
        ts = sorted(fd)
        for i in range(len(ts)):
            for j in range(i + 1, len(ts)):
                a, b = ts[i], ts[j]
                if fd[a] & fd[b] or lev(a, b, 2) > 2:
                    continue
                if len(fd[a]) == len(fd[b]):
                    empate += 1
                    continue
                X, dd = (a, b) if len(fd[a]) < len(fd[b]) else (b, a)
                op = operacao(dd, X)
                if op is None:
                    semop += 1
                    continue
                fases_c[(min(len(fd[X]), 4), min(len(fd[dd]), 4))] += 1
                mascaras[''.join('.' if x == y else 'x' for x, y in zip(X.zfill(12), dd.zfill(12)))] += 1
                for tn in ('1t', '2t'):
                    if any(t_ == tn for t_, f in fd[X]):
                        erros[tn].append((k, X.zfill(12), op))
    R = json.load(open(TRAB + '/saida/casos.json'))
    out = {'UFs': ambos, 'pares_sem_operacao_achada': semop, 'pares_em_empate_de_fases': empate,
           'fases (lado errado, lado certo), 4 = 4 ou mais': {f'{a},{b}': v for (a, b), v in sorted(fases_c.items(), key=lambda x: -x[1])},
           'mascaras_mais_comuns (x = posicao que muda)': dict(mascaras.most_common(15)),
           'parcela_dos_erros_que_comecam_na_posicao_2': sum(v for m, v in mascaras.items() if m.startswith('.x')) / max(1, sum(mascaras.values()))}
    ENTRE = ('municipios diferentes, mesma UF', 'UFs diferentes')
    for tn in ('1t', '2t'):
        esp = collections.Counter(); obs = collections.Counter(); sem_validos = 0
        for k, X, op in erros[tn]:
            outros_k = [k2 for k2 in idx[tn].get(X, []) if k2 != k]
            if outros_k:
                obs[classe_de([k, outros_k[0]], base, TN[tn])] += 1
            lista = por_uf[tn].get(X[8:10]) or []
            if len(lista) < 50:
                sem_validos += 1
                continue
            val = 0; hit = collections.Counter()
            for _ in range(300):
                t0 = lista[rnd.randrange(len(lista))]
                c = aplica(op, t0)
                if c == t0 or not dv_ok(c):
                    continue
                val += 1
                ks = idx[tn].get(c)
                if ks:
                    k0 = idx[tn][t0][0]
                    if ks[0] != k0:
                        hit[classe_de([k0, ks[0]], base, TN[tn])] += 1
            if not val:
                sem_validos += 1
                continue
            for c_, v in hit.items():
                esp[c_] += v / val
        out[tn] = {'erros_de_tecla_identificados': len(erros[tn]), 'erros_sem_conta_possivel': sem_validos,
                   'esperado_pelo_acaso_por_classe': dict(esp), 'esperado_entre_municipios': sum(v for c_, v in esp.items() if c_ in ENTRE),
                   'esperado_total': sum(esp.values()),
                   'observado_por_classe': dict(obs), 'observado_entre_municipios': sum(v for c_, v in obs.items() if c_ in ENTRE),
                   'observado_total': sum(obs.values())}
        e, o = out[tn]['esperado_entre_municipios'], out[tn]['observado_entre_municipios']
        # Poisson: P(X >= o) com média e
        pm = 1.0 - sum(math.exp(-e + i * math.log(e) - math.lgamma(i + 1)) for i in range(o)) if e > 0 else None
        out[tn]['poisson_P(X>=observado)'] = pm
    R['E12b_esperado_casado_com_o_tipo_de_erro'] = out
    with open(TRAB + '/saida/casos.json', 'w') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out


def relatorio():
    """Junta censo, casos e fichas em resultados/R33_mesarios_repetidos.json. Confere que nenhum número de título vai junto."""
    import re
    R = {'registro': 'Adendo 33, commit 26e8b09 (30/11/2026 00:35:06 UTC)',
         'nota': 'Nenhum número de título neste arquivo: seção, hora, contagens e pseudônimo (10 hex de SHA-256 com sal local).',
         'censo': json.load(open(TRAB + '/saida/censo.json')), 'casos_exploratorio': json.load(open(TRAB + '/saida/casos.json'))}
    if os.path.exists(TRAB + '/saida/fichas.json'):
        R['fichas_dos_casos_citados'] = json.load(open(TRAB + '/saida/fichas.json'))
    # exemplos longos de M9 ficam em 40 por turno; nada mais é cortado
    txt = json.dumps(R, ensure_ascii=False, indent=1)
    # conferência: nenhuma sequência de 8 a 13 dígitos do arquivo pode ser um título lido dos logs
    tits = set()
    for turno, uf in pacotes_prontos():
        for parte, r in ler_extrato(turno, uf):
            for g in r.get('reg', []):
                tits.add(g[1].zfill(12))
            for tit in r.get('hb', {}):
                tits.add(tit.zfill(12))
    achou = [s for s in set(re.findall(r'(?<!\d)\d{8,13}(?!\d)', txt)) if s.zfill(12) in tits]
    if achou:
        raise SystemExit(f'ERRO: {len(achou)} sequências do relatório coincidem com títulos lidos; nada gravado')
    dest = RAIZ + '/resultados/R33_mesarios_repetidos.json'
    with open(dest, 'w') as f:
        f.write(txt)
    A.P('gravado', dest, len(txt) // 1024, 'kB;', len(tits), 'títulos conferidos, nenhum no arquivo')
    # o mesmo para o json do Adendo 34 (os títulos dos logs da amostra entram na conferência)
    if os.path.exists(TRAB + '/saida/r34.json'):
        for f in glob.glob(TRAB + '/amostra34/*/*/*/*/*-log.jez'):
            for bloco_ in textos_do_log(open(f, 'rb').read()):
                for mm in re.finditer(r'[Mm]esário (\d{6,})|encerramento: (\d{6,})', bloco_):
                    tits.add((mm.group(1) or mm.group(2)).zfill(12))
        R34 = {'registro': 'Adendo 34, commit 0b861db (30/11/2026 05:45:35 UTC)',
               'nota': 'Nenhum número de título neste arquivo.', **json.load(open(TRAB + '/saida/r34.json'))}
        txt = json.dumps(R34, ensure_ascii=False, indent=1)
        achou = [s for s in set(re.findall(r'(?<!\d)\d{8,13}(?!\d)', txt)) if s.zfill(12) in tits]
        if achou:
            raise SystemExit(f'ERRO: {len(achou)} sequências do relatório R34 coincidem com títulos lidos; nada gravado')
        dest = RAIZ + '/resultados/R34_seguranca.json'
        with open(dest, 'w') as f:
            f.write(txt)
        A.P('gravado', dest, len(txt) // 1024, 'kB')


def coordenadas():
    """{turno: {chave: (lat, lon, aproximado)}} do arquivo de locais de votação do TSE (E18). Guarda um resumo no disco de trabalho."""
    import csv, statistics
    cache = TRAB + '/locais/coord.json.gz'
    if os.path.exists(cache):
        with gzip.open(cache, 'rt') as f:
            return json.load(f)
    z = zipfile.ZipFile(TRAB + '/locais/eleitorado_local_votacao_2026.zip')
    out = {'1t': {}, '2t': {}}
    for nome in z.namelist():
        if not nome.endswith('.csv') or 'BRASIL' in nome:
            continue
        with z.open(nome) as f:
            r = csv.reader(io.TextIOWrapper(f, encoding='latin1'), delimiter=';')
            h = next(r)
            ix = {c: h.index(c) for c in ('NR_TURNO', 'SG_UF', 'CD_MUNICIPIO', 'NR_ZONA', 'NR_SECAO', 'NR_LATITUDE', 'NR_LONGITUDE')}
            linhas = []
            for row in r:
                tn = {'1': '1t', '2': '2t'}.get(row[ix['NR_TURNO']])
                if tn is None:
                    continue
                k = f"{row[ix['SG_UF']]}|{int(row[ix['CD_MUNICIPIO']])}|{int(row[ix['NR_ZONA']])}|{int(row[ix['NR_SECAO']])}"
                try:
                    la = float(row[ix['NR_LATITUDE']].replace(',', '.')); lo = float(row[ix['NR_LONGITUDE']].replace(',', '.'))
                except ValueError:
                    la = lo = -1.0
                ok = not (la == -1.0 and lo == -1.0) and -35 < la < 7 and -75 < lo < -30
                linhas.append((tn, k, la if ok else None, lo if ok else None))
        # mediana por município para os locais sem coordenada
        pm = collections.defaultdict(list)
        for tn, k, la, lo in linhas:
            if la is not None:
                pm['|'.join(k.split('|')[:2])].append((la, lo))
        med = {m: (statistics.median(x[0] for x in v), statistics.median(x[1] for x in v)) for m, v in pm.items()}
        for tn, k, la, lo in linhas:
            if la is not None:
                out[tn][k] = (la, lo, 0)
            else:
                m = med.get('|'.join(k.split('|')[:2]))
                if m:
                    out[tn][k] = (m[0], m[1], 1)
    with gzip.open(cache, 'wt') as f:
        json.dump(out, f)
    return out


def km(a, b):
    """Distância em linha reta (haversine), em km."""
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def e18():
    """E18: distância e velocidade necessária para uma pessoa estar nas duas seções (tese de segurança)."""
    sys.path.insert(0, RAIZ + '/scripts')
    import lib
    prontos = pacotes_prontos()
    cob = {tn: sorted(uf for t, uf in prontos if t == tn) for tn in ('1t', '2t')}
    mesa, onde, desc, outros = carrega(prontos)
    base = lib.carregar(RAIZ + '/dados/secoes2026.json.gz')
    co = coordenadas()
    TN = {'1t': '1', '2t': '2'}

    def presencas(tn, k, tit):
        x = mesa[tn][k][tit]
        f = FUSO.get(k.split('|')[0], 0) * 3600
        ts = [p[0] - f for p in x[6]]
        if x[4] and x[7]:
            ts += [x[7][0] - f, x[7][1] - f]
        return sorted(ts)

    def classe_vel(d, s):
        if d < 2:
            return 'possível'
        if s <= 0:
            return 'impossível até de avião'
        v = d / (s / 3600.0)
        if v > 900:
            return 'impossível até de avião'
        if v > 150:
            return 'impossível para uma pessoa'
        return 'possível' if v <= 60 else 'duvidoso'

    R = {'cobertura': cob}
    for tn in ('1t', '2t'):
        idx = collections.defaultdict(list)
        for k, u in mesa[tn].items():
            for tit in u:
                idx[tit].append(k)
        tab = collections.Counter(); tab10 = collections.Counter(); linhas = []; semcoord = 0; aprox = 0
        dist_km = collections.defaultdict(list)
        secoes_imp = set(); preench = []
        for tit, ks in idx.items():
            if len(ks) < 2:
                continue
            cl = classe_de(ks, base, TN[tn])
            if cl == 'mesmo local':
                continue
            pior = None
            for i in range(len(ks)):
                for j in range(i + 1, len(ks)):
                    a, b = ks[i], ks[j]
                    sa = base.get(a, {}).get(TN[tn]); sb = base.get(b, {}).get(TN[tn])
                    if sa and sb and a.split('|')[:3] == b.split('|')[:3] and sa['loc'] == sb['loc']:
                        continue
                    ca, cb = co[tn].get(a), co[tn].get(b)
                    if not ca or not cb:
                        semcoord += 1
                        continue
                    d = km(ca, cb)
                    pa, pb = presencas(tn, a, tit), presencas(tn, b, tit)
                    s = min(abs(x - y) for x in pa for y in pb)
                    c0, c10 = classe_vel(d, s), classe_vel(d, s + 600)
                    ordem = ['possível', 'duvidoso', 'impossível para uma pessoa', 'impossível até de avião']
                    cand = (ordem.index(c0), d, s, a, b, c0, c10, bool(ca[2] or cb[2]))
                    if pior is None or cand > pior:
                        pior = cand
            if pior is None:
                continue
            _, d, s, a, b, c0, c10, ap = pior
            if len(ks) >= 5:
                preench.append({'pseud': pseud(tit), 'secoes': len(ks), 'pior_par': {'km': round(d, 1), 'menor_diferenca_s': s, 'classe': c0, 'classe_com_10_min': c10}})
                continue
            aprox += 1 if ap else 0
            tab[(cl, c0)] += 1; tab10[(cl, c10)] += 1
            dist_km[cl].append(d)
            if c0.startswith('impossível'):
                secoes_imp.update((a, b))
            if cl != 'mesmo municipio, locais diferentes' or c0.startswith('impossível'):
                linhas.append({'pseud': pseud(tit), 'classe': cl, 'a': a, 'b': b, 'km': round(d, 1), 'menor_diferenca_s': s,
                               'velocidade_necessaria_km_h': round(d / (s / 3600.0)) if s > 0 else None, 'leitura': c0, 'leitura_com_10_min': c10,
                               'coordenada_aproximada': ap, 'secoes_do_titulo': len(ks)})
        linhas.sort(key=lambda l: (l['classe'], -l['km']))
        def quantis(v):
            v = sorted(v)
            return {q: round(v[min(len(v) - 1, int(q * len(v)))], 1) for q in (0.1, 0.5, 0.9)} | {'maximo': round(v[-1], 1)} if v else {}
        R[tn] = {'titulos_em_locais_diferentes_com_conta': sum(tab.values()), 'pares_sem_coordenada': semcoord, 'titulos_com_coordenada_aproximada': aprox,
                 'por_classe_e_leitura': {f'{c} | {l}': v for (c, l), v in sorted(tab.items())},
                 'por_classe_e_leitura_com_10_min_de_tolerancia': {f'{c} | {l}': v for (c, l), v in sorted(tab10.items())},
                 'titulos_impossiveis': sum(v for (c, l), v in tab.items() if l.startswith('impossível')),
                 'titulos_impossiveis_com_10_min': sum(v for (c, l), v in tab10.items() if l.startswith('impossível')),
                 'titulos_impossiveis_ate_de_aviao': sum(v for (c, l), v in tab.items() if l == 'impossível até de avião'),
                 'secoes_envolvidas_nos_impossiveis': len(secoes_imp),
                 'votos_das_secoes_envolvidas_nos_impossiveis': sum(onde[tn][k][2] for k in secoes_imp),
                 'distancia_km_por_classe': {c: quantis(v) for c, v in dist_km.items()},
                 'numeros_de_preenchimento': preench,
                 'linhas (entre municipios todas; mesmo municipio so as impossiveis)': linhas[:400]}
    # ---------------- E19: duplas de seções de locais diferentes com 2 ou mais títulos em comum
    e19 = {}
    for tn in ('1t', '2t'):
        idx = collections.defaultdict(list)
        for k, u in mesa[tn].items():
            for tit in u:
                idx[tit].append(k)
        duplas = collections.Counter()
        for tit, ks in idx.items():
            if len(ks) < 2 or len(ks) >= 5:
                continue
            for i in range(len(ks)):
                for j in range(i + 1, len(ks)):
                    a, b = sorted((ks[i], ks[j]))
                    sa = base.get(a, {}).get(TN[tn]); sb = base.get(b, {}).get(TN[tn])
                    if sa and sb and a.split('|')[:3] == b.split('|')[:3] and sa['loc'] == sb['loc']:
                        continue
                    duplas[(a, b)] += 1
        lst = []
        for (a, b), n in duplas.items():
            if n < 2:
                continue
            ca, cb = co[tn].get(a), co[tn].get(b)
            comuns = [tit for tit in mesa[tn][a] if tit in mesa[tn][b]]
            s = min(min(abs(x - y) for x in presencas(tn, a, tit) for y in presencas(tn, b, tit)) for tit in comuns)
            try:
                S = S_par(votos_de(onde, tn, a), votos_de(onde, tn, b))
            except Exception:
                S = None
            lst.append({'a': a, 'b': b, 'titulos_em_comum': n, 'mesa_a': len(mesa[tn][a]), 'mesa_b': len(mesa[tn][b]),
                        'km': round(km(ca, cb), 1) if ca and cb else None, 'menor_diferenca_s': s, 'S_log_copiado': S,
                        'classe': classe_de([a, b], base, TN[tn]), 'votos_a': onde[tn][a][2], 'votos_b': onde[tn][b][2],
                        'eleitor_da_secao_em_a': sum(1 for tit in comuns if mesa[tn][a][tit][1] == 1),
                        'eleitor_da_secao_em_b': sum(1 for tit in comuns if mesa[tn][b][tit][1] == 1),
                        'fases_em_a': sorted({mesa[tn][a][tit][3] for tit in comuns}), 'fases_em_b': sorted({mesa[tn][b][tit][3] for tit in comuns})})
        lst.sort(key=lambda l: (-l['titulos_em_comum'], -(l['km'] or 0)))
        e19[tn] = {'duplas_de_locais_diferentes_por_titulos_em_comum': {str(k): v for k, v in sorted(collections.Counter(duplas.values()).items())},
                   'duplas_com_2_ou_mais': lst, 'maior_S': max([l['S_log_copiado'] for l in lst if l['S_log_copiado'] is not None], default=None)}
    C = json.load(open(TRAB + '/saida/casos.json'))
    C['E18_distancia_e_velocidade'] = R
    C['E19_duplas_com_titulos_em_comum'] = e19
    with open(TRAB + '/saida/casos.json', 'w') as f:
        json.dump(C, f, ensure_ascii=False, indent=1)
    for tn in ('1t', '2t'):
        print('===== E19', tn, e19[tn]['duplas_de_locais_diferentes_por_titulos_em_comum'], 'maior S', e19[tn]['maior_S'])
        for l in e19[tn]['duplas_com_2_ou_mais']:
            print('   ', json.dumps(l, ensure_ascii=False))
    for tn in ('1t', '2t'):
        print('=====', tn, json.dumps({k: v for k, v in R[tn].items() if not k.startswith('linhas')}, ensure_ascii=False, indent=1))
        for l in R[tn]['linhas (entre municipios todas; mesmo municipio so as impossiveis)']:
            if l['classe'] != 'mesmo municipio, locais diferentes':
                print('  ', l['pseud'], l['classe'][:12], f"{l['a']:<20} {l['b']:<20} {l['km']:>7} km {l['menor_diferenca_s']:>6} s  {str(l['velocidade_necessaria_km_h']):>9} km/h  {l['leitura']} | +10min: {l['leitura_com_10_min']}" + (' (aprox)' if l['coordenada_aproximada'] else ''))
    return R


_CACHE_UF = {}


def extrato_de_rapido(turno, chave):
    uf = chave.split('|')[0]
    if (turno, uf) not in _CACHE_UF:
        _CACHE_UF.clear()
        _CACHE_UF[(turno, uf)] = {r['k']: r for p, r in ler_extrato(turno, uf)}
    return _CACHE_UF[(turno, uf)].get(chave)


def mostra(R=None):
    R = R or json.load(open(TRAB + '/saida/censo.json'))
    def corta(o, n=1800):
        s = json.dumps(o, ensure_ascii=False)
        return s[:n] + (' ...' if len(s) > n else '')
    for k in ('cobertura', 'descritivo_M7', 'modelos_de_mensagem_nao_previstos', 'M2', 'M1', 'M3', 'M4', 'M5', 'M8', 'M6', 'M9'):
        print('=====', k)
        v = R.get(k)
        if isinstance(v, dict):
            for kk, vv in v.items():
                print(' --', kk, corta(vv))
        else:
            for x in v:
                print(' --', corta(x))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'm1site':
        m1site()
    elif cmd == 'censo':
        mostra(censo())
    elif cmd == 'mostra':
        mostra()
    elif cmd == 'fichas':
        fichas()
    elif cmd == 'casos':
        casos()
    elif cmd == 'm5site':
        m5site()
    elif cmd == 'e12b':
        e12b()
    elif cmd == 'e18':
        e18()
    elif cmd == 'relatorio':
        relatorio()
    else:
        raise SystemExit('comando desconhecido: ' + cmd)
