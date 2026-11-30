# Segunda implementacao, escrita de outro jeito, para pegar erro meu de programacao.
# Nao imprime nem grava titulo.
import os, json, gzip, glob, math, zipfile, io, csv, itertools
from array import array
from collections import Counter, defaultdict
from statistics import median
from multiprocessing import Pool
D = "/home/user/trabalho-eleicao/adendo33/extrato"
ZIP = "/home/user/trabalho-eleicao/adendo33/locais/eleitorado_local_votacao_2026.zip"
UFS = "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO ZZ".split()

def arquivos(t):
    out = []
    for uf in UFS:
        e = f"{D}/{t}_{uf}.estado.json"
        ok = os.path.exists(e) and json.load(open(e)).get("fim") is True
        out += sorted(glob.glob(f"{D}/{t}_{uf}.p*.jsonl.gz" if ok else f"{D}/{t}_{uf}.s*of*.p*.jsonl.gz"))
    return out

def um(path):
    c = Counter(); rep = []
    v = array("I")
    with open(path.replace(".jsonl.gz", ".votos.bin"), "rb") as f:
        v.frombytes(f.read())
    for line in gzip.open(path, "rt", encoding="utf-8"):
        o = json.loads(line)
        if "erro" in o:
            c["erro"] += 1; continue
        rows = o["reg"]; hb = o["hb"]; nv = o["nv"]
        U = {r[1] for r in rows if r[5] in (1, 2)}
        es1 = {r[1] for r in rows if r[3] == 1}; es0 = {r[1] for r in rows if r[3] == 0}
        c1 = {r[1] for r in rows if r[4] == 1}; c0 = {r[1] for r in rows if r[4] == 0}
        el = U & es1; nao = (U - es1) & es0; sem = U - es1 - es0
        conf = el & c1; cz = (el - c1) & c0; sc = el - c1 - c0
        lib = lambda s: sum(hb[x][0] for x in s if x in hb)
        c["sec"] += 1; c["votos"] += nv; c["unid"] += len(U)
        c["nao"] += len(nao); c["el"] += len(el); c["conf"] += len(conf); c["cz"] += len(cz); c["sc"] += len(sc); c["sem"] += len(sem)
        c["L_conf"] += lib(conf); c["L_cz"] += lib(cz); c["L_sc"] += lib(sc); c["L_nao"] += lib(nao); c["L_sem"] += lib(sem)
        if U:
            c["sec_u"] += 1
            if not conf: c["sec_u_semconf"] += 1
        z = {x for x in U if int(x) < 10000 and len(x) <= 12}
        c["b6"] += len(z); c["b6L"] += lib(z)
        if nv >= 20:
            if not U:
                c["b4"] += 1; c["b4v"] += nv
            else:
                t0 = min(r[0] for r in rows if r[5] in (1, 2))
                a = sum(1 for x in v[o["vo"]:o["vo"] + nv] if x < t0)
                if a: c["b5"] += 1; c["b5v"] += a
                if a >= 10: c["b5_10"] += 1
        for x in U:
            ts = [r[0] for r in rows if r[1] == x and r[5] in (1, 2)]
            if x in hb and hb[x][0] > 0: ts += [hb[x][1], hb[x][2]]
            rep.append((x, o["k"], ts))
    return c, rep

def km(a, b):
    f1, f2 = math.radians(a[0]), math.radians(b[0])
    h = math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 12742.0 * math.asin(math.sqrt(h))

def locais():
    L = {}
    z = zipfile.ZipFile(ZIP)
    for n in z.namelist():
        if not n.endswith(".csv") or "BRASIL" in n: continue
        for d in csv.DictReader(io.TextIOWrapper(z.open(n), encoding="latin1"), delimiter=";"):
            la = float(d["NR_LATITUDE"].replace(",", ".")); lo = float(d["NR_LONGITUDE"].replace(",", "."))
            L[(d["NR_TURNO"], "%s|%d|%d|%d" % (d["SG_UF"], int(d["CD_MUNICIPIO"]), int(d["NR_ZONA"]), int(d["NR_SECAO"])))] = (d["NR_LOCAL_VOTACAO"], None if (la == -1 or lo == -1) else (la, lo))
    M = defaultdict(list)
    for (tu, k), (lc, xy) in L.items():
        if xy: M[(tu, k.split("|")[0], k.split("|")[1])].append(xy)
    M = {k: (median(p[0] for p in v), median(p[1] for p in v)) for k, v in M.items()}
    return L, M

if __name__ == "__main__":
    assert abs(km((-23.5505, -46.6333), (-22.9068, -43.1729)) - 360) < 10
    L, M = locais()
    H = {"AC": 7200, "AM": 3600, "RR": 3600, "RO": 3600, "MT": 3600, "MS": 3600}
    for t in ("1t", "2t"):
        tot = Counter(); T = defaultdict(dict)
        with Pool(4) as p:
            for c, rep in p.imap_unordered(um, arquivos(t)):
                tot += c
                for x, k, ts in rep: T[x][k] = ts
        print(t, dict(sorted(tot.items())))
        cls = Counter(); imp = 0; av = 0; pulados = 0; mesmos = 0
        for x, d in T.items():
            if len(d) >= 5: cls["5+"] += 1
            if not 2 <= len(d) <= 4: continue
            ufs = {k.split("|")[0] for k in d}; ms = {k.split("|")[1] for k in d}
            cls["UF" if len(ufs) > 1 else "MUN" if len(ms) > 1 else "MESMO"] += 1
            fi = fa = False
            for ka, kb in itertools.combinations(sorted(d), 2):
                A = L.get((t[0], ka)); B = L.get((t[0], kb))
                pa = ka.split("|"); pb = kb.split("|")
                if A and B and pa[:3] == pb[:3] and A[0] == B[0]:
                    mesmos += 1; continue
                ca = (A[1] if A and A[1] else M.get((t[0], pa[0], pa[1]))); cb = (B[1] if B and B[1] else M.get((t[0], pb[0], pb[1])))
                if not ca or not cb:
                    pulados += 1; continue
                dist = km(ca, cb)
                dif = min(abs((u + H.get(pa[0], 0)) - (w + H.get(pb[0], 0))) for u in d[ka] for w in d[kb])
                if dist >= 2 and (dif == 0 or dist * 3600 / dif > 150): fi = True
                if dist >= 2 and (dif == 0 or dist * 3600 / dif > 900): fa = True
            imp += fi; av += fa
        print(t, "classes", dict(cls), "titulos impossiveis", imp, "acima de 900", av, "pares pulados", pulados, "pares mesmo local", mesmos)
