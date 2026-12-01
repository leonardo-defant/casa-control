"""Gera a narração do vídeo 2 (segurança da mesa) em duas partes, no formato do motor: narracao_seg_p1.json e
narracao_seg_p2.json. O texto é o do roteiro v4, aprovado em 30/11/2026. A barra "|" marca onde troca a legenda;
TROCAS põe algarismos na legenda no lugar dos números por extenso da fala.
Uso: python3 -I motor/narracao_seguranca.py
"""
import json, os, re

P1 = [
 ('s1_fato', "Dia da eleição, | cinco e sete da tarde. | Em Bragança, no Pará, | um mesário digita o número do título dele na urna. | Dois segundos depois, | o mesmo número é digitado em outra urna, | em Rio Maria. | Setecentos e oitenta e seis quilômetros dali. | Ninguém está em dois lugares | em dois segundos."),
 ('s2_origem', "Quem viu isso primeiro | foi um procurador de Mato Grosso do Sul. | Ele achou no diário que cada urna grava | de tudo o que acontece nela, | e que o TSE publica. | O TSE respondeu que era erro de digitação | e chamou de boato. | Eu fui conferir. | Li o diário de todas as urnas do país, | dos dois turnos. | Mais de um milhão de arquivos."),
 ('s3_erro', "E o TSE tem razão numa coisa: | é erro de digitação. | Não é uma pessoa em dois lugares. | É alguém, na segunda urna, | que digitou o próprio número errado, | e o erro caiu no número de outro mesário. | Mas olha o que essa explicação revela: | a urna aceitou. | Aceitou um número | que não era de quem estava ali. | Casos assim, do mesmo número em dois lugares | que ninguém alcança a tempo, | foram vinte e sete no primeiro turno | e vinte e seis no segundo."),
 ('s4_confere', "Para você votar, | a urna confere a sua digital com o cadastro. | Com o mesário, que é quem opera a urna, | é diferente. | Ela só confere se o número digitado | é um número possível, | por uma conta parecida com a do CPF. | Não confere se é dele. | Ela aceitou até número | com a sequência toda em zeros. | Em dois de cada três registros, | o mesário não vota naquela seção, | e aí a digital dele fica só guardada, | sem comparar com nada. | Em trinta e oito por cento das seções do segundo turno, | ninguém da mesa teve a identidade | conferida pela urna."),
 ('s5_opcional', "E tem mais: | registrar o mesário nem é obrigatório. | Antes de abrir, | a urna pergunta se vai haver registro de mesários. | O operador pode responder que não. | E ela abre a votação do mesmo jeito. | No segundo turno, | quatro mil cento e oitenta e três seções | receberam voto antes de qualquer mesário registrado. | Oitenta e nove passaram o dia inteiro | sem nenhum."),
 ('s6_poder', "Por que isso importa? | Porque quem opera a urna tem um poder: | liberar o eleitor | quando a digital do eleitor não é reconhecida. | Nessa hora a urna pede a digital do mesário, | para registrar quem autorizou. | Só que ela não exige | que seja de um mesário registrado. | Se o dedo não for de ninguém, | ela guarda a digital nova | e libera o eleitor do mesmo jeito. | Eu sorteei quatrocentas urnas. | Isso aconteceu mil duzentas e sessenta e oito vezes. | Liberou em todas."),
 ('s7_tamanho', "Agora o tamanho. | De cada cem votos do segundo turno, | oitenta e sete entraram | pela digital do próprio eleitor. | Nesses, a urna é rigorosa. | Os outros treze, | mais de dezesseis milhões de votos, | entraram sem a digital do eleitor: | ou porque ele não tem digital cadastrada, | ou porque foi liberado pela mesa. | Desses dezesseis milhões, | só dois milhões foram autorizados | por um mesário que a urna conferiu. | Sobram cerca de catorze milhões de votos | que entraram pela palavra de quem estava na mesa. | A eleição foi decidida | por quatro vírgula quatro milhões."),
 ('s7b_gancho', "Catorze milhões de votos | pela palavra da mesa. | Isso prova que houve fraude? | Na parte dois eu respondo, | e mostro o que mais pode estar errado."),
]
P2 = [
 ('s8a_abertura', "Na parte um eu mostrei | que a urna não confere quem a opera, | e que cerca de catorze milhões de votos | entraram pela palavra da mesa. | Agora, a pergunta que importa."),
 ('s8_prova', "Isso prova que houve fraude? | Não. | E eu preciso ser honesto. | Se alguém tivesse usado essa porta | para votar no lugar de quem faltou, | as seções mais expostas teriam mais gente votando | e mais voto para um lado. | Eu medi. | Elas não tiveram mais comparecimento | nem mais voto para um lado | que as vizinhas do mesmo prédio. | E da urna para fora, | o boletim impresso e a soma oficial batem. | Eu não achei sinal | de que essa porta foi usada."),
 ('s9_gravidade', "Então qual é a gravidade? | É que ninguém de fora consegue provar | que ela não foi usada. | A urna não sabe quem a operou. | O que garante esses catorze milhões de votos | está fora dela: | o caderno que o eleitor assina, | a lista dos mesários convocados | e as digitais que a urna guardou. | Nada disso é público. | A urna foi feita para desconfiar do eleitor | e confiar em quem a opera."),
 ('s10_possib', "E fica uma pergunta. | Se a urna confia assim em quem a opera, | onde mais ela confia? | Uma coisa eu já achei: | o relógio da urna é digitado à mão | por quem a prepara, | em todas as quatrocentas que eu sorteei. | O resto eu digo como possibilidade, | não como afirmação. | Pode ser que ninguém confira depois | as digitais que a urna guarda. | Se conferisse, | esses milhares de números errados | já seriam conhecidos. | Pode ser que o cadastro tenha falhas, | e a urna obedece ao cadastro. | E pode haver erro no próprio programa: | a urna confere que o programa | é o que o TSE assinou, | não que ele conta certo. | Eu não tenho nenhum indício disso. | Mas nenhum dado público permite descartar."),
 ('s11_pedido', "O TSE tem tudo isso. | Pode mostrar, seção por seção, | quem estava em cada mesa | e quem autorizou cada liberação. | Em vez de chamar a pergunta de boato, | é só publicar. | Eleição não se garante pedindo confiança. | Se garante deixando conferir."),
]
# Parte 2, versão B (aprovada em 01/12/2026): mantém as cenas s8, s9 e s10 e troca a abertura, a ponte, o apelo e o fim ("Publica, TSE")
P2B = [
 ('n1_abertura', "Na parte um eu mostrei | que a urna não confere quem a opera, | e que cerca de catorze milhões de votos | entraram na confiança de quem estava na mesa. | A eleição foi decidida | por quatro vírgula quatro milhões. | Cabe três vezes a margem | dentro dessa falha. | Agora, a pergunta | que todo mundo me fez."),
 P2[1],
 ('n3_ponte', "Só que não achar sinal | não é provar que não aconteceu. | E é aqui que fica sério."),
 P2[2],
 ('n5_apelo', "Pensa no que isso significa. | Você enfrentou fila, | pôs o dedo, | e a urna conferiu você. | Quem liberou catorze milhões de votos, | ela não conferiu. | De você ela exige prova. | De quem opera, | ela aceita a palavra."),
 P2[3],
 ('n7_declarada', "Então o que a gente tem hoje | não é uma eleição provada. | É uma eleição declarada. | O resultado pode estar certo. | Mas ninguém fora do TSE | consegue conferir. | E dá para resolver isso amanhã."),
 ('n8_publica', "O TSE tem a lista | de quem foi convocado para cada mesa. | Publica, TSE. | Tem o caderno | que cada eleitor assinou. | Publica, TSE. | Tem as digitais que a urna guardou | de quem liberou cada voto. | Publica, TSE. | Em vez de chamar a pergunta de boato, | mostra. | Eleição não se garante pedindo confiança. | Se garante deixando conferir. | Se você também quer conferir, | compartilha esse vídeo | e escreve nos comentários: | publica, TSE."),
]
TROCAS = [
 ("cinco e sete da tarde", "17h07"), ("Dois segundos depois", "2 segundos depois"), ("Setecentos e oitenta e seis quilômetros", "786 quilômetros"),
 ("em dois segundos", "em 2 segundos"), ("dos dois turnos", "dos 2 turnos"), ("Mais de um milhão", "Mais de 1 milhão"),
 ("foram vinte e sete no primeiro turno", "foram 27 no 1º turno"), ("e vinte e seis no segundo", "e 26 no 2º"),
 ("Em dois de cada três registros", "Em 2 de cada 3 registros"), ("Em trinta e oito por cento das seções do segundo turno", "Em 38% das seções do 2º turno"),
 ("No segundo turno", "No 2º turno"), ("quatro mil cento e oitenta e três seções", "4.183 seções"), ("Oitenta e nove passaram", "89 passaram"),
 ("quatrocentas urnas", "400 urnas"), ("mil duzentas e sessenta e oito vezes", "1.268 vezes"),
 ("De cada cem votos do segundo turno", "De cada 100 votos do 2º turno"), ("oitenta e sete entraram", "87 entraram"), ("Os outros treze", "Os outros 13"),
 ("mais de dezesseis milhões", "mais de 16 milhões"), ("Desses dezesseis milhões", "Desses 16 milhões"), ("só dois milhões", "só 2 milhões"),
 ("cerca de catorze milhões", "cerca de 14 milhões"), ("por quatro vírgula quatro milhões", "por 4,4 milhões"), ("Catorze milhões de votos", "14 milhões de votos"),
 ("Cabe três vezes a margem", "Cabe 3 vezes a margem"), ("Quem liberou catorze milhões", "Quem liberou 14 milhões"), ("Na parte dois", "Na parte 2"), ("Na parte um", "Na parte 1"), ("esses catorze milhões", "esses 14 milhões"), ("todas as quatrocentas", "todas as 400"),
]
EXTENSO = re.compile(r'\b(dois|duas|três|treze|catorze|dezesseis|vinte|trinta|oitenta|cem|cento|quatrocentas|duzentas|mil|milhão)\b', re.I)


def cenas(lista):
    out = []
    for tipo, bruto in lista:
        partes = [p.strip() for p in bruto.split('|')]
        texto = ' '.join(partes)
        leg = []
        for p in partes:
            l = p
            for a, b in TROCAS:
                l = l.replace(a, b)
            leg.append([p, l])
        out.append({'tipo': tipo, 'texto': texto, 'legendas': leg})
    return out


if __name__ == '__main__':
    aqui = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for nome, lista, versao in (('narracao_seg_p1.json', P1, 'Vídeo 2, parte 1 (o achado e o tamanho), roteiro v4'),
                                ('narracao_seg_p2.json', P2, 'Vídeo 2, parte 2 (o que prova, o que não prova e o que mais pode haver), roteiro v4'),
                                ('narracao_seg_p2b.json', P2B, 'Vídeo 2, parte 2, versão B (Publica, TSE), aprovada em 01/12/2026')):
        cs = cenas(lista)
        json.dump({'versao': versao, 'cenas': cs}, open(os.path.join(aqui, nome), 'w'), ensure_ascii=False, indent=1)
        pal = sum(len(c['texto'].split()) for c in cs)
        sobras = [l[1] for c in cs for l in c['legendas'] if EXTENSO.search(l[1])]
        longas = [l[1] for c in cs for l in c['legendas'] if len(l[1]) > 52]
        print(nome, len(cs), 'cenas', pal, 'palavras', sum(len(c['legendas']) for c in cs), 'legendas')
        print('   legendas ainda com número por extenso:', sobras)
        print('   legendas longas:', longas)
