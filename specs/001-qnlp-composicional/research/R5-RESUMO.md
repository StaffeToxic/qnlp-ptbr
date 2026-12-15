# R5 — Resumo executivo da pesquisa (Fase 0)

Data: 15/12/2026. Relatórios detalhados: [R5a-stack.md](./R5a-stack.md), [R5b-gramatica.md](./R5b-gramatica.md), [R5c-tarefas-e-baselines.md](./R5c-tarefas-e-baselines.md), [R5d-figuras.md](./R5d-figuras.md).

---

## Recomendações em 1 linha por tema

- **R5a (Stack):** Usar `lambeq 0.5.0` em Python 3.11/3.12 (instalando sem `jax` no Windows), diagramas manuais via `lambeq.backend.grammar`, `RemoveCupsRewriter` + `IQPAnsatz` (`n=1, s=1`), treino CPU via `PytorchQuantumModel`, e demonstração IBM via `to_tk()` → `tk_to_qiskit()` → `SamplerV2` (Open Plan, 10 min/28 dias, token só via variável de ambiente `QISKIT_IBM_TOKEN`).
- **R5b (Gramática):** Adotar 5 construções no MVP (SVO transitivo, SV intransitivo, negação pré-verbal `não : n.r @ s @ s.l @ n`, adjetivo pós-nominal `n.r @ n` e locativo pós-verbal `s.r @ s @ n.l`, ~2–5 qubits), validando concordância de gênero/número na camada lexical e mantendo tipos sintáticos unificados (`n`, `s`) nos circuitos.
- **R5c (Tarefas e baselines):** Usar classificação binária de sentenças organizadas em pares mínimos contrastivos de micromundo (inversão de papéis + negação balanceada 50/50 em ambas as classes, 120–240 itens), avaliada por acurácia balanceada + *pair accuracy* + IC 95% bootstrap em splits por família e lexicais contra BoW+Logística, DisCoCat clássico (`TensorAnsatz`), BiGRU/1D-CNN pequena e ablações estruturais.
- **R5d (Figuras):** Gerar todas as figuras em SVG por script com paleta única acessível (Okabe-Ito): Figura 1 em SVG Python puro, Figura 2 combinando `DrawableDiagram` (SVG customizado por papel, já que `lambeq.draw` não colore palavras individualmente) + `QuantumCircuit.draw(output='mpl', filename='...svg', style=...)`, e Figura 3 em Matplotlib SVG alimentada pelas métricas.

---

## Itens `UNVERIFIED` consolidados

1. **Instalação e resolução de dependências no Windows local** (`lambeq 0.5.0` + `pytket` + `pytket-qiskit` + `qiskit-aer` + `qiskit-ibm-runtime`) e compatibilidade com **Python 3.13+**.
2. **Compatibilidade de `qiskit-ibm-runtime < 0.37.0`** (restrição de `lambeq[extras]`) com os endpoints atuais da IBM Quantum Platform em dez/2026; **backends ativos, fila e restrições de modo** na conta Open Plan do mantenedor.
3. **Contagem exata de qubits, profundidade de portas e taxa real de pós-seleção** de cada uma das 5 construções após `RemoveCupsRewriter` + `IQPAnsatz` + transpilação para QPU.
4. **Ausência absoluta de publicação/repositório prévio** de gramática de pregroup DisCoCat/QNLP para português brasileiro, e detalhes internos de tipos de negação francesa no texto completo de Bargelli & Lambek (2001).
5. **Comportamento exato de `style={'displaycolor': ...}`** para portas compostas customizadas na versão específica do Qiskit instalada na Fase 1.

---

## Riscos que mudam o escopo

1. **Conflito de versões `lambeq` vs. `qiskit-ibm-runtime` / `jax` no Windows:** `lambeq[extras]` fixa `jax < 0.6.0` e `qiskit-ibm-runtime < 0.37.0`. *Mitigação:* nunca instalar `lambeq[extras]` inteiro; usar `PytorchQuantumModel` (sem JAX) e, se a IBM exigir `qiskit-ibm-runtime` mais recente, desacoplar o script de submissão IBM (que consome apenas circuitos OpenQASM/Qiskit congelados) em um venv separado.
2. **Pós-seleção severa em hardware real (descartando quase todos os shots):** se construções com 4–5 qubits ou cups residuais tiverem taxa de sobrevivência muito baixa na QPU, restringir os 4–8 circuitos congelados da QPU às famílias mais rasas (SVO transitivo e SV intransitivo, 2–3 qubits após `RemoveCupsRewriter`) e reportar simulador ruidoso para todas as 5 famílias.
3. **Pronome relativo `"que"` explodir orçamento de qubits/profundidade:** por exigir `Spider` de Frobenius ou adjuntos adicionais, deixá-lo explicitamente fora do MVP (como extensão pós-MVP) para preservar o teto de ≤ 5 qubits.
4. **Atalhos espúrios no corpus sintético (especialmente `"não"` → classe 0):** se a negação só ocorrer em exemplos negativos, BoW acerta sem aprender composição. *Mitigação:* balancear `"não"` 50%/50% entre classes `0` e `1` (negando tanto frases verdadeiras quanto invertidas) e usar *pair accuracy* como métrica secundária.
5. **Cota/fila do IBM Open Plan indisponível no prazo:** o protocolo já trata a execução em hardware como demonstração congelada opcional ao núcleo científico; o simulador ruidoso com `NoiseModel` de backend IBM garante a reprodutibilidade completa caso a QPU esteja indisponível (SC-005).
