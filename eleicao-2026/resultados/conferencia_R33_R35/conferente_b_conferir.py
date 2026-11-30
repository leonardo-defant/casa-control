# Conferente B - contagem independente a partir do extrato por secao.
# So le os dados; nunca imprime nem grava numero de titulo.
import os, sys, json, gzip, glob, re, math, zipfile, io, csv, statistics, time
from collections import Counter, defaultdict
from multiprocessing import Pool
import numpy as np

D = "/home/user/trabalho-eleicao/adendo33/extrato"
ZIP = "/home/user/trabalho-eleicao/adendo33/locais/eleitorado_local_votacao_2026.zip"
SAIDA = os.path.dirname(os.path.abspath(__file__))
UFS = "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO ZZ".split()
FUSO = {"AC": 7200, "AM": 3600, "RR": 3600, "RO": 3600, "MT": 3600, "MS": 3600}
B9 = {
    "1t": [("PA|4332|13|344", "PA|5690|60|50"), ("SP|66397|66|200", "SP|71072|255|478")],
    "2t": [("BA|38075|122|643", "BA|34436|66|249")],
}

def partes_de(t, uf):
    ep = os.path.join(D, f"{t}_{uf}.estado.json")
    fim = False
    if os.path.exists(ep):
        with open(ep) as f:
            fim = json.load(f).get("fim") is True
    if fim:
        ps = sorted(glob.glob(os.path.join(D, f"{t}_{uf}.p*.jsonl.gz")))
        modo = "inteiro"
    else:
        ps = sorted(glob.glob(os.path.join(D, f"{t}_{uf}.s*of*.p*.jsonl.gz")))
        modo = "fatias"
    return modo, ps

def classe(es1, es0, c1, c0):
    # devolve categoria da unidade
    if es1:
        if c1: return "conferida"
        if c0: return "eleitor_conf0"
        return "eleitor_semconf"
    if es0: return "nao_eleitor"
    return "sem_es"

def processa(caminho):
    S = Counter()
    unidades = []   # (titulo, k, ((t,fase),...), n, t0, t1)
    ks = []
    votos_path = caminho[:-len(".jsonl.gz")] + ".votos.bin"
    arr = np.fromfile(votos_path, dtype=np.uint32)
    soma_nv = 0
    with gzip.open(caminho, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            o = json.loads(line)
            S["linhas"] += 1
            if "erro" in o:
                S["erro"] += 1
                continue
            k = o["k"]
            ks.append(k)
            reg = o.get("reg") or []
            hb = o.get("hb") or {}
            nv = o.get("nv") or 0
            vo = o.get("vo")
            S["secoes"] += 1
            S["votos"] += nv
            soma_nv += nv
            if o.get("ilegivel"):
                S["secoes_com_ilegivel"] += 1
            # agrupa por titulo
            pt = {}
            t0sec = None; f0sec = None
            for r in reg:
                t, tit, fase, es, conf, rg = r[0], r[1], r[2], r[3], r[4], r[5]
                S["linhas_reg"] += 1
                if not isinstance(tit, str):
                    S["titulo_nao_texto"] += 1
                    tit = str(tit)
                S["titfmt|%d|%s" % (len(tit), tit.isdigit())] += 1
                S["rg|%r" % (rg,)] += 1
                S["fase|%r" % (fase,)] += 1
                d = pt.get(tit)
                if d is None:
                    # [tem_rg, es1, es0, c1, c0, tempos, es1r, es0r, c1r, c0r]
                    d = [False, False, False, False, False, [], False, False, False, False]
                    pt[tit] = d
                ehrg = rg in (1, 2)
                if es == 1: d[1] = True
                elif es == 0: d[2] = True
                if conf == 1: d[3] = True
                elif conf == 0: d[4] = True
                if ehrg:
                    d[0] = True
                    if t is None:
                        S["rg_sem_t"] += 1
                    else:
                        d[5].append((t, fase))
                        if t0sec is None or t < t0sec: t0sec = t; f0sec = fase
                    if es == 1: d[6] = True
                    elif es == 0: d[7] = True
                    if conf == 1: d[8] = True
                    elif conf == 0: d[9] = True
            nun = 0; nconf = 0; nconf_v = 0
            for tit, d in pt.items():
                if not d[0]:
                    S["pares_sem_rg"] += 1
                    continue
                nun += 1
                h = hb.get(tit)
                n = h[0] if h else 0
                if h: S["unid_com_hb"] += 1
                c = classe(d[1], d[2], d[3], d[4])
                cv = classe(d[6], d[7], d[8], d[9])
                S["u|" + c] += 1; S["lib|" + c] += n
                S["uv|" + cv] += 1; S["libv|" + cv] += n
                if c == "conferida": nconf += 1
                if cv == "conferida": nconf_v += 1
                if d[3] and not d[1]: S["unid_conf1_sem_es1"] += 1
                if tit.zfill(12)[:8] == "00000000":
                    S["b6_unid"] += 1; S["b6_lib"] += n
                    if not (len(tit) == 12 and tit.isdigit()): S["b6_fmt_estranho"] += 1
                unidades.append((tit, k, tuple(d[5]), n, h[1] if h else None, h[2] if h else None))
            S["unidades"] += nun
            # hb fora das unidades
            for tit, h in hb.items():
                S["hb_entradas"] += 1; S["hb_lib_total"] += h[0]
                d = pt.get(tit)
                if d is None or not d[0]:
                    S["hb_fora_unid"] += 1; S["hb_fora_lib"] += h[0]
            if nun > 0:
                S["sec_com_unid"] += 1
                if nconf == 0: S["sec_sem_conferida"] += 1
                if nconf_v == 0: S["sec_sem_conferida_v"] += 1
            if nv >= 20:
                S["sec_nv20"] += 1
                if nun == 0:
                    S["b4_sec"] += 1; S["b4_votos"] += nv
                    if not reg: S["b4_sem_reg"] += 1
                else:
                    S["b5_base"] += 1
                    if vo is None or vo + nv > len(arr):
                        S["b5_vo_invalido"] += 1
                    elif t0sec is None:
                        S["b5_sem_t0"] += 1
                    else:
                        antes = int(np.count_nonzero(arr[vo:vo + nv] < t0sec))
                        if antes > 0:
                            S["b5_sec_gt0"] += 1; S["b5_votos_antes"] += antes
                            S["b5_fase_t0|%s" % f0sec] += 1
                            if antes >= 10: S["b5_sec_ge10"] += 1
                            if antes == nv: S["b5_todos_os_votos_antes"] += 1
            elif nun == 0:
                S["sec_nvlt20_sem_unid"] += 1
    if soma_nv != len(arr):
        S["partes_votos_bin_divergente"] += 1
    if len(arr):
        S["votos_hora_ge_86400"] += int(np.count_nonzero(arr >= 86400))
        S["votos_hora_lt_6h"] += int(np.count_nonzero(arr < 6 * 3600))
        S["votos_hora_ge_20h"] += int(np.count_nonzero(arr >= 20 * 3600))
    return S, unidades, ks

def hav(la1, lo1, la2, lo2):
    p1, p2 = math.radians(la1), math.radians(la2)
    dp = p2 - p1; dl = math.radians(lo2 - lo1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(min(1.0, math.sqrt(a)))

def carrega_locais():
    def num(s):
        s = (s or "").strip().replace(",", ".")
        if s == "": return None
        try: v = float(s)
        except ValueError: return None
        return v
    loc = {}   # (turno, uf, mun, zona, secao) -> (local, lat, lon) ; lat/lon None se sem coord
    info = Counter()
    z = zipfile.ZipFile(ZIP)
    for i in z.infolist():
        fn = i.filename
        if not fn.lower().endswith(".csv") or "BRASIL" in fn.upper():
            continue
        with z.open(fn) as f:
            r = csv.reader(io.TextIOWrapper(f, encoding="latin1", newline=""), delimiter=";")
            h = next(r)
            ix = {c: h.index(c) for c in ("NR_TURNO", "SG_UF", "CD_MUNICIPIO", "NR_ZONA", "NR_SECAO", "NR_LOCAL_VOTACAO", "NR_LATITUDE", "NR_LONGITUDE")}
            for row in r:
                if not row: continue
                tu = row[ix["NR_TURNO"]].strip()
                key = (tu, row[ix["SG_UF"]].strip(), int(row[ix["CD_MUNICIPIO"]]), int(row[ix["NR_ZONA"]]), int(row[ix["NR_SECAO"]]))
                la = num(row[ix["NR_LATITUDE"]]); lo = num(row[ix["NR_LONGITUDE"]])
                if la is None or lo is None or la == -1 or lo == -1:
                    la = lo = None
                    info["linhas_sem_coord|" + tu] += 1
                val = (row[ix["NR_LOCAL_VOTACAO"]].strip(), la, lo)
                info["linhas|" + tu] += 1
                if key in loc:
                    info["chave_repetida|" + tu] += 1
                    if loc[key] != val: info["chave_repetida_divergente|" + tu] += 1
                    continue
                loc[key] = val
    # medianas por municipio (sobre linhas de secao com valor) e variante por local distinto
    porm = defaultdict(list); pormloc = defaultdict(dict)
    for (tu, uf, mun, zona, sec), (lc, la, lo) in loc.items():
        if la is not None:
            porm[(tu, uf, mun)].append((la, lo))
            pormloc[(tu, uf, mun)][(zona, lc)] = (la, lo)
    med = {k: (statistics.median(a for a, _ in v), statistics.median(b for _, b in v)) for k, v in porm.items()}
    medloc = {k: (statistics.median(a for a, _ in v.values()), statistics.median(b for _, b in v.values())) for k, v in pormloc.items()}
    return loc, med, medloc, info

def mindiff(a, b):
    best = None
    for x in a:
        for y in b:
            d = abs(x - y)
            if best is None or d < best: best = d
    return best

def main():
    t_ini = time.time()
    R = {}
    loc, med, medloc, linfo = carrega_locais()
    R["locais_info"] = dict(linfo)
    print("locais carregados:", dict(linfo), "municipios com mediana:", len(med), f"{time.time()-t_ini:.0f}s", flush=True)
    for t in ("1t", "2t"):
        tu = t[0]
        partes = []
        cob = {}
        for uf in UFS:
            modo, ps = partes_de(t, uf)
            cob[uf] = (modo, len(ps))
            partes += ps
        faltam = [uf for uf, (m, n) in cob.items() if n == 0]
        print(f"[{t}] partes: {len(partes)}; UFs sem partes: {faltam}; em fatias: {[uf for uf,(m,n) in cob.items() if m=='fatias']}", flush=True)
        S = Counter(); por_tit = defaultdict(list); kset = set(); kdup = 0
        sec_uf = Counter()
        with Pool(4) as pool:
            for s, us, ks in pool.imap_unordered(processa, partes):
                S.update(s)
                for u in us:
                    por_tit[u[0]].append(u[1:])
                for k in ks:
                    if k in kset: kdup += 1
                    else: kset.add(k)
                    sec_uf[k.split("|", 1)[0]] += 1
        S["k_repetido"] = kdup
        print(f"[{t}] lido em {time.time()-t_ini:.0f}s; secoes={S['secoes']} titulos distintos={len(por_tit)}", flush=True)
        res = {"cobertura": {uf: list(v) for uf, v in cob.items()}, "ufs_sem_partes": faltam, "S": dict(S), "sec_por_uf": dict(sec_uf)}
        # secoes do extrato fora do arquivo de locais
        fora = 0; semc = 0
        for k in kset:
            uf, mun, zona, sec = k.split("|")
            v = loc.get((tu, uf, int(mun), int(zona), int(sec)))
            if v is None: fora += 1
            elif v[1] is None: semc += 1
        res["secoes_extrato_fora_do_arquivo_locais"] = fora
        res["secoes_extrato_sem_coord_propria"] = semc

        # ---- B8
        nsec_dist = Counter(); b8 = Counter(); b8_ge5 = 0; b8_zeros = Counter()
        multi = {}
        # variante com titulo normalizado (zfill 12)
        norm = defaultdict(set)
        for tit, us in por_tit.items():
            secs = set(u[0] for u in us)
            if len(secs) != len(us): S["unidade_duplicada_no_titulo"] += 1
            norm[tit.zfill(12)].update(secs)
            n = len(secs)
            nsec_dist[min(n, 6)] += 1
            if n >= 5:
                b8_ge5 += 1
                if tit.zfill(12)[:8] == "00000000": b8_zeros["ge5"] += 1
            elif n >= 2:
                ufs = set(k.split("|")[0] for k in secs)
                muns = set(tuple(k.split("|")[:2]) for k in secs)
                c = "UFs diferentes" if len(ufs) > 1 else ("municipios diferentes" if len(muns) > 1 else "mesmo municipio")
                b8[c] += 1; b8["%s|%d" % (c, n)] += 1; b8["n|%d" % n] += 1
                if tit.zfill(12)[:8] == "00000000": b8_zeros["2a4"] += 1
                multi[tit] = (c, us)
        res["B8"] = dict(b8); res["B8_ge5"] = b8_ge5; res["B8_total_2a4"] = len(multi)
        res["B8_dist_nsec(6=6+)"] = dict(nsec_dist); res["B8_titulos_tipo_B6"] = dict(b8_zeros)
        nn = Counter()
        for tn, secs in norm.items():
            n = len(secs)
            nn["ge5" if n >= 5 else ("2a4" if n >= 2 else "1")] += 1
        res["B8_variante_titulo_normalizado"] = dict(nn)
        res["titulos_distintos"] = len(por_tit); res["titulos_distintos_normalizados"] = len(norm)

        # ---- B10
        def coord(k, usar=med):
            uf, mun, zona, sec = k.split("|")
            mun = int(mun); zona = int(zona); sec = int(sec)
            v = loc.get((tu, uf, mun, zona, sec))
            if v is not None and v[1] is not None:
                return v[0], (v[1], v[2]), "propria", (uf, mun, zona)
            m = usar.get((tu, uf, mun))
            return (v[0] if v else None), m, ("mediana" if m else "nenhuma"), (uf, mun, zona)
        def presenca(k, u, fuso=True, comhb=True):
            # u = (k, tempos_reg, n, t0, t1)
            off = FUSO.get(k.split("|")[0], 0) if fuso else 0
            ts = [x[0] + off for x in u[1]]
            if comhb and u[2] and u[2] > 0:
                if u[3] is not None: ts.append(u[3] + off)
                if u[4] is not None: ts.append(u[4] + off)
            return ts
        def avalia(usar, fuso=True, comhb=True):
            C = Counter(); imp_tit = 0; av_tit = 0; imp_cls = Counter(); av_cls = Counter()
            for tit, (c, us) in multi.items():
                bysec = {}
                for u in us: bysec.setdefault(u[0], u)
                secs = sorted(bysec)
                timp = False; tav = False
                for i in range(len(secs)):
                    for j in range(i + 1, len(secs)):
                        ka, kb = secs[i], secs[j]
                        la, ca, oa, ma = coord(ka, usar); lb, cb, ob, mb = coord(kb, usar)
                        C["pares"] += 1
                        if la is not None and lb is not None and ma == mb and la == lb:
                            C["pares_mesmo_local"] += 1
                            continue
                        C["pares_fora_mesmo_local"] += 1
                        if la is None or lb is None: C["pares_com_secao_fora_do_arquivo"] += 1
                        if ca is None or cb is None:
                            C["pares_pulados_sem_coord"] += 1
                            continue
                        if oa == "mediana" or ob == "mediana": C["pares_com_mediana"] += 1
                        dist = hav(ca[0], ca[1], cb[0], cb[1])
                        pa = presenca(ka, bysec[ka], fuso, comhb); pb = presenca(kb, bysec[kb], fuso, comhb)
                        dif = mindiff(pa, pb)
                        zz = ka.startswith("ZZ") or kb.startswith("ZZ")
                        fd = FUSO.get(ka[:2], 0) != FUSO.get(kb[:2], 0)
                        if zz: C["pares_avaliados_com_ZZ"] += 1
                        if fd: C["pares_avaliados_fusos_distintos"] += 1
                        if dif is None:
                            C["pares_sem_horario"] += 1
                            continue
                        C["pares_avaliados"] += 1
                        if dist >= 2:
                            C["pares_dist_ge2"] += 1
                            vel = float("inf") if dif == 0 else dist / (dif / 3600.0)
                            if vel > 150:
                                C["pares_impossiveis"] += 1; timp = True
                                if zz: C["pares_impossiveis_com_ZZ"] += 1
                                if fd: C["pares_impossiveis_fusos_distintos"] += 1
                                C["imp_dist|%s" % ("2-10" if dist < 10 else "10-50" if dist < 50 else "50-300" if dist < 300 else "300+")] += 1
                                C["imp_dif|%s" % ("0" if dif == 0 else "1-60s" if dif <= 60 else "1-10min" if dif <= 600 else "10-60min" if dif <= 3600 else ">1h")] += 1
                                if oa == "mediana" or ob == "mediana": C["pares_impossiveis_com_mediana"] += 1
                                if dif == 0: C["pares_impossiveis_dif0"] += 1
                            if vel > 900:
                                C["pares_aviao"] += 1; tav = True
                if timp:
                    imp_tit += 1; imp_cls[c] += 1
                if tav:
                    av_tit += 1; av_cls[c] += 1
            return {"C": dict(C), "titulos_com_par_impossivel": imp_tit, "desses_acima_900": av_tit,
                    "impossivel_por_classe": dict(imp_cls), "aviao_por_classe": dict(av_cls)}
        res["B10"] = avalia(med)
        res["B10_variante_mediana_por_local_distinto"] = avalia(medloc)
        res["B10_variante_sem_fuso"] = avalia(med, fuso=False)
        res["B10_variante_so_reg_sem_hb"] = avalia(med, comhb=False)

        # ---- B9 (e distancia/diferenca do B10 para os mesmos pares)
        b9 = []
        for ka, kb in B9[t]:
            item = {"par": [ka, kb], "secao_a_lida": ka in kset, "secao_b_lida": kb in kset, "titulos": []}
            la, ca, oa, ma = coord(ka); lb, cb, ob, mb = coord(kb)
            item["coord_a"] = oa; item["coord_b"] = ob
            item["mesmo_local"] = bool(la is not None and lb is not None and ma == mb and la == lb)
            item["dist_km"] = round(hav(ca[0], ca[1], cb[0], cb[1]), 2) if (ca and cb) else None
            comuns = []
            for tit, us in por_tit.items():
                ua = [u for u in us if u[0] == ka]; ub = [u for u in us if u[0] == kb]
                if ua and ub: comuns.append((len(set(u[0] for u in us)), ua[0], ub[0]))
            item["n_titulos_unidade_nas_duas"] = len(comuns)
            for idx, (nsecs, ua, ub) in enumerate(sorted(comuns, key=lambda x: (x[1][1], x[2][1])), 1):
                best = None; fases = set()
                for (x, fx) in ua[1]:
                    for (y, fy) in ub[1]:
                        d = abs(x - y)
                        if best is None or d < best: best = d; fases = {(fx, fy)}
                        elif d == best: fases.add((fx, fy))
                pdif = mindiff(presenca(ka, ua), presenca(kb, ub))
                dist = item["dist_km"]
                vel = None
                if dist is not None and pdif is not None:
                    vel = "inf" if pdif == 0 else round(dist / (pdif / 3600.0), 1)
                item["titulos"].append({"titulo_ordinal": idx, "n_secoes_em_que_e_unidade_no_turno": nsecs,
                    "menor_dif_reg_s": best, "fases(a,b)": sorted(fases),
                    "fases_todas_a": sorted(Counter(f for _, f in ua[1]).items()), "fases_todas_b": sorted(Counter(f for _, f in ub[1]).items()),
                    "n_linhas_rg_a": len(ua[1]), "n_linhas_rg_b": len(ub[1]),
                    "hb_n_a": ua[2], "hb_n_b": ub[2],
                    "menor_dif_presenca_s": pdif, "velocidade_kmh": vel})
            b9.append(item)
        res["B9"] = b9
        res["S"] = dict(S)
        R[t] = res
        del por_tit, multi, norm, kset
        print(f"[{t}] pronto em {time.time()-t_ini:.0f}s", flush=True)
    with open(os.path.join(SAIDA, "resultado_conferente_b.json"), "w") as f:
        json.dump(R, f, indent=1, ensure_ascii=False, sort_keys=True)
    print("gravado resultado_conferente_b.json")

if __name__ == "__main__":
    main()
