# checagens cruzadas do proprio codigo (sem titulos)
import gzip, json, os, pickle, glob
import numpy as np
OUT = os.path.dirname(os.path.abspath(__file__))
E = '/home/user/trabalho-eleicao/adendo33/extrato/'
R = {t: pickle.load(open(os.path.join(OUT, f'resumo_{t}.pkl'), 'rb')) for t in ('1t', '2t')}
for t in ('1t', '2t'):
    a = np.array(list(R[t].values()), dtype=np.int64)
    print(t, 'unidades', a[:, 0].sum(), 'conferidas a/b/c', a[:, 1].sum(), a[:, 2].sum(), a[:, 3].sum(),
          'lib tot', a[:, 4].sum(), 'lib conf a/b/c', a[:, 5].sum(), a[:, 6].sum(), a[:, 7].sum(),
          'nv', a[:, 8].sum(), 'antes', a[:, 9].sum(), 'hb total', a[:, 10].sum(), 'hb de titulo que nao e unidade', a[:, 11].sum(),
          'secoes com hb fora', int((a[:, 11] > 0).sum()), 'secoes sem unidade', int((a[:, 0] == 0).sum()))
    print('   secoes: variantes a!=b', int((a[:, 1] != a[:, 2]).sum()), 'a!=c', int((a[:, 1] != a[:, 3]).sum()))
# base
with gzip.open('/home/user/casa-control/eleicao-2026/dados/secoes2026.json.gz', 'rt', encoding='utf-8') as f:
    base = json.load(f)
# nv x comp no 2o turno
d = []
for k, v in R['2t'].items():
    b = base.get(k, {}).get('2')
    if b and b.get('comp') is not None:
        d.append(v[8] - b['comp'])
d = np.array(d)
print('nv - comp2: n', len(d), 'iguais', int((d == 0).sum()), 'media', d.mean(), 'p1/p50/p99', np.percentile(d, [1, 50, 99]))
# recontagem independente de "votos antes" com numpy em 3 arquivos, e faixa das horas
tot_dif = 0; n = 0; mn = 10**9; mx = 0
for fn in [E + '2t_AC.p0000.jsonl.gz', E + '2t_SP.s3of8.p0002.jsonl.gz', E + '2t_GO.s1of2.p0001.jsonl.gz', E + '2t_RJ.p0007.jsonl.gz']:
    vb = np.fromfile(fn[:-9] + '.votos.bin', dtype=np.uint32)
    mn = min(mn, int(vb.min())); mx = max(mx, int(vb.max()))
    soma_nv = 0
    with gzip.open(fn, 'rt') as f:
        for l in f:
            dd = json.loads(l)
            ts = [r[0] for r in dd['reg'] if r[5] in (1, 2)]
            vs = vb[dd['vo']:dd['vo'] + dd['nv']]
            soma_nv += dd['nv']
            antes = dd['nv'] if not ts else int((vs < min(ts)).sum())
            if antes != R['2t'][dd['k']][9]: tot_dif += 1
            n += 1
    print(os.path.basename(fn), 'votos no bin', len(vb), 'soma nv', soma_nv)
print('recontagem: secoes', n, 'diferencas', tot_dif, 'hora min/max (h)', mn / 3600, mx / 3600)
# distribuicao de "votos antes" entre secoes com unidade
a = np.array(list(R['2t'].values()), dtype=np.int64)
com_un = a[a[:, 0] > 0]
print('2t secoes com unidade: antes==0', int((com_un[:, 9] == 0).sum()), '1-9', int(((com_un[:, 9] > 0) & (com_un[:, 9] < 10)).sum()), '>=10', int((com_un[:, 9] >= 10).sum()))
# checagem da regressao: LSDV com lstsq numa amostra pequena (C2-A) e sandwich feito por laco
from analisa_fn import fe_ols
rng = np.random.default_rng(7)
G = 40
g = np.repeat(np.arange(G), rng.integers(1, 9, G))
N = len(g)
X = rng.normal(size=(N, 2)) + (g[:, None] % 5)
y = 0.5 * X[:, 0] - 0.3 * X[:, 1] + (g % 7) + rng.normal(size=N) * (1 + (g % 3))
b, se, n2, g2 = fe_ols(y, X, g)
# LSDV independente
cnt = np.bincount(g); keep = cnt[g] >= 2
yk, Xk, gk = y[keep], X[keep], g[keep]
ug = np.unique(gk)
D = (gk[:, None] == ug[None, :]).astype(float)
Z = np.column_stack([Xk, D])
coef = np.linalg.lstsq(Z, yk, rcond=None)[0]
res = yk - Z @ coef
# sandwich por laco, usando X residualizado em D
M = np.eye(len(yk)) - D @ np.linalg.pinv(D)
Xr = M @ Xk
A = np.linalg.inv(Xr.T @ Xr)
meat = np.zeros((2, 2))
for u in ug:
    s = (Xr[gk == u] * res[gk == u][:, None]).sum(0)
    meat += np.outer(s, s)
Gk = len(ug); Nk = len(yk)
V = Gk / (Gk - 1) * (Nk - 1) / (Nk - 2) * A @ meat @ A
print('fe_ols  :', b, se, n2, g2)
print('LSDV    :', coef[:2], np.sqrt(np.diag(V)), Nk, Gk)
