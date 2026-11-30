"""R34: falhas de controle em volta da mesa (Adendo 34, commit 0b861db, 30/11/2026 05:45:35 UTC).

Auditoria de controles pelos logs públicos: o que a urna confere, o que aceita sem conferir e que marca um abuso
deixaria. É detecção; não há aqui modo de explorar nada.

Uso:
  python3 -I scripts/analisar_R34_seguranca.py amostra   S3(b), S4, S5, S6 e S7 na amostra aleatória de 400 seções (2º turno)
  python3 -I scripts/analisar_R34_seguranca.py pais      S2, S3(a) e S8 no extrato nacional do Adendo 33
  python3 -I scripts/analisar_R34_seguranca.py s2site    conferência de S2 no log inteiro de 10 seções (site)

DECISÕES QUE O REGISTRO NÃO FIXA (escritas antes de rodar)
F1. Amostra: reproducao/R34_amostra_400_secoes_2t.txt (sorteio simples entre as 499.205 seções com 2º turno na base,
    semente 20261130). Log inteiro de cada seção pelo site. Linhas do dia 25/10/2026, todos os blocos do arquivo.
F2. Atendimento = da linha "Identificador do eleitor digitado pelo mesário" até a próxima. Classe da habilitação como
    no Adendo 24 (D2): B biometria do eleitor; MI mesário identificado; DG digital gravada no dia; OR digital nova;
    MX manual sem autorização vista; S sem biometria cadastrada (ano de nascimento); X o resto.
F3. S3(b): para cada linha de digital gravada ("bate com uma digital gravada após o registro inicial") e de digital
    nova ("vai salvar a digital em novo arquivo"), olho se o atendimento termina com "Eleitor foi habilitado".
F4. S4: tentativas erradas = linhas "Dado digitado não confere", "Dado digitado está incompleto", "Ano de nascimento
    digitado é diferente do cadastro" e "Ano de nascimento inválido" no atendimento, antes da habilitação.
F5. S7: para MI, a situação do mesário que autorizou vem do registro dele na mesma seção e no mesmo dia: conferido
    (eleitor da seção com "Realizada a conferência"), eleitor da seção com digital que não bateu ou sem linha de
    conferência, e não eleitor da seção. Projeção para o país: taxa da amostra vezes o comparecimento do 2º turno.
F6. Intervalo da projeção: erro-padrão da média por seção (amostra simples), 1,96 erro-padrão.
G1. S2 (país): seção e turno com 20 votos ou mais no log do dia e nenhum mesário registrado; e seção em que o
    primeiro voto do dia vem antes do primeiro pedido de leitura de mesário que terminou em registro. Conto também
    os votos computados antes desse primeiro registro.
G2. S3(a) (país): liberações "Mesário N habilitou o eleitor" pela situação de N na seção e no turno (como em F5),
    mais o grupo "número comprovadamente errado": N é o lado errado de um par a até 2 erros de tecla dentro da mesa
    (regra E14 do R33) ou tem a sequência em zeros.
G3. S8 (país): por seção com os dois turnos. v = liberações por mesário conferido, u = as demais atribuídas a
    mesário, por 100 aptos. Regressão com efeito fixo de local (o do 2º turno) e erro agrupado por local de
    y = variação entre os turnos dos votos de Lula por 100 aptos contra [variação de (v+u), variação de u]. O
    coeficiente de u é a diferença registrada (voto de Lula por liberação não conferida a mais, além do que rende
    uma liberação conferida). O mesmo com o comparecimento e, como espelho, com os votos de Flávio. Sem peso.
G4. Acrescentada depois da rodada parcial de S2, S3(a) e S8 (22 UFs no 1º turno, 17 no 2º), antes de rodar: (a)
    para S1, a digital que não bate é da pessoa ou do dia? Para cada título que é eleitor da seção e foi registrado
    na mesma seção nos dois turnos, tabela bateu ou não bateu no 1º contra o 2º turno. Descritivo. (b) Lista de até
    10 seções do 2º turno para conferir S2 no log inteiro do site: as 5 maiores sem mesário registrado e as 5 com
    mais votos antes do primeiro registro (TRAB/l7_s2.txt). (c) Fase em que aparecem os números comprovadamente
    errados (manhã, durante, encerramento). Descritivo.
G5. Escrita depois de rodar a amostra. Na varredura das mensagens da amostra apareceu "Título digitado para
    encerramento: N" em todas as seções: para encerrar, a urna pede um número de título. Rodei à mão, antes de
    escrever esta linha, a conta de quem é esse número (mesário conferido, eleitor da seção sem conferência, não
    eleitor da seção, ou nem registrado como mesário no dia); ela entra aqui como descritivo de S9. A conferência
    de S2 no log inteiro (comando s2site) conta, nas 10 seções da lista G4(b), os votos do dia e os mesários
    registrados antes do primeiro voto.
"""
import array, collections, glob, gzip, io, json, math, os, re, statistics, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analisar_R33_mesarios as A
import analisar_R33_censo as C
import lib

TRAB = A.TRAB
RAIZ = C.RAIZ
SAIDA = TRAB + '/saida/r34.json'
DIA2 = '25/10/2026'
MSG_ID = 'Identificador do eleitor digitado pelo mesário'
MSG_HAB = 'Eleitor foi habilitado'
MSG_VOTO = 'O voto do eleitor foi computado'
MSG_BIO = 'Tipo de habilitação do eleitor [biométrica]'
MSG_MAN = 'Solicitação de dado pessoal do eleitor para habilitação manual'
MSG_ANO = 'Ano de nascimento digitado é igual ao do cadastro'
MSG_NOVA = 'Não encontrou digital coletada em nenhum dos arquivos'
MSG_GRAV = 'Digital coletada bate com uma digital gravada após o registro inicial'
MSG_DIGMES = 'Solicita digital do mesário'
ERROS_DADO = ('Dado digitado não confere', 'Dado digitado está incompleto', 'Ano de nascimento digitado é diferente do cadastro',
              'Ano de nascimento inválido')
RX_MI = re.compile(r'^Mesário (\d+) habilitou o eleitor')
RX_NULO = re.compile(r'^Atribuido voto nulo por suspensão \[(.+)\]')


def grava(chave, valor):
    R = json.load(open(SAIDA)) if os.path.exists(SAIDA) else {}
    R[chave] = valor
    os.makedirs(os.path.dirname(SAIDA), exist_ok=True)
    with open(SAIDA, 'w') as f:
        json.dump(R, f, ensure_ascii=False, indent=1)


def atendimentos(linhas):
    """linhas = mensagens do dia, em ordem. Devolve a lista de atendimentos (dicts) e contagens soltas."""
    out = []; cur = None
    soltas = collections.Counter()
    for m in linhas:
        if m == MSG_ID:
            if cur is not None:
                out.append(cur)
            cur = {'bio': False, 'man': False, 'ano': False, 'erros': 0, 'erros_antes_hab': 0, 'aut': None, 'mi': None, 'pedidos': 0, 'hab': False,
                   'voto': False, 'susp': False, 'nulos': [], 'grav': 0, 'nova': 0, 'cpf': False, 'cancel': None}
            continue
        if cur is None:
            if m == MSG_VOTO:
                soltas['voto_sem_atendimento'] += 1
            continue
        if m == MSG_BIO:
            cur['bio'] = True
        elif m == MSG_MAN:
            cur['man'] = True
        elif m == MSG_ANO:
            cur['ano'] = True
        elif m.startswith(ERROS_DADO):
            cur['erros'] += 1
            if not cur['hab']:
                cur['erros_antes_hab'] += 1
        elif m == MSG_DIGMES:
            cur['pedidos'] += 1
        elif m.startswith(MSG_GRAV):
            cur['aut'] = 'DG'; cur['grav'] += 1
        elif m.startswith(MSG_NOVA):
            cur['aut'] = 'OR'; cur['nova'] += 1
        elif m == MSG_HAB:
            cur['hab'] = True
        elif m == MSG_VOTO:
            cur['voto'] = True
        elif m.startswith('Identificador digitado pelo mesário foi: (CPF)'):
            cur['cpf'] = True
        elif m.startswith('Eleitor foi suspenso'):
            cur['susp'] = True
        elif m.startswith('Habilitação cancelada'):
            cur['cancel'] = m
        else:
            mm = RX_MI.match(m)
            if mm:
                cur['aut'] = 'MI'; cur['mi'] = mm.group(1)
            else:
                mn = RX_NULO.match(m)
                if mn:
                    cur['nulos'].append(mn.group(1))
    if cur is not None:
        out.append(cur)
    return out, soltas


def classe(a):
    if a['bio']:
        return 'B'
    if a['man']:
        return a['aut'] or 'MX'
    if a['ano']:
        return 'S'
    return 'X'


def amostra():
    base = lib.carregar(RAIZ + '/dados/secoes2026.json.gz')
    lista = [l.strip() for l in open(RAIZ + '/reproducao/R34_amostra_400_secoes_2t.txt') if l.strip()]
    rx = A._rx(A.DIA['2t'])
    por_secao = []; faltam = []
    tot = collections.Counter(); erros_dist = {'manual': collections.Counter(), 'S': collections.Counter()}
    grav_nova = collections.Counter(); nulos = collections.Counter(); susp = collections.Counter()
    seq_S = collections.Counter(); max_erros = 0; hab_5 = 0; pedidos_S = 0
    for k in lista:
        uf, mun, zona, sec = k.split('|')
        fs = glob.glob(f'{TRAB}/amostra34/{uf.lower()}/{int(mun):05d}/{int(zona):04d}/{int(sec):04d}/*-log.jez')
        if not fs:
            faltam.append(k)
            continue
        b = open(fs[0], 'rb').read()
        linhas = []
        for txt in C.textos_do_log(b):
            for ln in txt.split('\n'):
                p = ln.split('\t')
                if len(p) >= 5 and p[0].startswith(DIA2):
                    linhas.append(p[4])
        ats, soltas = atendimentos(linhas)
        r, _ = A.ler_log(b, A.DIA['2t'], rx, (int(mun), int(zona), int(sec)))
        u = C.unidades_de(r)
        c = collections.Counter()
        for a in ats:
            cl = classe(a)
            if a['voto']:
                if cl == 'MI':
                    x = u.get(a['mi'])
                    if x is None:
                        cl2 = 'MI por número não registrado'
                    elif x['es'] == 1 and x['conf'] == 1:
                        cl2 = 'MI por mesário conferido'
                    elif x['es'] == 1:
                        cl2 = 'MI por eleitor da seção com digital não conferida'
                    else:
                        cl2 = 'MI por número que não é de eleitor da seção'
                    c[cl2] += 1
                c[cl] += 1
                c['votos'] += 1
            # S3(b): digital gravada ou nova termina em habilitação?
            if a['grav']:
                grav_nova[('DG', a['hab'])] += 1
            if a['nova']:
                grav_nova[('OR', a['hab'])] += 1
            if a['hab'] and cl in ('MI', 'DG', 'OR', 'MX'):
                erros_dist['manual'][min(a['erros_antes_hab'], 6)] += 1
            if a['hab'] and cl == 'S':
                erros_dist['S'][min(a['erros_antes_hab'], 6)] += 1
                pedidos_S += a['pedidos']
            if a['hab'] and a['erros_antes_hab'] >= 5:
                hab_5 += 1
            if a['hab']:
                max_erros = max(max_erros, a['erros_antes_hab'])
            if a['susp']:
                susp['atendimentos com suspensão'] += 1
                susp['com voto computado'] += 1 if a['voto'] else 0
            for cargo in a['nulos']:
                nulos[cargo] += 1
            if a['cancel']:
                tot['cancelamentos: ' + a['cancel']] += 1
        c['voto_sem_atendimento'] = soltas['voto_sem_atendimento']
        s2 = base.get(k, {}).get('2', {})
        c['comp_base'] = s2.get('comp', 0)
        c['mesa_sem_conferido'] = 0 if any(x['es'] == 1 and x['conf'] == 1 for x in u.values()) else 1
        por_secao.append((k, c))
        tot.update(c)
    n = len(por_secao)
    comp_pais = sum(s['2']['comp'] for s in base.values() if '2' in s)
    classes = ['B', 'S', 'MI', 'DG', 'OR', 'MX', 'X', 'MI por mesário conferido', 'MI por eleitor da seção com digital não conferida',
               'MI por número que não é de eleitor da seção', 'MI por número não registrado']
    quadro = {}
    for cl in classes:
        # razão de totais com erro-padrão por linearização (seção como unidade)
        tv = sum(c['votos'] for _, c in por_secao); tc = sum(c[cl] for _, c in por_secao)
        p = tc / tv if tv else 0.0
        res = [c[cl] - p * c['votos'] for _, c in por_secao]
        ep = math.sqrt(sum(x * x for x in res) * n / (n - 1)) / tv if n > 1 and tv else None
        quadro[cl] = {'votos_na_amostra': tc, 'parcela_dos_votos_pct': 100 * p, 'ep_pct': 100 * ep if ep is not None else None,
                      'projecao_no_pais': round(p * comp_pais), 'intervalo_95': [round((p - 1.96 * ep) * comp_pais), round((p + 1.96 * ep) * comp_pais)] if ep is not None else None}
    R = {'secoes_sorteadas': len(lista), 'logs_lidos': n, 'sem_log': faltam, 'votos_no_log': tot['votos'], 'comparecimento_na_base': tot['comp_base'],
         'votos_sem_atendimento_antes': tot['voto_sem_atendimento'], 'comparecimento_do_2t_no_pais': comp_pais,
         'S7_quadro_por_canal': quadro,
         'S3b_digital_gravada_ou_nova_termina_em_habilitacao': {f'{a} habilitado={h}': v for (a, h), v in sorted(grav_nova.items())},
         'S4_tentativas_erradas_antes_da_habilitacao (6 = 6 ou mais)': {k_: {str(i): v for i, v in sorted(d.items())} for k_, d in erros_dist.items()},
         'S4_maximo_de_tentativas_erradas_com_habilitacao': max_erros, 'S4_habilitacoes_depois_de_5_ou_mais_erradas': hab_5,
         'S5_pedidos_de_digital_de_mesario_em_atendimentos_S': pedidos_S,
         'S6_suspensao': dict(susp), 'S6_votos_nulos_atribuidos_por_suspensao': dict(nulos),
         'cancelamentos': {k_: v for k_, v in tot.items() if k_.startswith('cancelamentos')},
         'secoes_com_mesa_sem_nenhum_conferido': tot['mesa_sem_conferido']}
    R['S9_encerramento'] = encerramento(lista)
    for a, lim in (('DG', None), ('OR', None)):
        s = grav_nova[(a, True)]; f = grav_nova[(a, False)]
        R[f'S3b_{a}_parcela_habilitada'] = s / (s + f) if s + f else None
    ok = all((R[f'S3b_{a}_parcela_habilitada'] or 0) >= 0.95 for a in ('DG', 'OR'))
    R['S3b_leitura'] = 'FALHA CONFIRMADA: a digital do mesário não barra a liberação' if ok else 'NÃO CONFIRMADA'
    R['S4_leitura'] = 'SEM LIMITE VISÍVEL' if hab_5 > 0 else 'nenhuma habilitação depois de 5 ou mais tentativas erradas na amostra'
    # comparação com o Adendo 24 (2º turno, 3.897 seções): B 87,56; MI 4,97; DG 1,29; OR 1,10; S 5,08
    ref = {'B': 87.56, 'MI': 4.97, 'DG': 1.29, 'OR': 1.10, 'S': 5.08}
    R['comparacao_com_o_Adendo_24'] = {cl: {'adendo24_pct': v, 'amostra_pct': quadro[cl]['parcela_dos_votos_pct'],
                                           'diferenca_relativa': quadro[cl]['parcela_dos_votos_pct'] / v - 1} for cl, v in ref.items()}
    grava('amostra', R)
    print(json.dumps(R, ensure_ascii=False, indent=1))


def _log_da_secao(pasta, k):
    uf, mun, zona, sec = k.split('|')
    fs = glob.glob(f'{pasta}/{uf.lower()}/{int(mun):05d}/{int(zona):04d}/{int(sec):04d}/*-log.jez')
    return open(fs[0], 'rb').read() if fs else None


def _linhas_do_dia(b, dia=DIA2):
    out = []
    for txt in C.textos_do_log(b):
        for ln in txt.split('\n'):
            p = ln.split('\t')
            if len(p) >= 5 and p[0].startswith(dia):
                out.append((p[0][11:], p[4]))
    return out


def encerramento(lista):
    """G5: de quem é o título digitado para encerrar a votação (amostra)."""
    rx = A._rx(A.DIA['2t'])
    rxt = re.compile(r'^Título digitado para encerramento: (\d+)')
    tab = collections.Counter()
    for k in lista:
        b = _log_da_secao(TRAB + '/amostra34', k)
        if b is None:
            continue
        uf, mun, zona, sec = k.split('|')
        r, _ = A.ler_log(b, A.DIA['2t'], rx, (int(mun), int(zona), int(sec)))
        u = {t.zfill(12): x for t, x in C.unidades_de(r).items()}
        for h, m in _linhas_do_dia(b):
            mm = rxt.match(m)
            if not mm:
                continue
            x = u.get(mm.group(1).zfill(12))
            tab['total'] += 1
            if x is None:
                tab['nao_registrado'] += 1
            elif x['es'] == 1 and x['conf'] == 1:
                tab['por_mesario_conferido'] += 1
            elif x['es'] == 1:
                tab['por_eleitor_da_secao_sem_conferencia'] += 1
            else:
                tab['por_numero_que_nao_e_de_eleitor_da_secao'] += 1
            tab['dv_valido' if C.dv_ok(mm.group(1)) else 'dv_invalido'] += 1
    return dict(tab)


def s2site():
    """Conferência de S2 no log inteiro (site) das seções da lista G4(b)."""
    out = []
    for k in [l.strip() for l in open(TRAB + '/l7_s2.txt') if l.strip()]:
        b = _log_da_secao(TRAB + '/site/t2', k)
        if b is None:
            out.append({'secao': k, 'log': 'não baixado'})
            continue
        L = _linhas_do_dia(b)
        iv = next((i for i, (h, m) in enumerate(L) if m == MSG_VOTO), None)
        reg = [i for i, (h, m) in enumerate(L) if re.match(r'^Mesário \d+ registrado', m)]
        perg = [re.sub(r'\d{6,}', 'N', m) for h, m in (L[:iv] if iv is not None else L) if 'registro de mesários' in m or 'Registrando mesários' in m]
        out.append({'secao': k, 'votos_no_dia': sum(1 for h, m in L if m == MSG_VOTO), 'primeiro_voto': L[iv][0] if iv is not None else None,
                    'mesarios_registrados_antes_do_primeiro_voto': sum(1 for i in reg if iv is not None and i < iv),
                    'mesarios_registrados_no_dia': len(reg), 'primeiro_registro': L[reg[0]][0] if reg else None,
                    'liberacoes_manuais_no_dia': sum(1 for h, m in L if m == MSG_MAN),
                    'perguntas_antes_do_primeiro_voto': list(dict.fromkeys(perg))})
    conf = sum(1 for o in out if o.get('votos_no_dia', 0) >= 20 and o.get('mesarios_registrados_antes_do_primeiro_voto') == 0)
    res = {'secoes': out, 'conferidas_com_voto_e_sem_registro_antes': conf,
           'sem_nenhum_registro_no_dia': sum(1 for o in out if o.get('votos_no_dia', 0) >= 20 and o.get('mesarios_registrados_no_dia') == 0)}
    grava('s2site', res)
    print(json.dumps(res, ensure_ascii=False, indent=1))


def pais():
    prontos = C.pacotes_prontos()
    cob = {tn: sorted(uf for t, uf in prontos if t == tn) for tn in ('1t', '2t')}
    mesa, onde, desc, outros = C.carrega(prontos)
    base = lib.carregar(RAIZ + '/dados/secoes2026.json.gz')
    TN = {'1t': '1', '2t': '2'}
    R = {'cobertura': cob}
    # ---------------- S2
    s2 = {}
    for tn in ('1t', '2t'):
        por_parte = collections.defaultdict(list)
        for k, (parte, vo, nv) in onde[tn].items():
            por_parte[parte].append((k, vo, nv))
        sem = []; antes = []; votos_antes = 0
        for parte, itens in por_parte.items():
            a = array.array('I')
            with open(parte.replace('.jsonl.gz', '.votos.bin'), 'rb') as g:
                a.frombytes(g.read())
            for k, vo, nv in itens:
                if nv < 20:
                    continue
                u = mesa[tn][k]
                if not u:
                    sem.append((k, nv))
                    continue
                t0 = min(p[0] for x in u.values() for p in x[6])
                v = a[vo:vo + nv]
                na = sum(1 for t in v if t < t0)
                if na:
                    antes.append((k, nv, na, C.hms(min(v)), C.hms(t0)))
                    votos_antes += na
        s2[tn] = {'secoes_com_20_votos_ou_mais_sem_mesario_registrado': len(sem), 'votos_nessas_secoes': sum(n for _, n in sem),
                  'exemplos_sem_mesario': sorted(sem, key=lambda x: -x[1])[:15],
                  'secoes_com_voto_antes_do_primeiro_registro': len(antes), 'votos_antes_do_primeiro_registro': votos_antes,
                  'secoes_com_10_votos_ou_mais_antes': sum(1 for x in antes if x[2] >= 10),
                  'exemplos_voto_antes (secao, votos, votos antes, primeiro voto, primeiro registro)': sorted(antes, key=lambda x: -x[2])[:15],
                  'secoes_com_20_votos_ou_mais': sum(1 for k, (p, vo, nv) in onde[tn].items() if nv >= 20)}
        s2[tn]['leitura'] = 'CONFIRMADA (falta conferir no log inteiro)' if sem and antes else 'NÃO CONFIRMADA'
    R['S2_urna_vota_sem_mesario_registrado'] = s2
    # ---------------- S3(a)
    s3 = {}
    errados = {'1t': set(), '2t': set()}
    for k in set(mesa['1t']) | set(mesa['2t']):
        fd = collections.defaultdict(set)
        for tn in ('1t', '2t'):
            for tit, x in (mesa[tn].get(k) or {}).items():
                for f in x[3]:
                    fd[tit].add((tn, f))
        ts = sorted(fd)
        for i in range(len(ts)):
            for j in range(i + 1, len(ts)):
                a_, b_ = ts[i], ts[j]
                if fd[a_] & fd[b_] or len(fd[a_]) == len(fd[b_]) or C.lev(a_, b_, 2) > 2:
                    continue
                X = a_ if len(fd[a_]) < len(fd[b_]) else b_
                for tn in ('1t', '2t'):
                    if any(t_ == tn for t_, f in fd[X]):
                        errados[tn].add((k, X))
    for tn in ('1t', '2t'):
        c = collections.Counter(); n_un = collections.Counter()
        for k, u in mesa[tn].items():
            for tit, x in u.items():
                if (k, tit) in errados[tn] or tit.zfill(12)[:8] == '00000000':
                    g = 'número comprovadamente errado'
                elif x[1] == 1 and x[2] == 1:
                    g = 'mesário conferido (eleitor da seção, digital conferida)'
                elif x[1] == 1 and x[2] == 0:
                    g = 'eleitor da seção, digital não bateu'
                elif x[1] == 1:
                    g = 'eleitor da seção, sem linha de conferência'
                elif x[1] == 0:
                    g = 'não é eleitor da seção (sem conferência nenhuma)'
                else:
                    g = 'sem linha de eleitor da seção'
                c[g] += x[4]; n_un[g] += 1
        tot = sum(c.values())
        s3[tn] = {'liberacoes_atribuidas_a_mesario': tot, 'votos_nos_logs': desc[tn]['votos'], 'liberacoes_por_100_votos': 100 * tot / max(1, desc[tn]['votos']),
                  'por_situacao_do_numero': {g: {'liberacoes': v, 'pct': 100 * v / tot if tot else None, 'registros': n_un[g]} for g, v in sorted(c.items(), key=lambda x: -x[1])},
                  'liberacoes_por_titulo_nao_registrado': desc[tn]['liberacoes_por_titulo_nao_registrado']}
    R['S3a_quem_autoriza_a_liberacao_manual'] = s3
    # ---------------- G4
    tab = collections.Counter()
    for k, u1 in mesa['1t'].items():
        u2 = mesa['2t'].get(k)
        if not u2:
            continue
        for tit, x in u1.items():
            y = u2.get(tit)
            if y is None or x[1] != 1 or y[1] != 1 or x[2] is None or y[2] is None:
                continue
            tab[(x[2], y[2])] += 1
    n11, n10, n01, n00 = tab[(1, 1)], tab[(1, 0)], tab[(0, 1)], tab[(0, 0)]
    R['G4a_digital_do_mesario_eleitor_da_secao_nos_dois_turnos'] = {
        'bateu_nos_dois': n11, 'bateu_no_1t_nao_no_2t': n10, 'nao_no_1t_bateu_no_2t': n01, 'nao_bateu_em_nenhum': n00,
        'taxa_de_nao_bater_no_2t': (n10 + n00) / max(1, sum(tab.values())),
        'taxa_de_nao_bater_no_2t_entre_os_que_nao_bateram_no_1t': n00 / max(1, n01 + n00),
        'taxa_de_nao_bater_no_2t_entre_os_que_bateram_no_1t': n10 / max(1, n11 + n10)}
    fases_err = {tn: dict(collections.Counter(''.join(sorted(mesa[tn][k][tit][3])) for k, tit in errados[tn])) for tn in ('1t', '2t')}
    R['G4c_fases_dos_numeros_errados'] = fases_err
    l7 = [k for k, n in s2['2t']['exemplos_sem_mesario'][:5]] + [x[0] for x in s2['2t']['exemplos_voto_antes (secao, votos, votos antes, primeiro voto, primeiro registro)'][:5]]
    with open(TRAB + '/l7_s2.txt', 'w') as f:
        f.write('\n'.join(l7) + '\n')
    # ---------------- S8
    ambos = sorted(set(cob['1t']) & set(cob['2t']))
    linhas = []
    for k, s in base.items():
        if k.split('|')[0] not in ambos or '1' not in s or '2' not in s or k not in mesa['1t'] or k not in mesa['2t']:
            continue
        a, b = s['1'], s['2']
        if a['L'] + a['R'] < 20 or b['L'] + b['R'] < 20 or not a.get('apt') or not b.get('apt'):
            continue
        d = {}
        for tn, ss in (('1t', a), ('2t', b)):
            u = mesa[tn][k]
            v = sum(x[4] for x in u.values() if x[1] == 1 and x[2] == 1)
            t = sum(x[4] for x in u.values())
            d[tn] = (100 * t / ss['apt'], 100 * (t - v) / ss['apt'])
        linhas.append((lib.chave_local(k, b), d['2t'][0] - d['1t'][0], d['2t'][1] - d['1t'][1],
                       100 * (b['L'] / b['apt'] - a['L'] / a['apt']), 100 * (b['comp'] / b['apt'] - a['comp'] / a['apt']),
                       100 * (b['R'] / b['apt'] - a['R'] / a['apt'])))
    s8 = {'secoes': len(linhas), 'UFs': ambos,
          'dp_da_variacao_das_liberacoes_nao_conferidas_por_100_aptos': statistics.pstdev([l[2] for l in linhas]) if linhas else None}
    for nome, ci in (('votos_de_Lula_por_100_aptos', 3), ('comparecimento_por_100_aptos', 4), ('votos_de_Flavio_por_100_aptos', 5)):
        f = lib.fe_ols([l[ci] for l in linhas], [[l[1], l[2]] for l in linhas], [l[0] for l in linhas], nomes=['todas', 'nao_conferida'])
        bd, ep = f['coef']['nao_conferida'], f['ep']['nao_conferida']
        lei = 'SINAL' if (bd >= 0.20 and bd >= 3 * ep) else ('SEM PODER' if 2.8 * ep > 0.20 else ('SEM SINAL' if abs(bd) < 0.10 else 'INCONCLUSIVO'))
        s8[nome] = {'por_liberacao_conferida': f['coef']['todas'], 'ep_conferida': f['ep']['todas'],
                    'diferenca_da_nao_conferida': bd, 'ep': ep, 'emd_2,8ep': 2.8 * ep, 'leitura': lei if 'Flavio' not in nome else 'espelho', 'n': f['n'], 'locais': f['grupos']}
    R['S8_marca_de_abuso'] = s8
    grava('pais', R)
    print(json.dumps(R, ensure_ascii=False, indent=1)[:9000])


if __name__ == '__main__':
    {'amostra': amostra, 'pais': pais, 's2site': s2site}[sys.argv[1]]()
