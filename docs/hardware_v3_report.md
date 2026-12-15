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
| `hw-v3-ibm_fez` | `hardware` | `ibm_fez` | 4096 | 100 | 0.980 [0.950, 1.000] | 0.960 [0.900, 1.000] | 0.0489 | 58 |
| `hw-v3-ibm_kingston` | `hardware` | `ibm_kingston` | 4096 | 100 | 0.970 [0.930, 1.000] | 0.940 [0.860, 1.000] | 0.0480 | 60 |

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
| `hw-v3-ibm_fez` | `ibm_fez` | `adjetivo` | 4 | 20 (10) | 1.000 [1.000, 1.000] | 583.0 | 1.000 | 0.1423 | 0/20 |
| `hw-v3-ibm_fez` | `ibm_fez` | `locativo` | 5 | 20 (10) | 0.950 [0.850, 1.000] | 294.9 | 0.900 | 0.0720 | 0/20 |
| `hw-v3-ibm_fez` | `ibm_fez` | `negacao` | 7 | 20 (10) | 1.000 [1.000, 1.000] *(inconclusivo)* | 65.4 | 1.000 | 0.0160 | 18/20 |
| `hw-v3-ibm_fez` | `ibm_fez` | `adjetivo+negacao` | 8 | 20 (10) | 0.950 [0.850, 1.000] *(inconclusivo)* | 35.4 | 0.900 | 0.0086 | 20/20 |
| `hw-v3-ibm_fez` | `ibm_fez` | `locativo+negacao` | 9 | 20 (10) | 1.000 [1.000, 1.000] *(inconclusivo)* | 21.9 | 1.000 | 0.0053 | 20/20 |
| `hw-v3-ibm_kingston` | `ibm_kingston` | `adjetivo` | 4 | 20 (10) | 1.000 [1.000, 1.000] | 582.4 | 1.000 | 0.1422 | 0/20 |
| `hw-v3-ibm_kingston` | `ibm_kingston` | `locativo` | 5 | 20 (10) | 0.950 [0.850, 1.000] | 285.0 | 0.900 | 0.0696 | 0/20 |
| `hw-v3-ibm_kingston` | `ibm_kingston` | `negacao` | 7 | 20 (10) | 1.000 [1.000, 1.000] *(inconclusivo)* | 60.8 | 1.000 | 0.0148 | 20/20 |
| `hw-v3-ibm_kingston` | `ibm_kingston` | `adjetivo+negacao` | 8 | 20 (10) | 0.900 [0.750, 1.000] *(inconclusivo)* | 33.1 | 0.800 | 0.0081 | 20/20 |
| `hw-v3-ibm_kingston` | `ibm_kingston` | `locativo+negacao` | 9 | 20 (10) | 1.000 [1.000, 1.000] *(inconclusivo)* | 21.1 | 1.000 | 0.0052 | 20/20 |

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
| `hw-v3-ibm_fez` | `ibm_fez` | `test` | 40 (20) | 0.975 [0.925, 1.000] | 0.950 [0.850, 1.000] | 0.0471 | 22 |
| `hw-v3-ibm_fez` | `ibm_fez` | `train` | 40 (20) | 0.975 [0.925, 1.000] | 0.950 [0.850, 1.000] | 0.0525 | 24 |
| `hw-v3-ibm_fez` | `ibm_fez` | `val` | 20 (10) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.0451 | 12 |
| `hw-v3-ibm_kingston` | `ibm_kingston` | `test` | 40 (20) | 0.975 [0.925, 1.000] | 0.950 [0.850, 1.000] | 0.0465 | 24 |
| `hw-v3-ibm_kingston` | `ibm_kingston` | `train` | 40 (20) | 0.950 [0.875, 1.000] | 0.900 [0.750, 1.000] | 0.0511 | 24 |
| `hw-v3-ibm_kingston` | `ibm_kingston` | `val` | 20 (10) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.0445 | 12 |

## Comparação direta entre backends IBM no pacote v3

| Família (qubits) | `ibm_fez` bacc (med. válidas) / ps / inc | `ibm_kingston` bacc (med. válidas) / ps / inc |
|---|---|---|
| `adjetivo` (4q) | 1.000 (583.0 med.) / 0.1423 / 0/20 | 1.000 (582.4 med.) / 0.1422 / 0/20 |
| `locativo` (5q) | 0.950 (294.9 med.) / 0.0720 / 0/20 | 0.950 (285.0 med.) / 0.0696 / 0/20 |
| `negacao` (7q) | 1.000 (65.4 med.) [inconclusivo] / 0.0160 / 18/20 | 1.000 (60.8 med.) [inconclusivo] / 0.0148 / 20/20 |
| `adjetivo+negacao` (8q) | 0.950 (35.4 med.) [inconclusivo] / 0.0086 / 20/20 | 0.900 (33.1 med.) [inconclusivo] / 0.0081 / 20/20 |
| `locativo+negacao` (9q) | 1.000 (21.9 med.) [inconclusivo] / 0.0053 / 20/20 | 1.000 (21.1 med.) [inconclusivo] / 0.0052 / 20/20 |
