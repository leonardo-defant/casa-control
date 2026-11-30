import numpy as np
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
