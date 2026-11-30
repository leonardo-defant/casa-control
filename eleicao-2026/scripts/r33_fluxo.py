"""Leitura em fluxo dos pacotes "arquivos transmitidos para totalização" do TSE (cdn.tse.jus.br, arqurnatot).

Mesma técnica do teste W3 (Adendo 27): o índice do zip vem por dois pedidos de faixa e os membros são lidos em um
fluxo só, na ordem em que estão no pacote, com retomada por faixa quando a conexão cai. Nada do pacote vai a disco.
"""
import ssl, os, struct, time, urllib.request, urllib.error, zlib

URL = 'https://cdn.tse.jus.br/estatistica/sead/eleicoes/eleicoes{ano}/arqurnatot/bu_imgbu_logjez_rdv_vscmr_{ano}_{turno}_{uf}.zip'
AGENTE = 'auditoria-eleicao (pesquisa; leitura em fluxo, 1 pacote por vez)'
CTX = ssl.create_default_context(cafile=os.environ.get('SSL_CERT_FILE', '/root/.ccr/ca-bundle.crt'))


def P(*a):
    print(time.strftime('%H:%M:%S', time.gmtime()), *a, flush=True)


def _pedido(url, ini=None, fim=None):
    req = urllib.request.Request(url, headers={'User-Agent': AGENTE})
    if ini is not None:
        req.add_header('Range', f'bytes={ini}-{"" if fim is None else fim}')
    return urllib.request.urlopen(req, timeout=180, context=CTX)


def indice(url):
    """Lê o diretório central do zip (com até 6 tentativas, porque a conexão às vezes é recusada na abertura)."""
    for tent in range(6):
        try:
            return _indice(url)
        except RuntimeError:
            raise
        except Exception as e:
            if tent == 5:
                raise
            P(f'  índice: {e!r}; tento de novo')
            time.sleep(10 * (tent + 1))


def _indice(url):
    """Lê o diretório central do zip com dois pedidos de faixa. Devolve (tamanho, cabeçalhos, entradas)."""
    req = urllib.request.Request(url, method='HEAD', headers={'User-Agent': AGENTE})
    with urllib.request.urlopen(req, timeout=120, context=CTX) as r:
        tam = int(r.headers['Content-Length'])
        cab = {k: r.headers.get(k) for k in ('Last-Modified', 'ETag', 'Content-Length')}
    time.sleep(1)
    with _pedido(url, max(0, tam - 70000), tam - 1) as r:
        fim = r.read()
    i = fim.rfind(b'PK\x05\x06')
    if i < 0:
        raise RuntimeError('fim do diretório central não achado')
    _, _, _, _, n, sz, off, _ = struct.unpack('<IHHHHIIH', fim[i:i + 22])
    if off == 0xFFFFFFFF or n == 0xFFFF:
        j = fim.rfind(b'PK\x06\x06')
        if j < 0:
            raise RuntimeError('zip64 sem registro')
        sz, off = struct.unpack('<QQ', fim[j + 40:j + 56])
        n = struct.unpack('<Q', fim[j + 32:j + 40])[0]
    time.sleep(1)
    with _pedido(url, off, off + sz - 1) as r:
        cd = r.read()
    ents = []
    i = 0
    while cd[i:i + 4] == b'PK\x01\x02':
        (_, _, _, flag, meth, _, _, crc, cs, us, nl, el, cl, _, _, _, lo) = struct.unpack('<IHHHHHHIIIHHHHHII', cd[i:i + 46])
        nome = cd[i + 46:i + 46 + nl].decode('latin1')
        extra = cd[i + 46 + nl:i + 46 + nl + el]
        if 0xFFFFFFFF in (cs, us, lo):
            k = 0
            while k + 4 <= len(extra):
                hid, hsz = struct.unpack('<HH', extra[k:k + 4])
                if hid == 1:
                    d = extra[k + 4:k + 4 + hsz]
                    q = 0
                    if us == 0xFFFFFFFF:
                        us = struct.unpack('<Q', d[q:q + 8])[0]; q += 8
                    if cs == 0xFFFFFFFF:
                        cs = struct.unpack('<Q', d[q:q + 8])[0]; q += 8
                    if lo == 0xFFFFFFFF:
                        lo = struct.unpack('<Q', d[q:q + 8])[0]; q += 8
                k += 4 + hsz
        ents.append({'nome': nome, 'flag': flag, 'meth': meth, 'crc': crc, 'cs': cs, 'us': us, 'off': lo})
        i += 46 + nl + el + cl
    if len(ents) != n:
        raise RuntimeError(f'diretório central incompleto: {len(ents)} de {n}')
    ents.sort(key=lambda e: e['off'])
    return tam, cab, ents


class Fluxo:
    """Leitura sequencial de uma URL, retomando por faixa quando a conexão cai."""

    def __init__(self, url, pos, tam):
        self.url, self.pos, self.tam, self.resp, self.quedas, self.pedidos = url, pos, tam, None, 0, 0

    def _abre(self):
        self.resp = _pedido(self.url, self.pos)
        self.pedidos += 1
        if self.resp.status != 206:
            raise RuntimeError(f'resposta {self.resp.status} em pedido de faixa')

    def ler(self, n, guarda=True):
        partes = []
        falta = n
        while falta:
            try:
                if self.resp is None:
                    self._abre()
                b = self.resp.read(min(falta, 1 << 20))
                if not b:
                    raise IOError('conexão fechada antes do fim')
            except urllib.error.HTTPError as e:
                if e.code == 429:
                    raise RuntimeError('429: parei, como manda a regra')
                self._queda(e)
                continue
            except RuntimeError:
                raise
            except Exception as e:
                self._queda(e)
                continue
            if guarda:
                partes.append(b)
            falta -= len(b)
            self.pos += len(b)
        return b''.join(partes)

    def _queda(self, e):
        self.quedas += 1
        try:
            if self.resp is not None:
                self.resp.close()
        except Exception:
            pass
        self.resp = None
        if self.quedas > 60:
            raise RuntimeError(f'quedas demais: {e!r}')
        P(f'  queda {self.quedas} em {self.pos}: {e!r}; retomo')
        time.sleep(min(60, 5 * self.quedas))

    def fecha(self):
        try:
            if self.resp is not None:
                self.resp.close()
        except Exception:
            pass


def membros(url, quer, a_partir=0):
    """Gera (entrada, bytes crus) dos membros que passam em quer(nome), na ordem do pacote, a partir do índice dado."""
    tam, cab, ents = indice(url)
    alvo = [e for e in ents if quer(e['nome'])]
    yield ('INDICE', {'tam': tam, 'cab': cab, 'n_membros': len(ents), 'n_alvo': len(alvo)})
    alvo = alvo[a_partir:]
    if not alvo:
        return
    if any(e['flag'] & 8 for e in alvo) or any(e['meth'] not in (0, 8) for e in alvo):
        raise RuntimeError('membro com descritor de dados ou método não previsto')
    fl = Fluxo(url, alvo[0]['off'], tam)
    time.sleep(1)
    try:
        for e in alvo:
            if fl.pos < e['off']:
                fl.ler(e['off'] - fl.pos, guarda=False)
            if fl.pos != e['off']:
                raise RuntimeError('posição fora de ordem')
            h = fl.ler(30)
            if h[:4] != b'PK\x03\x04':
                raise RuntimeError('cabeçalho local inválido em ' + e['nome'])
            nl, el = struct.unpack('<HH', h[26:30])
            nome = fl.ler(nl + el)[:nl].decode('latin1')
            if nome != e['nome']:
                raise RuntimeError('nome local diferente do índice')
            dado = fl.ler(e['cs'])
            yield (e, dado, fl)
    finally:
        fl.fecha()


def cru(e, dado):
    b = zlib.decompress(dado, -15) if e['meth'] == 8 else dado
    if (zlib.crc32(b) & 0xFFFFFFFF) != e['crc'] or len(b) != e['us']:
        raise RuntimeError('CRC ou tamanho não confere em ' + e['nome'])
    return b
