# Conferente C - passo 1: resumo por secao a partir do extrato (sem gravar titulos)
import gzip, json, os, glob, re, sys, pickle
from array import array
from collections import Counter
from multiprocessing import Pool

E = '/home/user/trabalho-eleicao/adendo33/extrato/'
OUT = os.path.dirname(os.path.abspath(__file__))
UFS = "AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO ZZ".split()

def partes(t, uf):
    est = os.path.join(E, f'{t}_{uf}.estado.json')
    fim = False
    if os.path.exists(est):
        with open(est) as f:
            fim = json.load(f).get('fim') is True
    if fim:
        fs = sorted(glob.glob(os.path.join(E, f'{t}_{uf}.p*.jsonl.gz')))
        modo = 'inteiro'
    else:
        fs = sorted(glob.glob(os.path.join(E, f'{t}_{uf}.s*of*.p*.jsonl.gz')))
        modo = 'segmentado'
    return modo, fs

def proc(args):
    t, uf, fn = args
    vb = fn[:-len('.jsonl.gz')] + '.votos.bin'
    votos = array('I')
    assert votos.itemsize == 4
    sz = os.path.getsize(vb)
    with open(vb, 'rb') as f:
        votos.fromfile(f, sz // 4)
    diag = Counter()
    if sz % 4: diag['bin_tamanho_nao_multiplo_4'] += 1
    res = []
    with gzip.open(fn, 'rt', encoding='utf-8') as f:
        for line in f:
            if not line.strip():
                continue
            d = json.loads(line)
            k = d['k']
            reg = d.get('reg') or []
            hb = d.get('hb') or {}
            nv = d.get('nv') or 0
            vo = d.get('vo')
            # por titulo
            tem_rg = set()      # titulos com alguma linha rg 1/2
            es_all = set(); conf_all = set()     # variante (a): qualquer linha do titulo
            es_rg = set(); conf_rg = set()       # variante (b): so linhas com rg 1/2
            same_all = set()   # variante (c): es=1 e conf=1 na mesma linha (qualquer linha)
            t0 = None
            for r in reg:
                tt, tit, fase, es, conf, rg = r[0], r[1], r[2], r[3], r[4], r[5]
                if tit is None:
                    diag['reg_titulo_nulo'] += 1
                if not isinstance(tit, str):
                    diag['reg_titulo_nao_str'] += 1
                tit = str(tit)
                if es == 1: es_all.add(tit)
                if conf == 1: conf_all.add(tit)
                if es == 1 and conf == 1: same_all.add(tit)
                if rg == 1 or rg == 2:
                    tem_rg.add(tit)
                    if es == 1: es_rg.add(tit)
                    if conf == 1: conf_rg.add(tit)
                    if tt is None:
                        diag['reg_t_nulo_em_rg12'] += 1
                    else:
                        if t0 is None or tt < t0: t0 = tt
                diag['rg=%r' % (rg,)] += 1
                diag['es=%r' % (es,)] += 1
                diag['conf=%r' % (conf,)] += 1
            nun = len(tem_rg)
            conf_a = {x for x in tem_rg if x in es_all and x in conf_all}
            conf_b = {x for x in tem_rg if x in es_rg and x in conf_rg}
            conf_c = {x for x in tem_rg if x in same_all}
            tot = 0; va = 0; vb_ = 0; vc = 0
            hbn = {}
            for hk, hv in hb.items():
                hbn[str(hk)] = hv[0]
            for x in tem_rg:
                n = hbn.get(x, 0)
                tot += n
                if x in conf_a: va += n
                if x in conf_b: vb_ += n
                if x in conf_c: vc += n
            hb_total = sum(hbn.values())
            hb_fora = sum(n for x, n in hbn.items() if x not in tem_rg)
            # votos antes
            if vo is None or vo + nv > len(votos):
                diag['vo_fora_do_bin'] += 1
                vs = []
            else:
                vs = votos[vo:vo + nv]
            if nun == 0:
                antes = nv
            else:
                if t0 is None:
                    diag['unidade_sem_t0'] += 1
                    antes = 0
                else:
                    antes = sum(1 for x in vs if x < t0)
            res.append((k, nun, len(conf_a), len(conf_b), len(conf_c), tot, va, vb_, vc, nv, antes, hb_total, hb_fora, len(reg)))
            diag['linhas'] += 1
    return t, uf, os.path.basename(fn), res, diag

if __name__ == '__main__':
    for t in ('1t', '2t'):
        tarefas = []
        modos = {}
        for uf in UFS:
            modo, fs = partes(t, uf)
            modos[uf] = (modo, len(fs))
            for fn in fs:
                tarefas.append((t, uf, fn))
        print(t, 'modos:', {u: m for u, m in modos.items() if m[0] != 'inteiro'}, 'UFs sem parte:', [u for u, m in modos.items() if m[1] == 0], 'n arquivos', len(tarefas), flush=True)
        # conferir estado dos segmentos
        for uf, (modo, n) in modos.items():
            if modo == 'segmentado':
                for est in sorted(glob.glob(os.path.join(E, f'{t}_{uf}.s*of*.estado.json'))):
                    with open(est) as f:
                        dd = json.load(f)
                    if dd.get('fim') is not True:
                        print('  ATENCAO segmento sem fim:', os.path.basename(est))
        secs = {}
        dup = Counter()
        diag = Counter()
        poruf = Counter()
        with Pool(4) as p:
            for tt, uf, bn, res, dg in p.imap_unordered(proc, tarefas, chunksize=1):
                diag.update(dg)
                for r in res:
                    k = r[0]
                    if k in secs:
                        dup[uf] += 1
                        if secs[k] != r[1:]:
                            dup[uf + '_diferente'] += 1
                    else:
                        secs[k] = r[1:]
                        poruf[uf] += 1
        print(t, 'secoes', len(secs), 'duplicadas', dict(dup))
        print(t, 'diag', dict(sorted(diag.items())))
        print(t, 'por UF', dict(sorted(poruf.items())))
        with open(os.path.join(OUT, f'resumo_{t}.pkl'), 'wb') as f:
            pickle.dump(secs, f)
