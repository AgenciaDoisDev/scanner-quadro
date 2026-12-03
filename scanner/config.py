"""Parâmetros do pipeline (Entrega 2, seção 2). Calibrados com as fotos de amostras/."""

LADO_MAX = 1600            # maior lado da foto após o redimensionamento (px)
LIMIAR_BORDA = 60          # limiar da magnitude do gradiente de Sobel (mapa de bordas)
LADO_MIN_QUADRO = 20       # quadro marcado com lado menor que isso (px) é recusado

# Sugestão automática dos cantos (scanner/cantos.py)
LADO_CANTOS = 480          # a busca roda numa cópia reduzida da foto (px)
N_RETAS = 12               # retas candidatas de cada orientação
INCLINACAO_MAX_LADO = 30   # um lado "horizontal" pode inclinar até 30° (idem vertical)
AREA_MIN_QUADRO = 0.15     # o quadro ocupa ao menos 15% da foto
APOIO_MIN_LADO = 0.5       # cada lado precisa ter ao menos metade dos pontos sobre bordas
TOM_IGUAL = 25             # dentro do quadro, o fundo varia menos que isso (0 a 255)

K_ILUMINACAO = 41          # máscara k×k para estimar o fundo (correção de iluminação)
M_BINARIZACAO = 25         # máscara m×m da média local (binarização adaptativa)
C_BINARIZACAO = 10         # constante subtraída da média local
GAMA_REALCE = 1.6          # versão realçada: curva n^γ que escurece a tinta sem mexer no fundo branco
FUNDO_NEGRO = 120          # fundo (mediana dos tons) abaixo disso: quadro negro
FUNDO_BRANCO = 135         # acima disso: quadro branco; no meio decide a assimetria γ
SAT_MIN = 0.30             # cor de caneta: abaixo dessa saturação a letra fica preta
SAT_MIN_GIZ = 0.55         # no quadro negro só giz bem colorido conta (reflexo azulado não)

A_MIN_MANCHA = 25          # componente com área ≥ 25 px é escrita "forte"
A_MIN_PINGO = 4            # menor que 4 px é poeira e sai sempre
RAIO_VIZINHANCA = 12       # entre 4 e 24 px, fica só se houver escrita forte a até 12 px
FAIXA_BORDA = 0.03         # faixa junto à borda (3% do lado) apagada: resto da moldura

JANELA_OBSTACULO = 12      # pessoa/objeto: média numa janela de lado ≈ (menor lado do quadro)/12
LIMIAR_OBSTACULO = 0.6     # ... e mais escura que 60% do brilho do quadro limpo
MARGEM_OBSTACULO = 31      # apaga também a tinta até ~15 px em volta (contorno da pessoa)
AREA_MAX_OBSTACULO = 0.5   # se "obstáculo" passar de metade do quadro, a regra não se aplica

FATOR_BLOCOS = 4           # redução da imagem antes de agrupar blocos (acelera o flood fill)
DILATACAO_BLOCOS = (25, 51)  # dilatação (altura, largura) em px que une letras em blocos
AREA_MIN_BLOCO = 1500      # blocos menores que isso (px²) são descartados
TINTA_MIN_BLOCO = 75       # blocos com menos escrita forte que isso (px) são resto de mancha
MARGEM_BLOCO = 12          # margem extra ao recortar cada bloco (px)

MAX_BLOCOS_IA = 8          # acima disso, a IA recebe o quadro inteiro em vez dos recortes
ESFORCO_IA = "low"         # esforço do modelo (low | medium | high): low basta e gasta menos
