# qnlp-ptbr — PLN quântico composicional em português brasileiro

## Resumo

O projeto transforma frases curtas em português em circuitos quânticos para testar se a gramática ajuda um modelo a identificar **quem fez o quê**. Cada frase recebe um rótulo de verdadeiro ou falso pelas regras de um mundo fictício.

Quando a estrutura gramatical é removida ou suas ligações são embaralhadas, o desempenho do modelo quântico fica no nível do acaso. Com famílias de construção inteiras fora do treino, o modelo gramatical clássico generalizou ligeiramente melhor que a BiGRU na média, e o modelo quântico ficou atrás. Na divisão padrão, a BiGRU, uma rede neural clássica que considera a ordem das palavras, ficou à frente na média. As duas execuções na IBM demonstraram o fluxo em hardware. As medidas estão em [Resultados](#resultados).

### English Summary

qnlp-ptbr turns short Brazilian Portuguese sentences into quantum circuits whose connections reflect grammatical roles. The quantum model performs at chance level when grammatical structure is removed or shuffled. On held-out construction families, the grammar-based classical model slightly outperformed the BiGRU on average, and the quantum model scored lower. The BiGRU led on the standard split. Two IBM hardware runs demonstrated the workflow on small samples.

## A pergunta

Ligar as palavras de acordo com seus papéis gramaticais ajuda o modelo a distinguir quem faz a ação de quem a recebe? A estrutura também ajuda quando o teste traz construções ou palavras que ficaram de fora do treino?

## A ideia em linguagem simples

Pense em cada palavra como um bloco com pontos de ligação. O verbo *ajuda* tem uma ligação para quem ajuda e outra para quem recebe a ajuda. A gramática indica onde encaixar cada nome. O modelo aprende ajustes para os blocos durante o treino e os reaproveita quando as palavras aparecem em outras frases.

## O exemplo do par

- **Ana ajuda Bia.** Ana faz a ação e Bia recebe a ajuda. A frase é verdadeira no mundo fictício do projeto.
- **Bia ajuda Ana.** Bia faz a ação e Ana recebe a ajuda. A frase é falsa pelas regras desse mundo.

As palavras são as mesmas. Um modelo que apenas conta palavras recebe a mesma informação nas duas frases. No circuito, os blocos de Ana e Bia trocam de ligação com o verbo, pois as duas trocaram de papel.

![Ana ajuda Bia e Bia ajuda Ana, com sujeito em azul, verbo em laranja e objeto em verde.](docs/figures/fig1_par_exemplo.svg)

*Repare que o azul acompanha quem ajuda e o verde acompanha quem recebe a ajuda.*

## Como a frase vira circuito

1. O programa consulta um vocabulário e usa regras para identificar o sujeito, o verbo e o objeto.
2. Ele desenha as ligações entre esses papéis. Uma saída representa a frase inteira.
3. O programa simplifica o diagrama e o traduz em operações sobre qubits, as unidades de informação de um circuito quântico. Os ajustes das operações de cada palavra são aprendidos em um simulador.
4. A saída do circuito estima a classe da frase. Em execuções por amostragem, o circuito é repetido e a estimativa vem das medições aceitas.

```mermaid
flowchart LR
    F["Ana ajuda Bia"] --> D["Diagrama com sujeito, verbo e objeto"]
    D --> C["Circuito com operações para as palavras"]
    C --> M["Saída para classificar a frase"]
```

![Diagrama gramatical de Ana ajuda Bia ao lado do circuito, com as mesmas cores para sujeito, verbo e objeto.](docs/figures/fig2_diagrama_circuito.svg)

*Compare as cores das palavras à esquerda com os blocos de operações à direita.* Para acompanhar a conversão em mais detalhe, veja o [guia de conceitos](docs/conceitos.md).

## Resultados

Os modelos foram comparados nas mesmas divisões de dados. A **acurácia balanceada** dá o mesmo peso às taxas de acerto das frases verdadeiras e falsas. A **acurácia por par** só conta um par como correto quando o modelo acerta as duas frases. O gráfico por família separa as origens das medições e mostra a incerteza.

**Pós-seleção** é a fração de repetições cujas medições atendem aos critérios do circuito e entram no cálculo da previsão.

Em 15 de dezembro de 2026, a IBM executou duas amostras de frases com sujeito, verbo e objeto (SVO), com circuitos de 3 qubits por frase antes da adaptação ao processador.

- **v1 — `ibm_fez`, job `dcgn180o52fc73849gf0`.** Foram 8 frases com parâmetros congelados antes do treino final. A classificação ficou acima do acaso. [Acurácia balanceada e pós-seleção da v1](hardware/runs/2026-12-15-hardware/result.json).
- **v2 — `ibm_kingston`, job `dcgngmoo52fc7384a5n0`.** Foram 40 frases com o modelo final, semente 0: 24 de treino, 8 de validação e 8 de teste. O modelo acertou todas as frases em cada partição. Cerca de um quarto das repetições passou pela pós-seleção. [Métricas globais e por partição da v2](hardware/runs/hw-v2/result.json).

As 8 frases de teste da v2 são uma amostra pequena. As duas rodadas demonstram a execução desses circuitos em hardware.

<!-- results:start -->
![Gráfico de barras de acurácia balanceada global e por família comparando 8 séries de modelos (exato, shots) com intervalos de confiança e linha de acaso em 0,50.](docs/figures/fig3_resultados.svg)

*Desempenho por família com incerteza (IC 95% no global) e origem explícita (exato, shots). Observe a comparação honesta entre modelos quânticos e baselines clássicos acima da linha pontilhada de acaso (0,50).*

| Modelo | Split | Semente | Origem | Backend | Shots | Acurácia bal. | IC 95% | Acurácia par | F1 macro | Pós-seleção | n |
|---|---|---:|---|---|---:|---:|---|---:|---:|---:|---:|
| `ablation_order_ignored` | `family_holdout` | 0 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.495 | 0.049 | 80 |
| `ablation_order_ignored` | `family_holdout` | 1 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.048 | 80 |
| `ablation_order_ignored` | `family_holdout` | 2 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.467 | 0.045 | 80 |
| `ablation_order_ignored` | `family_holdout` | 3 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.451 | 0.048 | 80 |
| `ablation_order_ignored` | `family_holdout` | 4 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.495 | 0.048 | 80 |
| `ablation_order_ignored` | `family_holdout` | 5 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.467 | 0.050 | 80 |
| `ablation_order_ignored` | `family_holdout` | 6 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.479 | 0.045 | 80 |
| `ablation_order_ignored` | `family_holdout` | 7 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.043 | 80 |
| `ablation_order_ignored` | `family_holdout` | 8 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.390 | 0.050 | 80 |
| `ablation_order_ignored` | `family_holdout` | 9 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.044 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 0 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.512 | [0.412, 0.600] | 0.200 | 0.512 | 0.018 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 1 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.613 | [0.512, 0.713] | 0.350 | 0.612 | 0.016 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 2 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.438 | [0.338, 0.537] | 0.150 | 0.427 | 0.023 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 3 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.425 | [0.338, 0.512] | 0.125 | 0.425 | 0.036 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 4 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.463 | [0.350, 0.575] | 0.225 | 0.462 | 0.024 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 5 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.463 | [0.375, 0.550] | 0.125 | 0.462 | 0.045 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 6 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.537 | [0.438, 0.637] | 0.250 | 0.532 | 0.028 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 7 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.450 | [0.375, 0.525] | 0.075 | 0.444 | 0.026 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 8 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.438 | [0.338, 0.537] | 0.150 | 0.437 | 0.028 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 9 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.538 | [0.463, 0.613] | 0.175 | 0.537 | 0.035 | 80 |
| `ablation_order_ignored` | `lexical_holdout` | 0 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.118 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 1 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.486 | 0.070 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 2 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | 0.101 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 3 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.497 | 0.088 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 4 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.486 | 0.116 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 5 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.106 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 6 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | 0.120 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 7 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.438 | 0.084 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 8 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.367 | 0.105 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 9 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.395 | 0.117 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 0 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.500 | [0.375, 0.625] | 0.208 | 0.500 | 0.098 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 1 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.396 | [0.271, 0.521] | 0.125 | 0.374 | 0.096 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 2 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.375 | [0.271, 0.479] | 0.042 | 0.365 | 0.122 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 3 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.438 | [0.312, 0.562] | 0.167 | 0.437 | 0.102 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 4 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.500 | [0.417, 0.583] | 0.083 | 0.499 | 0.082 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 5 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.542 | [0.458, 0.625] | 0.125 | 0.538 | 0.070 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 6 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.417 | [0.333, 0.500] | 0.042 | 0.416 | 0.094 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 7 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.562 | [0.438, 0.688] | 0.250 | 0.562 | 0.078 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 8 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.604 | [0.500, 0.708] | 0.250 | 0.604 | 0.112 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 9 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.438 | [0.312, 0.562] | 0.125 | 0.437 | 0.084 | 48 |
| `ablation_order_ignored` | `standard` | 0 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.486 | 0.100 | 48 |
| `ablation_order_ignored` | `standard` | 1 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.477 | 0.112 | 48 |
| `ablation_order_ignored` | `standard` | 2 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.497 | 0.104 | 48 |
| `ablation_order_ignored` | `standard` | 3 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.497 | 0.110 | 48 |
| `ablation_order_ignored` | `standard` | 4 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.477 | 0.105 | 48 |
| `ablation_order_ignored` | `standard` | 5 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.454 | 0.110 | 48 |
| `ablation_order_ignored` | `standard` | 6 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.486 | 0.100 | 48 |
| `ablation_order_ignored` | `standard` | 7 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.106 | 48 |
| `ablation_order_ignored` | `standard` | 8 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | 0.111 | 48 |
| `ablation_order_ignored` | `standard` | 9 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | 0.101 | 48 |
| `ablation_scrambled_structure` | `standard` | 0 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.438 | [0.312, 0.562] | 0.167 | 0.435 | 0.102 | 48 |
| `ablation_scrambled_structure` | `standard` | 1 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.562 | [0.500, 0.625] | 0.125 | 0.561 | 0.145 | 48 |
| `ablation_scrambled_structure` | `standard` | 2 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.438 | [0.312, 0.562] | 0.125 | 0.437 | 0.083 | 48 |
| `ablation_scrambled_structure` | `standard` | 3 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.604 | [0.500, 0.708] | 0.250 | 0.604 | 0.102 | 48 |
| `ablation_scrambled_structure` | `standard` | 4 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.562 | [0.438, 0.688] | 0.250 | 0.558 | 0.081 | 48 |
| `ablation_scrambled_structure` | `standard` | 5 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.458 | [0.333, 0.562] | 0.125 | 0.455 | 0.078 | 48 |
| `ablation_scrambled_structure` | `standard` | 6 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.583 | [0.479, 0.688] | 0.250 | 0.583 | 0.096 | 48 |
| `ablation_scrambled_structure` | `standard` | 7 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.500 | [0.396, 0.604] | 0.125 | 0.497 | 0.114 | 48 |
| `ablation_scrambled_structure` | `standard` | 8 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.438 | [0.333, 0.542] | 0.083 | 0.435 | 0.128 | 48 |
| `ablation_scrambled_structure` | `standard` | 9 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.396 | [0.292, 0.500] | 0.042 | 0.396 | 0.068 | 48 |
| `bigru` | `standard` | 0 | `exato` | `pytorch-bigru-cpu` | — | 0.938 | [0.833, 1.000] | 0.917 | 0.937 | — | 48 |
| `bigru` | `standard` | 1 | `exato` | `pytorch-bigru-cpu` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | — | 48 |
| `bigru` | `standard` | 2 | `exato` | `pytorch-bigru-cpu` | — | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | — | 48 |
| `bigru` | `standard` | 3 | `exato` | `pytorch-bigru-cpu` | — | 0.938 | [0.833, 1.000] | 0.917 | 0.937 | — | 48 |
| `bigru` | `standard` | 4 | `exato` | `pytorch-bigru-cpu` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | — | 48 |
| `bigru` | `standard` | 5 | `exato` | `pytorch-bigru-cpu` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | — | 48 |
| `bigru` | `standard` | 6 | `exato` | `pytorch-bigru-cpu` | — | 0.812 | [0.688, 0.917] | 0.667 | 0.812 | — | 48 |
| `bigru` | `standard` | 7 | `exato` | `pytorch-bigru-cpu` | — | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | — | 48 |
| `bigru` | `standard` | 8 | `exato` | `pytorch-bigru-cpu` | — | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | — | 48 |
| `bigru` | `standard` | 9 | `exato` | `pytorch-bigru-cpu` | — | 0.958 | [0.875, 1.000] | 0.958 | 0.958 | — | 48 |
| `bow_unigram` | `standard` | 0 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 1 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 2 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 3 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 4 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 5 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 6 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 7 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 8 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `standard` | 9 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `discocat_tensor` | `standard` | 0 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.500 | [0.417, 0.583] | 0.083 | 0.499 | — | 48 |
| `discocat_tensor` | `standard` | 1 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.542 | [0.437, 0.646] | 0.208 | 0.534 | — | 48 |
| `discocat_tensor` | `standard` | 2 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.479 | [0.396, 0.562] | 0.083 | 0.460 | — | 48 |
| `discocat_tensor` | `standard` | 3 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.583 | [0.458, 0.729] | 0.333 | 0.583 | — | 48 |
| `discocat_tensor` | `standard` | 4 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.479 | [0.354, 0.604] | 0.167 | 0.479 | — | 48 |
| `discocat_tensor` | `standard` | 5 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | — | 48 |
| `discocat_tensor` | `standard` | 6 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.458 | [0.333, 0.563] | 0.125 | 0.457 | — | 48 |
| `discocat_tensor` | `standard` | 7 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.646 | [0.542, 0.750] | 0.333 | 0.644 | — | 48 |
| `discocat_tensor` | `standard` | 8 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.542 | [0.438, 0.646] | 0.208 | 0.541 | — | 48 |
| `discocat_tensor` | `standard` | 9 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.521 | [0.438, 0.604] | 0.125 | 0.516 | — | 48 |
| `ngram_12` | `standard` | 0 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.354, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 1 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.333, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 2 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.354, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 3 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.333, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 4 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.354, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 5 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.354, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 6 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.354, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 7 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.354, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 8 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.333, 0.729] | 0.500 | 0.542 | — | 48 |
| `ngram_12` | `standard` | 9 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.542 | [0.354, 0.729] | 0.500 | 0.542 | — | 48 |
| `quantum_exact` | `standard` | 0 | `exato` | `lambeq-pytorch-exact` | — | 0.438 | [0.333, 0.542] | 0.083 | 0.435 | 0.090 | 48 |
| `quantum_exact` | `standard` | 1 | `exato` | `lambeq-pytorch-exact` | — | 0.667 | [0.542, 0.792] | 0.417 | 0.664 | 0.093 | 48 |
| `quantum_exact` | `standard` | 2 | `exato` | `lambeq-pytorch-exact` | — | 0.521 | [0.417, 0.625] | 0.167 | 0.503 | 0.076 | 48 |
| `quantum_exact` | `standard` | 3 | `exato` | `lambeq-pytorch-exact` | — | 0.604 | [0.458, 0.750] | 0.375 | 0.600 | 0.115 | 48 |
| `quantum_exact` | `standard` | 4 | `exato` | `lambeq-pytorch-exact` | — | 0.771 | [0.646, 0.896] | 0.625 | 0.766 | 0.094 | 48 |
| `quantum_exact` | `standard` | 5 | `exato` | `lambeq-pytorch-exact` | — | 0.562 | [0.438, 0.688] | 0.250 | 0.561 | 0.082 | 48 |
| `quantum_exact` | `standard` | 6 | `exato` | `lambeq-pytorch-exact` | — | 0.667 | [0.562, 0.771] | 0.375 | 0.664 | 0.113 | 48 |
| `quantum_exact` | `standard` | 7 | `exato` | `lambeq-pytorch-exact` | — | 0.542 | [0.417, 0.667] | 0.250 | 0.541 | 0.105 | 48 |
| `quantum_exact` | `standard` | 8 | `exato` | `lambeq-pytorch-exact` | — | 0.625 | [0.479, 0.771] | 0.458 | 0.619 | 0.094 | 48 |
| `quantum_exact` | `standard` | 9 | `exato` | `lambeq-pytorch-exact` | — | 0.708 | [0.562, 0.833] | 0.542 | 0.704 | 0.095 | 48 |
| `quantum_shots` | `standard` | 0 | `shots` | `qiskit-aer-shots` | 1024 | 0.417 | [0.292, 0.542] | 0.125 | 0.413 | 0.081 | 48 |
| `quantum_shots` | `standard` | 1 | `shots` | `qiskit-aer-shots` | 1024 | 0.646 | [0.521, 0.771] | 0.375 | 0.646 | 0.076 | 48 |
| `quantum_shots` | `standard` | 2 | `shots` | `qiskit-aer-shots` | 1024 | 0.521 | [0.438, 0.604] | 0.125 | 0.503 | 0.069 | 48 |
| `quantum_shots` | `standard` | 3 | `shots` | `qiskit-aer-shots` | 1024 | 0.562 | [0.417, 0.688] | 0.292 | 0.561 | 0.093 | 48 |
| `quantum_shots` | `standard` | 4 | `shots` | `qiskit-aer-shots` | 1024 | 0.771 | [0.625, 0.896] | 0.667 | 0.768 | 0.080 | 48 |
| `quantum_shots` | `standard` | 5 | `shots` | `qiskit-aer-shots` | 1024 | 0.521 | [0.396, 0.646] | 0.208 | 0.510 | 0.071 | 48 |
| `quantum_shots` | `standard` | 6 | `shots` | `qiskit-aer-shots` | 1024 | 0.708 | [0.583, 0.812] | 0.458 | 0.704 | 0.088 | 48 |
| `quantum_shots` | `standard` | 7 | `shots` | `qiskit-aer-shots` | 1024 | 0.562 | [0.417, 0.708] | 0.333 | 0.562 | 0.086 | 48 |
| `quantum_shots` | `standard` | 8 | `shots` | `qiskit-aer-shots` | 1024 | 0.667 | [0.521, 0.792] | 0.458 | 0.657 | 0.079 | 48 |
| `quantum_shots` | `standard` | 9 | `shots` | `qiskit-aer-shots` | 1024 | 0.750 | [0.625, 0.875] | 0.583 | 0.748 | 0.077 | 48 |
| `bigru` | `family_holdout` | 0 | `exato` | `pytorch-bigru-cpu` | — | 0.512 | [0.475, 0.550] | 0.050 | 0.380 | — | 80 |
| `bigru` | `family_holdout` | 1 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.500, 0.750] | 0.475 | 0.621 | — | 80 |
| `bigru` | `family_holdout` | 2 | `exato` | `pytorch-bigru-cpu` | — | 0.663 | [0.525, 0.800] | 0.600 | 0.662 | — | 80 |
| `bigru` | `family_holdout` | 3 | `exato` | `pytorch-bigru-cpu` | — | 0.887 | [0.788, 0.963] | 0.850 | 0.887 | — | 80 |
| `bigru` | `family_holdout` | 4 | `exato` | `pytorch-bigru-cpu` | — | 0.663 | [0.525, 0.787] | 0.550 | 0.662 | — | 80 |
| `bigru` | `family_holdout` | 5 | `exato` | `pytorch-bigru-cpu` | — | 0.738 | [0.613, 0.863] | 0.675 | 0.737 | — | 80 |
| `bigru` | `family_holdout` | 6 | `exato` | `pytorch-bigru-cpu` | — | 0.887 | [0.787, 0.963] | 0.850 | 0.887 | — | 80 |
| `bigru` | `family_holdout` | 7 | `exato` | `pytorch-bigru-cpu` | — | 0.438 | [0.375, 0.500] | 0.025 | 0.322 | — | 80 |
| `bigru` | `family_holdout` | 8 | `exato` | `pytorch-bigru-cpu` | — | 0.787 | [0.662, 0.887] | 0.725 | 0.787 | — | 80 |
| `bigru` | `family_holdout` | 9 | `exato` | `pytorch-bigru-cpu` | — | 0.425 | [0.338, 0.500] | 0.075 | 0.387 | — | 80 |
| `bow_unigram` | `family_holdout` | 0 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 1 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 2 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 3 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 4 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 5 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 6 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 7 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 8 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `bow_unigram` | `family_holdout` | 9 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 80 |
| `discocat_tensor` | `family_holdout` | 0 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.500 | [0.412, 0.587] | 0.150 | 0.500 | — | 80 |
| `discocat_tensor` | `family_holdout` | 1 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.700 | [0.600, 0.800] | 0.475 | 0.700 | — | 80 |
| `discocat_tensor` | `family_holdout` | 2 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.450 | [0.338, 0.562] | 0.200 | 0.450 | — | 80 |
| `discocat_tensor` | `family_holdout` | 3 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.600 | [0.512, 0.688] | 0.300 | 0.594 | — | 80 |
| `discocat_tensor` | `family_holdout` | 4 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.550 | [0.450, 0.650] | 0.250 | 0.549 | — | 80 |
| `discocat_tensor` | `family_holdout` | 5 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.913 | [0.850, 0.963] | 0.825 | 0.912 | — | 80 |
| `discocat_tensor` | `family_holdout` | 6 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.900 | [0.812, 0.975] | 0.850 | 0.900 | — | 80 |
| `discocat_tensor` | `family_holdout` | 7 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.725 | [0.625, 0.825] | 0.525 | 0.725 | — | 80 |
| `discocat_tensor` | `family_holdout` | 8 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.800 | [0.700, 0.887] | 0.675 | 0.800 | — | 80 |
| `discocat_tensor` | `family_holdout` | 9 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.550 | [0.463, 0.637] | 0.200 | 0.550 | — | 80 |
| `ngram_12` | `family_holdout` | 0 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 1 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 2 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 3 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 4 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 5 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 6 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 7 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 8 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `ngram_12` | `family_holdout` | 9 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.200 | [0.100, 0.312] | 0.125 | 0.198 | — | 80 |
| `quantum_exact` | `family_holdout` | 0 | `exato` | `lambeq-pytorch-exact` | — | 0.550 | [0.463, 0.637] | 0.225 | 0.531 | 0.033 | 80 |
| `quantum_exact` | `family_holdout` | 1 | `exato` | `lambeq-pytorch-exact` | — | 0.650 | [0.537, 0.762] | 0.450 | 0.650 | 0.022 | 80 |
| `quantum_exact` | `family_holdout` | 2 | `exato` | `lambeq-pytorch-exact` | — | 0.500 | [0.400, 0.600] | 0.200 | 0.499 | 0.024 | 80 |
| `quantum_exact` | `family_holdout` | 3 | `exato` | `lambeq-pytorch-exact` | — | 0.500 | [0.388, 0.613] | 0.275 | 0.497 | 0.036 | 80 |
| `quantum_exact` | `family_holdout` | 4 | `exato` | `lambeq-pytorch-exact` | — | 0.562 | [0.463, 0.650] | 0.250 | 0.530 | 0.041 | 80 |
| `quantum_exact` | `family_holdout` | 5 | `exato` | `lambeq-pytorch-exact` | — | 0.625 | [0.525, 0.725] | 0.350 | 0.625 | 0.021 | 80 |
| `quantum_exact` | `family_holdout` | 6 | `exato` | `lambeq-pytorch-exact` | — | 0.450 | [0.375, 0.525] | 0.100 | 0.450 | 0.037 | 80 |
| `quantum_exact` | `family_holdout` | 7 | `exato` | `lambeq-pytorch-exact` | — | 0.625 | [0.512, 0.725] | 0.375 | 0.613 | 0.036 | 80 |
| `quantum_exact` | `family_holdout` | 8 | `exato` | `lambeq-pytorch-exact` | — | 0.512 | [0.425, 0.600] | 0.175 | 0.499 | 0.027 | 80 |
| `quantum_exact` | `family_holdout` | 9 | `exato` | `lambeq-pytorch-exact` | — | 0.363 | [0.263, 0.475] | 0.150 | 0.339 | 0.031 | 80 |
| `quantum_shots` | `family_holdout` | 0 | `shots` | `qiskit-aer-shots` | 1024 | 0.613 | [0.525, 0.700] | 0.300 | 0.610 | 0.008 | 80 |
| `quantum_shots` | `family_holdout` | 1 | `shots` | `qiskit-aer-shots` | 1024 | 0.562 | [0.450, 0.675] | 0.325 | 0.557 | 0.006 | 80 |
| `quantum_shots` | `family_holdout` | 2 | `shots` | `qiskit-aer-shots` | 1024 | 0.438 | [0.338, 0.537] | 0.150 | 0.422 | 0.006 | 80 |
| `quantum_shots` | `family_holdout` | 3 | `shots` | `qiskit-aer-shots` | 1024 | 0.475 | [0.363, 0.588] | 0.250 | 0.472 | 0.009 | 80 |
| `quantum_shots` | `family_holdout` | 4 | `shots` | `qiskit-aer-shots` | 1024 | 0.438 | [0.338, 0.525] | 0.125 | 0.437 | 0.010 | 80 |
| `quantum_shots` | `family_holdout` | 5 | `shots` | `qiskit-aer-shots` | 1024 | 0.625 | [0.537, 0.713] | 0.325 | 0.625 | 0.005 | 80 |
| `quantum_shots` | `family_holdout` | 6 | `shots` | `qiskit-aer-shots` | 1024 | 0.487 | [0.412, 0.575] | 0.125 | 0.484 | 0.009 | 80 |
| `quantum_shots` | `family_holdout` | 7 | `shots` | `qiskit-aer-shots` | 1024 | 0.688 | [0.588, 0.775] | 0.450 | 0.686 | 0.009 | 80 |
| `quantum_shots` | `family_holdout` | 8 | `shots` | `qiskit-aer-shots` | 1024 | 0.488 | [0.400, 0.575] | 0.150 | 0.441 | 0.007 | 80 |
| `quantum_shots` | `family_holdout` | 9 | `shots` | `qiskit-aer-shots` | 1024 | 0.463 | [0.350, 0.587] | 0.250 | 0.462 | 0.007 | 80 |
| `bigru` | `lexical_holdout` | 0 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.590 | — | 48 |
| `bigru` | `lexical_holdout` | 1 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.625 | — | 48 |
| `bigru` | `lexical_holdout` | 2 | `exato` | `pytorch-bigru-cpu` | — | 0.458 | [0.396, 0.500] | 0.000 | 0.408 | — | 48 |
| `bigru` | `lexical_holdout` | 3 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.590 | — | 48 |
| `bigru` | `lexical_holdout` | 4 | `exato` | `pytorch-bigru-cpu` | — | 0.583 | [0.521, 0.667] | 0.167 | 0.531 | — | 48 |
| `bigru` | `lexical_holdout` | 5 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.619 | — | 48 |
| `bigru` | `lexical_holdout` | 6 | `exato` | `pytorch-bigru-cpu` | — | 0.583 | [0.521, 0.667] | 0.167 | 0.496 | — | 48 |
| `bigru` | `lexical_holdout` | 7 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.578 | — | 48 |
| `bigru` | `lexical_holdout` | 8 | `exato` | `pytorch-bigru-cpu` | — | 0.542 | [0.500, 0.604] | 0.083 | 0.542 | — | 48 |
| `bigru` | `lexical_holdout` | 9 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.625 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 0 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 1 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 2 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 3 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 4 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 5 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 6 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 7 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 8 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `bow_unigram` | `lexical_holdout` | 9 | `exato` | `sklearn-tfidf-unigram-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 0 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.417 | [0.312, 0.521] | 0.083 | 0.416 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 1 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.312 | [0.188, 0.438] | 0.083 | 0.312 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 2 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.542 | [0.458, 0.625] | 0.125 | 0.534 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 3 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.542 | [0.396, 0.688] | 0.292 | 0.541 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 4 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.521 | [0.396, 0.646] | 0.208 | 0.521 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 5 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.542 | [0.438, 0.646] | 0.167 | 0.541 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 6 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.354 | [0.229, 0.479] | 0.083 | 0.354 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 7 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.417 | [0.312, 0.521] | 0.083 | 0.413 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 8 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.562 | [0.438, 0.688] | 0.250 | 0.538 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 9 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.500 | [0.438, 0.562] | 0.042 | 0.499 | — | 48 |
| `ngram_12` | `lexical_holdout` | 0 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 1 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 2 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 3 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 4 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 5 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 6 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 7 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 8 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `ngram_12` | `lexical_holdout` | 9 | `exato` | `sklearn-tfidf-ngram12-logreg` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | — | 48 |
| `quantum_exact` | `lexical_holdout` | 0 | `exato` | `lambeq-pytorch-exact` | — | 0.417 | [0.312, 0.521] | 0.083 | 0.390 | 0.056 | 48 |
| `quantum_exact` | `lexical_holdout` | 1 | `exato` | `lambeq-pytorch-exact` | — | 0.625 | [0.500, 0.750] | 0.375 | 0.622 | 0.109 | 48 |
| `quantum_exact` | `lexical_holdout` | 2 | `exato` | `lambeq-pytorch-exact` | — | 0.396 | [0.250, 0.542] | 0.167 | 0.389 | 0.098 | 48 |
| `quantum_exact` | `lexical_holdout` | 3 | `exato` | `lambeq-pytorch-exact` | — | 0.479 | [0.333, 0.625] | 0.250 | 0.477 | 0.110 | 48 |
| `quantum_exact` | `lexical_holdout` | 4 | `exato` | `lambeq-pytorch-exact` | — | 0.458 | [0.333, 0.583] | 0.167 | 0.457 | 0.113 | 48 |
| `quantum_exact` | `lexical_holdout` | 5 | `exato` | `lambeq-pytorch-exact` | — | 0.375 | [0.250, 0.500] | 0.083 | 0.375 | 0.089 | 48 |
| `quantum_exact` | `lexical_holdout` | 6 | `exato` | `lambeq-pytorch-exact` | — | 0.562 | [0.417, 0.708] | 0.333 | 0.561 | 0.090 | 48 |
| `quantum_exact` | `lexical_holdout` | 7 | `exato` | `lambeq-pytorch-exact` | — | 0.562 | [0.417, 0.708] | 0.333 | 0.562 | 0.066 | 48 |
| `quantum_exact` | `lexical_holdout` | 8 | `exato` | `lambeq-pytorch-exact` | — | 0.521 | [0.396, 0.646] | 0.208 | 0.521 | 0.089 | 48 |
| `quantum_exact` | `lexical_holdout` | 9 | `exato` | `lambeq-pytorch-exact` | — | 0.479 | [0.396, 0.562] | 0.083 | 0.479 | 0.103 | 48 |
| `quantum_shots` | `lexical_holdout` | 0 | `shots` | `qiskit-aer-shots` | 1024 | 0.458 | [0.354, 0.583] | 0.125 | 0.450 | 0.043 | 48 |
| `quantum_shots` | `lexical_holdout` | 1 | `shots` | `qiskit-aer-shots` | 1024 | 0.646 | [0.521, 0.771] | 0.375 | 0.642 | 0.090 | 48 |
| `quantum_shots` | `lexical_holdout` | 2 | `shots` | `qiskit-aer-shots` | 1024 | 0.417 | [0.271, 0.562] | 0.208 | 0.417 | 0.088 | 48 |
| `quantum_shots` | `lexical_holdout` | 3 | `shots` | `qiskit-aer-shots` | 1024 | 0.500 | [0.375, 0.646] | 0.250 | 0.499 | 0.085 | 48 |
| `quantum_shots` | `lexical_holdout` | 4 | `shots` | `qiskit-aer-shots` | 1024 | 0.438 | [0.312, 0.583] | 0.167 | 0.437 | 0.083 | 48 |
| `quantum_shots` | `lexical_holdout` | 5 | `shots` | `qiskit-aer-shots` | 1024 | 0.438 | [0.312, 0.562] | 0.125 | 0.435 | 0.067 | 48 |
| `quantum_shots` | `lexical_holdout` | 6 | `shots` | `qiskit-aer-shots` | 1024 | 0.479 | [0.354, 0.625] | 0.208 | 0.473 | 0.077 | 48 |
| `quantum_shots` | `lexical_holdout` | 7 | `shots` | `qiskit-aer-shots` | 1024 | 0.521 | [0.375, 0.667] | 0.292 | 0.519 | 0.059 | 48 |
| `quantum_shots` | `lexical_holdout` | 8 | `shots` | `qiskit-aer-shots` | 1024 | 0.521 | [0.396, 0.646] | 0.208 | 0.519 | 0.074 | 48 |
| `quantum_shots` | `lexical_holdout` | 9 | `shots` | `qiskit-aer-shots` | 1024 | 0.583 | [0.479, 0.688] | 0.250 | 0.564 | 0.088 | 48 |

Taxa média de pós-seleção por família:

- `ablation_order_ignored` (`exato`, seed `0`): adjetivo+negacao: 0.065, locativo+negacao: 0.034
- `ablation_order_ignored` (`exato`, seed `1`): adjetivo+negacao: 0.065, locativo+negacao: 0.032
- `ablation_order_ignored` (`exato`, seed `2`): adjetivo+negacao: 0.058, locativo+negacao: 0.032
- `ablation_order_ignored` (`exato`, seed `3`): adjetivo+negacao: 0.065, locativo+negacao: 0.030
- `ablation_order_ignored` (`exato`, seed `4`): adjetivo+negacao: 0.063, locativo+negacao: 0.033
- `ablation_order_ignored` (`exato`, seed `5`): adjetivo+negacao: 0.067, locativo+negacao: 0.033
- `ablation_order_ignored` (`exato`, seed `6`): adjetivo+negacao: 0.061, locativo+negacao: 0.030
- `ablation_order_ignored` (`exato`, seed `7`): adjetivo+negacao: 0.058, locativo+negacao: 0.028
- `ablation_order_ignored` (`exato`, seed `8`): adjetivo+negacao: 0.069, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `9`): adjetivo+negacao: 0.058, locativo+negacao: 0.030
- `ablation_scrambled_structure` (`exato`, seed `0`): adjetivo+negacao: 0.026, locativo+negacao: 0.010
- `ablation_scrambled_structure` (`exato`, seed `1`): adjetivo+negacao: 0.020, locativo+negacao: 0.012
- `ablation_scrambled_structure` (`exato`, seed `2`): adjetivo+negacao: 0.033, locativo+negacao: 0.014
- `ablation_scrambled_structure` (`exato`, seed `3`): adjetivo+negacao: 0.050, locativo+negacao: 0.022
- `ablation_scrambled_structure` (`exato`, seed `4`): adjetivo+negacao: 0.038, locativo+negacao: 0.011
- `ablation_scrambled_structure` (`exato`, seed `5`): adjetivo+negacao: 0.064, locativo+negacao: 0.027
- `ablation_scrambled_structure` (`exato`, seed `6`): adjetivo+negacao: 0.037, locativo+negacao: 0.020
- `ablation_scrambled_structure` (`exato`, seed `7`): adjetivo+negacao: 0.037, locativo+negacao: 0.015
- `ablation_scrambled_structure` (`exato`, seed `8`): adjetivo+negacao: 0.037, locativo+negacao: 0.018
- `ablation_scrambled_structure` (`exato`, seed `9`): adjetivo+negacao: 0.048, locativo+negacao: 0.021
- `ablation_order_ignored` (`exato`, seed `0`): adjetivo: 0.182, adjetivo+negacao: 0.089, locativo: 0.052, locativo+negacao: 0.025, negacao: 0.120, svo: 0.242
- `ablation_order_ignored` (`exato`, seed `1`): adjetivo: 0.093, adjetivo+negacao: 0.047, locativo: 0.029, locativo+negacao: 0.015, negacao: 0.080, svo: 0.159
- `ablation_order_ignored` (`exato`, seed `2`): adjetivo: 0.108, adjetivo+negacao: 0.058, locativo: 0.078, locativo+negacao: 0.042, negacao: 0.110, svo: 0.207
- `ablation_order_ignored` (`exato`, seed `3`): adjetivo: 0.112, adjetivo+negacao: 0.059, locativo: 0.047, locativo+negacao: 0.026, negacao: 0.097, svo: 0.186
- `ablation_order_ignored` (`exato`, seed `4`): adjetivo: 0.148, adjetivo+negacao: 0.072, locativo: 0.068, locativo+negacao: 0.032, negacao: 0.124, svo: 0.253
- `ablation_order_ignored` (`exato`, seed `5`): adjetivo: 0.094, adjetivo+negacao: 0.049, locativo: 0.033, locativo+negacao: 0.015, negacao: 0.158, svo: 0.285
- `ablation_order_ignored` (`exato`, seed `6`): adjetivo: 0.160, adjetivo+negacao: 0.078, locativo: 0.075, locativo+negacao: 0.034, negacao: 0.123, svo: 0.252
- `ablation_order_ignored` (`exato`, seed `7`): adjetivo: 0.098, adjetivo+negacao: 0.049, locativo: 0.044, locativo+negacao: 0.022, negacao: 0.097, svo: 0.193
- `ablation_order_ignored` (`exato`, seed `8`): adjetivo: 0.118, adjetivo+negacao: 0.058, locativo: 0.084, locativo+negacao: 0.041, negacao: 0.109, svo: 0.222
- `ablation_order_ignored` (`exato`, seed `9`): adjetivo: 0.129, adjetivo+negacao: 0.060, locativo: 0.070, locativo+negacao: 0.033, negacao: 0.131, svo: 0.278
- `ablation_scrambled_structure` (`exato`, seed `0`): adjetivo: 0.089, adjetivo+negacao: 0.052, locativo: 0.039, locativo+negacao: 0.028, negacao: 0.130, svo: 0.248
- `ablation_scrambled_structure` (`exato`, seed `1`): adjetivo: 0.162, adjetivo+negacao: 0.036, locativo: 0.077, locativo+negacao: 0.009, negacao: 0.069, svo: 0.226
- `ablation_scrambled_structure` (`exato`, seed `2`): adjetivo: 0.198, adjetivo+negacao: 0.049, locativo: 0.095, locativo+negacao: 0.019, negacao: 0.131, svo: 0.241
- `ablation_scrambled_structure` (`exato`, seed `3`): adjetivo: 0.113, adjetivo+negacao: 0.015, locativo: 0.085, locativo+negacao: 0.022, negacao: 0.066, svo: 0.314
- `ablation_scrambled_structure` (`exato`, seed `4`): adjetivo: 0.081, adjetivo+negacao: 0.021, locativo: 0.057, locativo+negacao: 0.018, negacao: 0.054, svo: 0.259
- `ablation_scrambled_structure` (`exato`, seed `5`): adjetivo: 0.173, adjetivo+negacao: 0.031, locativo: 0.056, locativo+negacao: 0.019, negacao: 0.027, svo: 0.117
- `ablation_scrambled_structure` (`exato`, seed `6`): adjetivo: 0.211, adjetivo+negacao: 0.058, locativo: 0.055, locativo+negacao: 0.008, negacao: 0.073, svo: 0.159
- `ablation_scrambled_structure` (`exato`, seed `7`): adjetivo: 0.129, adjetivo+negacao: 0.019, locativo: 0.062, locativo+negacao: 0.011, negacao: 0.038, svo: 0.208
- `ablation_scrambled_structure` (`exato`, seed `8`): adjetivo: 0.141, adjetivo+negacao: 0.036, locativo: 0.062, locativo+negacao: 0.014, negacao: 0.067, svo: 0.350
- `ablation_scrambled_structure` (`exato`, seed `9`): adjetivo: 0.084, adjetivo+negacao: 0.028, locativo: 0.047, locativo+negacao: 0.025, negacao: 0.096, svo: 0.223
- `ablation_order_ignored` (`exato`, seed `0`): adjetivo: 0.129, adjetivo+negacao: 0.055, locativo: 0.062, locativo+negacao: 0.034, negacao: 0.113, svo: 0.207
- `ablation_order_ignored` (`exato`, seed `1`): adjetivo: 0.124, adjetivo+negacao: 0.065, locativo: 0.063, locativo+negacao: 0.034, negacao: 0.132, svo: 0.252
- `ablation_order_ignored` (`exato`, seed `2`): adjetivo: 0.107, adjetivo+negacao: 0.059, locativo: 0.084, locativo+negacao: 0.025, negacao: 0.112, svo: 0.236
- `ablation_order_ignored` (`exato`, seed `3`): adjetivo: 0.127, adjetivo+negacao: 0.062, locativo: 0.056, locativo+negacao: 0.042, negacao: 0.121, svo: 0.254
- `ablation_order_ignored` (`exato`, seed `4`): adjetivo: 0.103, adjetivo+negacao: 0.062, locativo: 0.061, locativo+negacao: 0.031, negacao: 0.122, svo: 0.250
- `ablation_order_ignored` (`exato`, seed `5`): adjetivo: 0.114, adjetivo+negacao: 0.062, locativo: 0.054, locativo+negacao: 0.030, negacao: 0.135, svo: 0.267
- `ablation_order_ignored` (`exato`, seed `6`): adjetivo: 0.109, adjetivo+negacao: 0.059, locativo: 0.071, locativo+negacao: 0.027, negacao: 0.103, svo: 0.233
- `ablation_order_ignored` (`exato`, seed `7`): adjetivo: 0.127, adjetivo+negacao: 0.052, locativo: 0.055, locativo+negacao: 0.024, negacao: 0.116, svo: 0.265
- `ablation_order_ignored` (`exato`, seed `8`): adjetivo: 0.115, adjetivo+negacao: 0.061, locativo: 0.048, locativo+negacao: 0.031, negacao: 0.113, svo: 0.297
- `ablation_order_ignored` (`exato`, seed `9`): adjetivo: 0.114, adjetivo+negacao: 0.051, locativo: 0.058, locativo+negacao: 0.030, negacao: 0.113, svo: 0.237
- `ablation_scrambled_structure` (`exato`, seed `0`): adjetivo: 0.174, adjetivo+negacao: 0.038, locativo: 0.072, locativo+negacao: 0.015, negacao: 0.075, svo: 0.240
- `ablation_scrambled_structure` (`exato`, seed `1`): adjetivo: 0.234, adjetivo+negacao: 0.075, locativo: 0.051, locativo+negacao: 0.020, negacao: 0.102, svo: 0.390
- `ablation_scrambled_structure` (`exato`, seed `2`): adjetivo: 0.120, adjetivo+negacao: 0.017, locativo: 0.064, locativo+negacao: 0.005, negacao: 0.020, svo: 0.269
- `ablation_scrambled_structure` (`exato`, seed `3`): adjetivo: 0.085, adjetivo+negacao: 0.038, locativo: 0.098, locativo+negacao: 0.014, negacao: 0.036, svo: 0.343
- `ablation_scrambled_structure` (`exato`, seed `4`): adjetivo: 0.134, adjetivo+negacao: 0.028, locativo: 0.018, locativo+negacao: 0.027, negacao: 0.067, svo: 0.211
- `ablation_scrambled_structure` (`exato`, seed `5`): adjetivo: 0.117, adjetivo+negacao: 0.041, locativo: 0.038, locativo+negacao: 0.021, negacao: 0.046, svo: 0.205
- `ablation_scrambled_structure` (`exato`, seed `6`): adjetivo: 0.112, adjetivo+negacao: 0.042, locativo: 0.059, locativo+negacao: 0.024, negacao: 0.073, svo: 0.265
- `ablation_scrambled_structure` (`exato`, seed `7`): adjetivo: 0.154, adjetivo+negacao: 0.027, locativo: 0.061, locativo+negacao: 0.008, negacao: 0.085, svo: 0.352
- `ablation_scrambled_structure` (`exato`, seed `8`): adjetivo: 0.323, adjetivo+negacao: 0.032, locativo: 0.077, locativo+negacao: 0.025, negacao: 0.051, svo: 0.263
- `ablation_scrambled_structure` (`exato`, seed `9`): adjetivo: 0.110, adjetivo+negacao: 0.033, locativo: 0.056, locativo+negacao: 0.005, negacao: 0.025, svo: 0.175
- `quantum_exact` (`exato`, seed `0`): adjetivo: 0.143, adjetivo+negacao: 0.017, locativo: 0.065, locativo+negacao: 0.021, negacao: 0.030, svo: 0.265
- `quantum_exact` (`exato`, seed `1`): adjetivo: 0.153, adjetivo+negacao: 0.042, locativo: 0.047, locativo+negacao: 0.024, negacao: 0.062, svo: 0.233
- `quantum_exact` (`exato`, seed `2`): adjetivo: 0.088, adjetivo+negacao: 0.020, locativo: 0.065, locativo+negacao: 0.008, negacao: 0.027, svo: 0.251
- `quantum_exact` (`exato`, seed `3`): adjetivo: 0.165, adjetivo+negacao: 0.056, locativo: 0.076, locativo+negacao: 0.031, negacao: 0.089, svo: 0.276
- `quantum_exact` (`exato`, seed `4`): adjetivo: 0.119, adjetivo+negacao: 0.045, locativo: 0.072, locativo+negacao: 0.016, negacao: 0.044, svo: 0.265
- `quantum_exact` (`exato`, seed `5`): adjetivo: 0.083, adjetivo+negacao: 0.030, locativo: 0.076, locativo+negacao: 0.010, negacao: 0.056, svo: 0.239
- `quantum_exact` (`exato`, seed `6`): adjetivo: 0.130, adjetivo+negacao: 0.052, locativo: 0.098, locativo+negacao: 0.016, negacao: 0.125, svo: 0.258
- `quantum_exact` (`exato`, seed `7`): adjetivo: 0.114, adjetivo+negacao: 0.045, locativo: 0.122, locativo+negacao: 0.017, negacao: 0.092, svo: 0.238
- `quantum_exact` (`exato`, seed `8`): adjetivo: 0.114, adjetivo+negacao: 0.025, locativo: 0.084, locativo+negacao: 0.028, negacao: 0.069, svo: 0.246
- `quantum_exact` (`exato`, seed `9`): adjetivo: 0.144, adjetivo+negacao: 0.051, locativo: 0.061, locativo+negacao: 0.017, negacao: 0.068, svo: 0.228
- `quantum_shots` (`shots`, seed `0`): adjetivo: 0.142, adjetivo+negacao: 0.004, locativo: 0.064, locativo+negacao: 0.005, negacao: 0.006, svo: 0.263
- `quantum_shots` (`shots`, seed `1`): adjetivo: 0.154, adjetivo+negacao: 0.013, locativo: 0.046, locativo+negacao: 0.005, negacao: 0.016, svo: 0.224
- `quantum_shots` (`shots`, seed `2`): adjetivo: 0.090, adjetivo+negacao: 0.005, locativo: 0.065, locativo+negacao: 0.002, negacao: 0.007, svo: 0.243
- `quantum_shots` (`shots`, seed `3`): adjetivo: 0.171, adjetivo+negacao: 0.014, locativo: 0.073, locativo+negacao: 0.008, negacao: 0.021, svo: 0.272
- `quantum_shots` (`shots`, seed `4`): adjetivo: 0.121, adjetivo+negacao: 0.012, locativo: 0.069, locativo+negacao: 0.004, negacao: 0.011, svo: 0.264
- `quantum_shots` (`shots`, seed `5`): adjetivo: 0.087, adjetivo+negacao: 0.007, locativo: 0.077, locativo+negacao: 0.003, negacao: 0.014, svo: 0.240
- `quantum_shots` (`shots`, seed `6`): adjetivo: 0.128, adjetivo+negacao: 0.014, locativo: 0.097, locativo+negacao: 0.004, negacao: 0.030, svo: 0.256
- `quantum_shots` (`shots`, seed `7`): adjetivo: 0.119, adjetivo+negacao: 0.011, locativo: 0.123, locativo+negacao: 0.004, negacao: 0.019, svo: 0.239
- `quantum_shots` (`shots`, seed `8`): adjetivo: 0.117, adjetivo+negacao: 0.006, locativo: 0.088, locativo+negacao: 0.007, negacao: 0.014, svo: 0.241
- `quantum_shots` (`shots`, seed `9`): adjetivo: 0.141, adjetivo+negacao: 0.012, locativo: 0.063, locativo+negacao: 0.005, negacao: 0.013, svo: 0.225
- `quantum_exact` (`exato`, seed `0`): adjetivo+negacao: 0.047, locativo+negacao: 0.019
- `quantum_exact` (`exato`, seed `1`): adjetivo+negacao: 0.028, locativo+negacao: 0.017
- `quantum_exact` (`exato`, seed `2`): adjetivo+negacao: 0.036, locativo+negacao: 0.012
- `quantum_exact` (`exato`, seed `3`): adjetivo+negacao: 0.049, locativo+negacao: 0.024
- `quantum_exact` (`exato`, seed `4`): adjetivo+negacao: 0.052, locativo+negacao: 0.029
- `quantum_exact` (`exato`, seed `5`): adjetivo+negacao: 0.030, locativo+negacao: 0.012
- `quantum_exact` (`exato`, seed `6`): adjetivo+negacao: 0.043, locativo+negacao: 0.031
- `quantum_exact` (`exato`, seed `7`): adjetivo+negacao: 0.054, locativo+negacao: 0.019
- `quantum_exact` (`exato`, seed `8`): adjetivo+negacao: 0.040, locativo+negacao: 0.013
- `quantum_exact` (`exato`, seed `9`): adjetivo+negacao: 0.046, locativo+negacao: 0.016
- `quantum_shots` (`shots`, seed `0`): adjetivo+negacao: 0.011, locativo+negacao: 0.005
- `quantum_shots` (`shots`, seed `1`): adjetivo+negacao: 0.007, locativo+negacao: 0.004
- `quantum_shots` (`shots`, seed `2`): adjetivo+negacao: 0.009, locativo+negacao: 0.003
- `quantum_shots` (`shots`, seed `3`): adjetivo+negacao: 0.012, locativo+negacao: 0.006
- `quantum_shots` (`shots`, seed `4`): adjetivo+negacao: 0.012, locativo+negacao: 0.007
- `quantum_shots` (`shots`, seed `5`): adjetivo+negacao: 0.007, locativo+negacao: 0.003
- `quantum_shots` (`shots`, seed `6`): adjetivo+negacao: 0.011, locativo+negacao: 0.008
- `quantum_shots` (`shots`, seed `7`): adjetivo+negacao: 0.013, locativo+negacao: 0.005
- `quantum_shots` (`shots`, seed `8`): adjetivo+negacao: 0.010, locativo+negacao: 0.004
- `quantum_shots` (`shots`, seed `9`): adjetivo+negacao: 0.011, locativo+negacao: 0.004
- `quantum_exact` (`exato`, seed `0`): adjetivo: 0.039, adjetivo+negacao: 0.032, locativo: 0.036, locativo+negacao: 0.019, negacao: 0.054, svo: 0.157
- `quantum_exact` (`exato`, seed `1`): adjetivo: 0.175, adjetivo+negacao: 0.061, locativo: 0.053, locativo+negacao: 0.016, negacao: 0.083, svo: 0.263
- `quantum_exact` (`exato`, seed `2`): adjetivo: 0.177, adjetivo+negacao: 0.007, locativo: 0.039, locativo+negacao: 0.007, negacao: 0.057, svo: 0.303
- `quantum_exact` (`exato`, seed `3`): adjetivo: 0.155, adjetivo+negacao: 0.067, locativo: 0.070, locativo+negacao: 0.030, negacao: 0.096, svo: 0.241
- `quantum_exact` (`exato`, seed `4`): adjetivo: 0.209, adjetivo+negacao: 0.047, locativo: 0.058, locativo+negacao: 0.036, negacao: 0.146, svo: 0.181
- `quantum_exact` (`exato`, seed `5`): adjetivo: 0.156, adjetivo+negacao: 0.045, locativo: 0.050, locativo+negacao: 0.022, negacao: 0.102, svo: 0.161
- `quantum_exact` (`exato`, seed `6`): adjetivo: 0.142, adjetivo+negacao: 0.020, locativo: 0.048, locativo+negacao: 0.012, negacao: 0.071, svo: 0.245
- `quantum_exact` (`exato`, seed `7`): adjetivo: 0.075, adjetivo+negacao: 0.018, locativo: 0.071, locativo+negacao: 0.007, negacao: 0.023, svo: 0.202
- `quantum_exact` (`exato`, seed `8`): adjetivo: 0.147, adjetivo+negacao: 0.035, locativo: 0.041, locativo+negacao: 0.014, negacao: 0.076, svo: 0.220
- `quantum_exact` (`exato`, seed `9`): adjetivo: 0.131, adjetivo+negacao: 0.030, locativo: 0.051, locativo+negacao: 0.020, negacao: 0.075, svo: 0.314
- `quantum_shots` (`shots`, seed `0`): adjetivo: 0.044, adjetivo+negacao: 0.008, locativo: 0.032, locativo+negacao: 0.004, negacao: 0.013, svo: 0.158
- `quantum_shots` (`shots`, seed `1`): adjetivo: 0.175, adjetivo+negacao: 0.017, locativo: 0.052, locativo+negacao: 0.005, negacao: 0.020, svo: 0.269
- `quantum_shots` (`shots`, seed `2`): adjetivo: 0.170, adjetivo+negacao: 0.002, locativo: 0.035, locativo+negacao: 0.002, negacao: 0.015, svo: 0.301
- `quantum_shots` (`shots`, seed `3`): adjetivo: 0.151, adjetivo+negacao: 0.020, locativo: 0.067, locativo+negacao: 0.007, negacao: 0.020, svo: 0.244
- `quantum_shots` (`shots`, seed `4`): adjetivo: 0.205, adjetivo+negacao: 0.013, locativo: 0.052, locativo+negacao: 0.006, negacao: 0.034, svo: 0.188
- `quantum_shots` (`shots`, seed `5`): adjetivo: 0.151, adjetivo+negacao: 0.010, locativo: 0.050, locativo+negacao: 0.006, negacao: 0.030, svo: 0.157
- `quantum_shots` (`shots`, seed `6`): adjetivo: 0.142, adjetivo+negacao: 0.005, locativo: 0.047, locativo+negacao: 0.003, negacao: 0.022, svo: 0.243
- `quantum_shots` (`shots`, seed `7`): adjetivo: 0.067, adjetivo+negacao: 0.004, locativo: 0.077, locativo+negacao: 0.002, negacao: 0.006, svo: 0.201
- `quantum_shots` (`shots`, seed `8`): adjetivo: 0.146, adjetivo+negacao: 0.008, locativo: 0.043, locativo+negacao: 0.004, negacao: 0.019, svo: 0.224
- `quantum_shots` (`shots`, seed `9`): adjetivo: 0.133, adjetivo+negacao: 0.006, locativo: 0.050, locativo+negacao: 0.006, negacao: 0.017, svo: 0.316

Gerado automaticamente por `qnlp report` a partir de 240 resultado(s) versionado(s) (commit(s): `bdcdb190a8`, `git_dirty: false`).
<!-- results:end -->

## Como reproduzir

Com Python 3.12 e `uv`, rode a partir da raiz do repositório:

```bash
uv sync --locked --python 3.12
uv run pytest
uv run qnlp report
```

O último comando recria o gráfico e a tabela a partir dos resultados versionados. Ele roda em CPU, sem reservar tempo no computador quântico. Para rodar os experimentos em simulador, veja o [guia de avaliação](docs/avaliacao.md).

## Limites

- **Dados controlados.** São 240 frases feitas com um vocabulário pequeno e regras explícitas de um mundo fictício. O desempenho nesse conjunto tem alcance limitado para textos do cotidiano.
- **Comparação clássica.** A BiGRU ficou à frente na média da divisão padrão. As comparações com novas construções e palavras são feitas em divisões próprias. O estudo não sustenta uma alegação de vantagem quântica.
- **Hardware como demonstração.** As duas rodadas da IBM avaliaram circuitos rasos de frases com sujeito, verbo e objeto. Só parte das repetições passou pela pós-seleção. O resultado descreve essa amostra.

### Perguntas de compreensão

1. O que o projeto tenta descobrir ao transformar frases em circuitos?
2. Por que “Ana ajuda Bia” e “Bia ajuda Ana” viram circuitos diferentes?
3. O que aconteceu quando a estrutura gramatical foi removida ou embaralhada, e qual foi o alcance das execuções na IBM?

**SC-007 — UNVERIFIED.** Falta aplicar as perguntas a duas pessoas leigas que tenham lido apenas este README.

## Como citar

Se utilizar este código, a microgramática ou o conjunto contrastivo, cite o repositório:

```bibtex
@software{oliveira2026qnlpptbr,
  author = {Oliveira, Anthony},
  title  = {qnlp-ptbr: Compositional Quantum NLP for Brazilian Portuguese},
  year   = {2026},
  license = {MIT (code), CC-BY-4.0 (dataset and reports)}
}
```

## Licença

- **Código-fonte:** [MIT License](LICENSE) (Copyright © 2026 Anthony Oliveira).
- **Conjunto de dados próprio e relatórios:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
