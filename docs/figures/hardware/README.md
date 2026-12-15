# Figuras dos jobs da IBM

Cada histograma compara as duas frases de um par mínimo no hardware e no simulador ideal. O diagrama mostra o circuito lógico e o transpilado da primeira frase. Leia as faixas do circuito de cima para baixo. Os fios transpilados mostram os índices físicos do chip, e a descrição do SVG traz os ângulos em radianos.

| Rodada | Família | Histograma | Circuitos |
|---|---|---|---|
| v1 · ibm_fez | Sujeito, verbo e objeto | [Par mínimo](2026-12-15-hardware/histograma.svg) | [Lógico e transpilado](2026-12-15-hardware/circuitos.svg) |
| v2 · ibm_kingston | Sujeito, verbo e objeto | [Par mínimo](hw-v2/histograma.svg) | [Lógico e transpilado](hw-v2/circuitos.svg) |
| v3 · ibm_fez | Adjetivo · 4 qubits | [Par mínimo](hw-v3-ibm_fez/adjetivo/histograma.svg) | [Lógico e transpilado](hw-v3-ibm_fez/adjetivo/circuitos.svg) |
| v3 · ibm_fez | Locativo · 5 qubits | [Par mínimo](hw-v3-ibm_fez/locativo/histograma.svg) | [Lógico e transpilado](hw-v3-ibm_fez/locativo/circuitos.svg) |
| v3 · ibm_fez | Negação · 7 qubits | [Par inconclusivo](hw-v3-ibm_fez/negacao/histograma.svg) | [Lógico e transpilado](hw-v3-ibm_fez/negacao/circuitos.svg) |
| v3 · ibm_kingston | Adjetivo · 4 qubits | [Par mínimo](hw-v3-ibm_kingston/adjetivo/histograma.svg) | [Lógico e transpilado](hw-v3-ibm_kingston/adjetivo/circuitos.svg) |
| v3 · ibm_kingston | Locativo · 5 qubits | [Par mínimo](hw-v3-ibm_kingston/locativo/histograma.svg) | [Lógico e transpilado](hw-v3-ibm_kingston/locativo/circuitos.svg) |
| v3 · ibm_kingston | Negação · 7 qubits | [Par inconclusivo](hw-v3-ibm_kingston/negacao/histograma.svg) | [Lógico e transpilado](hw-v3-ibm_kingston/negacao/circuitos.svg) |

Cada frase com menos de 100 medições válidas após a pós-seleção é marcada como inconclusiva. O rótulo mostra as contagens válidas e totais.

Regenere offline com `uv run qnlp report --hardware-job-figures`.
