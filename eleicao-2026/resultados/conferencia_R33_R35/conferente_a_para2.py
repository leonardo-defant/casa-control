# -*- coding: utf-8 -*-
"""Checagem bruta independente de P1/P2 (regex direto no texto). So contagens e horarios."""
import io, re, zipfile, glob
P = ['/home/user/trabalho-eleicao/adendo33/site/t1/pa/04332/0013/0344', '/home/user/trabalho-eleicao/adendo33/site/t1/pa/05690/0060/0050']
def texto(p):
    f = glob.glob(p + '/*-log.jez'); assert len(f) == 1
    z = zipfile.ZipFile(f[0]); nomes = z.namelist()
    t = ''
    for n in nomes:
        b = z.read(n)
        if b[:2] == b'PK':
            z2 = zipfile.ZipFile(io.BytesIO(b))
            for n2 in z2.namelist(): t += z2.read(n2).decode('latin1')
        else:
            t += b.decode('latin1')
    return t, len(nomes)
S = []; TX = []
for p in P:
    t, k = texto(p); TX.append(t)
    s = set(re.findall(r'^04/10/2026 [^\t]*\t[^\t]*\t[^\t]*\t[^\t]*\tMesário (\d+) (?:já )?registrado\t', t, flags=re.M))
    S.append(s); print('membros no zip', k, '| registrados no dia', len(s))
c = S[0] & S[1]
print('em comum', len(c))
for n in c:
    for i, t in enumerate(TX):
        hs = re.findall(r'^04/10/2026 (\d\d:\d\d:\d\d)\t[^\t]*\t[^\t]*\t[^\t]*\tPedido de leitura da biometria do mesário ' + n + r'\t', t, flags=re.M)
        eh = len(re.findall(r'^04/10/2026 [^\n]*\tMesário ' + n + r' é eleitor da seção\t', t, flags=re.M))
        nao = len(re.findall(r'^04/10/2026 [^\n]*\tMesário ' + n + r' não é eleitor da seção\t', t, flags=re.M))
        hab = len(re.findall(r'^04/10/2026 [^\n]*\tMesário ' + n + r' habilitou o eleitor\t', t, flags=re.M))
        habq = len(re.findall(r'Mesário ' + n + r' habilitou o eleitor', t))
        print('  log', 'AB'[i], 'pedidos', hs, '| linhas "é eleitor"', eh, '| linhas "não é eleitor"', nao, '| habilitou (dia)', hab, '| habilitou (qualquer dia)', habq, '| digitos do numero:', len(n))
