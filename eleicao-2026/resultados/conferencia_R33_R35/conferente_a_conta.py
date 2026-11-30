# -*- coding: utf-8 -*-
"""Conferencia independente - amostra de 400 secoes (2o turno).
Nunca imprime numero de titulo: so contagens."""
import glob
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leitor  # noqa: E402

RAIZ = '/home/user/trabalho-eleicao/adendo33/amostra34'
DIA = '25/10/2026'

M_VOTO = 'O voto do eleitor foi computado'
M_ID = 'Identificador do eleitor digitado pelo mesário'
M_BIO = 'Tipo de habilitação do eleitor [biométrica]'
M_MAN = 'Solicitação de dado pessoal do eleitor para habilitação manual'
M_ANO = 'Ano de nascimento digitado é igual ao do cadastro'
M_DG = 'Digital coletada bate com uma digital gravada após o registro inicial'
M_OR = 'Não encontrou digital coletada em nenhum dos arquivos'
M_HAB = 'Eleitor foi habilitado'
M_CONF = 'Realizada a conferência da biometria do mesário'
M_NC = 'Digital capturada não corresponde a digital do eleitor'
M_ENC = 'Procedimento de encerramento confirmado'
M_JAV = 'O eleitor identificado já votou'
M_DH = 'Data e hora que foi digitada pelo operador'
M_VA = 'Verificação de assinatura'

RE_MI = re.compile(r'Mesário (\d+) habilitou o eleitor')
RE_PED = re.compile(r'Pedido de leitura da biometria do mesário (\d+)')
RE_EH = re.compile(r'Mesário (\d+) é eleitor da seção')
RE_NAO = re.compile(r'Mesário (\d+) não é eleitor da seção')
RE_REG = re.compile(r'Mesário (\d+) registrado')
RE_JA = re.compile(r'Mesário (\d+) já registrado')


def carrega(path):
    """Devolve lista de blocos; cada bloco = lista de linhas parseadas (todas as datas)."""
    blocos = []
    for nome, c in leitor.ler_blocos(path):
        blocos.append((nome, leitor.parse_linhas(c)))
    return blocos


def linhas_do_dia(blocos, dia):
    """Concatena as linhas do dia, blocos ordenados pelo primeiro horario do dia.
    Devolve lista de (hh:mm:ss, msg, idx_bloco)."""
    partes = []
    for nome, ls in blocos:
        d = [(l[0][11:19], l[4]) for l in ls if l[0][:10] == dia]
        if d:
            partes.append((d[0][0], nome, d))
    partes.sort(key=lambda x: (x[0], x[1]))
    out = []
    for bi, (_, _, d) in enumerate(partes):
        for h, m in d:
            out.append((h, m, bi))
    return out, len(partes)


def registro_mesarios(dia_ls):
    """Maquina de estados do registro de mesarios da secao no dia.
    Devolve dict numero -> info, mais contadores de diagnostico."""
    info = defaultdict(lambda: {'reg': False, 'eh': False, 'nao': False,
                                'conf': False, 'nc': False,
                                'conf_estrito': False, 'nc_estrito': False,
                                'ped': 0})
    diag = Counter()
    aberto = None       # numero do registro aberto
    ab_conf = False
    ab_nc = False
    ab_bloco = None
    padroes = Counter()
    seq = None
    for h, m, bi in dia_ls:
        if aberto is not None and bi != ab_bloco:
            padroes[tuple(seq + ['<troca de bloco>'])] += 1
            aberto = None
        mp = RE_PED.search(m)
        if mp:
            if aberto is not None:
                padroes[tuple(seq + ['<novo pedido>'])] += 1
            aberto = mp.group(1)
            ab_conf = False
            ab_nc = False
            ab_bloco = bi
            seq = ['PED']
            info[aberto]['ped'] += 1
            if not RE_PED.fullmatch(m):
                diag['ped_nao_exato'] += 1
            continue
        if m.startswith(M_CONF) or M_CONF in m:
            if aberto is None:
                diag['conf_fora_de_registro'] += 1
            else:
                ab_conf = True
                info[aberto]['conf'] = True
                seq.append('CONF')
            continue
        if M_NC in m:
            if aberto is None:
                diag['nc_fora_de_registro'] += 1
            else:
                ab_nc = True
                info[aberto]['nc'] = True
                seq.append('NC')
            continue
        me = RE_NAO.search(m)
        if me:
            n = me.group(1)
            info[n]['nao'] = True
            if aberto is None:
                diag['nao_fora_de_registro'] += 1
            elif n != aberto:
                diag['nao_numero_diferente'] += 1
            else:
                seq.append('NAO')
            continue
        me = RE_EH.search(m)
        if me:
            n = me.group(1)
            info[n]['eh'] = True
            if aberto is None:
                diag['eh_fora_de_registro'] += 1
            elif n != aberto:
                diag['eh_numero_diferente'] += 1
            else:
                seq.append('EH')
            continue
        mj = RE_JA.search(m)
        mr = None if mj else RE_REG.search(m)
        if mj or mr:
            n = (mj or mr).group(1)
            info[n]['reg'] = True
            diag['linhas_ja' if mj else 'linhas_reg'] += 1
            if aberto is None:
                diag['term_fora_de_registro'] += 1
            elif n != aberto:
                diag['term_numero_diferente'] += 1
                padroes[tuple(seq + ['<terminal de outro numero>'])] += 1
                aberto = None
            else:
                if ab_conf:
                    info[n]['conf_estrito'] = True
                if ab_nc:
                    info[n]['nc_estrito'] = True
                seq.append('JA' if mj else 'REG')
                padroes[tuple(seq)] += 1
                aberto = None
            continue
        if aberto is not None:
            # outras linhas dentro do registro aberto
            if m.startswith('Operador ') or m.startswith('Registrando ') or m.startswith('Digitado ') \
                    or m == M_ID or m == M_VOTO or m.startswith('Aguardando digita'):
                padroes[tuple(seq + ['<' + leitor.redigir(m)[:45] + '>'])] += 1
                aberto = None
    if aberto is not None:
        padroes[tuple(seq + ['<fim do dia>'])] += 1
    return info, diag, padroes


def atendimentos(dia_ls, cortar_bloco=True):
    """Lista de atendimentos: cada um = lista de mensagens, da linha ID ate a proxima.
    Tambem devolve mensagens fora de qualquer atendimento (antes da 1a linha ID de cada bloco)."""
    ats = []
    fora = []
    atual = None
    bl = None
    for h, m, bi in dia_ls:
        if cortar_bloco and bl is not None and bi != bl:
            if atual is not None:
                ats.append(atual)
            atual = None
        bl = bi
        if m == M_ID:
            if atual is not None:
                ats.append(atual)
            atual = [m]
        elif atual is not None:
            atual.append(m)
        else:
            fora.append(m)
    if atual is not None:
        ats.append(atual)
    return ats, fora


def classifica(at):
    """Devolve (classe, numeros MI na ordem, flags)."""
    tem_b = tem_man = tem_ano = tem_dg = tem_or = False
    mis = []
    for m in at:
        if M_BIO in m:
            tem_b = True
        if M_MAN in m:
            tem_man = True
        if M_ANO in m:
            tem_ano = True
        if m.startswith(M_DG):
            tem_dg = True
        if m.startswith(M_OR):
            tem_or = True
        x = RE_MI.search(m)
        if x:
            mis.append(x.group(1))
    if tem_b:
        cl = 'B'
    elif tem_man:
        if mis:
            cl = 'MI'
        elif tem_dg:
            cl = 'DG'
        elif tem_or:
            cl = 'OR'
        else:
            cl = 'MX'
    elif tem_ano:
        cl = 'S'
    else:
        cl = 'X'
    return cl, mis, {'b': tem_b, 'man': tem_man, 'ano': tem_ano, 'dg': tem_dg, 'or': tem_or, 'mi': bool(mis)}


def ep_razao(num_por_sec, den_por_sec):
    n = len(den_por_sec)
    T = sum(den_por_sec)
    p = sum(num_por_sec) / T
    s2 = sum((a - p * b) ** 2 for a, b in zip(num_por_sec, den_por_sec))
    return p, math.sqrt(s2 * n / (n - 1)) / T


def main():
    arqs = sorted(glob.glob(RAIZ + '/*/*/*/*/*-log.jez'))
    assert len(arqs) == 400, len(arqs)
    G = Counter()
    classes = Counter()
    mi_sit = Counter()
    sec = []           # por secao
    diag_reg = Counter()
    padroes_reg = Counter()
    a3 = Counter()
    a8_datas_linha = Counter()
    a8_datas_msg = Counter()
    a8_secoes = 0
    a8_exemplos = []
    a10 = Counter()
    a10_naosuc = Counter()
    a5_exemplo = None
    sobreposicao = Counter()
    naomonot = 0
    multi_voto_at = Counter()
    for a in arqs:
        nome_sec = os.path.relpath(os.path.dirname(a), RAIZ)
        blocos = carrega(a)
        # ---------- qualquer dia: A8, A10
        tem_dh = False
        for nome, ls in blocos:
            for l in ls:
                m = l[4]
                if M_DH in m:
                    tem_dh = True
                    G['a8_linhas'] += 1
                    a8_datas_linha[l[0][:10]] += 1
                    dm = re.search(r'(\d{2}/\d{2}/\d{4})', m)
                    a8_datas_msg[dm.group(1) if dm else '(sem data na msg)'] += 1
                    if len(a8_exemplos) < 4:
                        a8_exemplos.append(l[0] + ' | ' + leitor.redigir(m)[:120])
                if m.startswith(M_VA):
                    if m.endswith('[SUCESSO]'):
                        a10['suc'] += 1
                    else:
                        a10['nao'] += 1
                        a10_naosuc[re.sub(r'\d+', '#', m)[-60:]] += 1
                    if m.rstrip() != m:
                        a10['com_espaco_final'] += 1
                    if l[0][:10] == DIA:
                        a10['no_dia_suc' if m.endswith('[SUCESSO]') else 'no_dia_nao'] += 1
                elif M_VA in m:
                    a10['contem_mas_nao_comeca'] += 1
        if tem_dh:
            a8_secoes += 1
        # ---------- dia
        dia_ls, nblocos_dia = linhas_do_dia(blocos, DIA)
        G['secoes_com_linha_no_dia'] += 1 if dia_ls else 0
        if nblocos_dia > 1:
            G['secoes_com_2_blocos_no_dia'] += 1
        # monotonia de horario
        ant = None
        nm = False
        for h, m, bi in dia_ls:
            if ant is not None and h < ant:
                nm = True
            ant = h
        naomonot += 1 if nm else 0
        # A1
        idx_votos = [i for i, (h, m, bi) in enumerate(dia_ls) if m == M_VOTO]
        nv = len(idx_votos)
        G['votos'] += nv
        G['votos_contem'] += sum(1 for h, m, bi in dia_ls if M_VOTO in m)
        # A4 registro
        info, dg, pad = registro_mesarios(dia_ls)
        diag_reg.update(dg)
        padroes_reg.update(pad)
        regs = {n: v for n, v in info.items() if v['reg']}
        n_reg = len(regs)
        n_eh = sum(1 for v in regs.values() if v['eh'])
        n_nao = n_reg - n_eh
        n_conf = sum(1 for v in regs.values() if v['eh'] and v['conf'])
        n_conf_estr = sum(1 for v in regs.values() if v['eh'] and v['conf_estrito'])
        n_so_nc = sum(1 for v in regs.values() if v['eh'] and not v['conf'] and v['nc'])
        n_nem = sum(1 for v in regs.values() if v['eh'] and not v['conf'] and not v['nc'])
        G['a4_pares'] += n_reg
        G['a4_eh'] += n_eh
        G['a4_nao'] += n_nao
        G['a4_conf'] += n_conf
        G['a4_conf_estrito'] += n_conf_estr
        G['a4_so_nc'] += n_so_nc
        G['a4_nem'] += n_nem
        G['a4_reg_sem_linha_eh_nem_nao'] += sum(1 for v in regs.values() if not v['eh'] and not v['nao'])
        G['a4_reg_com_eh_e_nao'] += sum(1 for v in regs.values() if v['eh'] and v['nao'])
        G['a4_naoeleitor_com_conf'] += sum(1 for v in regs.values() if not v['eh'] and v['conf'])
        G['a4_naoeleitor_com_nc'] += sum(1 for v in regs.values() if not v['eh'] and v['nc'])
        G['a4_reg_sem_pedido'] += sum(1 for v in regs.values() if v['ped'] == 0)
        G['a4_pedidos_de_nao_registrados'] += sum(1 for v in info.values() if not v['reg'] and v['ped'] > 0)
        if n_conf == 0:
            G['a4_secoes_sem_conferido'] += 1
        if n_reg == 0:
            G['a4_secoes_sem_registrado'] += 1
        if n_eh == 0:
            G['a4_secoes_sem_eleitor_da_secao'] += 1
        # A5
        idx_reg = [i for i, (h, m, bi) in enumerate(dia_ls) if RE_REG.search(m) and not RE_JA.search(m)]
        idx_regja = [i for i, (h, m, bi) in enumerate(dia_ls) if RE_REG.search(m) or RE_JA.search(m)]
        caso = None
        if not idx_reg:
            G['a5_sem_linha_registrado'] += 1
            if nv:
                G['a5_sem_linha_registrado_e_com_voto'] += 1
            caso = 'sem'
        elif idx_votos and idx_votos[0] < idx_reg[0]:
            G['a5_voto_antes_do_primeiro_registrado'] += 1
            G['a5_votos_antes_(soma)'] += sum(1 for i in idx_votos if i < idx_reg[0])
            caso = 'antes'
        if not idx_regja:
            G['a5v_sem_linha_registrado_ou_ja'] += 1
        elif idx_votos and idx_votos[0] < idx_regja[0]:
            G['a5v_voto_antes_do_primeiro_registrado_ou_ja'] += 1
        if caso and idx_votos:
            msgs = [(h, leitor.redigir(m)) for h, m, bi in dia_ls[:idx_votos[0]] if 'registro de mesários' in m]
            cand = (caso, nome_sec, msgs, nv,
                    dia_ls[idx_votos[0]][0],
                    dia_ls[idx_reg[0]][0] if idx_reg else None)
            if a5_exemplo is None:
                a5_exemplo = []
            a5_exemplo.append(cand)
        # A2 / A3 / A6
        ats, fora = atendimentos(dia_ls)
        G['atendimentos'] += len(ats)
        votos_fora = sum(1 for m in fora if m == M_VOTO)
        G['votos_fora_de_atendimento'] += votos_fora
        cs = Counter()
        cs['X'] += votos_fora
        mi_s = Counter()
        for at in ats:
            k = sum(1 for m in at if m == M_VOTO)
            cl, mis, fl = classifica(at)
            # A3
            if fl['dg']:
                a3['dg_total'] += 1
                if any(M_HAB in m for m in at):
                    a3['dg_hab'] += 1
                if k:
                    a3['dg_voto'] += 1
            if fl['or']:
                a3['or_total'] += 1
                if any(M_HAB in m for m in at):
                    a3['or_hab'] += 1
                if k:
                    a3['or_voto'] += 1
            if k == 0:
                continue
            multi_voto_at[k] += 1
            cs[cl] += k
            if fl['man']:
                sobreposicao[(fl['b'], fl['mi'], fl['dg'], fl['or'])] += k
            if fl['b'] and fl['ano']:
                G['b_com_ano'] += k
            if cl == 'MI':
                dist = set(mis)
                if len(dist) > 1:
                    G['mi_at_com_numeros_diferentes'] += 1
                if len(mis) > 1:
                    G['mi_at_com_mais_de_uma_linha'] += 1
                n = mis[-1]
                v = info.get(n)
                if v is None or not v['reg']:
                    s = 'nao_registrado'
                elif v['eh'] and v['conf']:
                    s = 'conferido'
                elif v['eh']:
                    s = 'eleitor_nao_conferido'
                else:
                    s = 'nao_eleitor_da_secao'
                mi_s[s] += k
                # variante: situacao pelo primeiro numero
                n0 = mis[0]
                v0 = info.get(n0)
                if v0 is None or not v0['reg']:
                    s0 = 'nao_registrado'
                elif v0['eh'] and v0['conf']:
                    s0 = 'conferido'
                elif v0['eh']:
                    s0 = 'eleitor_nao_conferido'
                else:
                    s0 = 'nao_eleitor_da_secao'
                if s0 != s:
                    G['mi_situacao_muda_com_primeiro_numero'] += k
                # conferido estrito
                if v is not None and v['reg'] and v['eh'] and v['conf_estrito']:
                    mi_s['conferido_estrito'] += k
        classes.update(cs)
        mi_sit.update(mi_s)
        assert sum(cs.values()) == nv, (nome_sec, sum(cs.values()), nv)
        # variante sem corte de bloco
        if nblocos_dia > 1:
            ats2, fora2 = atendimentos(dia_ls, cortar_bloco=False)
            cs2 = Counter()
            cs2['X'] += sum(1 for m in fora2 if m == M_VOTO)
            for at in ats2:
                k = sum(1 for m in at if m == M_VOTO)
                if k:
                    cs2[classifica(at)[0]] += k
            if cs2 != cs:
                G['secoes_onde_corte_de_bloco_muda_classe'] += 1
        # A9
        idx_enc = [i for i, (h, m, bi) in enumerate(dia_ls) if m == M_ENC]
        G['a9_linhas_enc'] += len(idx_enc)
        G['a9_linhas_enc_contem'] += sum(1 for h, m, bi in dia_ls if M_ENC in m)
        if not idx_enc:
            G['a9_secoes_sem_enc'] += 1
        else:
            dep = sum(1 for i in idx_votos if i > idx_enc[-1])
            G['a9_votos_depois_do_ultimo_enc'] += dep
            if len(idx_enc) > 1:
                G['a9_secoes_com_mais_de_um_enc'] += 1
                G['a9_votos_depois_do_PRIMEIRO_enc'] += sum(1 for i in idx_votos if i > idx_enc[0])
        njav = sum(1 for h, m, bi in dia_ls if m == M_JAV)
        njav2 = sum(1 for h, m, bi in dia_ls if M_JAV in m)
        G['a9_javotou'] += njav
        G['a9_javotou_contem'] += njav2
        if njav:
            G['a9_javotou_secoes'] += 1
        sec.append({'sec': nome_sec, 'votos': nv, 'B': cs['B'], 'S': cs['S'], 'MI': cs['MI'], 'DG': cs['DG'],
                    'OR': cs['OR'], 'MX': cs['MX'], 'X': cs['X'],
                    'mi_conf': mi_s['conferido'], 'mi_conf_estrito': mi_s['conferido_estrito'],
                    'n_reg': n_reg, 'n_eh': n_eh, 'n_conf': n_conf})

    T = G['votos']
    P = lambda x: '%d (%.4f%%)' % (x, 100.0 * x / T)
    print('== GERAL')
    print('secoes', len(sec), '| secoes com linhas no dia', G['secoes_com_linha_no_dia'],
          '| secoes com 2 blocos com linhas no dia', G['secoes_com_2_blocos_no_dia'],
          '| secoes com horario nao monotono no dia', naomonot,
          '| secoes com 0 voto', sum(1 for s in sec if s['votos'] == 0))
    print('== A1 votos computados (msg exata):', T, '| por "contem":', G['votos_contem'])
    print('== A2 atendimentos no dia:', G['atendimentos'], '| votos fora de qualquer atendimento:',
          G['votos_fora_de_atendimento'], '| atendimentos por n. de votos:', dict(multi_voto_at))
    for c in ['B', 'S', 'MI', 'DG', 'OR', 'MX', 'X']:
        print('   %-3s %s' % (c, P(classes[c])))
    print('   soma', sum(classes.values()), '| manual total (MI+DG+OR+MX)', P(classes['MI'] + classes['DG'] + classes['OR'] + classes['MX']))
    print('   sobreposicoes em atendimentos manuais c/ voto (B, MI, DG, OR) -> votos:',
          {str(k): v for k, v in sorted(sobreposicao.items())})
    print('   votos B que tambem tem linha "ano igual":', G['b_com_ano'],
          '| secoes onde o corte por bloco muda a classe:', G['secoes_onde_corte_de_bloco_muda_classe'])
    print('== A3 DG: %d de %d com "Eleitor foi habilitado" (com voto: %d) | OR: %d de %d (com voto: %d)' % (
        a3['dg_hab'], a3['dg_total'], a3['dg_voto'], a3['or_hab'], a3['or_total'], a3['or_voto']))
    print('== A4 (a) pares registrados:', G['a4_pares'])
    print('   (b) nao eleitores da secao: %d (%.4f%%) | eleitores da secao: %d' % (
        G['a4_nao'], 100.0 * G['a4_nao'] / G['a4_pares'], G['a4_eh']))
    print('   (c) entre eleitores da secao: conferido %d | so "nao corresponde" %d | nem um nem outro %d | conferido (estrito: registro terminado em registrado) %d' % (
        G['a4_conf'], G['a4_so_nc'], G['a4_nem'], G['a4_conf_estrito']))
    print('   (d) secoes sem nenhum conferido:', G['a4_secoes_sem_conferido'],
          '| secoes sem nenhum registrado:', G['a4_secoes_sem_registrado'],
          '| secoes sem nenhum registrado eleitor da secao:', G['a4_secoes_sem_eleitor_da_secao'])
    print('   diag:', {k: v for k, v in G.items() if k.startswith('a4_reg') or k.startswith('a4_nao') or k.startswith('a4_ped')})
    print('   diag maquina:', dict(diag_reg))
    print('   padroes de registro (top 25):')
    for k, v in padroes_reg.most_common(25):
        print('      %6d  %s' % (v, ' > '.join(k)))
    print('== A5 secoes com voto antes do 1o "Mesário N registrado":', G['a5_voto_antes_do_primeiro_registrado'],
          '(votos antes, soma: %d)' % G['a5_votos_antes_(soma)'],
          '| secoes sem nenhuma linha dessas no dia:', G['a5_sem_linha_registrado'],
          '(com voto: %d)' % G['a5_sem_linha_registrado_e_com_voto'])
    print('   variante contando tambem "já registrado": antes', G['a5v_voto_antes_do_primeiro_registrado_ou_ja'],
          '| sem', G['a5v_sem_linha_registrado_ou_ja'])
    if a5_exemplo:
        for caso in ('antes', 'sem'):
            ex = [e for e in a5_exemplo if e[0] == caso]
            if ex:
                e = ex[0]
                print('   exemplo (%s): %s | votos no dia %d | 1o voto %s | 1o registrado %s' % (caso, e[1], e[3], e[4], e[5]))
                for h, m in e[2]:
                    print('        ', h, m)
        # resumo das mensagens em todas essas secoes
        res = Counter()
        for e in a5_exemplo:
            res[tuple(m for h, m in e[2])] += 1
        print('   sequencias de msgs "registro de mesários" antes do 1o voto, em todas essas secoes:')
        for k, v in res.most_common(12):
            print('      %4d  %s' % (v, ' | '.join(k) if k else '(nenhuma)'))
    print('== A6 votos MI por situacao do mesario:')
    for s in ['conferido', 'eleitor_nao_conferido', 'nao_eleitor_da_secao', 'nao_registrado']:
        print('   %-24s %s' % (s, P(mi_sit[s])))
    print('   soma', sum(mi_sit[s] for s in ['conferido', 'eleitor_nao_conferido', 'nao_eleitor_da_secao', 'nao_registrado']),
          '| MI total', classes['MI'], '| conferido estrito', mi_sit['conferido_estrito'],
          '| at. MI com >1 linha', G['mi_at_com_mais_de_uma_linha'], '| com numeros diferentes', G['mi_at_com_numeros_diferentes'],
          '| situacao muda se usar o 1o numero', G['mi_situacao_muda_com_primeiro_numero'])
    den = [s['votos'] for s in sec]
    naoB = [s['votos'] - s['B'] for s in sec]
    naoB_naoMIc = [s['votos'] - s['B'] - s['mi_conf'] for s in sec]
    p1, e1 = ep_razao(naoB, den)
    p2, e2 = ep_razao(naoB_naoMIc, den)
    print('== A7 nao-B: %d = %.4f%% (ep %.4f p.p.) | nao-B e nao MI-conferido: %d = %.4f%% (ep %.4f p.p.) | n secoes %d' % (
        sum(naoB), 100 * p1, 100 * e1, sum(naoB_naoMIc), 100 * p2, 100 * e2, len(den)))
    print('== A8 secoes com "%s": %d | linhas %d' % (M_DH, a8_secoes, G['a8_linhas']))
    print('   datas (da linha do log) top 8:', a8_datas_linha.most_common(8))
    print('   04/10:', a8_datas_linha.get('04/10/2026', 0), '| 25/10:', a8_datas_linha.get('25/10/2026', 0),
          '| n datas distintas', len(a8_datas_linha))
    print('   datas (dentro da msg) top 8:', a8_datas_msg.most_common(8))
    print('   04/10 na msg:', a8_datas_msg.get('04/10/2026', 0), '| 25/10 na msg:', a8_datas_msg.get('25/10/2026', 0))
    for e in a8_exemplos:
        print('     ex:', e)
    print('== A9 votos depois do ultimo "encerramento confirmado" (soma):', G['a9_votos_depois_do_ultimo_enc'],
          '| linhas enc', G['a9_linhas_enc'], '(contem: %d)' % G['a9_linhas_enc_contem'],
          '| secoes sem enc', G['a9_secoes_sem_enc'], '| secoes com >1 enc', G['a9_secoes_com_mais_de_um_enc'],
          '| votos depois do PRIMEIRO enc nessas', G['a9_votos_depois_do_PRIMEIRO_enc'])
    print('   "ja votou": linhas %d (contem: %d) em %d secoes' % (G['a9_javotou'], G['a9_javotou_contem'], G['a9_javotou_secoes']))
    print('== A10 qualquer dia: comeca e termina [SUCESSO]: %d | comeca e NAO termina: %d | com espaco final: %d | contem mas nao comeca: %d | no dia 25/10: suc %d nao %d' % (
        a10['suc'], a10['nao'], a10['com_espaco_final'], a10['contem_mas_nao_comeca'], a10['no_dia_suc'], a10['no_dia_nao']))
    for k, v in a10_naosuc.most_common(10):
        print('     nao-sucesso:', v, repr(k))
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'por_secao.json'), 'w') as f:
        json.dump(sec, f)


if __name__ == '__main__':
    main()
