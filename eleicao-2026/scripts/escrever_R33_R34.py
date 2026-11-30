"""Escreve resultados/ADENDO33_resultados.txt e resultados/ADENDO34_resultados.txt a partir dos JSON de trabalho.

Os números saem direto de TRAB/saida/censo.json, casos.json, fichas.json e r34.json (gerados por
analisar_R33_censo.py e analisar_R34_seguranca.py). O texto em volta é fixo e foi escrito com os resultados à vista.
Uso: python3 -I scripts/escrever_R33_R34.py
"""
import json, os, sys, textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import analisar_R33_mesarios as A
import lib

TRAB = A.TRAB
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARGEM = 4430191


def n(x):
    return f'{int(round(x)):,}'.replace(',', '.')


def d(x, c=2):
    return f'{x:.{c}f}'.replace('.', ',')


def pct(a, b, c=1):
    return d(100 * a / b, c) + '%' if b else 'n/d'


def bloco(s, larg=118, recuo=''):
    out = []
    for par in s.strip('\n').split('\n'):
        if not par.strip():
            out.append('')
            continue
        ind = len(par) - len(par.lstrip(' '))
        marc = par.lstrip(' ')
        sub = ' ' * ind + ('  ' if marc[:2] in ('- ', '* ') else '')
        out.extend(textwrap.wrap(marc, larg, initial_indent=' ' * ind, subsequent_indent=sub, break_long_words=False, break_on_hyphens=False) or [''])
    return '\n'.join(out) + '\n'


def main():
    R = json.load(open(TRAB + '/saida/censo.json'))
    C = json.load(open(TRAB + '/saida/casos.json'))
    F = json.load(open(TRAB + '/saida/fichas.json')) if os.path.exists(TRAB + '/saida/fichas.json') else None
    S = json.load(open(TRAB + '/saida/r34.json'))
    base = lib.carregar(RAIZ + '/dados/secoes2026.json.gz')
    aptos2 = sum(s['2']['apt'] for s in base.values() if '2' in s)
    comp2 = sum(s['2']['comp'] for s in base.values() if '2' in s)
    cob = R['cobertura']
    completo = len(cob['1t']) == 28 and len(cob['2t']) == 28
    cobtxt = ('as 27 UFs e o exterior, nos dois turnos' if completo else
              f"PARCIAL: {len(cob['1t'])} pacotes do 1º turno e {len(cob['2t'])} do 2º (de 28 em cada)")
    M7, M2, M3, M4, M5, M8, M9 = R['descritivo_M7'], R['M2'], R['M3'], R['M4'], R['M5'], R['M8'], R['M9']
    E13, E11, E15, E16, E17 = C['E13_pares_entre_municipios'], C['E11_casos_de_M5'], C['E15_numeros_degenerados'], C['E16_efeito_no_voto'], C['E17_mesa_sem_conferencia_x_voto']
    E12b, E18, E19 = C['E12b_esperado_casado_com_o_tipo_de_erro'], C['E18_distancia_e_velocidade'], C['E19_duplas_com_titulos_em_comum']
    E11s = C.get('E11_mensagens_de_eleitor_impedido_nas_secoes_dos_casos', [])
    tn2 = {'1t': '1º turno', '2t': '2º turno'}
    logs = M7['1t']['logs'] + M7['2t']['logs']

    def cls(tn, c):
        return M2[tn]['por_classe'].get(c, 0)

    def e18linha(a, b):
        for tn in ('1t', '2t'):
            for l in E18[tn]['linhas (entre municipios todas; mesmo municipio so as impossiveis)']:
                if {l['a'], l['b']} == {a, b}:
                    return l
        return None

    citados = [('Bragança e Rio Maria (PA), 1º turno', 'PA|4332|13|344', 'PA|5690|60|50', '780 km e 2 s'),
               ('Limeira e São Paulo (SP), 1º turno', 'SP|66397|66|200', 'SP|71072|255|478', '130 km e 23 s'),
               ('Porto Seguro e Casa Nova (BA), 2º turno', 'BA|38075|122|643', 'BA|34436|66|249', '800 km e 22 s'),
               ('Ribeira do Pombal (BA) e Rio de Janeiro (RJ), 1º turno', 'BA|38334|110|40', 'RJ|60011|229|53', None)]
    t = []
    t.append('ADENDO 33: CHECAGEM DO VÍDEO "O NOVO ESCÂNDALO DO TSE (MESÁRIOS FANTASMAS!)" (RESULTADOS)\n')
    t.append(bloco(f'''
Registro: Adendo 33, commit 26e8b09 (30/11/2026 00:35:06 UTC), antes de abrir qualquer log para este fim. Decisões que o registro não fixava: D1 a D7 em scripts/analisar_R33_mesarios.py e E1 a E19 em scripts/analisar_R33_censo.py, cada uma em commit anterior à conta. E10 em diante foram escritas depois de ver resultado e valem como exploratórias.
Vídeo: Paulo Figueiredo Show, https://www.youtube.com/watch?v=8GxZgXavKXA, sobre o achado do procurador Felipe Gimenez (MS).
Dados: os pacotes "arquivos transmitidos para totalização" do TSE ({cobtxt}), lidos em fluxo, {n(logs)} logs de urna; coordenadas dos locais de votação do TSE; logs inteiros de {n(sum(F['conferencia_site_x_pacote'].values())) if F else 'n/d'} seções pelo site de resultados.
Números: resultados/R33_mesarios_repetidos.json. Nenhum número de título vai para o repositório: seção, hora, contagens e pseudônimo.
Feito por um agente só. Os casos citados foram conferidos por um segundo caminho de dados (o log da seção no site contra o pacote). Depois, dois conferentes independentes refizeram os números principais com código próprio, sem divergência: resultados/conferencia_R33_R35/CONFERENCIA.txt (não cobre os testes de efeito no voto).
A parte de segurança (o que a urna aceita sem conferir e o que isso permite) está em resultados/ADENDO34_resultados.txt.
'''))
    imp1, imp2 = E18['1t'], E18['2t']
    t.append('\nRESUMO\n')
    t.append(bloco(f'''
1. O fato existe. Os casos do vídeo estão nos logs, com as distâncias e os segundos citados. No país, {n(imp1['titulos_impossiveis'])} números de mesário no 1º turno e {n(imp2['titulos_impossiveis'])} no 2º aparecem registrados em dois lugares que uma pessoa não alcançaria (mais de 150 km/h em linha reta); {n(imp1['titulos_impossiveis_ate_de_aviao'])} e {n(imp2['titulos_impossiveis_ate_de_aviao'])} nem de avião.
2. A tese de segurança do vídeo está certa. Cada um desses casos prova que a urna aceitou, de pelo menos um lado, um número que não era de quem digitou. A urna só confere o dígito verificador do número do mesário. A explicação do TSE (erro de digitação) é verdadeira para os casos que deu para abrir e confirma a fragilidade em vez de negá-la.
3. Não há marca de fraude no voto. As seções envolvidas votaram como as vizinhas de prédio, não há log copiado, e a quantidade de coincidências é a que os erros de digitação medidos no próprio log produziriam. O teto, lido tudo a favor da tese, é {d(M8['1t']['pct_da_margem'], 2)}% da margem no 1º turno e {d(M8['2t']['pct_da_margem'], 2)}% no 2º.
'''))
    t.append('\nM1. OS CASOS CITADOS EXISTEM? SIM\n')
    for nome, a, b, video in citados:
        l = e18linha(a, b)
        if l:
            v_ = f'vídeo: {video}' if video else 'citado pelo procurador como 2 minutos; não está no vídeo'
            t.append(bloco(f"  {nome}: {n(l['km'])} km em linha reta, menor diferença {n(l['menor_diferenca_s'])} s ({v_}). Seções {a} e {b}."))
    t.append(bloco('''
  O que o log mostra em cada um (números trocados por rótulos; fichas em R33_mesarios_repetidos.json):
  - Bragança e Rio Maria: em Bragança o número é registrado de manhã e no encerramento e libera 2 eleitores. Em Rio Maria aparece só no encerramento, no lugar do quarto mesário da manhã, cujo número está a 2 erros de tecla dele (um dígito a menos e um a mais, 6 posições deslocadas).
  - Limeira e São Paulo: em Limeira, manhã e encerramento. Em São Paulo, só no encerramento, no lugar de um mesário que é eleitor da seção e teve a digital conferida de manhã, cujo número está a 2 erros de tecla (4 posições).
  - Porto Seguro e Casa Nova: em Porto Seguro o número é de eleitor da seção e a digital bateu com o cadastro. Em Casa Nova aparece só no encerramento, no lugar de um mesário eleitor da seção, com digital conferida de manhã, cujo número está a 2 erros de tecla (4 posições).
  - Ribeira do Pombal e Rio: no Rio o número (emitido na Bahia) é de eleitor da seção, manhã e encerramento. Em Pombal aparece só de manhã; a mesma pessoa usou no encerramento e no 2º turno inteiro um número a 2 erros de tecla (8 posições).
  Nos quatro, um lado é o dono do número e o outro é alguém que errou o próprio número. Não é a mesma pessoa em dois lugares: é o mesmo número digitado em dois lugares.
'''))
    if F:
        cf = F['conferencia_site_x_pacote']
        t.append(bloco(f"  Conferência por segundo caminho: {n(cf.get('iguais', 0))} seções com o extrato do log do site igual ao do pacote, {n(cf.get('diferentes', 0))} diferentes, {n(cf.get('secao_ausente_no_pacote', 0))} ausentes do pacote."))
    t.append('\nE18. A DISTÂNCIA (o ponto do vídeo: uma pessoa não estaria nos dois lugares)\n')
    for tn in ('1t', '2t'):
        r = E18[tn]
        t.append(bloco(f"  {tn2[tn]}: {n(r['titulos_em_locais_diferentes_com_conta'])} números registrados em seções de locais diferentes. Impossíveis para uma pessoa: {n(r['titulos_impossiveis'])} (até de avião: {n(r['titulos_impossiveis_ate_de_aviao'])}). Dando 10 minutos de erro de relógio: {n(r['titulos_impossiveis_com_10_min'])}. Seções envolvidas nos impossíveis: {n(r['secoes_envolvidas_nos_impossiveis'])}, com {n(r['votos_das_secoes_envolvidas_nos_impossiveis'])} votos."))
        t.append(bloco('    Por classe: ' + '; '.join(f'{k}: {v}' for k, v in r['por_classe_e_leitura'].items()) + '.'))
    t.append(bloco('''
  Regra: distância em linha reta entre os dois locais (coordenadas do TSE) dividida pela menor diferença entre presenças do número nas duas seções; impossível acima de 150 km/h com 2 km ou mais; até de avião acima de 900 km/h.
  Leitura: é a contagem dura da tese de segurança. Não mede fraude; mede quantas vezes a urna aceitou com certeza um número que não era de quem digitou. O piso real é muito maior (ver M9 e o Adendo 34): a maioria dos números errados não coincide com o de outro mesário e por isso não aparece aqui.
'''))
    t.append('\nM2. CENSO\n')
    for tn in ('1t', '2t'):
        m = M2[tn]
        t.append(bloco(f"  {tn2[tn]}: {n(m['unidades'])} registros (seção e número), {n(m['titulos_distintos'])} números distintos, {n(m['titulos_repetidos'])} repetidos em 2 ou mais seções: {n(cls(tn, 'mesmo local'))} no mesmo local de votação, {n(cls(tn, 'mesmo municipio, locais diferentes'))} no mesmo município em locais diferentes, {n(cls(tn, 'municipios diferentes, mesma UF'))} entre municípios da mesma UF e {n(cls(tn, 'UFs diferentes'))} entre UFs. Seções com repetição entre municípios: {n(m['secoes_com_repeticao_entre_municipios'])}."))
        pre = m['numeros_de_preenchimento (5 ou mais secoes)']
        if pre:
            t.append(bloco('    Números em 5 ou mais seções: ' + '; '.join(f"{p['secoes']} seções em {p['municipios']} município(s)" for p in pre) + '.'))
    t.append(bloco('''
  A repetição no mesmo local é, na maior parte, gente de verdade que atende duas salas do mesmo prédio. O que interessa à alegação é a repetição entre locais.
'''))
    t.append('\nE13. OS PARES ENTRE MUNICÍPIOS, UM A UM (exploratório)\n')
    for tn in ('1t', '2t'):
        e = E13[tn]
        t.append(bloco(f"  {tn2[tn]}: {n(e['pares'])} pares. " + '; '.join(f'{k[2:]}: {v}' for k, v in e['por_tipo'].items()) + f". Votos das seções do lado avulso ou errado: {n(e['votos_das_secoes_do_lado_avulso_ou_errado'])}; eleitores liberados por esse lado: {n(e['liberacoes_pelo_lado_avulso_ou_errado'])}."))
    t.append(bloco('''
  Tipos: erro de tecla identificado = na mesa da seção há outro número a até 2 erros de tecla, nunca registrado na mesma fase; mesma zona eleitoral = municípios vizinhos atendidos pelo mesmo cartório; da casa = eleitor da seção ou registrado em 3 fases ou mais nos dois turnos; avulso = 1 ou 2 fases.
  Nos pares "um lado da casa, o outro avulso" que abri, o dono está comprovado numa cidade (em vários, com a digital conferida) e, na outra, o número aparece uma vez de manhã no lugar de alguém que depois se registra com um número completamente diferente. Não é erro de tecla; é número lido do lugar errado (lista, documento). O log não diz qual.
  O par "os dois avulsos" do 1º turno (uma seção do RJ e uma de SP) é um número com a sequência toda em zeros (E15).
  Um par fica sem explicação pelo log: o mesmo número em 3 fases numa seção e nas 4 fases dos dois turnos na outra, em municípios diferentes do RJ, a 114 km e 27 s. Na primeira seção o número some no 2º turno e entra outro, sem parentesco de digitação.
'''))
    t.append('\nM3. OS SEGUNDOS SÃO ANORMAIS? NÃO, MAS ESTA NÃO ERA A PERGUNTA DO VÍDEO\n')
    for tn in ('1t', '2t'):
        m = M3[tn]
        s = m.get('secundaria_E10_menor_diferenca_entre_quaisquer_registros', {})
        a30 = m.get('ate_30s', {}); s30 = s.get('ate_30s', {})
        t.append(bloco(f"  {tn2[tn]}: {m.get('pares_observados (titulo em exatamente 2 secoes, municipios diferentes, mesma UF)')} pares. Registrado (primeiro registro do dia): {a30.get('observado')} pares a até 30 s, sorteio {d(100 * a30.get('parcela_do_sorteio', 0), 1)}%: {m.get('leitura')}. Pela menor diferença entre quaisquer registros (E10): {s30.get('observado')} pares a até 30 s, sorteio {d(100 * s30.get('parcela_do_sorteio', 0), 1)}%, binomial {d(s30.get('binomial_P(X>=x)', 0), 2)}: {s.get('leitura')}."))
    t.append(bloco('''
  Toda seção registra os mesários de novo logo depois das 17h, então dois registros de encerramento sorteados ao acaso caem a menos de 30 s um do outro em 10% a 20% das vezes. Os segundos não são suspeitos. O vídeo usa os segundos para outra coisa (provar que não é a mesma pessoa, dada a distância), e nisso tem razão: ver E18.
'''))
    t.append('\nM4 e E19. LOG COPIADO OU FABRICADO? SEM SINAL\n')
    for tn in ('1t', '2t'):
        m = M4[tn]; s = m.get('S', {}); e = E19[tn]
        t.append(bloco(f"  {tn2[tn]}: {m.get('pares_de_secoes_entre_municipios')} duplas de seções entre municípios, {m.get('n_pares_com_2_ou_mais')} com 2 ou mais números em comum. Medida S (maior fração dos instantes de voto que coincidem sob um mesmo deslocamento): máximo {d(s.get('maximo_observado', 0), 3)}, régua de pares ao acaso p99 {d(s.get('regua_p99', 0), 3)}; limiar de sinal 0,5. {m.get('leitura')}. Em locais diferentes de qualquer classe (E19): {len(e['duplas_com_2_ou_mais'])} duplas com 2 ou mais números em comum, S máximo {d(e['maior_S'] or 0, 3)}."))
    imp19 = [l for tn in ('1t', '2t') for l in E19[tn]['duplas_com_2_ou_mais'] if l['km'] and l['km'] >= 2 and (l['menor_diferenca_s'] <= 0 or l['km'] / (l['menor_diferenca_s'] / 3600.0) > 150)]
    t.append(bloco(f'''
  As duplas com muitos números em comum são quase todas do mesmo município, com as duas mesas inteiras registradas nas duas urnas com horas de intervalo (compatível com a mesma equipe atendendo dois lugares). {len(imp19)} são impossíveis pela distância ({'; '.join(f"{l['a']} e {l['b']}, {l['titulos_em_comum']} números, {d(l['km'], 0)} km em {n(l['menor_diferenca_s'])} s" for l in imp19)}): numa seção a mesa se registrou com os números da mesa de outra, na mesma hora em que os donos se registravam na seção certa. Em nenhuma dupla os votos de uma urna repetem os da outra.
'''))
    t.append('\nM5 e E11. QUEM É QUEM\n')
    for tn in ('1t', '2t'):
        m = M5[tn]; e = E11[tn]
        cond = '; '.join(f"{k.replace('nao', 'não')}: {v}" for k, v in m['pares_entre_municipios_por_condicao'].items())
        lei = '; '.join(f"{k[3:]}: {v}" for k, v in sorted(e['por_leitura'].items())) or 'nenhum'
        t.append(bloco(f"  {tn2[tn]}: pares entre municípios pela condição dos dois lados: {cond}. Mesmo número como eleitor de duas seções: {m['n_sinal_duro']} ({m['leitura']} pela letra). Abertos um a um (E11): {lei}."))
    comimp = sum(1 for o in E11s if any(isinstance(v, dict) and any('convocado' in k for k in v) for v in o['secoes'].values()))
    n_a = sum(v for tn in ('1t', '2t') for k, v in E11[tn]['por_leitura'].items() if k.startswith('a'))
    n_c = sum(v for tn in ('1t', '2t') for k, v in E11[tn]['por_leitura'].items() if k.startswith('c'))
    t.append(bloco(f'''
  O critério de sinal duro supunha que um título só está no cadastro de uma urna. Os próprios casos mostram que não é assim: em {n_a} dos {len(E11s)} a digital bateu com o cadastro NAS DUAS seções, ou seja, as duas urnas têm a mesma pessoa no cadastro e a pessoa esteve nas duas. Os outros são compatíveis com uma pessoa só (mesmo município, registros separados no tempo); não explicados: {n_c}. A urna de origem continua com o eleitor que foi deslocado, marcado como impedido: em {comimp} dos {len(E11s)} casos o log de uma das duas seções traz no dia "Eleitor impedido - eleitor convocado pela Justiça Eleitoral" (mesário habilitado a votar em outra seção). Todos os casos são dentro de um município. Leio como explicado pelo próprio log; o sinal pela letra fica registrado.
'''))
    m6 = R['M6'].get('todas', {})
    t.append('\nM6, E16 e E17. TOCA O VOTO? SEM SINAL\n')
    if 'mudanca_da_fatia_de_Lula_pontos' in m6:
        x = m6['mudanca_da_fatia_de_Lula_pontos']
        t.append(bloco(f"  M6 (registrado): {m6['secoes_tratadas']} seções com repetição entre municípios contra {n(m6['secoes_de_controle'])} vizinhas do mesmo local. Mudança da fatia de Lula entre os turnos: {d(x['diferenca'], 2)} ponto (erro-padrão {d(x['ep'], 2)}; efeito mínimo detectável {d(x['emd_2,8ep'], 2)}). {m6.get('leitura')}."))
    for nome, e in E16.items():
        if 'mudanca_da_fatia_de_Lula_pontos' in e:
            a_, b_ = e['mudanca_da_fatia_de_Lula_pontos'], e['fatia_de_Lula_no_2t_pontos']
            c_ = e['comparecimento_no_2t_pontos']
            t.append(bloco(f"  E16, {nome}: {n(e['secoes_tratadas'])} seções tratadas. Mudança da fatia de Lula {d(a_['diferenca'], 2)} (ep {d(a_['ep'], 2)}): {a_['leitura']}. Nível no 2º turno {d(b_['diferenca'], 2)} (ep {d(b_['ep'], 2)}): {b_['leitura']}. Comparecimento no 2º turno {d(c_['diferenca'], 2)} (ep {d(c_['ep'], 2)}): {c_['leitura']}."))
    if 'fatia_de_Lula_no_2t_pontos' in E17:
        a_, c_ = E17['fatia_de_Lula_no_2t_pontos'], E17['comparecimento_no_2t_pontos']
        t.append(bloco(f"  E17, mesa sem nenhum membro conferido: {n(E17['sem_nenhum_membro_conferido_no_total'])} de {n(E17['secoes_no_total'])} seções do 2º turno ({pct(E17['sem_nenhum_membro_conferido_no_total'], E17['secoes_no_total'])}). Contra as vizinhas de prédio com algum membro conferido: fatia de Lula {d(a_['diferenca'], 2)} ponto (ep {d(a_['ep'], 3)}), comparecimento {d(c_['diferenca'], 2)} (ep {d(c_['ep'], 3)}). A hipótese de voto lançado pela mesa previa mais comparecimento e mais Lula; o comparecimento é menor e a fatia é igual."))
    t.append('\nM8. TETO, LIDO TUDO A FAVOR DA TESE\n')
    for tn in ('1t', '2t'):
        m = M8[tn]
        t.append(bloco(f"  {tn2[tn]}: comparecimento somado das seções com repetição entre municípios {n(m['comparecimento_das_secoes_com_repeticao_entre_municipios'])} votos ({d(m['pct_da_margem'], 2)}% da margem de {n(MARGEM)}); eleitores liberados por número repetido entre municípios {n(m['eleitores_liberados_por_titulo_repetido_entre_municipios'])}."))
    t.append('\nM9 e E14. A EXPLICAÇÃO DO TSE (ERRO DE DIGITAÇÃO) SE SUSTENTA?\n')
    for tn in ('1t', '2t'):
        m = M9.get(tn, {}); aj = m.get('regra_ajustada_E10_exploratoria', {}); e = E12b.get(tn, {})
        t.append(bloco(f"  {tn2[tn]}: pela regra registrada (posições diferentes, só contra o outro turno): {m.get('pares_explicados (dono + erro identificado)')} de {m.get('pares_em_que_a_conta_e_possivel')} pares explicados: {m.get('leitura')}. Pela regra ajustada depois de ver o primeiro caso (até 2 erros de tecla, qualquer fase dos dois turnos; exploratória): {aj.get('pares_com_erro_de_tecla_identificado_em_um_lado')} de {aj.get('pares')}. Erros de tecla identificados no turno: {n(e.get('erros_de_tecla_identificados', 0))}; pelo acaso, {d(e.get('esperado_entre_municipios', 0), 1)} cairiam no número de um mesário de outro município; observados {e.get('observado_entre_municipios')} (Poisson {d(e.get('poisson_P(X>=observado)') or 0, 2)})."))
    pl = M9.get('regra_ajustada_E10_exploratoria', {})
    t.append(bloco(f'''
  Pela letra do registro, a leitura de M9 é a que está acima em cada turno. Não a adoto, e o motivo é verificável nos casos: a regra registrada conta posições diferentes e só olha o outro turno; nos casos reais o erro é de 2 teclas (um dígito a menos e um a mais), que desloca várias posições, e a prova está no mesmo dia. A regra ajustada é pós-resultado e vale como exploratória; é ela que descreve o que os logs mostram. Falso positivo da regra ajustada no placebo: {d(100 * (pl.get('falso_positivo_do_placebo') or 0), 3)}%.
  A primeira conta do acaso (E12, vizinhos sorteados por igual) dava {d(C['E12_M9b_por_classe']['1t']['esperado_entre_municipios'], 0)} e {d(C['E12_M9b_por_classe']['2t']['esperado_entre_municipios'], 0)} coincidências esperadas entre municípios, bem mais que as observadas; abrindo os pares vi que o erro real tem forma própria e refiz a conta (E14). As duas ficam no JSON.
  A conta do acaso (E14) usa a forma real dos erros: {d(100 * E12b.get('parcela_dos_erros_que_comecam_na_posicao_2', 0), 0)}% começam no segundo dígito. O número de coincidências observado está dentro do que os erros de digitação medidos produziriam. A explicação do TSE se sustenta para os pares com erro identificado; os demais (mesma zona, número lido do lugar errado, sequência em zeros) são outros mecanismos, todos de digitação de número que não é de quem digita.
'''))
    t.append('\nE15. A URNA ACEITA UM "TÍTULO" COM A SEQUÊNCIA TODA EM ZEROS\n')
    for tn in ('1t', '2t'):
        e = E15[tn]
        t.append(bloco(f"  {tn2[tn]}: {e['unidades']} registros de mesário com número de sequência zero ou até 2 dígitos distintos; esses registros liberaram {e['liberacoes']} eleitores."))
    t.append('\nM7. A SUPERFÍCIE SEM CONFERÊNCIA (descritivo; desenvolvido no Adendo 34)\n')
    for tn in ('1t', '2t'):
        m = M7[tn]
        t.append(bloco(f"  {tn2[tn]}: {n(m['unidades'])} registros; {pct(m['es_nao'], m['unidades'])} não são de eleitor da seção (a urna não tem com que comparar a digital). Dos {n(m['es_sim'])} que são, a digital bateu em {pct(m['es_sim_conf_bateu'], m['es_sim'])} e não bateu em {pct(m['es_sim_conf_nao_bateu'], m['es_sim'])} (o registro segue do mesmo jeito). Título inválido digitado (dígito verificador recusado): {n(m['titulo_invalido_digitado'])} vezes."))
    t.append('\nO QUE O VÍDEO ACERTA E O QUE NÃO SE SUSTENTA\n')
    t.append(bloco(f'''
  Acerta:
  - O fato: o mesmo número em cidades a centenas de km, com segundos de diferença. Está nos logs públicos.
  - A tese de segurança: a urna aceita como mesário um número que não é de quem digita, e não tem como saber.
  - A crítica à resposta do TSE: o "Fato ou Boato" explicou como poderia acontecer e não mostrou o que aconteceu em cada município. Com os logs públicos dava para mostrar, como está feito acima.
  - A pesquisa: AtlasIntel/Bloomberg de 13/11/2026, 42,2% dizem que houve fraude. Falta dizer que a Quaest de 08/11 mediu 61% "limpas e justas" e 30% "fraudadas".
  - Os testes públicos de segurança de 2012 e 2017 (equipe de Diego Aranha) existiram e acharam o que o vídeo diz.
  Não se sustenta:
  - "Mesários fantasmas": nos casos abertos há gente de verdade dos dois lados. O lado errado registra digital, libera eleitor e, em outra fase, aparece com o número certo.
  - "100 milhões": 42,2% dos {n(aptos2)} eleitores aptos são {n(0.422 * aptos2)}; e a pesquisa mede opinião, não fato.
  - A passagem de "o sistema aceita isso" para "a eleição foi fraudada": as seções envolvidas não diferem das vizinhas e somam {d(M8['2t']['pct_da_margem'], 2)}% da margem no 2º turno.
'''))
    t.append('\nDESVIOS DO REGISTRO\n')
    t.append(bloco('''
  - D5: o registro dizia um fluxo por vez; usei até 12, e 13 na última hora (o limite do servidor é por conexão), com SP e MG em fatias.
  - M1 passou a usar a menor diferença entre quaisquer registros (E10), porque os 2 segundos do vídeo são entre os registros do encerramento.
  - M9: regra ajustada (E10) e conta do acaso casada com o tipo de erro (E14), pós-resultado.
  - E11 a E19: contas acrescentadas depois de ver parciais, cada uma com a regra em commit anterior à conta. E18 nasceu da observação do Léo de que o ponto do vídeo é a distância.
  - M5: sinal duro pela letra, lido como explicado depois de abrir os casos.
'''))
    t.append('\nLIMITES\n')
    t.append(bloco('''
  - O log sai do mesmo programa que conta os votos. Um programa adulterado na origem escreveria o log que quisesse; este teste não enxerga isso.
  - Quem esteve em cada mesa só os cadernos, as atas, a lista de convocados e as digitais gravadas dizem. Ficam com os cartórios e o TSE.
  - Número errado que não coincide com o de outro mesário não aparece no censo de repetidos; a regra de erro de tecla só pega os casos em que o número certo também foi registrado na mesma mesa.
  - Hora de urna pode estar errada; por isso a conta de distância é dada também com 10 minutos de tolerância.
'''))
    with open(RAIZ + '/resultados/ADENDO33_resultados.txt', 'w') as f:
        f.write(''.join(t).replace('municipios', 'municípios').replace('municipio', 'município'))

    # ------------------------------------------------------------------ Adendo 34
    Am, P = S['amostra'], S['pais']
    s2s = S.get('s2site', {})
    q = Am['S7_quadro_por_canal']
    s2, s3, s8 = P['S2_urna_vota_sem_mesario_registrado'], P['S3a_quem_autoriza_a_liberacao_manual'], P['S8_marca_de_abuso']
    g4 = P.get('G4a_digital_do_mesario_eleitor_da_secao_nos_dois_turnos', {})

    def qq(c):
        return q[c]['parcela_dos_votos_pct']

    sem_bio = qq('S') + qq('MI') + qq('DG') + qq('OR') + qq('MX')
    conferido = qq('MI por mesário conferido')
    u = []
    u.append('ADENDO 34: FALHAS DE CONTROLE EM VOLTA DA MESA, CONSEQUÊNCIAS E FALHAS INFERIDAS (RESULTADOS)\n')
    u.append(bloco(f'''
Registro: Adendo 34, commit 0b861db (30/11/2026 05:45:35 UTC), antes de rodar. Decisões F1 a F6 e G1 a G5 em scripts/analisar_R34_seguranca.py, em commit anterior à conta (G5, a do encerramento, foi escrita depois de uma primeira rodada à mão e está marcada assim).
Origem: o vídeo checado no Adendo 33 sustenta que a urna é frágil por aceitar o mesmo número de mesário em seções a centenas de km. Aqui a pergunta é de auditoria: o que a urna confere, o que aceita sem conferir, o que isso permite passar, e que marca um abuso deixaria. É detecção. Não há aqui modo de explorar nada.
Dados: extrato nacional dos logs do Adendo 33 ({cobtxt}) e amostra aleatória de {Am['logs_lidos']} seções do 2º turno (reproducao/R34_amostra_400_secoes_2t.txt, semente 20261130), log inteiro, {n(Am['votos_no_log'])} votos; os votos lidos no log batem com o comparecimento oficial em todas ({n(Am['comparecimento_na_base'])}).
Feito por um agente só. As parcelas por canal são comparadas com as do Adendo 24, que teve conferente. Depois, dois conferentes independentes refizeram os números principais com código próprio, sem divergência: resultados/conferencia_R33_R35/CONFERENCIA.txt (não cobre S8).
'''))
    u.append('\nRESUMO\n')
    u.append(bloco(f'''
A urna confere bem uma coisa: a digital do eleitor contra o cadastro da seção. {d(qq('B'), 1)}% dos votos do 2º turno entram assim. Tudo o que fica fora disso depende de quem está na mesa, e a urna não confere quem está na mesa. O registro de mesário é opcional, aceita qualquer número com dígito verificador válido, e a digital pedida ao mesário para liberar um eleitor não barra nada: se não for de ninguém, a urna grava e libera. São {d(sem_bio, 1)}% dos votos ({n(sem_bio / 100 * comp2)}; a margem foi de {n(MARGEM)}) sem a biometria do eleitor, e só {d(conferido, 2)} ponto percentual desses {d(sem_bio, 1)} foi autorizado por alguém que a urna conferiu.
Isso é o tamanho da porta, não a medida de quem passou por ela. Os testes de abuso (S8 aqui; E16 e E17 no Adendo 33; Adendos 24, 27 e 28) não acham marca: as liberações sem conferência não trazem mais voto nem mais comparecimento que as conferidas. O que segura essa porta está fora da urna (caderno assinado, fiscais, o próprio eleitor, a conferência posterior das digitais) e nada disso é público.
'''))
    u.append('\nCOMO A URNA DECIDE QUEM VOTA (lido nos logs)\n')
    u.append(bloco('''
  1. O mesário digita o título ou o CPF do eleitor.
  2. Eleitor com biometria: a urna compara a digital com o cadastro, até 4 tentativas. Se bate, vota.
  3. Se não bate nas 4: "habilitação manual". O mesário digita um dado pessoal do eleitor (o ano de nascimento); se confere, a urna pede a digital do mesário, compara com as dos mesários registrados e habilita o eleitor.
  4. Eleitor sem biometria cadastrada: título e ano de nascimento, e vota. Não há digital de ninguém.
  Antes de tudo isso, a urna pergunta se haverá registro de mesários; e pede o registro de novo no encerramento.
'''))
    u.append('\nFALHAS CONFIRMADAS NOS LOGS\n')
    m1, m2 = M7['1t'], M7['2t']
    i1, i2 = E18['1t'], E18['2t']
    e1, e2 = E12b.get('1t', {}), E12b.get('2t', {})
    u.append(bloco(f'''
  S1. O número do mesário só passa pelo dígito verificador.
  - {pct(m1['es_nao'], m1['unidades'])} dos registros do 1º turno e {pct(m2['es_nao'], m2['unidades'])} do 2º são de números que não estão no cadastro da seção: a urna guarda a digital e não compara com nada.
  - Quando o número é de eleitor da seção, a digital não bate em {pct(m1['es_sim_conf_nao_bateu'], m1['es_sim'])} (1º turno) e {pct(m2['es_sim_conf_nao_bateu'], m2['es_sim'])} (2º) das vezes, e o registro segue.
  - Números que com certeza não eram de quem digitou: {n(i1['titulos_impossiveis'])} e {n(i2['titulos_impossiveis'])} fisicamente impossíveis (E18); {n(e1.get('erros_de_tecla_identificados', 0))} e {n(e2.get('erros_de_tecla_identificados', 0))} erros de tecla em que o número certo aparece na mesma mesa (E14); {E15['1t']['unidades']} e {E15['2t']['unidades']} com a sequência em zeros (E15).
  - {pct(E17['sem_nenhum_membro_conferido_no_total'], E17['secoes_no_total'])} das seções do 2º turno não têm nenhum mesário conferido por digital.
'''))
    if g4:
        u.append(bloco(f"  - A digital que não bate é mais da pessoa que do dia: entre os mesários eleitores da seção presentes nos dois turnos, quem não bateu no 1º não bate no 2º em {d(100 * g4['taxa_de_nao_bater_no_2t_entre_os_que_nao_bateram_no_1t'], 0)}% das vezes; quem bateu no 1º não bate no 2º em {d(100 * g4['taxa_de_nao_bater_no_2t_entre_os_que_bateram_no_1t'], 0)}%."))
    u.append(bloco(f'''
  S2. O registro de mesários é opcional. {s2['1t']['leitura'].split(' (')[0]}.
  - A urna pergunta "ocorrerá registro de mesários?"; o operador pode cancelar e ela abre a votação do mesmo jeito (sequência "Operador cancelou o registro de mesários", "Operador encerrou ciclo de registro de mesários", "Urna pronta para receber votos"). Conferido no log inteiro: {s2s.get('conferidas_com_voto_e_sem_registro_antes', 'n/d')} de {len(s2s.get('secoes', []))} seções abertas pelo site tinham voto e nenhum mesário registrado antes do primeiro voto; {s2s.get('sem_nenhum_registro_no_dia', 'n/d')} sem nenhum registro no dia inteiro.
  - 1º turno: {n(s2['1t']['secoes_com_voto_antes_do_primeiro_registro'])} seções com voto antes do primeiro registro de mesário ({n(s2['1t']['votos_antes_do_primeiro_registro'])} votos antes de qualquer registro) e {n(s2['1t']['secoes_com_20_votos_ou_mais_sem_mesario_registrado'])} seções com 20 votos ou mais e nenhum mesário registrado no dia inteiro ({n(s2['1t']['votos_nessas_secoes'])} votos), de {n(s2['1t']['secoes_com_20_votos_ou_mais'])}.
  - 2º turno: {n(s2['2t']['secoes_com_voto_antes_do_primeiro_registro'])} seções ({n(s2['2t']['votos_antes_do_primeiro_registro'])} votos) e {n(s2['2t']['secoes_com_20_votos_ou_mais_sem_mesario_registrado'])} seções sem nenhum registro ({n(s2['2t']['votos_nessas_secoes'])} votos), de {n(s2['2t']['secoes_com_20_votos_ou_mais'])}.
'''))
    dg, orf = Am['S3b_digital_gravada_ou_nova_termina_em_habilitacao'].get('DG habilitado=True', 0), Am['S3b_digital_gravada_ou_nova_termina_em_habilitacao'].get('OR habilitado=True', 0)
    dgn, orn = Am['S3b_digital_gravada_ou_nova_termina_em_habilitacao'].get('DG habilitado=False', 0), Am['S3b_digital_gravada_ou_nova_termina_em_habilitacao'].get('OR habilitado=False', 0)
    u.append(bloco(f'''
  S3. A digital do mesário não barra a liberação manual. {Am['S3b_leitura'].split(':')[0]}.
  - Quando a digital apresentada não é de nenhum mesário registrado, a urna escreve "Não encontrou digital coletada em nenhum dos arquivos, vai salvar a digital em novo arquivo" e em seguida "Eleitor foi habilitado". Na amostra: {n(orf)} de {n(orf + orn)} vezes. Na vez seguinte o mesmo dedo "bate com uma digital gravada após o registro inicial de mesário. Não é possível associar a habilitação a um mesário", e o eleitor é habilitado: {n(dg)} de {n(dg + dgn)}.
  - No país, das liberações atribuídas a um mesário (2º turno, {n(s3['2t']['liberacoes_atribuidas_a_mesario'])}):
'''))
    for g, v in s3['2t']['por_situacao_do_numero'].items():
        if v['liberacoes']:
            u.append(bloco(f"      {d(v['pct'], 1)}%  {g}"))
    ms = Am['S4_tentativas_erradas_antes_da_habilitacao (6 = 6 ou mais)']
    tm = sum(ms['manual'].values()); ts_ = sum(ms['S'].values())
    u.append(bloco(f'''
  S4. O dado pessoal (ano de nascimento) admite repetição. {Am['S4_leitura']}.
  - Na amostra, {pct(ms['manual'].get('0', 0), tm)} das liberações manuais e {pct(ms['S'].get('0', 0), ts_)} das entradas sem biometria acertam de primeira. O máximo visto antes de uma habilitação foi de {Am['S4_maximo_de_tentativas_erradas_com_habilitacao']} tentativas erradas; {Am['S4_habilitacoes_depois_de_5_ou_mais_erradas']} habilitação depois de 5 ou mais. Não vi bloqueio por excesso de tentativas. É raro, mas o limite não existe ou não aparece.
  S5. O eleitor sem biometria cadastrada entra com título (ou CPF) e ano de nascimento digitados pelo mesário. Em {n(q['S']['votos_na_amostra'])} entradas desse tipo na amostra, nenhum pedido de digital de mesário.
  S6. Suspensão do eleitor pelo mesário: {Am['S6_suspensao'].get('atendimentos com suspensão', 0)} em {n(Am['votos_no_log'])} votos, com {sum(Am['S6_votos_nulos_atribuidos_por_suspensao'].values())} voto nulo atribuído para presidente. Existe, é raro, e só anula.
'''))
    u.append('\nS7. POR ONDE ENTRARAM OS VOTOS DO 2º TURNO E QUEM AUTORIZOU (amostra; projeção com intervalo de 95%)\n')
    rot = [('B', 'biometria do próprio eleitor'), ('S', 'sem biometria cadastrada: título e ano de nascimento'),
           ('MI por mesário conferido', 'liberação manual por mesário conferido'),
           ('MI por eleitor da seção com digital não conferida', 'liberação manual por mesário eleitor da seção, digital não conferida'),
           ('MI por número que não é de eleitor da seção', 'liberação manual por número sem conferência nenhuma'),
           ('DG', 'liberação manual por digital gravada no dia, sem mesário'), ('OR', 'liberação manual por digital nova, de ninguém registrado')]
    for c, nome in rot:
        v = q[c]
        u.append(f"  {d(v['parcela_dos_votos_pct'], 2):>6}%  {n(v['projecao_no_pais']):>12}  ({n(v['intervalo_95'][0])} a {n(v['intervalo_95'][1])})  {nome}\n")
    cmp_ = Am['comparacao_com_o_Adendo_24']
    div = [f"{c} {d(100 * v['diferenca_relativa'], 0)}%" for c, v in cmp_.items() if abs(v['diferenca_relativa']) > 0.20]
    u.append(bloco(f'''
  Sem a biometria do eleitor: {d(sem_bio, 1)}% ({n(sem_bio / 100 * comp2)} votos). Autorizados por alguém que a urna conferiu: {d(conferido, 2)}% ({n(q['MI por mesário conferido']['projecao_no_pais'])}). Pela palavra de quem está na mesa, sem identidade conferida pela máquina: {d(sem_bio - conferido, 1)}% ({n((sem_bio - conferido) / 100 * comp2)}), {d((sem_bio - conferido) / 100 * comp2 / MARGEM, 1)} vezes a margem.
  Conferência com o Adendo 24 (amostra de 3.897 seções em locais inteiros): B {d(cmp_['B']['amostra_pct'], 1)} contra {d(cmp_['B']['adendo24_pct'], 1)}; S {d(cmp_['S']['amostra_pct'], 1)} contra {d(cmp_['S']['adendo24_pct'], 1)}; MI {d(cmp_['MI']['amostra_pct'], 1)} contra {d(cmp_['MI']['adendo24_pct'], 1)}; DG {d(cmp_['DG']['amostra_pct'], 2)} contra {d(cmp_['DG']['adendo24_pct'], 2)}; OR {d(cmp_['OR']['amostra_pct'], 2)} contra {d(cmp_['OR']['adendo24_pct'], 2)}. Divergência acima de 20%: {', '.join(div) if div else 'nenhuma'}. A amostra antiga não era aleatória (locais inteiros de poucas cidades); para parcela nacional vale esta.
'''))
    u.append('\nCONSEQUÊNCIAS PARA O PROCESSO\n')
    u.append(bloco(f'''
  1. O log não prova quem operou a urna. O número registrado pode ser de outra pessoa, pode não ser de ninguém, e pode não haver registro. Qualquer apuração posterior de responsabilidade por seção começa sem saber quem estava na mesa.
  2. A urna não garante a presença do eleitor em {d(sem_bio, 1)}% dos votos. Nesses, o que a máquina tem é um título e um ano de nascimento digitados pela mesa e, em parte, uma digital que não precisa ser de ninguém. A garantia de que o eleitor esteve lá está fora da urna.
  3. O que fica fora da urna não é auditável pelo público: caderno de votação assinado, ata da seção, lista de convocados, e os arquivos de digitais (dos mesários e das "novas") que a urna grava e manda ao tribunal. O TSE citou esses meios ao responder ao vídeo e, até onde achei, não publicou a conferência.
  4. O sistema não avisa. Milhares de números errados por turno, seções abrindo sem mesa registrada e liberações por digital de ninguém não geram nenhum alerta visível nos dados públicos. O controle é só de registro, para conferência posterior, e a conferência posterior não aparece.
  5. Para a pergunta da fraude: a falha é condição necessária de um tipo de fraude (voto lançado pela mesa em nome de quem faltou), não é a fraude. Ela exigiria mesa conivente, eleitor ausente e caderno assinado por outro, seção por seção. A marca que deixaria é medida abaixo.
'''))
    u.append('\nS8. A MARCA DE ABUSO: ' + s8['votos_de_Lula_por_100_aptos']['leitura'] + '\n')
    a_, c_, f_ = s8['votos_de_Lula_por_100_aptos'], s8['comparecimento_por_100_aptos'], s8['votos_de_Flavio_por_100_aptos']
    u.append(bloco(f'''
  Se a liberação por mesário não conferido fosse usada para lançar voto de quem faltou, cada liberação a mais desse tipo traria perto de 1 voto e 1 comparecimento a mais; a liberação por mesário conferido serve de controle. Em {n(a_['n'])} seções de {n(a_['locais'])} locais, entre os turnos:
  - votos de Lula por liberação não conferida a mais, além do que rende uma conferida: {d(a_['diferenca_da_nao_conferida'], 4)} (erro-padrão {d(a_['ep'], 4)}; efeito mínimo detectável {d(a_['emd_2,8ep'], 3)}). {a_['leitura']}.
  - comparecimento: {d(c_['diferenca_da_nao_conferida'], 4)} (ep {d(c_['ep'], 4)}). {c_['leitura']}.
  - espelho, votos de Flávio: {d(f_['diferenca_da_nao_conferida'], 4)} (ep {d(f_['ep'], 4)}).
  - uma liberação conferida a mais vem com {d(c_['por_liberacao_conferida'], 3)} de comparecimento a mais: liberação manual troca de canal um eleitor que já ia votar, não acrescenta eleitor.
  O teste enxergaria abuso em menos de 1% das liberações não conferidas. Limite: usa a variação entre os turnos; um abuso igual nos dois turnos na mesma seção não aparece aqui e é coberto pelo teste de nível (E17 do Adendo 33: seções com mesa sem nenhum conferido têm comparecimento menor, não maior, e a mesma fatia de Lula).
  Testes anteriores na mesma direção: Adendo 24 (digitais novas contra o voto da seção, sem sinal); Adendos 27 e 28 (voto lançado pela mesa, teto de 15% da margem).
'''))
    u.append('\nS9. FALHAS INFERIDAS PELO MESMO DESENHO\n')
    comimp = sum(1 for o in E11s if any(isinstance(v, dict) and any('convocado' in k for k in v) for v in o['secoes'].values()))
    enc = Am.get('S9_encerramento', {})
    u.append(bloco(f'''
  O desenho que os logs revelam: a urna, sem rede, confere a forma do dado (dígito verificador, ano de nascimento) e o que está no cadastro da própria seção; o resto ela registra para conferência posterior. Onde mais isso vale:
  - CONFIRMADA. Encerramento: para encerrar, a urna pede um número de título. Na amostra, {enc.get('por_mesario_conferido', 'n/d')} de {enc.get('total', 'n/d')} encerramentos foram por mesário conferido e {enc.get('nao_registrado', 'n/d')} por número que nem era de mesário registrado na seção. No encerramento aparecem também os números de preenchimento: um mesmo número em 10 seções de 10 locais da mesma zona de São Paulo, entre 17:01 e 17:12.
  - CONFIRMADA. Eleitor em dois cadastros: a urna de origem mantém o eleitor deslocado (mesário habilitado a votar em outra seção, voto em trânsito) e o barra por uma marca de impedimento. Vi {sum(len(E11[tn]['casos']) for tn in ('1t', '2t'))} mesários que são eleitores de duas seções no mesmo turno; em {comimp} deles o log de uma das seções traz a mensagem de impedimento no dia (o log não diz de qual eleitor). Se a marca falhasse, o mesmo eleitor estaria apto em duas urnas. Não testável para o eleitor comum: o log não grava o título de quem vota. Quem tem a prova: TSE (cadastro e lista de impedimentos por seção).
  - NÃO TESTÁVEL. A conferência posterior das digitais dos mesários. Inferência: se fosse feita de rotina, os milhares de números errados por turno seriam conhecidos e a resposta ao vídeo viria com eles. Quem tem a prova: TSE e TREs (arquivos de digitais das urnas).
  - NÃO TESTÁVEL. Lista de convocados contra o log: comparar o número registrado com o mesário nomeado para a seção pegaria todos os casos do Adendo 33. Quem tem a lista: cartórios eleitorais.
  - NÃO TESTÁVEL. Caderno de votação contra o comparecimento da urna, nas seções com mesa sem conferência. Quem tem: juízos eleitorais.
  - NÃO TESTÁVEL. Integridade do próprio log: ele sai do mesmo programa que conta os votos.
  - TESTADA, FUNCIONA. Hora de encerramento: a urna recusa encerrar antes das 17h ("Encerramento só pode ser solicitado após as 17:00:00 horas", visto na amostra).
'''))
    u.append('\nO QUE FECHARIA CADA FALHA (inferência de quem só viu os logs)\n')
    u.append(bloco('''
  - Carregar na urna a lista dos mesários nomeados para a seção e recusar número fora dela (ou exigir justificativa registrada em ata).
  - Exigir pelo menos um mesário conferido por digital para abrir a votação.
  - Na liberação manual, exigir digital de mesário registrado; digital desconhecida não habilita.
  - Limitar as tentativas do dado pessoal na habilitação sem biometria.
  - Publicar, por seção, a conferência posterior: números de mesário que não batem com a nomeação, digitais novas, e o resultado do cotejo com o caderno.
  Nenhum desses depende de voto impresso nem de rede na urna.
'''))
    u.append('\nLIMITES\n')
    u.append(bloco('''
  - Tudo aqui é o que o log diz que a urna fez. Não vi o código nem as normas internas; onde escrevo "a urna aceita", leia "o log mostra a urna aceitando".
  - As parcelas de S7 vêm de 400 seções; os intervalos estão ao lado. As contagens nacionais de S1, S2, S3(a) e S8 vêm de todos os logs lidos.
  - S2 conta voto antes do primeiro registro pelo relógio da própria urna.
  - A ausência de marca de abuso vale para abuso que mude comparecimento ou voto de forma mensurável por seção. Não vale para um programa adulterado na origem, que nenhum teste com dado público alcança.
'''))
    with open(RAIZ + '/resultados/ADENDO34_resultados.txt', 'w') as f:
        f.write(''.join(u))
    print('gravados os dois arquivos')


if __name__ == '__main__':
    main()
