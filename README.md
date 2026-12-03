# BoardScan · Scanner de Quadro com IA

Projeto A3 — Estruturas Matemáticas e Computação Gráfica (UNIFACS, 2026.2)
Artur Jansen Almeida de Souza · Davi Jansen Almeida de Souza · Luiz Henrique Figueredo Santos

O aluno tira uma foto do quadro (torta, com reflexo e manchas). O sistema endireita o quadro
por homografia, corrige a iluminação, binariza, remove manchas com flood fill, separa o conteúdo
em blocos e, no fim, uma IA gera o tema, o resumo e a explicação da aula.

## Instalação

**Versão online (abre no celular):** https://scanner-quadro.streamlit.app

Requer Python 3.9 ou mais novo (testado no 3.9).

```bash
python -m venv .venv
# Windows:  .venv\Scripts\activate
# Mac/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt   # app + testes (só o app: requirements.txt)
```

## Execução

```bash
streamlit run app.py         # abre o app no navegador (http://localhost:8501)
```

Para usar pelo celular na mesma rede Wi-Fi, abra o endereço "Network URL" que o Streamlit mostra.
A foto de teste `amostras/quadro_sintetico.jpg` já vem no repositório; `python gerar_amostra.py`
a recria (precisa do OpenCV, que está em `requirements-dev.txt`). Há mais 16 fotos reais em
`amostras/reais/`.

## Como usar

1. No topo da página, envie a foto do quadro (no celular, o botão abre a câmera) ou escolha a
   amostra de teste.
2. O sistema encontra o quadro e sugere os 4 cantos (transformada de Hough). Se estiverem
   errados, use "Limpar pontos" e clique nos 4 cantos, em qualquer ordem.
   Foto de perto, sem os cantos? Use "Usar a foto inteira".
3. O quadro endireitado e limpo aparece embaixo, com os PDFs para baixar.
4. A chave "Manter as cores das canetas" (ligada) pinta cada letra com a cor da caneta
   (preto, azul, vermelho, verde ou amarelo). A chave "Apagar pessoa ou objeto na frente do quadro" (ligada) tira do scan quem estiver
   na frente de um quadro branco.
5. O botão "Gerar resumo da aula com IA" pede tema, resumo e explicação (precisa da chave no `.env`).
   O resumo pode ser baixado em PDF (com a imagem do quadro tratado) ou copiado com um clique.

Se os cantos ficarem alinhados (det A = 0) ou formarem um quadro minúsculo, o app avisa
e pede para marcar de novo.

### Resumo com IA (opcional)

Copie `.env.example` para `.env` e preencha `ANTHROPIC_API_KEY`. Sem a chave, o app funciona
normalmente; apenas o resumo fica desligado. No Streamlit Cloud, a chave vai em
*Settings → Secrets*, no formato `ANTHROPIC_API_KEY = "..."`.

## Testes

```bash
python -m pytest -q
```

Os testes comparam as funções feitas pelo grupo com as equivalentes do OpenCV
(convolução, média local, homografia, warp e rotulação), conferem o Teorema 3 (custo 4n + 1
do flood fill), a limpeza de manchas, a correção de iluminação e o aviso de cantos inválidos.

O teste com 17 fotos reais de quadros está em `docs/resultados-fotos-reais.md`.

## Documentação

- `docs/entrega1-relatorio.pdf`: situação-problema e modelagem matemática
- `docs/entrega2-documentacao-tecnica.pdf`: arquitetura, pipeline, pseudocódigo e bibliotecas
- `docs/resultados-fotos-reais.md`: teste com fotos reais (imagens em `docs/resultados/`)
- `docs/diretrizes-A3.pdf`: diretrizes do professor
- `CLAUDE.md`: contexto do projeto e decisões tomadas
- `RESUMO-DA-CONVERSA.md`: histórico completo do planejamento

## Estrutura

| Arquivo | O que faz | Relatório |
| --- | --- | --- |
| `scanner/captura.py` | Leitura e redimensionamento da foto | Etapa 0 |
| `scanner/preprocessamento.py` | Tons de cinza, convolução, Gaussiano, Sobel separável, média por imagem integral | Seções 5.2 e 5.3 |
| `scanner/cantos.py` | Sugestão dos 4 cantos: Sobel, transformada de Hough, interseção de retas | — |
| `scanner/geometria.py` | Ordenação dos cantos, sistema 8×8 com eliminação de Gauss, homografia, warp inverso bilinear | Seção 5.4 |
| `scanner/realce.py` | Correção de iluminação e binarização adaptativa | Seções 5.5 e 5.6 |
| `scanner/segmentacao.py` | Flood fill iterativo, rotulação, limpeza de manchas, blocos | Seção 6 |
| `scanner/ia.py` | Transcrição, tema, resumo e explicação via API | Seção 7 |
| `scanner/pipeline.py` | Orquestrador (PROCESSAR_FOTO) e exportação em PDF | Entrega 2, 3.1 |
| `scanner/config.py` | Parâmetros do pipeline | Entrega 2, seção 2 |
| `app.py` | Interface Streamlit, com antes/depois e cada etapa | — |
| `componentes/visual.py`, `.streamlit/config.toml` | Visual do app: tema, cabeçalho, etapas e cartões | — |
| `componentes/clique_foto/` | Foto clicável para marcar os 4 cantos (componente próprio, HTML + JS) | — |

O pacote `scanner/` não usa o OpenCV: ele aparece só nos testes, como referência. Os cantos do quadro (etapa 4) são marcados pelo usuário, clicando na foto.
Toda a matemática avaliada (convolução, homografia, warp, flood fill e rotulação) é implementação própria em NumPy.
