# Conferente C - passo 2: comparacoes
import gzip, json, os, pickle, sys
import numpy as np
OUT = os.path.dirname(os.path.abspath(__file__))
B = '/home/user/casa-control/eleicao-2026/dados/secoes2026.json.gz'
with gzip.open(B, 'rt', encoding='utf-8') as f:
    base = json.load(f)
R = {}
for t in ('1t', '2t'):
    with open(os.path.join(OUT, f'resumo_{t}.pkl'), 'rb') as f:
        R[t] = pickle.load(f)
# campos do resumo: nun, nconf_a, nconf_b, nconf_c, tot, va, vb, vc, nv, antes, hb_total, hb_fora, nreg
NUN, NCA, NCB, NCC, TOT, VA, VB, VC, NV, ANT, HBT, HBF, NREG = range(13)

def fe_ols(y, X, g):
    """MQO com efeito fixo de grupo (within), descarta grupos unitarios, EP agrupado CR1."""
    y = np.asarray(y, dtype=np.float64)
    X = np.asarray(X, dtype=np.float64)
    if X.ndim == 1: X = X[:, None]
    _, gi = np.unique(np.asarray(g), return_inverse=True)
    cnt = np.bincount(gi)
    keep = cnt[gi] >= 2
    y = y[keep]; X = X[keep]; gi = gi[keep]
    _, gi = np.unique(gi, return_inverse=True)
    G = gi.max() + 1
    cnt = np.bincount(gi, minlength=G).astype(np.float64)
    N, k = X.shape
    yd = y - (np.bincount(gi, weights=y, minlength=G) / cnt)[gi]
    Xd = np.empty_like(X)
    for j in range(k):
        Xd[:, j] = X[:, j] - (np.bincount(gi, weights=X[:, j], minlength=G) / cnt)[gi]
    XtX = Xd.T @ Xd
    XtXi = np.linalg.inv(XtX)
    b = XtXi @ (Xd.T @ yd)
    e = yd - Xd @ b
    S = np.empty((G, k))
    for j in range(k):
        S[:, j] = np.bincount(gi, weights=Xd[:, j] * e, minlength=G)
    meat = S.T @ S
    c = G / (G - 1.0) * (N - 1.0) / (N - k)
    V = c * XtXi @ meat @ XtXi
    return b, np.sqrt(np.diag(V)), N, G

# ---- filtro comum
com = []
cnt = dict(base=len(base), tem12=0, lr20=0, apt=0)
for k, v in base.items():
    if '1' not in v or '2' not in v: continue
    a, b2 = v['1'], v['2']
    cnt['tem12'] += 1
    try:
        L1, R1, L2, R2 = a['L'], a['R'], b2['L'], b2['R']
        ap1, ap2, c1, c2 = a['apt'], b2['apt'], a['comp'], b2['comp']
    except KeyError:
        cnt['falta_campo'] = cnt.get('falta_campo', 0) + 1
        continue
    if None in (L1, R1, L2, R2, ap1, ap2, c1, c2):
        cnt['campo_nulo'] = cnt.get('campo_nulo', 0) + 1
        continue
    if not (L1 + R1 >= 20 and L2 + R2 >= 20): continue
    cnt['lr20'] += 1
    if not (ap1 > 0 and ap2 > 0): continue
    cnt['apt'] += 1
    uf, mun, zona, sec = k.split('|')
    loc = '|'.join((uf, mun, zona, str(b2['loc'])))
    com.append((k, loc, L1, R1, L2, R2, ap1, ap2, c1, c2))
print('FILTRO COMUM:', cnt)
print('no extrato 1t:', sum(1 for r in com if r[0] in R['1t']), ' 2t:', sum(1 for r in com if r[0] in R['2t']),
      ' ambos:', sum(1 for r in com if r[0] in R['1t'] and r[0] in R['2t']))
print('extrato 2t fora da base/filtro:', sum(1 for k in R['2t'] if k not in base), '(nao na base)')

def medidas(rows):
    a = np.array([r[2:] for r in rows], dtype=np.float64)
    L1, R1, L2, R2, ap1, ap2, c1, c2 = a.T
    f2 = 100 * L2 / (L2 + R2); f1 = 100 * L1 / (L1 + R1)
    cc2 = 100 * c2 / ap2; cc1 = 100 * c1 / ap1
    return f2, f1, cc2, cc1, a

def restringe(loc, tr):
    """mascara dos locais que tem tratada e nao tratada"""
    _, gi = np.unique(loc, return_inverse=True)
    nt = np.bincount(gi, weights=tr)
    n = np.bincount(gi)
    ok = (nt > 0) & (nt < n)
    return ok[gi]

def bloco(nome, rows, tr):
    loc = np.array([r[1] for r in rows])
    tr = np.asarray(tr, dtype=np.float64)
    f2, f1, c2, c1, _ = medidas(rows)
    print(f'--- {nome}: secoes antes do corte={len(rows)} tratadas antes do corte={int(tr.sum())}')
    m = restringe(loc, tr)
    print(f'    depois do corte: N={int(m.sum())} tratadas={int(tr[m].sum())} controles={int((1-tr[m]).sum())} locais={len(set(loc[m]))}')
    for yn, y in (('f2', f2), ('c2', c2), ('f2-f1', f2 - f1), ('c2-c1', c2 - c1)):
        b, se, N, G = fe_ols(y[m], tr[m], loc[m])
        print(f'    y={yn:6s} coef={b[0]:+.6f} ep={se[0]:.6f} t={b[0]/se[0]:+.3f} N={N} trat={int(tr[m].sum())} ctrl={int(N-tr[m].sum())} locais={G}')

# ================= COMPARACAO 1
print('\n===== COMPARACAO 1 =====')
r2 = R['2t']
rows = [r for r in com if r[0] in r2 and r2[r[0]][NUN] >= 1]
print('filtro comum no extrato 2t:', sum(1 for r in com if r[0] in r2), ' com >=1 unidade:', len(rows))
for var, idx in (('(a) qualquer linha do titulo', NCA), ('(b) so linhas com rg 1/2', NCB), ('(c) es=1 e conf=1 na MESMA linha', NCC)):
    tr = [1.0 if r2[r[0]][idx] == 0 else 0.0 for r in rows]
    bloco('C1 variante ' + var, rows, tr)

# ================= COMPARACAO 2
print('\n===== COMPARACAO 2 =====')
rows = [r for r in com if r[0] in r2]
trA = [1.0 if (r2[r[0]][NUN] == 0 and r2[r[0]][NV] >= 20) else 0.0 for r in rows]
trB = [1.0 if r2[r[0]][ANT] >= 10 else 0.0 for r in rows]
print('sem unidade (no filtro):', sum(1 for r in rows if r2[r[0]][NUN] == 0), ' A:', int(sum(trA)), ' B:', int(sum(trB)),
      ' A e B:', int(sum(a*b for a, b in zip(trA, trB))))
print('todo o extrato 2t (sem filtro): sem unidade', sum(1 for v in r2.values() if v[NUN] == 0),
      ' A', sum(1 for v in r2.values() if v[NUN] == 0 and v[NV] >= 20), ' B', sum(1 for v in r2.values() if v[ANT] >= 10))
bloco('C2 tratada A (sem unidade e nv>=20)', rows, trA)
bloco('C2 tratada B (votos antes >= 10)', rows, trB)

# ================= COMPARACAO 3
print('\n===== COMPARACAO 3 =====')
r1 = R['1t']
rows = [r for r in com if r[0] in r1 and r[0] in r2]
loc = np.array([r[1] for r in rows])
f2, f1, c2, c1, a = medidas(rows)
L1, R1_, L2, R2_, ap1, ap2, cp1, cp2 = a.T
yL = 100 * (L2 / ap2 - L1 / ap1); yC = 100 * (cp2 / ap2 - cp1 / ap1); yR = 100 * (R2_ / ap2 - R1_ / ap1)
for var, idx in (('(a) qualquer linha do titulo', VA), ('(b) so linhas com rg 1/2', VB), ('(c) mesma linha', VC)):
    tot1 = np.array([r1[r[0]][TOT] for r in rows], dtype=np.float64); v1 = np.array([r1[r[0]][idx] for r in rows], dtype=np.float64)
    tot2 = np.array([r2[r[0]][TOT] for r in rows], dtype=np.float64); v2 = np.array([r2[r[0]][idx] for r in rows], dtype=np.float64)
    T1 = 100 * tot1 / ap1; T2 = 100 * tot2 / ap2
    U1 = 100 * (tot1 - v1) / ap1; U2 = 100 * (tot2 - v2) / ap2
    x1 = T2 - T1; x2 = U2 - U1
    print(f'--- C3 variante {var}: secoes={len(rows)}  media T1={T1.mean():.4f} T2={T2.mean():.4f} U1={U1.mean():.4f} U2={U2.mean():.4f}')
    X = np.column_stack([x1, x2])
    for yn, y in (('yL', yL), ('yC', yC), ('yR', yR)):
        b, se, N, G = fe_ols(y, X, loc)
        print(f'    {yn}: b_x1={b[0]:+.6f} ep={se[0]:.6f} (t={b[0]/se[0]:+.2f})  b_x2={b[1]:+.6f} ep={se[1]:.6f} (t={b[1]/se[1]:+.2f})  N={N} locais={G}')
