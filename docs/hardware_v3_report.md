# Relatório de escala em hardware — Q009b (v2) e Q009c (v3)

![Gráfico em dois painéis comparando acurácia balanceada (barras hachuradas para famílias majoritariamente inconclusivas, com média de medições válidas por frase) e taxa de pós-seleção em escala logarítmica de 3 a 9 qubits nos pacotes v2 e v3.](docs/figures/fig_hardware_qubits.svg)

*Figura — Acurácia balanceada (IC 95%) com média de medições válidas por frase e taxa de pós-seleção em escala logarítmica de 3 qubits (SVO, v2) a 9 qubits (locativo+negação, v3). Barras hachuradas e marcadores vazados indicam famílias majoritariamente inconclusivas (>50% dos itens com menos de 100 medições válidas).*

> **Nota sobre inconclusivos**: toda família em que mais de 50% das frases ficam abaixo de 100 medições válidas após pós-seleção é marcada explicitamente como `inconclusivo` junto à acurácia e acompanhada da média de medições válidas por frase.

## Comparação entre rodadas e backends (resumo global)

| Run ID | Origem | Backend | Shots | n | Acurácia bal. (IC 95%) | Acurácia par (IC 95%) | Pós-seleção | Inconclusivos |
|---|---|---|---:|---:|---|---|---:|---:|
| `2026-12-15-noisy-v2` | `ruidoso` | `aer_noisy:fake_manila` | 4096 | 40 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.2343 | 0 |
| `2026-12-15-noisy-v3` | `ruidoso` | `aer_noisy:fake_guadalupe` | 4096 | 100 | 0.990 [0.970, 1.000] | 0.980 [0.940, 1.000] | 0.0441 | 60 |
| `hw-v2` | `hardware` | `ibm_kingston` | 4096 | 40 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.2500 | 0 |

## Resultados por família e número de qubits

| Run ID | Backend | Família | Qubits | n (pares) | Acurácia bal. (IC 95%) | Medições válidas/frase | Acurácia par | Pós-seleção | Inconclusivos |
|---|---|---|---:|---:|---|---:|---:|---:|---:|
| `2026-12-15-noisy-v2` | `aer_noisy:fake_manila` | `svo` | 3 | 40 (20) | 1.000 [1.000, 1.000] | 959.6 | 1.000 | 0.2343 | 0/40 |
| `2026-12-15-noisy-v3` | `aer_noisy:fake_guadalupe` | `adjetivo` | 4 | 20 (10) | 1.000 [1.000, 1.000] | 542.5 | 1.000 | 0.1324 | 0/20 |
| `2026-12-15-noisy-v3` | `aer_noisy:fake_guadalupe` | `locativo` | 5 | 20 (10) | 0.950 [0.850, 1.000] | 263.4 | 0.900 | 0.0643 | 0/20 |
| `2026-12-15-noisy-v3` | `aer_noisy:fake_guadalupe` | `negacao` | 7 | 20 (10) | 1.000 [1.000, 1.000] *(inconclusivo)* | 52.3 | 1.000 | 0.0128 | 20/20 |
| `2026-12-15-noisy-v3` | `aer_noisy:fake_guadalupe` | `adjetivo+negacao` | 8 | 20 (10) | 1.000 [1.000, 1.000] *(inconclusivo)* | 29.1 | 1.000 | 0.0071 | 20/20 |
| `2026-12-15-noisy-v3` | `aer_noisy:fake_guadalupe` | `locativo+negacao` | 9 | 20 (10) | 1.000 [1.000, 1.000] *(inconclusivo)* | 15.1 | 1.000 | 0.0037 | 20/20 |
| `hw-v2` | `ibm_kingston` | `svo` | 3 | 40 (20) | 1.000 [1.000, 1.000] | 1024.0 | 1.000 | 0.2500 | 0/40 |

## Resultados por partição (treino / validação / teste)

| Run ID | Backend | Partição | n (pares) | Acurácia bal. (IC 95%) | Acurácia par (IC 95%) | Pós-seleção | Inconclusivos |
|---|---|---|---:|---|---|---:|---:|
| `2026-12-15-noisy-v2` | `aer_noisy:fake_manila` | `test` | 8 (4) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.2269 | 0 |
| `2026-12-15-noisy-v2` | `aer_noisy:fake_manila` | `train` | 24 (12) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.2439 | 0 |
| `2026-12-15-noisy-v2` | `aer_noisy:fake_manila` | `val` | 8 (4) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.2130 | 0 |
| `2026-12-15-noisy-v3` | `aer_noisy:fake_guadalupe` | `test` | 40 (20) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.0426 | 24 |
| `2026-12-15-noisy-v3` | `aer_noisy:fake_guadalupe` | `train` | 40 (20) | 0.975 [0.925, 1.000] | 0.950 [0.850, 1.000] | 0.0469 | 24 |
| `2026-12-15-noisy-v3` | `aer_noisy:fake_guadalupe` | `val` | 20 (10) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.0414 | 12 |
| `hw-v2` | `ibm_kingston` | `test` | 8 (4) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.2389 | 0 |
| `hw-v2` | `ibm_kingston` | `train` | 24 (12) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.2626 | 0 |
| `hw-v2` | `ibm_kingston` | `val` | 8 (4) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.2233 | 0 |
