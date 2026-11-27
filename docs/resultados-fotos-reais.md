# Teste com fotos reais (atualizado em 27/11/2026)

O pipeline foi testado com 16 fotos reais de quadros com licença livre, baixadas do Wikimedia
Commons (`amostras/reais/`, créditos em `amostras/reais/CREDITOS.md`), e com a foto sintética.
São 9 quadros brancos e 7 quadros negros/verdes, com pessoas na frente, perspectiva, reflexo,
fotos fechadas (close) e uma sala de aula brasileira (web_09).

Cada imagem em `docs/resultados/` mostra: foto com os cantos marcados (vermelho) |
binarização | scan final com os blocos (azul). Os cantos foram marcados à mão, como o
usuário faz no app; nas fotos fechadas foi usada a foto inteira.

## Resultado por foto

| Foto | Situação | Tipo de quadro | Blocos | Observação |
| --- | --- | --- | --- | --- |
| branco_01 | close, professor na frente | branco ✔ | 5 | professor quase todo apagado; sobram rosto e mão |
| branco_02 | close, duas pessoas | branco ✔ | 5 | pessoa de roupa escura apagada; a de roupa clara fica |
| branco_03 | quadro inteiro, pessoa e planta na frente | branco ✔ | 3 | pessoa apagada |
| branco_04 | idem | branco ✔ | 10 | pessoa apagada; sobra parte do braço |
| branco_05 | quadro em cavalete, exercícios | branco ✔ | 18 | cada resposta emoldurada vira um bloco |
| branco_06 | quadro largo, texto miúdo e denso | branco ✔ | 2 | texto miúdo preservado; pessoa apagada |
| negro_01 | close de quadro verde, 3 colunas | negro ✔ | 7 | bom |
| negro_02 | quadro verde com moldura de madeira | negro ✔ | 7 | ótimo |
| negro_03 | sala com 3 painéis | negro ✔ | 2 | linha divisória vira um bloco grande |
| negro_04 | close de giz | negro ✔ | 16 | bom |
| negro_05 | anfiteatro, plateia na frente | negro ✔ | 1 | escrita densa: um bloco só |
| sintética | — | branco ✔ | 5 | título, fórmulas, coordenadas, composição e desenho separados |
| web_01 | close de quadro branco, pouca escrita | branco ✔ | 10 | marcas soltas do quadro viram blocos pequenos |
| web_03 | sala com vários quadros; marcado só o da direita | branco ✔ | 1 | só o quadro escolhido é endireitado |
| web_04 | quadro branco pequeno, criança na frente | branco ✔ | 7 | criança apagada |
| web_08 | quadro verde com marcas de apagador, mão na frente | negro ✔ | 12 | marcas de apagador viram blocos pequenos |
| web_09 | sala de aula brasileira, quadro verde de lado | negro ✔ | 3 | ótimo: texto inteiro legível |

**Tipo de quadro:** 17 de 17. **Erros:** nenhum. **Tempo:** menos de 1 s por foto.

## O que mudou no código depois dos testes

1. **Cantos marcados pelo usuário.** O usuário clica nos 4 cantos do quadro no app. A detecção
   automática da primeira versão errava quando a moldura encostava em outras bordas.
2. **Quadro negro pela assimetria** (`realce.e_quadro_negro`). A regra "média < 100" falhava com
   quadro verde iluminado. Agora usa o sinal da assimetria γ = E[(f − μ)³] / σ³ dos tons: a
   escrita é a cauda do histograma (escura no branco, γ < 0; clara no negro, γ > 0). Nas 12
   fotos, branco ficou entre −0,6 e −2,1 e negro entre +0,9 e +4,6.
3. **Fundo em duas passadas** (`realce.corrigir_iluminacao`): b₁ = média(f), b = média(max(f, b₁)).
   A segunda passada tira a tinta da estimativa do fundo.
4. **Limpeza por vizinhança** (`segmentacao.limpar_manchas`): componente com ao menos 25 px é
   escrita; de 4 a 24 px só fica se estiver a até 12 px de escrita; menos de 4 px sai sempre.
   Com 40 ou 60 px de corte, o texto miúdo de branco_06 sumia.
5. **Blocos** com dilatação mais larga na horizontal (25 × 51 px) e mínimo de 75 px de escrita
   forte.
6. **Pessoa ou objeto na frente** (`realce.mascara_obstaculo`, só quadro branco). Uma pessoa é
   uma região grande e escura; a escrita, feita de traços finos, some numa média com janela
   grande. Obstáculo = pixels onde a média numa janela de (menor lado)/12 fica abaixo de 60% do
   brilho do quadro limpo (percentil 90). A tinta nessa região (mais ~15 px em volta) é apagada.
   Uma primeira tentativa, pela densidade de tinta na imagem já binarizada, não funcionou: depois
   da binarização a pessoa vira só contorno, com densidade igual à das letras grandes.

## Limitações conhecidas

- **Pessoa na frente do quadro:** em quadro branco é apagada quando é escura. Partes claras
  (rosto, mão, camisa branca) podem ficar. A escrita que a pessoa tapava some junto, porque não
  aparece na foto. Em quadro negro a regra fica desligada: o reflexo da luz no quadro verde
  parece uma "pessoa" e apagaria escrita (web_09).
- **Linhas divisórias** do quadro podem virar um bloco grande (negro_03).
- **Escrita densa** vira um bloco só (negro_05). Para a IA não é problema: ela recebe o quadro.
- **Marcas de apagador** fortes (web_08) e riscos soltos (web_01) viram blocos pequenos. Com mais
  de 8 blocos a IA recebe o quadro inteiro, então o resumo não é afetado.
- As fotos são de outras instituições. Ainda vale testar com fotos dos quadros da UNIFACS.
