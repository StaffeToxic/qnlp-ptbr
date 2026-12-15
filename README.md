# qnlp-ptbr — PLN quântico composicional em português brasileiro

## Resumo

O projeto transforma frases curtas em português em circuitos quânticos para testar se a gramática ajuda um modelo a identificar **quem fez o quê**. Cada frase recebe um rótulo de verdadeiro ou falso pelas regras de um mundo fictício.

Remover ou embaralhar a estrutura gramatical derruba o desempenho do modelo quântico para perto do acaso. Na divisão padrão, o modelo quântico em simulador exato e a BiGRU, uma rede neural clássica, empatam na prática: a diferença entre as médias é menor que a variação entre sementes de treino. Com famílias de construção inteiras fora do treino, os dois modelos que usam gramática superam a BiGRU na média. O DisCoCat clássico fica acima do quântico, com alta variação entre sementes nessa divisão. Quando o teste traz palavras que ficaram fora do treino, todos os modelos ficam perto do acaso. Em hardware real da IBM (`ibm_fez` e `ibm_kingston`), circuitos de 3 a 5 qubits reproduzem a simulação, mas de 7 a 9 qubits a pós-seleção descarta quase todas as repetições e torna as famílias com negação inconclusivas.

> **Quer a explicação completa, passo a passo?** Leia o [guia didático em PDF](docs/explicacao/qnlp-ptbr-guia-didatico.pdf) (15 páginas, para quem nunca estudou computação quântica).

### English Summary

qnlp-ptbr turns short Brazilian Portuguese sentences into quantum circuits whose connections reflect grammatical roles. Removing or shuffling that structure brings quantum performance down to chance level. On the standard split, the exact-simulator quantum model and the classical BiGRU are effectively tied: the difference between their means is smaller than the variation across training seeds. On held-out construction families, both grammar-based models outperform the BiGRU on average, with classical DisCoCat ahead of the quantum model and high variability across seeds. All tested models perform near chance when the test contains words held out from training. On real IBM quantum processors (`ibm_fez` and `ibm_kingston`), 3- to 5-qubit circuits match simulation, whereas at 7 to 9 qubits exponential post-selection discards almost all shots and leaves the negation families inconclusive.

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

Em 15 de dezembro de 2026, o projeto executou quatro rodadas em processadores quânticos reais da IBM (`ibm_fez` e `ibm_kingston`, 4.096 repetições por circuito):

- **v1 — `ibm_fez`, job `dcgn180o52fc73849gf0`.** Foram 8 frases SVO (3 qubits) com parâmetros congelados antes do treino final. Acurácia balanceada `0,875` e pós-seleção `21,2%`. [Resultado da v1](hardware/runs/2026-12-15-hardware/result.json).
- **v2 — `ibm_kingston`, job `dcgngmoo52fc7384a5n0`.** Foram 40 frases SVO (3 qubits) com o modelo final, semente 0 (24 treino, 8 validação, 8 teste). Acertou todas as frases em cada partição (`1,000`), com `25,0%` das repetições aproveitadas (~1.024 medições válidas/frase). [Resultado da v2](hardware/runs/hw-v2/result.json).
- **v3 — `ibm_fez` (`dcgnreo51mas73dhs4bg`) e `ibm_kingston` (`dcgo2jg51mas73dhscgg`).** Foram 100 circuitos maiores (20 por família; 40 treino, 20 validação, 40 teste) cobrindo 4, 5, 7, 8 e 9 qubits. Nos dois processadores, **4 qubits (`adjetivo`, `1,000`, ~583 medições válidas/frase) e 5 qubits (`locativo`, `0,950`, ~285–295 medições válidas/frase) funcionaram no hardware real exatamente igual à simulação ruidosa**. Já de **7 a 9 qubits** (`negacao`, `adjetivo+negacao` e `locativo+negacao`), a pós-seleção descartou quase todas as repetições — restaram apenas ~61–65 (7q), ~33–35 (8q) e ~21–22 (9q) medições válidas por frase —, deixando `58/100` frases no `ibm_fez` e `60/100` no `ibm_kingston` abaixo do mínimo de 100 medições válidas e, portanto, **inconclusivas apesar dos acertos altos** (`0,900` a `1,000`). Esse descarte cresce exponencialmente com o tamanho da frase (a fração útil cai aproximadamente pela metade a cada qubit extra). [Resultado v3 `ibm_fez`](hardware/runs/hw-v3-ibm_fez/result.json), [resultado v3 `ibm_kingston`](hardware/runs/hw-v3-ibm_kingston/result.json) e [relatório completo por família e partição](docs/hardware_v3_report.md).

![Gráfico em dois painéis comparando acurácia balanceada (barras hachuradas para famílias majoritariamente inconclusivas, com média de medições válidas por frase) e taxa de pós-seleção em escala logarítmica de 3 a 9 qubits nos pacotes v2 e v3.](docs/figures/fig_hardware_qubits.svg)

*Repare que de 3 a 5 qubits as barras são sólidas com centenas de medições válidas; de 7 a 9 qubits a curva em escala logarítmica cruza abaixo do limiar de 100 medições e as barras ficam hachuradas como inconclusivas.*

![Histograma comparando as contagens de medição de um par mínimo SVO na rodada v2 em ibm_kingston e no simulador ideal.](docs/figures/hardware/hw-v2/histograma.svg)

*Exemplo de par mínimo em `ibm_kingston` (v2): a frase verdadeira e a falsa concentram massa em saídas opostas, acompanhando o simulador. Veja todas as demais figuras de circuitos e histogramas em [docs/figures/hardware/README.md](docs/figures/hardware/README.md).*

Segundo o painel da IBM (registrado nos arquivos `ibm_job_metadata.json` de cada rodada), as quatro execuções consumiram juntas **278 segundos (4 min 38 s) de QPU** e **4,60 RU** (dentro da cota gratuita): v1 `11 s` / `0,18 RU` (`ibm_fez`), v2 `46 s` / `0,76 RU` (`ibm_kingston`), v3 `110 s` / `1,82 RU` (`ibm_fez`) e v3 `111 s` / `1,84 RU` (`ibm_kingston`).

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
| `aer_noisy:fake_guadalupe` | `local-noisy-2026-12-15-noisy-v3` | 100 | 0.990 | 0.044 |
| `ibm_fez` | `dcgnreo51mas73dhs4bg` | 100 | 0.980 | 0.049 |
| `ibm_kingston` | `dcgo2jg51mas73dhscgg` | 100 | 0.970 | 0.048 |

Tabela completa por semente (com IC 95% e pós-seleção por família): [docs/resultados.md](docs/resultados.md).

Gerado automaticamente por `qnlp report` a partir de 240 resultado(s) principal(is) versionado(s) (commit(s): `248d7eef54`, `b3fab65c91`, `git_dirty: false`).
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

- **Dados controlados.** O vocabulário é pequeno e os rótulos seguem regras explícitas de um mundo fictício. Com palavras reservadas para o teste, nenhum modelo se afasta claramente do acaso.
- **Famílias inéditas.** Os resultados variam bastante entre sementes. O modelo de n-gramas fica abaixo do acaso nessa divisão porque o conjunto foi construído para que contar palavras e sequências curtas não revele de forma confiável quem fez a ação. As comparações não sustentam uma alegação de vantagem quântica.
- **Hardware e limite de pós-seleção.** Em `ibm_fez` e `ibm_kingston`, circuitos de 3 a 5 qubits reproduziram a simulação, mas de 7 a 9 qubits a pós-seleção descartou quase todas as medições (21 a 65 válidas por frase em média), tornando essas famílias inconclusivas. Esse gargalo cresce exponencialmente com o tamanho da frase nesta codificação.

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
