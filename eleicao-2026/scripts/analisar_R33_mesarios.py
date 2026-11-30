"""R33: TÍTULO DE MESÁRIO REPETIDO EM SEÇÕES DIFERENTES (checagem do vídeo "Mesários fantasmas").

Registro: Adendo 33, commit 26e8b09 (30/11/2026 00:35:06 UTC), antes de abrir qualquer log para este fim.
Os critérios (M1 a M9) valem como estão no registro. Este docstring foi escrito ANTES de qualquer contagem de
título repetido. Até aqui só foi lida estrutura: o índice do pacote do AC (nomes e tamanhos), os modelos de mensagem
com "mesário" em 150 logs do AC do 1º turno com os dígitos mascarados, e a sequência de mensagens de um ciclo de
registro de mesário em 40 logs, também mascarada.

Uso:
  python3 -I scripts/analisar_R33_mesarios.py ler 1t AC            lê um pacote em fluxo e guarda só o extrato
  python3 -I scripts/analisar_R33_mesarios.py fila 3 1t:PA 1t:SP   vários pacotes, N fluxos ao mesmo tempo
  python3 -I scripts/analisar_R33_mesarios.py estado               o que já foi lido
Trabalho: /home/user/trabalho-eleicao/adendo33/ (fora do repositório; os títulos ficam só lá).

O QUE O LOG DIZ (visto no inventário, sem contar nada)
- Registro de mesário, antes, durante ou depois da votação ("Registrando mesários antes da votação" etc.):
    "Pedido de leitura da biometria do mesário N"
    "Realizada a conferência da biometria do mesário"            (a digital bateu com o cadastro da seção)
      ou "Digital capturada não corresponde a digital do eleitor" (não bateu; registra mesmo assim)
    "Mesário N é eleitor da seção" ou "Mesário N não é eleitor da seção"
    "Mesário N registrado" (ou "Mesário N já registrado")
  Título com dígito verificador errado: "Digitado título inválido para o registro de mesário" (o número não é gravado).
- Liberação de eleitor pelo mesário: "Mesário N habilitou o eleitor"; "Biometria coletada não é do mesário N";
  "Biometria do mesário N encontrada em eleitores" ou "nos arquivos coletados".
- Identidade: "Município: N", "Zona Eleitoral: N", "Seção Eleitoral: N" (aplicativo GAP).
- Voto: "O voto do eleitor foi computado".
- O relógio do log é o da hora local da urna.

DECISÕES QUE O REGISTRO NÃO FIXA (escritas antes de contar; saem no resultado como desvios quando mudam algo)
D1. Só contam linhas do dia da eleição do turno (04/10/2026 no 1º, 25/10/2026 no 2º). Blocos = logd.dat do pacote e
    de cada .jez aninhado (urna substituída). Um registro só conta para a seção se a identidade corrente do bloco
    (as três linhas do GAP mais recentes naquele dia) for a da seção, ou se o bloco for o logd.dat principal sem
    identidade no dia. Registros de bloco com identidade de outra seção são contados à parte e ficam fora.
D2. "Registro" de um título numa seção = existe a linha "Mesário N registrado" ou "já registrado" naquele dia.
    Pedido de leitura sem registro é contado à parte. Hora do registro = hora do primeiro "Pedido de leitura" do
    título na seção no dia (o primeiro instante em que o número aparece).
D3. Título repetido = o mesmo N registrado em duas ou mais seções (chave UF|município|zona|seção) no mesmo turno.
D4. Fuso para comparar horas entre UFs: AC -2; AM, RR, RO, MT e MS -1; demais 0 (horas de Brasília). O oeste do AM
    usa a hora do AC; pares que cruzem esse limite ficam marcados. Dentro da mesma UF não há correção.
D5. Fluxos: o registro diz "um por vez". A velocidade medida no cdn em 30/11 foi de 1,8 MB/s; um fluxo só levaria
    mais de 30 horas para os 56 pacotes. Uso 3 fluxos ao mesmo tempo, em pacotes diferentes (até 12, e 13 na última hora, com GO e SC do 2º turno em duas fatias: a velocidade medida foi de
    0,9 MB/s por fluxo, sem cair com mais fluxos; os pacotes de SP e MG são lidos em fatias). É DESVIO do registro e sai como tal no resultado. Ordem: primeiro os
    pacotes dos casos citados (PA, SP, BA e RJ no 1º turno; BA no 2º).
D6. Dígito verificador do título (para M7): os 8 primeiros dígitos com pesos 2 a 9, módulo 11; o segundo com os dois
    dígitos da UF e o primeiro verificador, pesos 7, 8 e 9. Resto 10 vira 0; nas UFs 01 (SP) e 02 (MG), resto 0 vira 1.
D7. Pseudônimo de título nos arquivos do repositório: os 10 primeiros caracteres hexadecimais de SHA-256 de um sal
    aleatório guardado só no disco de trabalho mais o título. No repositório não entra título nenhum.
"""
import array, collections, gzip, hashlib, io, json, os, re, subprocess, sys, time, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r33_fluxo as F

TRAB = '/home/user/trabalho-eleicao/adendo33'
EXT = TRAB + '/extrato'
DIA = {'1t': b'04/10/2026', '2t': b'25/10/2026'}
UFS = ['AC', 'AL', 'AM', 'AP', 'BA', 'CE', 'DF', 'ES', 'GO', 'MA', 'MG', 'MS', 'MT', 'PA', 'PB', 'PE', 'PI', 'PR', 'RJ',
       'RN', 'RO', 'RR', 'RS', 'SC', 'SE', 'SP', 'TO', 'ZZ']
PARTE = 3000  # logs por parte gravada (ponto de retomada)
P = F.P


def _rx(dia):
    msg = (rb'(O voto do eleitor foi computado'
           rb'|Munic\xedpio: \d+|Zona Eleitoral: \d+|Se\xe7\xe3o Eleitoral: \d+'
           rb'|Pedido de leitura da biometria do mes\xe1rio \d+'
           rb'|Mes\xe1rio \d+ [^\t\n]*'
           rb'|Biometria do mes\xe1rio \d+ [^\t\n]*'
           rb'|Biometria coletada n\xe3o \xe9 do mes\xe1rio \d+[^\t\n]*'
           rb'|Registrando mes\xe1rios [^\t\n]*'
           rb'|Digitado t\xedtulo inv\xe1lido[^\t\n]*'
           rb'|Realizada a confer\xeancia da biometria do mes\xe1rio'
           rb'|Digital capturada n\xe3o corresponde a digital do eleitor'
           rb'|Operador (?:encerrou ciclo|cancelou o registro)[^\t\n]*'
           rb'|[^\t\n]*mes\xe1rio \d{6,}[^\t\n]*)')
    return re.compile(rb'^' + dia + rb' (\d\d):(\d\d):(\d\d)\t[^\t\n]*\t[^\t\n]*\t[^\t\n]*\t' + msg, re.M)


RX_NUM = re.compile(rb'\d+')
PL_N = len('Pedido de leitura da biometria do mesário ')
RX_DIG = re.compile(r'\d')


def ler_bloco(b, dia, rx, ident_secao):
    """Lê um logd. Devolve dict com registros, inválidos, liberações por título, votos e identidade vista no dia."""
    out = {'reg': [], 'inv': [], 'hb': {}, 'bn': {}, 'be': {}, 'ba': {}, 'votos': [], 'idents': [], 'outros': {},
           'pl_sem_rg': 0}
    i = b.find(dia)
    if i < 0:
        return out
    while i > 0 and b[i - 1:i] != b'\n':
        i = b.find(dia, i + 1)
        if i < 0:
            return out
    j = b.rfind(b'\n' + dia)
    fim = b.find(b'\n', j + 1) if j >= 0 else b.find(b'\n', i)
    seg = b[i:(fim + 1 if fim >= 0 else len(b))]
    fase = None
    cur = None  # registro em aberto: [t, titulo, fase, es, conf, rg, t_rg, ident_ok]
    mun = zona = sec = None
    ident_ok = None  # None = sem identidade no dia; True/False = confere com a seção do pacote
    votos = out['votos']
    for m in rx.finditer(seg):
        t = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3))
        s = m.group(4)
        c = s[:1]
        if c == b'O' and s.startswith(b'O voto'):
            votos.append(t)
            continue
        if c == b'D' and s.startswith(b'Digital capturada'):
            if cur is not None and cur[4] is None:
                cur[4] = 0
            continue
        if s.startswith(b'Munic\xedpio: '):
            mun = int(s[11:]); zona = sec = None; continue
        if s.startswith(b'Zona Eleitoral: '):
            zona = int(s[16:]); continue
        if s.startswith(b'Se\xe7\xe3o Eleitoral: '):
            sec = int(s[17:])
            ident = (mun, zona, sec)
            ident_ok = (ident == ident_secao)
            out['idents'].append([t, mun, zona, sec])
            continue
        if s.startswith(b'Registrando mes\xe1rios '):
            fase = {b'antes': 'A', b'duran': 'D', b'ap\xf3s ': 'P'}.get(s[21:26], '?')
            continue
        if s.startswith(b'Digitado t\xedtulo inv'):
            out['inv'].append([t, fase, ident_ok])
            continue
        if s.startswith(b'Realizada a confer'):
            if cur is not None and cur[4] is None:
                cur[4] = 1
            continue
        if s.startswith(b'Operador '):
            if cur is not None:
                out['reg'].append(cur); cur = None
            continue
        if s.startswith(b'Pedido de leitura da biometria do mes\xe1rio '):
            if cur is not None:
                out['reg'].append(cur)
            cur = [t, s[PL_N:].decode(), fase, None, None, 0, None, ident_ok]
            continue
        if s.startswith(b'Mes\xe1rio '):
            k = s.find(b' ', 8)
            tit = s[8:k].decode()
            resto = s[k + 1:]
            if resto.startswith(b'habilitou o eleitor'):
                h = out['hb'].get(tit)
                if h is None:
                    out['hb'][tit] = [1, t, t]
                else:
                    h[0] += 1; h[2] = t
                continue
            if cur is None or cur[1] != tit:
                if cur is not None:
                    out['reg'].append(cur)
                cur = [t, tit, fase, None, None, 0, None, ident_ok]
            if resto.startswith(b'\xe9 eleitor da se'):
                cur[3] = 1
            elif resto.startswith(b'n\xe3o \xe9 eleitor da se'):
                cur[3] = 0
            elif resto.startswith(b'registrado'):
                cur[5] = 1; cur[6] = t
                out['reg'].append(cur); cur = None
            elif resto.startswith(b'j\xe1 registrado'):
                cur[5] = 2; cur[6] = t
                out['reg'].append(cur); cur = None
            else:
                kk = 'Mesário N ' + RX_DIG.sub('9', resto.decode('latin1'))
                out['outros'][kk] = out['outros'].get(kk, 0) + 1
            continue
        if s.startswith(b'Biometria coletada n\xe3o \xe9 do mes\xe1rio '):
            tit = RX_NUM.search(s, 30).group().decode()
            out['bn'][tit] = out['bn'].get(tit, 0) + 1
            continue
        if s.startswith(b'Biometria do mes\xe1rio '):
            k = s.find(b' ', 21)
            tit = s[21:k].decode()
            d = out['be'] if b'em eleitores' in s else (out['ba'] if b'arquivos coletados' in s else None)
            if d is None:
                kk = RX_DIG.sub('9', s.decode('latin1'))
                out['outros'][kk] = out['outros'].get(kk, 0) + 1
            else:
                d[tit] = d.get(tit, 0) + 1
            continue
        kk = RX_DIG.sub('9', s.decode('latin1'))
        out['outros'][kk] = out['outros'].get(kk, 0) + 1
    if cur is not None:
        out['reg'].append(cur)
    return out


def chave_do_nome(nome):
    corpo = nome.split('/')[-1].split('-')[0]  # o{pleito:5}{uf:2}{mun:5}{zona:4}{secao:4}
    return corpo[6:8].upper(), int(corpo[8:13]), int(corpo[13:17]), int(corpo[17:21])


def ler_log(b, dia, rx, ident_secao):
    """b = bytes do -log.jez. Devolve o extrato da seção (um dict) e a lista de instantes de voto."""
    z = zipfile.ZipFile(io.BytesIO(b))
    blocos = []
    for n in z.namelist():
        if n.startswith('logd'):
            blocos.append((0, z.read(n)))
        elif n.endswith('.jez'):
            try:
                zz = zipfile.ZipFile(io.BytesIO(z.read(n)))
                for mm in zz.namelist():
                    if mm.startswith('logd'):
                        blocos.append((1, zz.read(mm)))
            except zipfile.BadZipFile:
                blocos.append((2, b''))
    r = {'nb': len(blocos), 'reg': [], 'inv': [], 'hb': {}, 'bn': {}, 'be': {}, 'ba': {}, 'idents': [], 'outros': {},
         'fora': [], 'ilegivel': sum(1 for a, _ in blocos if a == 2)}
    votos = []
    for bi, (aninhado, dados) in enumerate(blocos):
        o = ler_bloco(dados, dia, rx, ident_secao)
        for g in o['reg']:
            ok = g[7]
            conta = (ok is True) or (ok is None and aninhado == 0)
            (r['reg'] if conta else r['fora']).append(g[:7] + [bi])
        for g in o['inv']:
            r['inv'].append(g[:2] + [bi])
        for nome in ('hb',):
            for tit, v in o[nome].items():
                a = r[nome].get(tit)
                if a is None:
                    r[nome][tit] = list(v)
                else:
                    a[0] += v[0]; a[1] = min(a[1], v[1]); a[2] = max(a[2], v[2])
        for nome in ('bn', 'be', 'ba', 'outros'):
            for tit, v in o[nome].items():
                r[nome][tit] = r[nome].get(tit, 0) + v
        if o['idents']:
            r['idents'].append([bi] + o['idents'][-1][1:] + [len(o['idents'])])
        votos.extend(o['votos'])
    r['nv'] = len(votos)
    return r, votos


def _estado_pacote(turno, uf):
    f = f'{EXT}/{turno}_{uf}.estado.json'
    if os.path.exists(f):
        return json.load(open(f))
    return {'feitos': 0, 'partes': 0, 'fim': False}


def pacote_pronto(turno, uf):
    """Pronto = lido inteiro, de uma vez ou em fatias (todas as fatias de um mesmo n terminadas)."""
    if _estado_pacote(turno, uf).get('fim'):
        return True
    import glob
    por_n = collections.defaultdict(set)
    for f in glob.glob(f'{EXT}/{turno}_{uf}.s*of*.estado.json'):
        r = f.split('/')[-1].split('.')[1]
        i, n = r[1:].split('of')
        if json.load(open(f)).get('fim'):
            por_n[int(n)].add(int(i))
    return any(len(s) == n for n, s in por_n.items())


def _item_pronto(x):
    p = x.split(':')
    if len(p) == 3:
        return _estado_pacote(p[0], f'{p[1]}.s{p[2].replace("/", "of")}').get('fim')
    return pacote_pronto(p[0], p[1])


def ler(turno, uf, seg=None):
    """seg = (i, n): só a i-ésima de n fatias iguais dos logs do pacote (para pacotes grandes, em fluxos paralelos)."""
    os.makedirs(EXT, exist_ok=True)
    import fcntl
    rot = uf if seg is None else f'{uf}.s{seg[0]}of{seg[1]}'
    if seg is None and os.path.exists(f'{EXT}/{turno}_{uf}.SEGMENTADO'):
        P(f'{turno} {uf}: pacote lido em fatias por outra fila; saio')
        sys.exit(4)
    uf_pacote = uf
    uf = rot  # daqui em diante "uf" é o rótulo dos arquivos de estado e das partes
    tranca = open(f'{EXT}/{turno}_{uf}.tranca', 'w')
    try:
        fcntl.flock(tranca, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        P(f'{turno} {uf}: outro processo está lendo este pacote; saio')
        sys.exit(3)
    est = _estado_pacote(turno, uf)
    if est.get('fim'):
        P(f'{turno} {uf}: já lido ({est["feitos"]} logs)')
        return
    url = F.URL.format(ano=2026, turno=turno, uf=uf_pacote)
    dia = DIA[turno]
    rx = _rx(dia)
    t0 = time.time()
    ini_seg, fim_seg = 0, None
    if seg is not None:
        n_logs = est.get('n_logs_pacote')
        if n_logs is None:
            _, _, ents = F.indice(url)
            n_logs = sum(1 for e in ents if e['nome'].endswith('-log.jez'))
            est['n_logs_pacote'] = n_logs
            time.sleep(1)
        ini_seg = n_logs * seg[0] // seg[1]
        fim_seg = n_logs * (seg[0] + 1) // seg[1]
    feitos = est['feitos']
    parte = est['partes']
    linhas, votos_parte, off = [], array.array('I'), 0
    info = None
    erros = est.get('erros', 0)

    def fecha_parte():
        nonlocal linhas, votos_parte, off, parte
        base = f'{EXT}/{turno}_{uf}.p{parte:04d}'
        with gzip.open(base + '.jsonl.gz.tmp', 'wt', encoding='utf-8', compresslevel=5) as g:
            for ln in linhas:
                g.write(ln); g.write('\n')
        with open(base + '.votos.bin.tmp', 'wb') as g:
            votos_parte.tofile(g)
        os.replace(base + '.jsonl.gz.tmp', base + '.jsonl.gz')
        os.replace(base + '.votos.bin.tmp', base + '.votos.bin')
        parte += 1
        linhas, votos_parte, off = [], array.array('I'), 0
        est.update({'feitos': feitos, 'partes': parte, 'erros': erros, 'info': info,
                    'segundos': est.get('segundos', 0) + round(time.time() - t_parte[0], 1)})
        t_parte[0] = time.time()
        with open(f'{EXT}/{turno}_{uf}.estado.json.tmp', 'w') as g:
            json.dump(est, g)
        os.replace(f'{EXT}/{turno}_{uf}.estado.json.tmp', f'{EXT}/{turno}_{uf}.estado.json')

    t_parte = [time.time()]
    fl = None
    for it in F.membros(url, lambda nm: nm.endswith('-log.jez'), a_partir=ini_seg + feitos):
        if it[0] == 'INDICE':
            info = it[1]
            if fim_seg is not None:
                info['fatia'] = [ini_seg, fim_seg]
                info['n_alvo'] = fim_seg - ini_seg
            P(f'{turno} {uf}: {info["tam"] / 1e6:.0f} MB, {info["n_alvo"]} logs; retomo em {feitos}')
            continue
        if fim_seg is not None and ini_seg + feitos >= fim_seg:
            break
        e, dado, fl = it
        ufn, mun, zona, sec = chave_do_nome(e['nome'])
        chave = f'{ufn}|{mun}|{zona}|{sec}'
        try:
            r, votos = ler_log(F.cru(e, dado), dia, rx, (mun, zona, sec))
        except Exception as ex:  # log ilegível: registra e segue
            erros += 1
            r, votos = {'erro': repr(ex)[:200]}, []
        r['k'] = chave
        r['vo'] = off
        votos_parte.extend(votos)
        off += len(votos)
        linhas.append(json.dumps(r, ensure_ascii=False, separators=(',', ':')))
        feitos += 1
        if len(linhas) >= PARTE:
            fecha_parte()
            dt = time.time() - t0
            P(f'  {turno} {uf}: {feitos}/{info["n_alvo"]} logs, {fl.pos / 1e6:.0f} MB, quedas {fl.quedas}, {dt:.0f} s nesta corrida')
    if linhas:
        fecha_parte()
    est.update({'feitos': feitos, 'partes': parte, 'erros': erros, 'info': info, 'fim': True,
                'lido_em_utc': time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())})
    with open(f'{EXT}/{turno}_{uf}.estado.json.tmp', 'w') as g:
        json.dump(est, g)
    os.replace(f'{EXT}/{turno}_{uf}.estado.json.tmp', f'{EXT}/{turno}_{uf}.estado.json')
    P(f'{turno} {uf}: PRONTO, {feitos} logs, erros {erros}, {time.time() - t0:.0f} s nesta corrida')


def fila(n, itens):
    """Roda os pacotes da lista com n processos ao mesmo tempo (cada um um fluxo). Retoma o que estiver pela metade."""
    pend = [x for x in itens if not _item_pronto(x)]
    P(f'fila: {len(pend)} pacotes pendentes de {len(itens)}, {n} fluxos')
    vivos = {}
    tent = collections.Counter()
    ocup = collections.Counter()
    while pend or vivos:
        while pend and len(vivos) < n:
            x = pend.pop(0)
            if _item_pronto(x):
                continue
            px = x.split(':')
            log = open(f'{TRAB}/log_{"_".join(px).replace("/", "of")}.txt', 'a')
            vivos[x] = subprocess.Popen([sys.executable, '-I', os.path.abspath(__file__), 'ler'] + px, stdout=log, stderr=log)
            time.sleep(3)
        time.sleep(20)
        for x, p in list(vivos.items()):
            if p.poll() is not None:
                del vivos[x]
                if p.returncode == 4:  # pacote entregue a uma fila de fatias: não é mais desta fila
                    P(f'fila: {x} fica com a fila de fatias')
                elif p.returncode == 3:  # outro processo está neste pacote: volta para o fim da fila, sem contar tentativa
                    ocup[x] += 1
                    if ocup[x] < 2000:
                        time.sleep(10)
                        pend.append(x)
                elif not _item_pronto(x):
                    tent[x] += 1
                    if tent[x] < 8:
                        P(f'fila: {x} saiu sem terminar (código {p.returncode}); recoloco (tentativa {tent[x]})')
                        time.sleep(30)
                        pend.append(x)
                    else:
                        P(f'fila: {x} desisto depois de 8 tentativas')
                else:
                    P(f'fila: {x} pronto; faltam {len(pend) + len(vivos)}')
    P('fila: FIM')
    open(f'{TRAB}/FILA_FIM', 'a').write(time.strftime('%Y-%m-%d %H:%M:%S\n', time.gmtime()))


def estado():
    tot = 0
    for turno in ('1t', '2t'):
        for uf in UFS:
            import glob
            rots = [uf] + sorted('.'.join(f.split('/')[-1].split('.')[:2])[len(turno) + 1:] for f in glob.glob(f'{EXT}/{turno}_{uf}.s*of*.estado.json'))
            for rot in rots:
                e = _estado_pacote(turno, rot)
                if e['feitos']:
                    n = (e.get('info') or {}).get('n_alvo')
                    print(turno, rot, e['feitos'], 'de', n, 'FIM' if e.get('fim') else '', 'erros', e.get('erros', 0))
                    tot += e['feitos']
    print('logs lidos:', tot)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'ler':
        ler(sys.argv[2], sys.argv[3], tuple(int(v) for v in sys.argv[4].split('/')) if len(sys.argv) > 4 else None)
    elif cmd == 'fila':
        fila(int(sys.argv[2]), sys.argv[3:])
    elif cmd == 'estado':
        estado()
    else:
        raise SystemExit('comando desconhecido')
