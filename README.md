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

| Modelo | Split | Origem | Sementes | Acurácia bal. (média ± dp) | Acurácia par (média ± dp) |
|---|---|---|---:|---:|---:|
| `bow_unigram` | `standard` | `exato` | 10 | 0.500 ± 0.000 | 0.000 ± 0.000 |
| `ngram_12` | `standard` | `exato` | 10 | 0.542 ± 0.000 | 0.500 ± 0.000 |
| `discocat_tensor` | `standard` | `exato` | 10 | 0.765 ± 0.160 | 0.621 ± 0.296 |
| `bigru` | `standard` | `exato` | 10 | 0.958 ± 0.044 | 0.938 ± 0.063 |
| `quantum_exact` | `standard` | `exato` | 10 | 0.954 ± 0.043 | 0.917 ± 0.073 |
| `quantum_shots` | `standard` | `shots` | 10 | 0.927 ± 0.045 | 0.858 ± 0.088 |
| `ablation_scrambled_structure` | `standard` | `exato` | 10 | 0.485 ± 0.058 | 0.125 ± 0.081 |
| `ablation_order_ignored` | `standard` | `exato` | 10 | 0.500 ± 0.000 | 0.000 ± 0.000 |
| `bow_unigram` | `family_holdout` | `exato` | 10 | 0.500 ± 0.000 | 0.000 ± 0.000 |
| `ngram_12` | `family_holdout` | `exato` | 10 | 0.200 ± 0.000 | 0.125 ± 0.000 |
| `discocat_tensor` | `family_holdout` | `exato` | 10 | 0.794 ± 0.173 | 0.665 ± 0.280 |
| `bigru` | `family_holdout` | `exato` | 10 | 0.599 ± 0.117 | 0.435 ± 0.187 |
| `quantum_exact` | `family_holdout` | `exato` | 10 | 0.735 ± 0.109 | 0.578 ± 0.155 |
| `quantum_shots` | `family_holdout` | `shots` | 10 | 0.659 ± 0.112 | 0.458 ± 0.156 |
| `ablation_scrambled_structure` | `family_holdout` | `exato` | 10 | 0.510 ± 0.038 | 0.168 ± 0.031 |
| `ablation_order_ignored` | `family_holdout` | `exato` | 10 | 0.500 ± 0.000 | 0.000 ± 0.000 |
| `bow_unigram` | `lexical_holdout` | `exato` | 10 | 0.500 ± 0.000 | 0.000 ± 0.000 |
| `ngram_12` | `lexical_holdout` | `exato` | 10 | 0.500 ± 0.000 | 0.000 ± 0.000 |
| `discocat_tensor` | `lexical_holdout` | `exato` | 10 | 0.492 ± 0.103 | 0.325 ± 0.081 |
| `bigru` | `lexical_holdout` | `exato` | 10 | 0.544 ± 0.061 | 0.096 ± 0.111 |
| `quantum_exact` | `lexical_holdout` | `exato` | 10 | 0.531 ± 0.046 | 0.217 ± 0.055 |
| `quantum_shots` | `lexical_holdout` | `shots` | 10 | 0.523 ± 0.059 | 0.204 ± 0.069 |
| `ablation_scrambled_structure` | `lexical_holdout` | `exato` | 10 | 0.512 ± 0.049 | 0.154 ± 0.098 |
| `ablation_order_ignored` | `lexical_holdout` | `exato` | 10 | 0.500 ± 0.000 | 0.000 ± 0.000 |

### Rodadas em hardware / simulador ruidoso

| Backend | Job ID | n | Acurácia bal. | Pós-seleção |
|---|---|---:|---:|---:|
| `aer_noisy:fake_manila` | `local-noisy-2026-12-15-noisy` | 8 | 1.000 | 0.201 |
| `ibm_fez` | `dcgn180o52fc73849gf0` | 8 | 0.875 | 0.212 |
| `aer_noisy:fake_manila` | `local-noisy-2026-12-15-noisy-v2` | 40 | 1.000 | 0.234 |
| `ibm_kingston` | `dcgngmoo52fc7384a5n0` | 40 | 1.000 | 0.250 |

Tabela completa por semente (com IC 95% e pós-seleção por família): [docs/resultados.md](docs/resultados.md).

Gerado automaticamente por `qnlp report` a partir de 240 resultado(s) principal(is) versionado(s) (commit(s): `248d7eef54`, `b3fab65c91`, `git_dirty: false`).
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
