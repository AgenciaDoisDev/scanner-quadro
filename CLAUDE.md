# Contexto do projeto (para o Claude no VS Code)

Este arquivo resume a conversa em que o projeto foi planejado e o protótipo foi criado.
Leia antes de mexer no código.

## O que é

Projeto A3 da disciplina **Estruturas Matemáticas e Computação Gráfica** (UNIFACS, 2026.2).
Professores: Alberlan Lopes, Inácio Borges, Norberto Maciel.
Grupo: Artur Jansen Almeida de Souza, Davi Jansen Almeida de Souza, Luiz Henrique Figueredo Santos.

**Tema: Scanner de Quadro com IA.** Nome do app (03/12): **BoardScan**. O aluno fotografa o quadro da aula (torta, com reflexo,
sombra e manchas). O sistema endireita o quadro (homografia), corrige a iluminação, binariza,
remove manchas e separa o conteúdo em blocos (flood fill) e, no fim, uma IA gera tema, resumo
e explicação da aula. A IA é módulo complementar: a nota vem do pipeline visual e da matemática.

O tema anterior (corretor de gabaritos) foi descartado porque a faculdade não usa folha de bolhas.

## Exigências do professor (docs/diretrizes-A3.pdf)

- Pilar 1, Álgebra Linear: imagem como matriz, filtros de convolução, transformações com
  matrizes homogêneas, mapeamento de coordenadas.
- Pilar 2, Indução e Recorrência: algoritmo (flood fill) formulado por recorrência, com caso
  base e passo indutivo.
- Bibliotecas como OpenCV e NumPy são permitidas, desde que a matemática seja documentada.

| Entrega | Conteúdo | Prazo | Situação |
| --- | --- | --- | --- |
| 1 | Situação-problema, justificativa, técnicas, demonstração matemática | 29/10 (atrasada) | Pronta: docs/entrega1-relatorio.pdf |
| 2 | Arquitetura, pipeline, pseudocódigo, bibliotecas | 12/11 | Pronta e revisada em 11/11 (versão simplificada: cantos por clique, limpeza por vizinhança, seção 6 com fotos reais): docs/entrega2-documentacao-tecnica.pdf |
| 3 | Protótipo executável, repositório organizado, README | 29/11 | Protótipo inicial pronto (este repositório) |
| 4 | Código final comentado, relatório unificado, slides, vídeo de 10–15 min | — | A fazer |

Pendência: confirmar com os professores se podem aceitar a Entrega 1 com atraso e se pode usar API externa de IA.
Os professores (Alberlan e Norberto) não gostam de IA usada para fazer o projeto. Por isso, em 11/11 o código
foi simplificado de propósito para o grupo entender e defender. Em 02/12 o grupo pediu de volta a sugestão
automática de cantos (scanner/cantos.py) e as cores das canetas. Não acrescentar mais sem o grupo pedir.

## Decisões técnicas

- Python + NumPy para toda a matemática avaliada (implementação própria): convolução,
  Sobel separável, média local por imagem integral (janela k×k ou kh×kw), sistema 8×8 com
  eliminação de Gauss, homografia, warp inverso bilinear, correção de iluminação, binarização
  adaptativa, flood fill iterativo (pilha explícita), rotulação, assimetria dos tons.
- OpenCV só como referência nos testes (o pacote `scanner/` não usa).
- Cantos: o usuário clica nos 4 cantos no app (componente próprio `componentes/clique_foto`;
  o `streamlit-image-coordinates` media a altura antes do CSS carregar e sobrava espaço no site);
  `geometria.ordenar_cantos` aceita qualquer ordem. Botão "usar a foto inteira" para closes.
  A detecção automática por Hough foi removida em 11/11 para simplificar.
- Sugestão de cantos (scanner/cantos.py, 02/12): Sobel → Hough → 12+12 retas (+ bordas da foto) →
  quadriláteros por interseção (Gauss 2×2) → nota = apoio² · √área · √uniformidade da COR do fundo.
  Acerta 11/13 fotos com gabarito; o aluno confere e arrasta os cantos. Testado em 03/12 e descartado:
  região do quadro por flood fill (por cor e com bordas como barreira) — a escrita quebra a região
  e a nota piorou (6/13).
- Quadro negro (realce.e_quadro_negro): mediana dos tons < 120 → negro; > 135 → branco; no meio
  decide a assimetria γ > 0. Só γ falhava quando o canto sugerido pegava uma faixa de parede.
  Não usar a média ("média < 100"): quadro verde iluminado passa de 100.
- Resultado "Realçado" (padrão, realce.realcar, 03/12): luz corrigida por canal (f_c/b_c, fundo em duas
  passadas), esticamento de contraste (1% mais escuro → 0) e curva n^1,6. Fica fiel à foto e bem mais
  legível que a binarização em fotos de longe. "Limpo" = binarizado + cores (scan_cor).
- Cantos arrastáveis (componentes/clique_foto, 03/12): a foto vai à tela uma vez; pontos em SVG por cima.
  Nada pode aparecer/sumir ANTES da foto na página (o Streamlit recriaria a moldura).
- Cores das canetas (realce.colorir_escrita): absorção por canal d = 1 − f/b no quadro branco,
  cor do próprio giz no negro; cada letra do flood fill vota (saturação média, matiz médio) e vira
  preto/azul/vermelho/verde/amarelo. SAT_MIN 0,30 (branco) e 0,55 (giz).
- Iluminação: fundo em duas passadas, b₁ = média(f), b = média(max(f, b₁)) (ideia do Luiz).
- Pessoa/objeto na frente (realce.mascara_obstaculo, 27/11): só em quadro BRANCO; média numa janela
  de (menor lado)/12 < 0,6 · P90 → apaga a tinta ali (+31 px). Em quadro negro o reflexo vira falso
  positivo, por isso fica desligado. Densidade de tinta na binária NÃO separa pessoa de letra grande.
- Streamlit para a interface (abre no navegador, inclusive no celular). Visual em componentes/visual.py
  (CSS, cabeçalho, barra de 4 etapas, cartões por seção) e tema em .streamlit/config.toml. Sem barra lateral e sem abas
  de etapas nem bloco de cálculos: as imagens e os números de cada etapa ficam nos slides.
  O resumo da IA: "Baixar resumo (PDF)" (componentes/resumo_pdf.py, fpdf2, símbolos trocados por
  texto latino) e "Copiar resumo" (componentes/copiar.py, Clipboard API com fallback execCommand).
- IA via SDK `anthropic` (ANTHROPIC_API_KEY no .env; modelo em MODELO_IA). Uma chamada só,
  com os blocos em ordem de leitura (ou o quadro inteiro se > 8 blocos), devolvendo JSON;
  o prompt pede "[ilegível]" em vez de inventar (ideia do Luiz). Sem chave, só o resumo desliga.
- O flood fill iterativo corresponde 1:1 à recorrência FF(p, V) do relatório (seção 6.2),
  com vizinhança-4, então valem os Teoremas 1–3 (terminação, correção, custo 4n + 1). Não trocar
  por vizinhança-8 nem por cv2.floodFill/connectedComponents: a implementação própria é o que é avaliado.

## Regras de limpeza (segmentacao.limpar_manchas)

- Componente com área ≥ A_MIN_MANCHA (25 px) é escrita forte e fica.
- De A_MIN_PINGO (4 px) a 24 px fica só se houver escrita forte a até RAIO_VIZINHANCA (12 px):
  preserva pontos, ":" e pingos do "i". Menos de 4 px sai sempre.
  Com corte de 40 ou 60 px o texto miúdo (branco_06) some.
- Apaga a faixa de 3% junto à borda (resto da moldura). Com 1,5% a moldura da amostra
  sintética sobrava e virava um bloco do tamanho do quadro.
- Blocos: imagem reduzida 4×, dilatação 25 × 51 px (mais larga na horizontal), rotulação,
  retângulos envolventes; descarta blocos com menos de 75 px de escrita forte.

## Estado atual (27/11)

- 21 testes passando (`python -m pytest -q`), comparando com OpenCV; inclui cantos inválidos.
- Instalação limpa pelo README testada (Python 3.9, requirements-dev.txt).
- Testado com 16 fotos reais do Wikimedia Commons (`amostras/reais/`) + a sintética, com os
  cantos marcados à mão: tipo de quadro certo em 17/17, nenhum erro, < 1 s por foto.
  Detalhes e limitações em docs/resultados-fotos-reais.md.
- App testado num Chrome de verdade (Playwright) em tela de computador e de celular (390 px):
  cliques nos cantos, resultado, download do PDF e "desfazer" funcionam.
- Cantos alinhados (det A = 0) ou quadro < LADO_MIN_QUADRO viram `pipeline.CantosInvalidos`,
  que o app mostra como erro amigável. A foto do clique ocupa uma coluna cuja largura depende
  da proporção da foto (altura ≈ 40% da largura da página); imagens de resultado têm no máximo 420 px.
- Falta testar com fotos dos quadros da UNIFACS.
- IA testada de verdade em 27/11 (web_09, Ditadura Militar): transcrição e resumo corretos,
  ~10 s, US$ 0,015 por resumo (Sonnet 5.5, esforço low). No app, a IA só roda no botão
  "Gerar resumo" e fica em cache (mesma foto e cantos não pagam de novo).

## Próximos passos sugeridos

1. Pessoa na frente do quadro continua no scan.
2. Entrega 4: relatório unificado (juntar docs/entrega1 e entrega2 + resultados), slides e vídeo.

Divisão sugerida: Artur → preprocessamento/geometria; Davi → realce/segmentação; Luiz → IA, app, testes, README.

## Convenções

- Código e textos em português do Brasil.
- Cada função matemática cita a seção do relatório que ela implementa.
- Toda função própria nova ganha um teste comparando com o OpenCV.
