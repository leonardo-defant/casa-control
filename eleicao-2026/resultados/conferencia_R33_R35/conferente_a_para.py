# -*- coding: utf-8 -*-
"""Dois logs do Para (1o turno, 04/10/2026). Nunca imprime numero de titulo."""
import glob
import os
import sys
from collections import Counter
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leitor  # noqa: E402
import conta  # noqa: E402

DIA = '04/10/2026'
PASTAS = ['/home/user/trabalho-eleicao/adendo33/site/t1/pa/04332/0013/0344',
          '/home/user/trabalho-eleicao/adendo33/site/t1/pa/05690/0060/0050']
R = leitor.redigir


def carrega_dia(pasta):
    arqs = sorted(glob.glob(pasta + '/*-log.jez'))
    assert len(arqs) == 1, arqs
    blocos = conta.carrega(arqs[0])
    print('log', pasta[-18:], '| blocos:', [(R(n), len(ls), ls[0][0], ls[-1][0]) for n, ls in blocos])
    # linhas do dia com data/hora completa, blocos ordenados pelo primeiro horario do dia
    partes = []
    for nome, ls in blocos:
        d = [(l[0], l[4]) for l in ls if l[0][:10] == DIA]
        if d:
            partes.append((d[0][0], nome, d))
    partes.sort(key=lambda x: (x[0], x[1]))
    out = []
    for bi, (_, _, d) in enumerate(partes):
        for dh, m in d:
            out.append((dh, m, bi))
    todas = [(l[0], l[4]) for nome, ls in blocos for l in ls]
    return out, todas


dados = []
for p in PASTAS:
    dia_ls, todas = carrega_dia(p)
    info, dg, pad = conta.registro_mesarios([(dh[11:19], m, bi) for dh, m, bi in dia_ls])
    regs = {n for n, v in info.items() if v['reg']}
    votos = sum(1 for dh, m, bi in dia_ls if m == conta.M_VOTO)
    print('   linhas no dia', len(dia_ls), '| votos no dia', votos, '| numeros registrados no dia', len(regs),
          '| eleitores da secao', sum(1 for n in regs if info[n]['eh']),
          '| conferidos', sum(1 for n in regs if info[n]['eh'] and info[n]['conf']),
          '| nao-eleitores (linha explicita)', sum(1 for n in regs if info[n]['nao']),
          '| pedidos no dia', sum(v['ped'] for v in info.values()),
          '| diag', dict(dg))
    print('   padroes:', [(v, ' > '.join(k)) for k, v in pad.most_common(8)])
    print('   horario do dia: de', dia_ls[0][0][11:], 'a', dia_ls[-1][0][11:],
          '| 1o voto', next((dh[11:] for dh, m, bi in dia_ls if m == conta.M_VOTO), None),
          '| ultimo voto', next((dh[11:] for dh, m, bi in reversed(dia_ls) if m == conta.M_VOTO), None))
    dados.append({'dia': dia_ls, 'todas': todas, 'info': info, 'regs': regs})

comuns = sorted(dados[0]['regs'] & dados[1]['regs'])
print('== P1 numeros registrados: log A', len(dados[0]['regs']), '| log B', len(dados[1]['regs']),
      '| em comum', len(comuns), '| uniao', len(dados[0]['regs'] | dados[1]['regs']))
# variante: numeros com qualquer mencao de mesario (pedido) nos dois
ped0 = {n for n, v in dados[0]['info'].items() if v['ped'] > 0}
ped1 = {n for n, v in dados[1]['info'].items() if v['ped'] > 0}
print('   (variante) numeros com "Pedido de leitura" no dia: A', len(ped0), 'B', len(ped1), 'em comum', len(ped0 & ped1))

fmt = '%d/%m/%Y %H:%M:%S'
for k, n in enumerate(comuns, 1):
    print('== P2 numero em comum #%d' % k)
    hs = []
    for li, d in enumerate(dados):
        nome = 'AB'[li]
        peds = [dh for dh, m, bi in d['dia'] if (lambda x: x and x.group(1) == n)(conta.RE_PED.search(m))]
        peds_todas = [dh for dh, m in d['todas'] if (lambda x: x and x.group(1) == n)(conta.RE_PED.search(m))]
        hab = sum(1 for dh, m, bi in d['dia'] if (lambda x: x and x.group(1) == n)(conta.RE_MI.search(m)))
        hab_todas = sum(1 for dh, m in d['todas'] if (lambda x: x and x.group(1) == n)(conta.RE_MI.search(m)))
        v = d['info'][n]
        term = [(dh[11:], 'já registrado' if conta.RE_JA.search(m) else 'registrado') for dh, m, bi in d['dia']
                if (lambda x: x and x.group(1) == n)(conta.RE_JA.search(m) or conta.RE_REG.search(m))]
        outras = Counter()
        for dh, m, bi in d['dia']:
            if n in m:
                outras[R(m).replace('<N>', '#')[:60]] += 1
        print('   log %s (%s): pedidos de leitura no dia: %s | eh eleitor da secao: %s | linha "nao eh eleitor": %s | conferencia realizada: %s | "nao corresponde": %s | linhas "habilitou o eleitor" no dia: %d (qualquer dia: %d) | terminais: %s | pedidos em qualquer dia: %d' % (
            nome, PASTAS[li][-18:], [h[11:] for h in peds], 'SIM' if v['eh'] else 'NAO', 'SIM' if v['nao'] else 'NAO',
            'SIM' if v['conf'] else 'NAO', 'SIM' if v['nc'] else 'NAO', hab, hab_todas, term, len(peds_todas)))
        print('        todas as linhas do dia que citam o numero (redigidas):', dict(outras))
        hs.append([datetime.strptime(h, fmt) for h in peds])
    if hs[0] and hs[1]:
        difs = sorted((abs((a - b).total_seconds()), a.strftime('%H:%M:%S'), b.strftime('%H:%M:%S')) for a in hs[0] for b in hs[1])
        print('   menor diferenca entre um pedido em A e um em B: %d s (A %s x B %s) | todas as diferencas (s): %s' % (
            difs[0][0], difs[0][1], difs[0][2], [int(x[0]) for x in difs]))
    else:
        print('   sem pedido de leitura em um dos logs')
