# qnlp-ptbr — PLN quântico composicional em português brasileiro

## Resumo

> **Status:** em construção (Fase 1 — setup). Os resultados numéricos e figuras serão preenchidos automaticamente por script nas próximas etapas.

Este projeto implementa uma microgramática de **pregroup** e um conjunto controlado de pares contrastivos em **português brasileiro** para **Processamento de Linguagem Natural Quântico composicional (DisCoCat / `lambeq`)**. Cada frase curta é convertida em um diagrama gramatical e, em seguida, em um circuito quântico parametrizado (`IQPAnsatz`), treinado em simulador local de CPU e comparado de forma honesta com baselines clássicos e ablações estruturais — além de uma demonstração congelada de circuitos rasos em simulador ruidoso e hardware da IBM (quando houver cota). **Nenhuma alegação de vantagem quântica é feita.**

### English Summary

**qnlp-ptbr** builds a controlled **pregroup microgrammar** and a rule-labeled contrastive dataset in **Brazilian Portuguese** for compositional Quantum Natural Language Processing (DisCoCat with `lambeq 0.5.0`). Short Portuguese sentences are deterministically mapped to string diagrams and parameterized `IQPAnsatz` quantum circuits, trained on a local CPU simulator, and evaluated on identical splits against classical baselines (TF-IDF logistic regression, classical DisCoCat tensor networks, and a small order-sensitive neural model) plus structural ablations. No quantum advantage is claimed; every reported metric states its execution origin (exact simulator, shot-based, noisy simulator, or real IBM QPU) and post-selection rate.

## A pergunta

Se transformarmos a gramática de frases em português em circuitos quânticos — ligando palavras de acordo com seus papéis sintáticos —, **essa estrutura ajuda o modelo a distinguir papéis e generalizar para novas construções**, quando comparada a modelos que ignoram a ordem ou embaralham a fiação do circuito?

## A ideia em linguagem simples

Em vez de tratar uma frase como um "saco de palavras" sem ordem, o modelo composicional (**DisCoCat**) trata cada palavra como uma pequena peça com conectores definidos pela gramática. A frase vira um diagrama de conexões, e esse diagrama vira um circuito quântico pequeno (2 a 5 qubits no MVP). Os parâmetros treináveis ficam nas palavras, mas o jeito como eles se ligam depende da gramática. Para uma explicação passo a passo voltada a leigos, veja [docs/conceitos.md](docs/conceitos.md).

## O exemplo do par

Considere o par mínimo:

- **"Ana ajuda Bia"** — sujeito: *Ana* · verbo: *ajuda* · objeto: *Bia*
- **"Bia ajuda Ana"** — sujeito: *Bia* · verbo: *ajuda* · objeto: *Ana*

As duas frases têm **exatamente as mesmas palavras**, mas papéis invertidos. Um classificador *bag-of-words* vê o mesmo vetor para ambas; no modelo composicional, os mesmos blocos de parâmetros são conectados em posições diferentes, gerando circuitos distintos.

![Par mínimo contrastivo "Ana ajuda Bia" versus "Bia ajuda Ana" com papéis gramaticais coloridos na paleta Okabe-Ito: sujeito em azul, verbo em laranja e objeto em verde.](docs/figures/fig1_par_exemplo.svg)

*Par mínimo "Ana ajuda Bia" vs. "Bia ajuda Ana". Observe que as palavras são idênticas, mas os papéis de sujeito (azul) e objeto (verde) trocam de posição.*

## Como a frase vira circuito

```mermaid
flowchart LR
    F["Frase em PT-BR<br/>Ex.: Ana ajuda Bia"] --> P["Análise de pregroup<br/>Ana(n) ajuda(n.r s n.l) Bia(n)"]
    P --> D["Diagrama de strings<br/>Conexões (cups) entre papéis"]
    D --> R["Reescrita<br/>RemoveCupsRewriter"]
    R --> C["Circuito quântico (IQP)<br/>Parâmetros por palavra"]
    C --> M["Medição do fio s<br/>Probabilidade de classe"]
```

![Painel lado a lado mostrando o diagrama de pregroup de "Ana ajuda Bia" (sujeito em azul, verbo em laranja, objeto em verde) e o circuito quântico IQP compilado (3 qubits e 8 parâmetros) com pós-seleção.](docs/figures/fig2_diagrama_circuito.svg)

*Conversão de "Ana ajuda Bia" em circuito IQP (3 qubits, 8 parâmetros). Observe que as cores dos papéis gramaticais (Okabe-Ito) correspondem aos blocos de portas nos fios do circuito.*

## Resultados

<!-- results:start -->
![Gráfico de barras de acurácia balanceada global e por família comparando 8 séries de modelos (exato, shots) com intervalos de confiança e linha de acaso em 0,50.](docs/figures/fig3_resultados.svg)

*Desempenho por família com incerteza (IC 95% no global) e origem explícita (exato, shots). Observe a comparação honesta entre modelos quânticos e baselines clássicos acima da linha pontilhada de acaso (0,50).*

| Modelo | Split | Semente | Origem | Backend | Shots | Acurácia bal. | IC 95% | Acurácia par | F1 macro | Pós-seleção | n |
|---|---|---:|---|---|---:|---:|---|---:|---:|---:|---:|
| `ablation_order_ignored` | `family_holdout` | 0 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.467 | 0.047 | 80 |
| `ablation_order_ignored` | `family_holdout` | 1 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | 0.047 | 80 |
| `ablation_order_ignored` | `family_holdout` | 2 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.467 | 0.046 | 80 |
| `ablation_order_ignored` | `family_holdout` | 3 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.499 | 0.047 | 80 |
| `ablation_order_ignored` | `family_holdout` | 4 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.499 | 0.047 | 80 |
| `ablation_order_ignored` | `family_holdout` | 5 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | 0.046 | 80 |
| `ablation_order_ignored` | `family_holdout` | 6 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.479 | 0.046 | 80 |
| `ablation_order_ignored` | `family_holdout` | 7 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.495 | 0.046 | 80 |
| `ablation_order_ignored` | `family_holdout` | 8 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.484 | 0.046 | 80 |
| `ablation_order_ignored` | `family_holdout` | 9 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.046 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 0 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.450 | [0.362, 0.538] | 0.125 | 0.447 | 0.016 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 1 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.487 | [0.400, 0.575] | 0.150 | 0.478 | 0.032 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 2 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.512 | [0.438, 0.600] | 0.150 | 0.509 | 0.032 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 3 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.550 | [0.463, 0.637] | 0.200 | 0.547 | 0.029 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 4 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.512 | [0.425, 0.600] | 0.175 | 0.511 | 0.030 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 5 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.475 | [0.388, 0.562] | 0.125 | 0.440 | 0.030 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 6 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.550 | [0.463, 0.637] | 0.200 | 0.543 | 0.030 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 7 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.562 | [0.487, 0.637] | 0.200 | 0.562 | 0.023 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 8 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.525 | [0.438, 0.613] | 0.200 | 0.500 | 0.030 | 80 |
| `ablation_scrambled_structure` | `family_holdout` | 9 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.475 | [0.387, 0.562] | 0.150 | 0.474 | 0.029 | 80 |
| `ablation_order_ignored` | `lexical_holdout` | 0 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.112 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 1 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.497 | 0.062 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 2 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | 0.099 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 3 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.092 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 4 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.486 | 0.125 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 5 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | 0.095 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 6 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.497 | 0.098 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 7 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.467 | 0.086 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 8 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.333 | 0.115 | 48 |
| `ablation_order_ignored` | `lexical_holdout` | 9 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.438 | 0.119 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 0 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.542 | [0.438, 0.646] | 0.208 | 0.541 | 0.093 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 1 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.479 | [0.396, 0.542] | 0.042 | 0.460 | 0.154 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 2 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.521 | [0.458, 0.583] | 0.083 | 0.494 | 0.113 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 3 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.604 | [0.479, 0.729] | 0.292 | 0.604 | 0.105 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 4 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.458 | [0.375, 0.542] | 0.042 | 0.443 | 0.103 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 5 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.479 | [0.375, 0.583] | 0.125 | 0.460 | 0.099 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 6 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.479 | [0.375, 0.583] | 0.125 | 0.479 | 0.105 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 7 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.583 | [0.458, 0.708] | 0.292 | 0.580 | 0.081 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 8 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.500 | [0.354, 0.646] | 0.250 | 0.499 | 0.109 | 48 |
| `ablation_scrambled_structure` | `lexical_holdout` | 9 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.479 | [0.396, 0.562] | 0.083 | 0.473 | 0.071 | 48 |
| `ablation_order_ignored` | `standard` | 0 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | 0.108 | 48 |
| `ablation_order_ignored` | `standard` | 1 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.467 | 0.109 | 48 |
| `ablation_order_ignored` | `standard` | 2 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.467 | 0.109 | 48 |
| `ablation_order_ignored` | `standard` | 3 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.499 | 0.109 | 48 |
| `ablation_order_ignored` | `standard` | 4 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.477 | 0.110 | 48 |
| `ablation_order_ignored` | `standard` | 5 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.486 | 0.109 | 48 |
| `ablation_order_ignored` | `standard` | 6 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.497 | 0.109 | 48 |
| `ablation_order_ignored` | `standard` | 7 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.497 | 0.110 | 48 |
| `ablation_order_ignored` | `standard` | 8 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.486 | 0.110 | 48 |
| `ablation_order_ignored` | `standard` | 9 | `exato` | `lambeq-pytorch-exact-order_ignored` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.492 | 0.108 | 48 |
| `ablation_scrambled_structure` | `standard` | 0 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.500 | [0.396, 0.584] | 0.125 | 0.492 | 0.112 | 48 |
| `ablation_scrambled_structure` | `standard` | 1 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.500 | [0.417, 0.583] | 0.083 | 0.499 | 0.166 | 48 |
| `ablation_scrambled_structure` | `standard` | 2 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.500 | [0.396, 0.604] | 0.125 | 0.500 | 0.063 | 48 |
| `ablation_scrambled_structure` | `standard` | 3 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.479 | [0.354, 0.604] | 0.167 | 0.479 | 0.076 | 48 |
| `ablation_scrambled_structure` | `standard` | 4 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.562 | [0.438, 0.688] | 0.250 | 0.561 | 0.066 | 48 |
| `ablation_scrambled_structure` | `standard` | 5 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.375 | [0.250, 0.500] | 0.083 | 0.374 | 0.089 | 48 |
| `ablation_scrambled_structure` | `standard` | 6 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.458 | [0.375, 0.542] | 0.042 | 0.458 | 0.083 | 48 |
| `ablation_scrambled_structure` | `standard` | 7 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.417 | [0.333, 0.479] | 0.000 | 0.400 | 0.077 | 48 |
| `ablation_scrambled_structure` | `standard` | 8 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.562 | [0.438, 0.688] | 0.250 | 0.561 | 0.138 | 48 |
| `ablation_scrambled_structure` | `standard` | 9 | `exato` | `lambeq-pytorch-exact-scrambled_structure` | — | 0.500 | [0.396, 0.604] | 0.125 | 0.499 | 0.112 | 48 |
| `bigru` | `standard` | 0 | `exato` | `pytorch-bigru-cpu` | — | 0.896 | [0.792, 0.979] | 0.833 | 0.896 | — | 48 |
| `bigru` | `standard` | 1 | `exato` | `pytorch-bigru-cpu` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | — | 48 |
| `bigru` | `standard` | 2 | `exato` | `pytorch-bigru-cpu` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | — | 48 |
| `bigru` | `standard` | 3 | `exato` | `pytorch-bigru-cpu` | — | 0.896 | [0.771, 1.000] | 0.875 | 0.896 | — | 48 |
| `bigru` | `standard` | 4 | `exato` | `pytorch-bigru-cpu` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | — | 48 |
| `bigru` | `standard` | 5 | `exato` | `pytorch-bigru-cpu` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | — | 48 |
| `bigru` | `standard` | 6 | `exato` | `pytorch-bigru-cpu` | — | 0.938 | [0.875, 1.000] | 0.875 | 0.937 | — | 48 |
| `bigru` | `standard` | 7 | `exato` | `pytorch-bigru-cpu` | — | 0.958 | [0.896, 1.000] | 0.917 | 0.958 | — | 48 |
| `bigru` | `standard` | 8 | `exato` | `pytorch-bigru-cpu` | — | 0.917 | [0.792, 1.000] | 0.917 | 0.917 | — | 48 |
| `bigru` | `standard` | 9 | `exato` | `pytorch-bigru-cpu` | — | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | — | 48 |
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
| `discocat_tensor` | `standard` | 0 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.854 | [0.708, 0.979] | 0.833 | 0.854 | — | 48 |
| `discocat_tensor` | `standard` | 1 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.667 | [0.521, 0.812] | 0.500 | 0.664 | — | 48 |
| `discocat_tensor` | `standard` | 2 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.833 | [0.708, 0.938] | 0.750 | 0.833 | — | 48 |
| `discocat_tensor` | `standard` | 3 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.938 | [0.833, 1.000] | 0.917 | 0.937 | — | 48 |
| `discocat_tensor` | `standard` | 4 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.583 | [0.438, 0.729] | 0.333 | 0.580 | — | 48 |
| `discocat_tensor` | `standard` | 5 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.625 | [0.521, 0.729] | 0.292 | 0.625 | — | 48 |
| `discocat_tensor` | `standard` | 6 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.542 | [0.458, 0.625] | 0.125 | 0.542 | — | 48 |
| `discocat_tensor` | `standard` | 7 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.896 | [0.792, 0.979] | 0.833 | 0.895 | — | 48 |
| `discocat_tensor` | `standard` | 8 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.708 | [0.542, 0.854] | 0.625 | 0.708 | — | 48 |
| `discocat_tensor` | `standard` | 9 | `exato` | `lambeq-tensor-dim2-cpu` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | — | 48 |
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
| `quantum_exact` | `standard` | 0 | `exato` | `lambeq-pytorch-exact` | — | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | 0.085 | 48 |
| `quantum_exact` | `standard` | 1 | `exato` | `lambeq-pytorch-exact` | — | 0.958 | [0.896, 1.000] | 0.917 | 0.958 | 0.070 | 48 |
| `quantum_exact` | `standard` | 2 | `exato` | `lambeq-pytorch-exact` | — | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | 0.056 | 48 |
| `quantum_exact` | `standard` | 3 | `exato` | `lambeq-pytorch-exact` | — | 0.896 | [0.812, 0.979] | 0.792 | 0.895 | 0.088 | 48 |
| `quantum_exact` | `standard` | 4 | `exato` | `lambeq-pytorch-exact` | — | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | 0.078 | 48 |
| `quantum_exact` | `standard` | 5 | `exato` | `lambeq-pytorch-exact` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | 0.097 | 48 |
| `quantum_exact` | `standard` | 6 | `exato` | `lambeq-pytorch-exact` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | 0.094 | 48 |
| `quantum_exact` | `standard` | 7 | `exato` | `lambeq-pytorch-exact` | — | 0.896 | [0.792, 0.979] | 0.833 | 0.896 | 0.069 | 48 |
| `quantum_exact` | `standard` | 8 | `exato` | `lambeq-pytorch-exact` | — | 0.958 | [0.896, 1.000] | 0.917 | 0.958 | 0.078 | 48 |
| `quantum_exact` | `standard` | 9 | `exato` | `lambeq-pytorch-exact` | — | 0.896 | [0.792, 0.979] | 0.833 | 0.895 | 0.078 | 48 |
| `quantum_shots` | `standard` | 0 | `shots` | `qiskit-aer-shots` | 1024 | 0.938 | [0.854, 1.000] | 0.875 | 0.937 | 0.072 | 48 |
| `quantum_shots` | `standard` | 1 | `shots` | `qiskit-aer-shots` | 1024 | 0.875 | [0.792, 0.958] | 0.750 | 0.875 | 0.059 | 48 |
| `quantum_shots` | `standard` | 2 | `shots` | `qiskit-aer-shots` | 1024 | 0.958 | [0.896, 1.000] | 0.917 | 0.958 | 0.049 | 48 |
| `quantum_shots` | `standard` | 3 | `shots` | `qiskit-aer-shots` | 1024 | 0.875 | [0.792, 0.958] | 0.750 | 0.875 | 0.072 | 48 |
| `quantum_shots` | `standard` | 4 | `shots` | `qiskit-aer-shots` | 1024 | 0.938 | [0.875, 1.000] | 0.875 | 0.937 | 0.055 | 48 |
| `quantum_shots` | `standard` | 5 | `shots` | `qiskit-aer-shots` | 1024 | 0.979 | [0.938, 1.000] | 0.958 | 0.979 | 0.075 | 48 |
| `quantum_shots` | `standard` | 6 | `shots` | `qiskit-aer-shots` | 1024 | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | 0.077 | 48 |
| `quantum_shots` | `standard` | 7 | `shots` | `qiskit-aer-shots` | 1024 | 0.896 | [0.792, 0.979] | 0.833 | 0.896 | 0.058 | 48 |
| `quantum_shots` | `standard` | 8 | `shots` | `qiskit-aer-shots` | 1024 | 0.938 | [0.875, 1.000] | 0.875 | 0.937 | 0.058 | 48 |
| `quantum_shots` | `standard` | 9 | `shots` | `qiskit-aer-shots` | 1024 | 0.875 | [0.792, 0.958] | 0.750 | 0.875 | 0.068 | 48 |
| `bigru` | `family_holdout` | 0 | `exato` | `pytorch-bigru-cpu` | — | 0.475 | [0.338, 0.613] | 0.400 | 0.474 | — | 80 |
| `bigru` | `family_holdout` | 1 | `exato` | `pytorch-bigru-cpu` | — | 0.550 | [0.450, 0.650] | 0.250 | 0.526 | — | 80 |
| `bigru` | `family_holdout` | 2 | `exato` | `pytorch-bigru-cpu` | — | 0.613 | [0.488, 0.725] | 0.425 | 0.612 | — | 80 |
| `bigru` | `family_holdout` | 3 | `exato` | `pytorch-bigru-cpu` | — | 0.650 | [0.537, 0.762] | 0.475 | 0.646 | — | 80 |
| `bigru` | `family_holdout` | 4 | `exato` | `pytorch-bigru-cpu` | — | 0.738 | [0.625, 0.838] | 0.575 | 0.736 | — | 80 |
| `bigru` | `family_holdout` | 5 | `exato` | `pytorch-bigru-cpu` | — | 0.412 | [0.325, 0.500] | 0.075 | 0.349 | — | 80 |
| `bigru` | `family_holdout` | 6 | `exato` | `pytorch-bigru-cpu` | — | 0.675 | [0.550, 0.800] | 0.550 | 0.672 | — | 80 |
| `bigru` | `family_holdout` | 7 | `exato` | `pytorch-bigru-cpu` | — | 0.688 | [0.562, 0.812] | 0.600 | 0.687 | — | 80 |
| `bigru` | `family_holdout` | 8 | `exato` | `pytorch-bigru-cpu` | — | 0.725 | [0.587, 0.850] | 0.700 | 0.725 | — | 80 |
| `bigru` | `family_holdout` | 9 | `exato` | `pytorch-bigru-cpu` | — | 0.463 | [0.338, 0.588] | 0.300 | 0.462 | — | 80 |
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
| `discocat_tensor` | `family_holdout` | 0 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.713 | [0.600, 0.813] | 0.550 | 0.712 | — | 80 |
| `discocat_tensor` | `family_holdout` | 1 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.837 | [0.750, 0.925] | 0.725 | 0.837 | — | 80 |
| `discocat_tensor` | `family_holdout` | 2 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.950 | [0.900, 0.988] | 0.900 | 0.950 | — | 80 |
| `discocat_tensor` | `family_holdout` | 3 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.950 | [0.875, 1.000] | 0.950 | 0.950 | — | 80 |
| `discocat_tensor` | `family_holdout` | 4 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.988 | [0.963, 1.000] | 0.975 | 0.987 | — | 80 |
| `discocat_tensor` | `family_holdout` | 5 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.950 | [0.887, 1.000] | 0.925 | 0.950 | — | 80 |
| `discocat_tensor` | `family_holdout` | 6 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.550 | [0.438, 0.662] | 0.300 | 0.545 | — | 80 |
| `discocat_tensor` | `family_holdout` | 7 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.762 | [0.675, 0.850] | 0.575 | 0.762 | — | 80 |
| `discocat_tensor` | `family_holdout` | 8 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.738 | [0.637, 0.838] | 0.575 | 0.737 | — | 80 |
| `discocat_tensor` | `family_holdout` | 9 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.500 | [0.412, 0.588] | 0.175 | 0.492 | — | 80 |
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
| `quantum_exact` | `family_holdout` | 0 | `exato` | `lambeq-pytorch-exact` | — | 0.850 | [0.775, 0.912] | 0.700 | 0.847 | 0.038 | 80 |
| `quantum_exact` | `family_holdout` | 1 | `exato` | `lambeq-pytorch-exact` | — | 0.663 | [0.550, 0.762] | 0.450 | 0.662 | 0.024 | 80 |
| `quantum_exact` | `family_holdout` | 2 | `exato` | `lambeq-pytorch-exact` | — | 0.538 | [0.425, 0.650] | 0.300 | 0.537 | 0.028 | 80 |
| `quantum_exact` | `family_holdout` | 3 | `exato` | `lambeq-pytorch-exact` | — | 0.812 | [0.700, 0.913] | 0.750 | 0.812 | 0.025 | 80 |
| `quantum_exact` | `family_holdout` | 4 | `exato` | `lambeq-pytorch-exact` | — | 0.637 | [0.512, 0.762] | 0.500 | 0.635 | 0.019 | 80 |
| `quantum_exact` | `family_holdout` | 5 | `exato` | `lambeq-pytorch-exact` | — | 0.738 | [0.650, 0.825] | 0.500 | 0.722 | 0.025 | 80 |
| `quantum_exact` | `family_holdout` | 6 | `exato` | `lambeq-pytorch-exact` | — | 0.713 | [0.600, 0.812] | 0.525 | 0.710 | 0.021 | 80 |
| `quantum_exact` | `family_holdout` | 7 | `exato` | `lambeq-pytorch-exact` | — | 0.700 | [0.575, 0.812] | 0.600 | 0.698 | 0.030 | 80 |
| `quantum_exact` | `family_holdout` | 8 | `exato` | `lambeq-pytorch-exact` | — | 0.900 | [0.825, 0.963] | 0.825 | 0.899 | 0.021 | 80 |
| `quantum_exact` | `family_holdout` | 9 | `exato` | `lambeq-pytorch-exact` | — | 0.800 | [0.713, 0.875] | 0.625 | 0.800 | 0.035 | 80 |
| `quantum_shots` | `family_holdout` | 0 | `shots` | `qiskit-aer-shots` | 1024 | 0.775 | [0.688, 0.863] | 0.600 | 0.774 | 0.010 | 80 |
| `quantum_shots` | `family_holdout` | 1 | `shots` | `qiskit-aer-shots` | 1024 | 0.625 | [0.525, 0.725] | 0.350 | 0.621 | 0.006 | 80 |
| `quantum_shots` | `family_holdout` | 2 | `shots` | `qiskit-aer-shots` | 1024 | 0.525 | [0.412, 0.637] | 0.300 | 0.517 | 0.007 | 80 |
| `quantum_shots` | `family_holdout` | 3 | `shots` | `qiskit-aer-shots` | 1024 | 0.738 | [0.625, 0.838] | 0.600 | 0.737 | 0.006 | 80 |
| `quantum_shots` | `family_holdout` | 4 | `shots` | `qiskit-aer-shots` | 1024 | 0.500 | [0.400, 0.600] | 0.200 | 0.467 | 0.005 | 80 |
| `quantum_shots` | `family_holdout` | 5 | `shots` | `qiskit-aer-shots` | 1024 | 0.675 | [0.562, 0.788] | 0.500 | 0.674 | 0.006 | 80 |
| `quantum_shots` | `family_holdout` | 6 | `shots` | `qiskit-aer-shots` | 1024 | 0.537 | [0.425, 0.650] | 0.300 | 0.536 | 0.005 | 80 |
| `quantum_shots` | `family_holdout` | 7 | `shots` | `qiskit-aer-shots` | 1024 | 0.637 | [0.512, 0.762] | 0.500 | 0.636 | 0.007 | 80 |
| `quantum_shots` | `family_holdout` | 8 | `shots` | `qiskit-aer-shots` | 1024 | 0.775 | [0.675, 0.863] | 0.600 | 0.771 | 0.005 | 80 |
| `quantum_shots` | `family_holdout` | 9 | `shots` | `qiskit-aer-shots` | 1024 | 0.800 | [0.713, 0.875] | 0.625 | 0.800 | 0.009 | 80 |
| `bigru` | `lexical_holdout` | 0 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.622 | — | 48 |
| `bigru` | `lexical_holdout` | 1 | `exato` | `pytorch-bigru-cpu` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.500 | — | 48 |
| `bigru` | `lexical_holdout` | 2 | `exato` | `pytorch-bigru-cpu` | — | 0.542 | [0.500, 0.604] | 0.083 | 0.521 | — | 48 |
| `bigru` | `lexical_holdout` | 3 | `exato` | `pytorch-bigru-cpu` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.486 | — | 48 |
| `bigru` | `lexical_holdout` | 4 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.624 | — | 48 |
| `bigru` | `lexical_holdout` | 5 | `exato` | `pytorch-bigru-cpu` | — | 0.500 | [0.500, 0.500] | 0.000 | 0.499 | — | 48 |
| `bigru` | `lexical_holdout` | 6 | `exato` | `pytorch-bigru-cpu` | — | 0.542 | [0.500, 0.604] | 0.083 | 0.484 | — | 48 |
| `bigru` | `lexical_holdout` | 7 | `exato` | `pytorch-bigru-cpu` | — | 0.458 | [0.396, 0.500] | 0.000 | 0.370 | — | 48 |
| `bigru` | `lexical_holdout` | 8 | `exato` | `pytorch-bigru-cpu` | — | 0.521 | [0.500, 0.562] | 0.042 | 0.516 | — | 48 |
| `bigru` | `lexical_holdout` | 9 | `exato` | `pytorch-bigru-cpu` | — | 0.625 | [0.542, 0.708] | 0.250 | 0.624 | — | 48 |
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
| `discocat_tensor` | `lexical_holdout` | 0 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.500 | [0.312, 0.688] | 0.417 | 0.500 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 1 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.604 | [0.458, 0.729] | 0.375 | 0.604 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 2 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.562 | [0.396, 0.708] | 0.375 | 0.562 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 3 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.292 | [0.125, 0.479] | 0.250 | 0.290 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 4 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.479 | [0.292, 0.667] | 0.375 | 0.477 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 5 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.583 | [0.438, 0.729] | 0.375 | 0.580 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 6 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.458 | [0.312, 0.604] | 0.250 | 0.457 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 7 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.500 | [0.354, 0.667] | 0.292 | 0.500 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 8 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.354 | [0.208, 0.500] | 0.167 | 0.354 | — | 48 |
| `discocat_tensor` | `lexical_holdout` | 9 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.583 | [0.438, 0.729] | 0.375 | 0.583 | — | 48 |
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
| `quantum_exact` | `lexical_holdout` | 0 | `exato` | `lambeq-pytorch-exact` | — | 0.479 | [0.354, 0.604] | 0.167 | 0.473 | 0.087 | 48 |
| `quantum_exact` | `lexical_holdout` | 1 | `exato` | `lambeq-pytorch-exact` | — | 0.521 | [0.396, 0.646] | 0.208 | 0.503 | 0.155 | 48 |
| `quantum_exact` | `lexical_holdout` | 2 | `exato` | `lambeq-pytorch-exact` | — | 0.604 | [0.521, 0.688] | 0.208 | 0.603 | 0.119 | 48 |
| `quantum_exact` | `lexical_holdout` | 3 | `exato` | `lambeq-pytorch-exact` | — | 0.521 | [0.396, 0.646] | 0.208 | 0.521 | 0.077 | 48 |
| `quantum_exact` | `lexical_holdout` | 4 | `exato` | `lambeq-pytorch-exact` | — | 0.479 | [0.354, 0.604] | 0.167 | 0.479 | 0.115 | 48 |
| `quantum_exact` | `lexical_holdout` | 5 | `exato` | `lambeq-pytorch-exact` | — | 0.583 | [0.458, 0.708] | 0.292 | 0.580 | 0.120 | 48 |
| `quantum_exact` | `lexical_holdout` | 6 | `exato` | `lambeq-pytorch-exact` | — | 0.542 | [0.438, 0.646] | 0.208 | 0.538 | 0.068 | 48 |
| `quantum_exact` | `lexical_holdout` | 7 | `exato` | `lambeq-pytorch-exact` | — | 0.583 | [0.458, 0.729] | 0.333 | 0.583 | 0.075 | 48 |
| `quantum_exact` | `lexical_holdout` | 8 | `exato` | `lambeq-pytorch-exact` | — | 0.521 | [0.417, 0.625] | 0.167 | 0.521 | 0.125 | 48 |
| `quantum_exact` | `lexical_holdout` | 9 | `exato` | `lambeq-pytorch-exact` | — | 0.479 | [0.354, 0.625] | 0.208 | 0.479 | 0.107 | 48 |
| `quantum_shots` | `lexical_holdout` | 0 | `shots` | `qiskit-aer-shots` | 1024 | 0.458 | [0.333, 0.583] | 0.167 | 0.443 | 0.076 | 48 |
| `quantum_shots` | `lexical_holdout` | 1 | `shots` | `qiskit-aer-shots` | 1024 | 0.479 | [0.354, 0.604] | 0.167 | 0.473 | 0.126 | 48 |
| `quantum_shots` | `lexical_holdout` | 2 | `shots` | `qiskit-aer-shots` | 1024 | 0.583 | [0.521, 0.667] | 0.167 | 0.583 | 0.102 | 48 |
| `quantum_shots` | `lexical_holdout` | 3 | `shots` | `qiskit-aer-shots` | 1024 | 0.625 | [0.500, 0.750] | 0.333 | 0.624 | 0.067 | 48 |
| `quantum_shots` | `lexical_holdout` | 4 | `shots` | `qiskit-aer-shots` | 1024 | 0.500 | [0.375, 0.625] | 0.167 | 0.499 | 0.086 | 48 |
| `quantum_shots` | `lexical_holdout` | 5 | `shots` | `qiskit-aer-shots` | 1024 | 0.583 | [0.479, 0.688] | 0.250 | 0.571 | 0.105 | 48 |
| `quantum_shots` | `lexical_holdout` | 6 | `shots` | `qiskit-aer-shots` | 1024 | 0.438 | [0.333, 0.542] | 0.083 | 0.435 | 0.058 | 48 |
| `quantum_shots` | `lexical_holdout` | 7 | `shots` | `qiskit-aer-shots` | 1024 | 0.521 | [0.396, 0.667] | 0.250 | 0.519 | 0.068 | 48 |
| `quantum_shots` | `lexical_holdout` | 8 | `shots` | `qiskit-aer-shots` | 1024 | 0.521 | [0.396, 0.646] | 0.250 | 0.521 | 0.095 | 48 |
| `quantum_shots` | `lexical_holdout` | 9 | `shots` | `qiskit-aer-shots` | 1024 | 0.521 | [0.396, 0.646] | 0.208 | 0.521 | 0.093 | 48 |
| `discocat_tensor` | `standard` | 0 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.542 | [0.396, 0.688] | 0.333 | 0.542 | — | 48 |
| `discocat_tensor` | `standard` | 1 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.500 | [0.375, 0.625] | 0.208 | 0.499 | — | 48 |
| `discocat_tensor` | `standard` | 2 | `exato` | `lambeq-tensor-dim2-cpu` | — | 0.625 | [0.479, 0.771] | 0.417 | 0.619 | — | 48 |
| `quantum_exact` | `standard` | 0 | `exato` | `lambeq-pytorch-exact` | — | 1.000 | [1.000, 1.000] | 1.000 | 1.000 | 0.101 | 48 |
| `quantum_exact` | `standard` | 1 | `exato` | `lambeq-pytorch-exact` | — | 0.792 | [0.667, 0.896] | 0.625 | 0.790 | 0.119 | 48 |
| `quantum_exact` | `standard` | 2 | `exato` | `lambeq-pytorch-exact` | — | 0.854 | [0.729, 0.958] | 0.792 | 0.854 | 0.072 | 48 |

Taxa média de pós-seleção por família:

- `ablation_order_ignored` (`exato`, seed `0`): adjetivo+negacao: 0.063, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `1`): adjetivo+negacao: 0.063, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `2`): adjetivo+negacao: 0.062, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `3`): adjetivo+negacao: 0.062, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `4`): adjetivo+negacao: 0.062, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `5`): adjetivo+negacao: 0.062, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `6`): adjetivo+negacao: 0.061, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `7`): adjetivo+negacao: 0.061, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `8`): adjetivo+negacao: 0.061, locativo+negacao: 0.031
- `ablation_order_ignored` (`exato`, seed `9`): adjetivo+negacao: 0.062, locativo+negacao: 0.030
- `ablation_scrambled_structure` (`exato`, seed `0`): adjetivo+negacao: 0.025, locativo+negacao: 0.008
- `ablation_scrambled_structure` (`exato`, seed `1`): adjetivo+negacao: 0.044, locativo+negacao: 0.021
- `ablation_scrambled_structure` (`exato`, seed `2`): adjetivo+negacao: 0.046, locativo+negacao: 0.019
- `ablation_scrambled_structure` (`exato`, seed `3`): adjetivo+negacao: 0.037, locativo+negacao: 0.020
- `ablation_scrambled_structure` (`exato`, seed `4`): adjetivo+negacao: 0.040, locativo+negacao: 0.021
- `ablation_scrambled_structure` (`exato`, seed `5`): adjetivo+negacao: 0.044, locativo+negacao: 0.016
- `ablation_scrambled_structure` (`exato`, seed `6`): adjetivo+negacao: 0.037, locativo+negacao: 0.024
- `ablation_scrambled_structure` (`exato`, seed `7`): adjetivo+negacao: 0.033, locativo+negacao: 0.013
- `ablation_scrambled_structure` (`exato`, seed `8`): adjetivo+negacao: 0.041, locativo+negacao: 0.018
- `ablation_scrambled_structure` (`exato`, seed `9`): adjetivo+negacao: 0.038, locativo+negacao: 0.021
- `ablation_order_ignored` (`exato`, seed `0`): adjetivo: 0.157, adjetivo+negacao: 0.076, locativo: 0.057, locativo+negacao: 0.028, negacao: 0.118, svo: 0.239
- `ablation_order_ignored` (`exato`, seed `1`): adjetivo: 0.076, adjetivo+negacao: 0.038, locativo: 0.032, locativo+negacao: 0.016, negacao: 0.071, svo: 0.141
- `ablation_order_ignored` (`exato`, seed `2`): adjetivo: 0.119, adjetivo+negacao: 0.060, locativo: 0.074, locativo+negacao: 0.038, negacao: 0.102, svo: 0.202
- `ablation_order_ignored` (`exato`, seed `3`): adjetivo: 0.123, adjetivo+negacao: 0.062, locativo: 0.047, locativo+negacao: 0.024, negacao: 0.099, svo: 0.196
- `ablation_order_ignored` (`exato`, seed `4`): adjetivo: 0.150, adjetivo+negacao: 0.076, locativo: 0.074, locativo+negacao: 0.038, negacao: 0.138, svo: 0.274
- `ablation_order_ignored` (`exato`, seed `5`): adjetivo: 0.096, adjetivo+negacao: 0.048, locativo: 0.048, locativo+negacao: 0.024, negacao: 0.118, svo: 0.236
- `ablation_order_ignored` (`exato`, seed `6`): adjetivo: 0.119, adjetivo+negacao: 0.059, locativo: 0.053, locativo+negacao: 0.026, negacao: 0.109, svo: 0.219
- `ablation_order_ignored` (`exato`, seed `7`): adjetivo: 0.100, adjetivo+negacao: 0.049, locativo: 0.047, locativo+negacao: 0.023, negacao: 0.099, svo: 0.200
- `ablation_order_ignored` (`exato`, seed `8`): adjetivo: 0.135, adjetivo+negacao: 0.071, locativo: 0.077, locativo+negacao: 0.041, negacao: 0.127, svo: 0.241
- `ablation_order_ignored` (`exato`, seed `9`): adjetivo: 0.141, adjetivo+negacao: 0.069, locativo: 0.059, locativo+negacao: 0.029, negacao: 0.137, svo: 0.278
- `ablation_scrambled_structure` (`exato`, seed `0`): adjetivo: 0.078, adjetivo+negacao: 0.025, locativo: 0.069, locativo+negacao: 0.014, negacao: 0.082, svo: 0.289
- `ablation_scrambled_structure` (`exato`, seed `1`): adjetivo: 0.171, adjetivo+negacao: 0.037, locativo: 0.145, locativo+negacao: 0.022, negacao: 0.157, svo: 0.392
- `ablation_scrambled_structure` (`exato`, seed `2`): adjetivo: 0.176, adjetivo+negacao: 0.038, locativo: 0.049, locativo+negacao: 0.017, negacao: 0.049, svo: 0.346
- `ablation_scrambled_structure` (`exato`, seed `3`): adjetivo: 0.141, adjetivo+negacao: 0.043, locativo: 0.062, locativo+negacao: 0.012, negacao: 0.056, svo: 0.318
- `ablation_scrambled_structure` (`exato`, seed `4`): adjetivo: 0.174, adjetivo+negacao: 0.083, locativo: 0.074, locativo+negacao: 0.028, negacao: 0.072, svo: 0.187
- `ablation_scrambled_structure` (`exato`, seed `5`): adjetivo: 0.166, adjetivo+negacao: 0.052, locativo: 0.053, locativo+negacao: 0.014, negacao: 0.090, svo: 0.221
- `ablation_scrambled_structure` (`exato`, seed `6`): adjetivo: 0.164, adjetivo+negacao: 0.038, locativo: 0.071, locativo+negacao: 0.018, negacao: 0.026, svo: 0.314
- `ablation_scrambled_structure` (`exato`, seed `7`): adjetivo: 0.107, adjetivo+negacao: 0.037, locativo: 0.058, locativo+negacao: 0.023, negacao: 0.087, svo: 0.176
- `ablation_scrambled_structure` (`exato`, seed `8`): adjetivo: 0.146, adjetivo+negacao: 0.041, locativo: 0.058, locativo+negacao: 0.011, negacao: 0.102, svo: 0.298
- `ablation_scrambled_structure` (`exato`, seed `9`): adjetivo: 0.102, adjetivo+negacao: 0.017, locativo: 0.055, locativo+negacao: 0.016, negacao: 0.038, svo: 0.198
- `ablation_order_ignored` (`exato`, seed `0`): adjetivo: 0.123, adjetivo+negacao: 0.062, locativo: 0.060, locativo+negacao: 0.030, negacao: 0.124, svo: 0.251
- `ablation_order_ignored` (`exato`, seed `1`): adjetivo: 0.123, adjetivo+negacao: 0.063, locativo: 0.063, locativo+negacao: 0.031, negacao: 0.126, svo: 0.251
- `ablation_order_ignored` (`exato`, seed `2`): adjetivo: 0.125, adjetivo+negacao: 0.062, locativo: 0.062, locativo+negacao: 0.031, negacao: 0.123, svo: 0.248
- `ablation_order_ignored` (`exato`, seed `3`): adjetivo: 0.124, adjetivo+negacao: 0.063, locativo: 0.060, locativo+negacao: 0.030, negacao: 0.126, svo: 0.250
- `ablation_order_ignored` (`exato`, seed `4`): adjetivo: 0.127, adjetivo+negacao: 0.062, locativo: 0.062, locativo+negacao: 0.031, negacao: 0.123, svo: 0.252
- `ablation_order_ignored` (`exato`, seed `5`): adjetivo: 0.124, adjetivo+negacao: 0.062, locativo: 0.062, locativo+negacao: 0.031, negacao: 0.125, svo: 0.252
- `ablation_order_ignored` (`exato`, seed `6`): adjetivo: 0.125, adjetivo+negacao: 0.064, locativo: 0.061, locativo+negacao: 0.031, negacao: 0.124, svo: 0.249
- `ablation_order_ignored` (`exato`, seed `7`): adjetivo: 0.126, adjetivo+negacao: 0.063, locativo: 0.062, locativo+negacao: 0.032, negacao: 0.126, svo: 0.251
- `ablation_order_ignored` (`exato`, seed `8`): adjetivo: 0.125, adjetivo+negacao: 0.064, locativo: 0.062, locativo+negacao: 0.031, negacao: 0.125, svo: 0.250
- `ablation_order_ignored` (`exato`, seed `9`): adjetivo: 0.126, adjetivo+negacao: 0.061, locativo: 0.063, locativo+negacao: 0.030, negacao: 0.123, svo: 0.245
- `ablation_scrambled_structure` (`exato`, seed `0`): adjetivo: 0.190, adjetivo+negacao: 0.026, locativo: 0.093, locativo+negacao: 0.020, negacao: 0.071, svo: 0.274
- `ablation_scrambled_structure` (`exato`, seed `1`): adjetivo: 0.192, adjetivo+negacao: 0.139, locativo: 0.112, locativo+negacao: 0.031, negacao: 0.106, svo: 0.415
- `ablation_scrambled_structure` (`exato`, seed `2`): adjetivo: 0.117, adjetivo+negacao: 0.023, locativo: 0.049, locativo+negacao: 0.004, negacao: 0.051, svo: 0.132
- `ablation_scrambled_structure` (`exato`, seed `3`): adjetivo: 0.110, adjetivo+negacao: 0.043, locativo: 0.029, locativo+negacao: 0.009, negacao: 0.054, svo: 0.211
- `ablation_scrambled_structure` (`exato`, seed `4`): adjetivo: 0.097, adjetivo+negacao: 0.017, locativo: 0.055, locativo+negacao: 0.004, negacao: 0.064, svo: 0.158
- `ablation_scrambled_structure` (`exato`, seed `5`): adjetivo: 0.099, adjetivo+negacao: 0.026, locativo: 0.046, locativo+negacao: 0.016, negacao: 0.059, svo: 0.285
- `ablation_scrambled_structure` (`exato`, seed `6`): adjetivo: 0.178, adjetivo+negacao: 0.008, locativo: 0.052, locativo+negacao: 0.014, negacao: 0.052, svo: 0.190
- `ablation_scrambled_structure` (`exato`, seed `7`): adjetivo: 0.072, adjetivo+negacao: 0.031, locativo: 0.031, locativo+negacao: 0.011, negacao: 0.055, svo: 0.260
- `ablation_scrambled_structure` (`exato`, seed `8`): adjetivo: 0.158, adjetivo+negacao: 0.109, locativo: 0.064, locativo+negacao: 0.034, negacao: 0.165, svo: 0.297
- `ablation_scrambled_structure` (`exato`, seed `9`): adjetivo: 0.168, adjetivo+negacao: 0.043, locativo: 0.075, locativo+negacao: 0.018, negacao: 0.072, svo: 0.295
- `quantum_exact` (`exato`, seed `0`): adjetivo: 0.129, adjetivo+negacao: 0.026, locativo: 0.063, locativo+negacao: 0.011, negacao: 0.056, svo: 0.227
- `quantum_exact` (`exato`, seed `1`): adjetivo: 0.090, adjetivo+negacao: 0.019, locativo: 0.046, locativo+negacao: 0.007, negacao: 0.060, svo: 0.197
- `quantum_exact` (`exato`, seed `2`): adjetivo: 0.086, adjetivo+negacao: 0.011, locativo: 0.045, locativo+negacao: 0.008, negacao: 0.038, svo: 0.145
- `quantum_exact` (`exato`, seed `3`): adjetivo: 0.095, adjetivo+negacao: 0.045, locativo: 0.066, locativo+negacao: 0.008, negacao: 0.078, svo: 0.233
- `quantum_exact` (`exato`, seed `4`): adjetivo: 0.074, adjetivo+negacao: 0.052, locativo: 0.045, locativo+negacao: 0.029, negacao: 0.112, svo: 0.157
- `quantum_exact` (`exato`, seed `5`): adjetivo: 0.108, adjetivo+negacao: 0.050, locativo: 0.068, locativo+negacao: 0.012, negacao: 0.099, svo: 0.242
- `quantum_exact` (`exato`, seed `6`): adjetivo: 0.127, adjetivo+negacao: 0.041, locativo: 0.058, locativo+negacao: 0.013, negacao: 0.070, svo: 0.252
- `quantum_exact` (`exato`, seed `7`): adjetivo: 0.081, adjetivo+negacao: 0.029, locativo: 0.041, locativo+negacao: 0.010, negacao: 0.045, svo: 0.210
- `quantum_exact` (`exato`, seed `8`): adjetivo: 0.102, adjetivo+negacao: 0.040, locativo: 0.056, locativo+negacao: 0.012, negacao: 0.109, svo: 0.151
- `quantum_exact` (`exato`, seed `9`): adjetivo: 0.083, adjetivo+negacao: 0.026, locativo: 0.040, locativo+negacao: 0.019, negacao: 0.041, svo: 0.261
- `quantum_shots` (`shots`, seed `0`): adjetivo: 0.126, adjetivo+negacao: 0.008, locativo: 0.057, locativo+negacao: 0.003, negacao: 0.013, svo: 0.225
- `quantum_shots` (`shots`, seed `1`): adjetivo: 0.090, adjetivo+negacao: 0.004, locativo: 0.045, locativo+negacao: 0.001, negacao: 0.014, svo: 0.199
- `quantum_shots` (`shots`, seed `2`): adjetivo: 0.093, adjetivo+negacao: 0.003, locativo: 0.041, locativo+negacao: 0.002, negacao: 0.009, svo: 0.147
- `quantum_shots` (`shots`, seed `3`): adjetivo: 0.100, adjetivo+negacao: 0.011, locativo: 0.066, locativo+negacao: 0.002, negacao: 0.019, svo: 0.233
- `quantum_shots` (`shots`, seed `4`): adjetivo: 0.080, adjetivo+negacao: 0.014, locativo: 0.040, locativo+negacao: 0.007, negacao: 0.029, svo: 0.159
- `quantum_shots` (`shots`, seed `5`): adjetivo: 0.104, adjetivo+negacao: 0.011, locativo: 0.067, locativo+negacao: 0.004, negacao: 0.023, svo: 0.239
- `quantum_shots` (`shots`, seed `6`): adjetivo: 0.129, adjetivo+negacao: 0.010, locativo: 0.057, locativo+negacao: 0.004, negacao: 0.016, svo: 0.250
- `quantum_shots` (`shots`, seed `7`): adjetivo: 0.081, adjetivo+negacao: 0.007, locativo: 0.040, locativo+negacao: 0.004, negacao: 0.011, svo: 0.208
- `quantum_shots` (`shots`, seed `8`): adjetivo: 0.103, adjetivo+negacao: 0.009, locativo: 0.052, locativo+negacao: 0.003, negacao: 0.023, svo: 0.156
- `quantum_shots` (`shots`, seed `9`): adjetivo: 0.086, adjetivo+negacao: 0.007, locativo: 0.043, locativo+negacao: 0.005, negacao: 0.008, svo: 0.258
- `quantum_exact` (`exato`, seed `0`): adjetivo+negacao: 0.050, locativo+negacao: 0.027
- `quantum_exact` (`exato`, seed `1`): adjetivo+negacao: 0.026, locativo+negacao: 0.021
- `quantum_exact` (`exato`, seed `2`): adjetivo+negacao: 0.032, locativo+negacao: 0.024
- `quantum_exact` (`exato`, seed `3`): adjetivo+negacao: 0.033, locativo+negacao: 0.017
- `quantum_exact` (`exato`, seed `4`): adjetivo+negacao: 0.021, locativo+negacao: 0.016
- `quantum_exact` (`exato`, seed `5`): adjetivo+negacao: 0.034, locativo+negacao: 0.016
- `quantum_exact` (`exato`, seed `6`): adjetivo+negacao: 0.026, locativo+negacao: 0.015
- `quantum_exact` (`exato`, seed `7`): adjetivo+negacao: 0.040, locativo+negacao: 0.019
- `quantum_exact` (`exato`, seed `8`): adjetivo+negacao: 0.028, locativo+negacao: 0.014
- `quantum_exact` (`exato`, seed `9`): adjetivo+negacao: 0.047, locativo+negacao: 0.023
- `quantum_shots` (`shots`, seed `0`): adjetivo+negacao: 0.012, locativo+negacao: 0.007
- `quantum_shots` (`shots`, seed `1`): adjetivo+negacao: 0.006, locativo+negacao: 0.006
- `quantum_shots` (`shots`, seed `2`): adjetivo+negacao: 0.008, locativo+negacao: 0.006
- `quantum_shots` (`shots`, seed `3`): adjetivo+negacao: 0.007, locativo+negacao: 0.004
- `quantum_shots` (`shots`, seed `4`): adjetivo+negacao: 0.005, locativo+negacao: 0.004
- `quantum_shots` (`shots`, seed `5`): adjetivo+negacao: 0.008, locativo+negacao: 0.004
- `quantum_shots` (`shots`, seed `6`): adjetivo+negacao: 0.007, locativo+negacao: 0.004
- `quantum_shots` (`shots`, seed `7`): adjetivo+negacao: 0.010, locativo+negacao: 0.005
- `quantum_shots` (`shots`, seed `8`): adjetivo+negacao: 0.007, locativo+negacao: 0.004
- `quantum_shots` (`shots`, seed `9`): adjetivo+negacao: 0.012, locativo+negacao: 0.005
- `quantum_exact` (`exato`, seed `0`): adjetivo: 0.118, adjetivo+negacao: 0.021, locativo: 0.077, locativo+negacao: 0.020, negacao: 0.051, svo: 0.236
- `quantum_exact` (`exato`, seed `1`): adjetivo: 0.232, adjetivo+negacao: 0.069, locativo: 0.100, locativo+negacao: 0.033, negacao: 0.128, svo: 0.368
- `quantum_exact` (`exato`, seed `2`): adjetivo: 0.201, adjetivo+negacao: 0.045, locativo: 0.091, locativo+negacao: 0.017, negacao: 0.071, svo: 0.291
- `quantum_exact` (`exato`, seed `3`): adjetivo: 0.120, adjetivo+negacao: 0.014, locativo: 0.057, locativo+negacao: 0.012, negacao: 0.041, svo: 0.218
- `quantum_exact` (`exato`, seed `4`): adjetivo: 0.198, adjetivo+negacao: 0.100, locativo: 0.054, locativo+negacao: 0.027, negacao: 0.105, svo: 0.204
- `quantum_exact` (`exato`, seed `5`): adjetivo: 0.224, adjetivo+negacao: 0.061, locativo: 0.041, locativo+negacao: 0.012, negacao: 0.063, svo: 0.321
- `quantum_exact` (`exato`, seed `6`): adjetivo: 0.158, adjetivo+negacao: 0.032, locativo: 0.014, locativo+negacao: 0.006, negacao: 0.044, svo: 0.156
- `quantum_exact` (`exato`, seed `7`): adjetivo: 0.120, adjetivo+negacao: 0.017, locativo: 0.049, locativo+negacao: 0.007, negacao: 0.031, svo: 0.224
- `quantum_exact` (`exato`, seed `8`): adjetivo: 0.129, adjetivo+negacao: 0.061, locativo: 0.059, locativo+negacao: 0.030, negacao: 0.139, svo: 0.330
- `quantum_exact` (`exato`, seed `9`): adjetivo: 0.121, adjetivo+negacao: 0.030, locativo: 0.088, locativo+negacao: 0.014, negacao: 0.077, svo: 0.314
- `quantum_shots` (`shots`, seed `0`): adjetivo: 0.127, adjetivo+negacao: 0.006, locativo: 0.074, locativo+negacao: 0.005, negacao: 0.012, svo: 0.231
- `quantum_shots` (`shots`, seed `1`): adjetivo: 0.231, adjetivo+negacao: 0.017, locativo: 0.099, locativo+negacao: 0.011, negacao: 0.029, svo: 0.371
- `quantum_shots` (`shots`, seed `2`): adjetivo: 0.198, adjetivo+negacao: 0.012, locativo: 0.089, locativo+negacao: 0.005, negacao: 0.017, svo: 0.292
- `quantum_shots` (`shots`, seed `3`): adjetivo: 0.114, adjetivo+negacao: 0.003, locativo: 0.054, locativo+negacao: 0.002, negacao: 0.011, svo: 0.220
- `quantum_shots` (`shots`, seed `4`): adjetivo: 0.196, adjetivo+negacao: 0.026, locativo: 0.052, locativo+negacao: 0.006, negacao: 0.026, svo: 0.210
- `quantum_shots` (`shots`, seed `5`): adjetivo: 0.227, adjetivo+negacao: 0.016, locativo: 0.043, locativo+negacao: 0.004, negacao: 0.019, svo: 0.320
- `quantum_shots` (`shots`, seed `6`): adjetivo: 0.158, adjetivo+negacao: 0.008, locativo: 0.013, locativo+negacao: 0.001, negacao: 0.013, svo: 0.154
- `quantum_shots` (`shots`, seed `7`): adjetivo: 0.118, adjetivo+negacao: 0.004, locativo: 0.053, locativo+negacao: 0.002, negacao: 0.009, svo: 0.223
- `quantum_shots` (`shots`, seed `8`): adjetivo: 0.124, adjetivo+negacao: 0.014, locativo: 0.062, locativo+negacao: 0.005, negacao: 0.030, svo: 0.333
- `quantum_shots` (`shots`, seed `9`): adjetivo: 0.124, adjetivo+negacao: 0.006, locativo: 0.091, locativo+negacao: 0.004, negacao: 0.018, svo: 0.317
- `quantum_exact` (`exato`, seed `0`): adjetivo: 0.166, adjetivo+negacao: 0.051, locativo: 0.064, locativo+negacao: 0.018, negacao: 0.087, svo: 0.222
- `quantum_exact` (`exato`, seed `1`): adjetivo: 0.177, adjetivo+negacao: 0.052, locativo: 0.075, locativo+negacao: 0.035, negacao: 0.062, svo: 0.315
- `quantum_exact` (`exato`, seed `2`): adjetivo: 0.132, adjetivo+negacao: 0.030, locativo: 0.037, locativo+negacao: 0.014, negacao: 0.054, svo: 0.165

Gerado automaticamente por `qnlp report` a partir de 246 resultado(s) versionado(s) (commit(s): `025270bc16`, `248d7eef54`, `b3fab65c91`, `git_dirty: false`).
<!-- results:end -->

## Como reproduzir

Pré-requisitos: **Python 3.12** e [`uv`](https://docs.astral.sh/uv/). Todos os testes e experimentos de simulação rodam em **CPU local**, sem necessidade de GPU ou acesso à internet após a instalação.

```bash
uv sync --python 3.12
uv run pytest
uv run qnlp report --check --allow-empty-results
uv run qnlp --help
```

Para o grupo opcional de envio a hardware IBM (uso exclusivo do mantenedor, exigindo `QISKIT_IBM_TOKEN` fora do repositório):

```bash
uv sync --python 3.12 --extra hardware
```

## Limites

- **Escopo gramatical controlado:** cobre 5 construções explícitas do português brasileiro (SVO transitivo, SV intransitivo, negação pré-verbal com *"não"*, adjetivo pós-nominal e locativo pós-verbal); não é um parser de cobertura ampla do português.
- **Sem vantagem quântica:** o projeto avalia composição gramatical em circuitos pequenos (≤ 5 qubits); resultados em que baselines clássicos vencem são publicados com o mesmo destaque.
- **Hardware real limitado:** a execução em QPU da IBM usa um conjunto pequeno e congelado de circuitos rasos (≤ 3 qubits), sujeito à cota do plano gratuito (Open Plan) e à taxa de pós-seleção, sempre reportada com denominador explícito.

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
