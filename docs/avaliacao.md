# Como ler a avaliação

## O que foi comparado

As 240 frases foram construídas a partir dos fatos de um [mundo fictício](../data/world.yaml). Na divisão padrão, os dois itens de cada par ficam juntos no treino, na validação ou no teste. Em outras divisões, famílias de construções ou palavras inteiras ficam de fora do treino para testar a generalização.

A comparação inclui modelos clássicos que contam palavras ou sequências curtas, um modelo clássico que usa o mesmo diagrama gramatical e uma BiGRU, rede que leva em conta a ordem das palavras. O estudo também testa versões do modelo quântico com as ligações embaralhadas ou com a ordem ignorada para investigar o papel da estrutura. Na divisão padrão, a BiGRU e o modelo quântico em simulador exato empatam na prática, com diferença entre médias menor que a variação entre sementes. Nas famílias retidas, o DisCoCat clássico e o quântico ficam acima da BiGRU na média, com o DisCoCat clássico à frente do quântico e alta variação entre sementes. Consulte a [tabela final](../README.md#resultados) para os agregados de cada divisão.

## Como interpretar as medidas

- **Acurácia balanceada.** É a média das taxas de acerto das frases verdadeiras e das falsas.
- **Acurácia por par.** Um par só é contado como correto se as duas frases forem classificadas corretamente.
- **Intervalo de confiança.** Indica a incerteza da estimativa ao reamostrar pares inteiros. Uma amostra pequena limita a precisão.
- **Pós-seleção.** É a quantidade de repetições aceitas dividida pelo total de repetições. Ela mede quanto das medições contribuiu para a previsão. A coluna `n` informa quantas frases foram avaliadas.

A [tabela e o gráfico gerados no README](../README.md#resultados) identificam a origem de cada medida. O simulador exato calcula as probabilidades do circuito. O simulador por amostragem imita repetições individuais, e o simulador ruidoso acrescenta um modelo de erros. As quatro execuções em hardware real da IBM estão registradas nos arquivos abaixo.

## Execuções na IBM

Em 15 de dezembro de 2026, o projeto executou quatro rodadas na IBM Quantum Platform (`ibm_fez` e `ibm_kingston`, 4.096 repetições por circuito):

- **v1 — `ibm_fez`, job `dcgn180o52fc73849gf0`.** 8 frases SVO (3 qubits) com parâmetros congelados antes do treino final; acurácia balanceada `0,875` e pós-seleção `21,2%`. [Resultado da v1](../hardware/runs/2026-12-15-hardware/result.json).
- **v2 — `ibm_kingston`, job `dcgngmoo52fc7384a5n0`.** 40 frases SVO (3 qubits) com o modelo final, semente 0 (24 treino, 8 validação, 8 teste); acurácia balanceada `1,000` em todas as partições e pós-seleção `25,0%` (~1.024 medições válidas/frase). [Resultado da v2](../hardware/runs/hw-v2/result.json).
- **v3 — `ibm_fez` (`dcgnreo51mas73dhs4bg`) e `ibm_kingston` (`dcgo2jg51mas73dhscgg`).** 100 circuitos maiores (20 por família; 40 treino, 20 validação, 40 teste) de 4 a 9 qubits:
  - **4 e 5 qubits (conclusivos):** `adjetivo` (4q) atingiu `1,000` nos dois backends (~583 medições válidas/frase, `0/20` inconclusivas) e `locativo` (5q) atingiu `0,950` nos dois backends (~295 válidas no `ibm_fez` e ~285 no `ibm_kingston`, `0/20` inconclusivas), idêntico à simulação ruidosa.
  - **7 a 9 qubits (inconclusivos):** em `negacao` (7q), `adjetivo+negacao` (8q) e `locativo+negacao` (9q), a pós-seleção descartou quase todas as repetições — sobrando em média ~61–65 (7q), ~33–35 (8q) e ~21–22 (9q) medições válidas por frase (`58/100` frases inconclusivas no `ibm_fez` e `60/100` no `ibm_kingston`, abaixo do limiar de 100 medições válidas). Apesar dos acertos aparentes de `0,900` a `1,000`, essas famílias são marcadas como **inconclusivas**, ilustrando um gargalo que cresce exponencialmente com o número de qubits da frase.
  - [Resultado v3 `ibm_fez`](../hardware/runs/hw-v3-ibm_fez/result.json), [resultado v3 `ibm_kingston`](../hardware/runs/hw-v3-ibm_kingston/result.json) e [relatório detalhado v2+v3](hardware_v3_report.md).

![Gráfico em dois painéis comparando acurácia balanceada (barras hachuradas para famílias majoritariamente inconclusivas, com média de medições válidas por frase) e taxa de pós-seleção em escala logarítmica de 3 a 9 qubits nos pacotes v2 e v3.](figures/fig_hardware_qubits.svg)

*Note a queda exponencial da pós-seleção em escala logarítmica e as barras hachuradas marcando as famílias de 7 a 9 qubits como inconclusivas.*

![Histograma comparando as contagens de medição de um par mínimo SVO na rodada v2 em ibm_kingston e no simulador ideal.](figures/hardware/hw-v2/histograma.svg)

*Histograma de um par mínimo em `ibm_kingston` (v2). As figuras de histogramas e circuitos de todas as rodadas estão catalogadas em [docs/figures/hardware/README.md](figures/hardware/README.md).*

### Tempo de QPU e uso das quatro rodadas

Valores transcritos do painel da IBM (`fonte: painel_web`) e registrados nos arquivos `hardware/runs/*/ibm_job_metadata.json`:

| Rodada | Backend | Job ID | Circuitos | Tempo de QPU | Custo (RU) | Tempo total (fila) |
|---|---|---|---:|---:|---:|---:|
| v1 | `ibm_fez` | `dcgn180o52fc73849gf0` | 8 | 11 s | 0,18 RU | 59 s (1 s) |
| v2 | `ibm_kingston` | `dcgngmoo52fc7384a5n0` | 40 | 46 s | 0,76 RU | 294 s (113 s) |
| v3 | `ibm_fez` | `dcgnreo51mas73dhs4bg` | 100 | 110 s | 1,82 RU | 898 s (726 s) |
| v3 | `ibm_kingston` | `dcgo2jg51mas73dhscgg` | 100 | 111 s | 1,84 RU | 213 s (1 s) |
| **Total** | — | — | **248** | **278 s** | **4,60 RU** | — |

Os diretórios das rodadas [v1](../hardware/runs/2026-12-15-hardware), [v2](../hardware/runs/hw-v2), [v3 `ibm_fez`](../hardware/runs/hw-v3-ibm_fez) e [v3 `ibm_kingston`](../hardware/runs/hw-v3-ibm_kingston) guardam os metadados, os circuitos adaptados a cada processador e as contagens brutas por frase.

Para gerar as figuras offline, use `uv run qnlp report --hardware-job-figures`. Em cada rodada, `ibm_job_metadata.json` registra `fonte` (`api` ou `painel_web`), `job_id`, `backend`, `status`, `created`, `in_progress`, `completed`, `pending_seconds`, `qpu_seconds`, `usage_ru`, `total_seconds`, `n_items`, `shots` e `lido_em`. A API acrescenta métricas, topologia, qubits usados e calibração histórica quando disponível.

## Reprodução local

Depois da instalação descrita no [README](../README.md#como-reproduzir), estes comandos executam as configurações de simulação disponíveis nesta revisão:

```bash
uv run qnlp train --config configs/base.yaml
uv run qnlp train --config configs/ablations.yaml
```

As configurações especificam modelos, divisões e sementes. Os experimentos de simulação rodam em CPU. Para gerar o relatório a partir dos resultados versionados, use `uv run qnlp report` na raiz do projeto.
