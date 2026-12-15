# Tasks: PLN quântico composicional em português brasileiro

**Input**: `spec.md`, `plan.md`, `research.md`. Testes obrigatórios em toda história (constituição,
Princípio III). Todo gate novo é visto reprovando com entrada sabotada; o relatório mostra as duas saídas.

**Regras para todo agente**: ler `.specify/memory/constitution.md`, `plan.md` e `research.md`; Python 3.12
via `uv`; UTF-8; branch `t/<ID>` a partir de `001-qnlp-composicional`; Conventional Commits em inglês,
autor = identidade git configurada, sem `Co-Authored-By`; **sem push, sem merge, sem publicar, sem enviar
nada à IBM**; não editar `specs/` nem a constituição; confirmar API na documentação oficial (lambeq 0.5.0,
pytket, qiskit); o que não verificar é `UNVERIFIED`.

## Fase 1 — Setup

- [x] Q001 Setup em `pyproject.toml`, `uv.lock`, `LICENSE` (MIT, Anthony Oliveira), `src/qnlp_ptbr/__init__.py`,
  `src/qnlp_ptbr/cli.py`, `tests/conftest.py`, `README.md` (esqueleto nas seções da US5, com resumo em
  inglês e marcadores `<!-- results:start/end -->`), `docs/conceitos.md` (para leigos: frase → diagrama →
  circuito, com 1 diagrama Mermaid embutido também no README), `tests/contract/test_readme.py`.
  blockedBy=[]; conflictKeys=[pyproject,readme,docs,cli]; risco=médio. Resolver e fixar lambeq 0.5.0 sem
  extras + pytket + pytket-qiskit + qiskit + qiskit-aer em 3.12 no Windows; grupo `hardware` separado.
  Teste de fumaça: construir à mão o diagrama de "Ana ajuda Bia" com `lambeq.backend.grammar`, aplicar
  `RemoveCupsRewriter` e `IQPAnsatz`, e contar qubits. Teste do README reprova sem uma seção.

## Fase 2 — US1 Gramática e dados (P1) 🎯 MVP

- [x] Q002 [US1] Léxico e analisador em `data/lexicon.yaml`, `src/qnlp_ptbr/grammar/`,
  `tests/fixtures/gold.yaml`, `tests/unit/test_parser.py`, `docs/gramatica.md`. blockedBy=[Q001];
  conflictKeys=[grammar,lexicon,docs]; risco=médio. As 5 construções (research D3); gabarito com tipos
  esperados; rejeições `lexico`, `concordancia`, `ambigua`, `fora-da-gramatica` com motivo; teste sabotado
  (trocar o tipo do verbo transitivo no léxico faz o gabarito reprovar).
- [x] Q003 [US1] Micromundo, gerador e splits em `data/world.yaml`, `src/qnlp_ptbr/dataset/`,
  `data/dataset.jsonl`, `tests/unit/test_dataset.py`. blockedBy=[Q002]; conflictKeys=[dataset,data];
  risco=médio. ≥ 120 itens, ≥ 4 famílias (SC-002), pares mínimos, `regra_id` por item, sem duplicatas;
  checks anti-atalho (D4) como gate, sabotado com um corpus em que "não" só aparece na classe 0; 3
  splits (D5) com pares nunca separados e relatório de contagens.

## Fase 3 — US2 Circuitos, treino e baselines (P1)

- [x] Q004 [P] [US2] Frase → circuito em `src/qnlp_ptbr/circuits.py`, `tests/integration/test_circuits.py`.
  blockedBy=[Q002]; conflictKeys=[circuits]; risco=médio. Análise → diagrama lambeq → `RemoveCupsRewriter`
  → `IQPAnsatz`; "Ana ajuda Bia" e "Bia ajuda Ana" usam os mesmos símbolos de parâmetro em posições
  diferentes (teste); qubits por construção medidos e registrados (substitui as estimativas UNVERIFIED da
  R5b); frase acima do orçamento é excluída com motivo.
- [x] Q005 [P] [US2] Métricas, bootstrap e resultados em `src/qnlp_ptbr/evaluate/`, `src/qnlp_ptbr/results.py`,
  `tests/unit/test_metrics.py`, `tests/contract/test_results.py`. blockedBy=[Q001];
  conflictKeys=[evaluate,schema]; risco=baixo. Acurácia balanceada, por par, F1, log-loss contra valores
  calculados à mão; bootstrap em bloco por `par_id` reprodutível com semente; esquema do resultado (plan,
  decisão 4) validado; resultado sem `origem` reprova.
- [x] Q006 [US2] Treino e baselines em `src/qnlp_ptbr/models/quantum.py`, `src/qnlp_ptbr/models/baselines.py`,
  `src/qnlp_ptbr/cli.py` (`train`, `evaluate`), `configs/base.yaml`, `tests/integration/test_training.py`.
  blockedBy=[Q003,Q004,Q005]; conflictKeys=[models,cli]; risco=alto. Quântico exato e com shots; BoW,
  uni+bigramas, DisCoCat tensorial, BiGRU no mesmo split; treino curto num subconjunto supera o acaso;
  mesma semente reproduz o resultado.

## Fase 4 — US5 Página principal (P1, evolui com as histórias)

- [x] Q007 [P] [US5] Figuras e relatório em `src/qnlp_ptbr/report/`, `src/qnlp_ptbr/cli.py` (`report`),
  `docs/figures/`, `tests/contract/test_report.py`, `tests/fixtures/results/`. blockedBy=[Q004,Q005];
  conflictKeys=[report,readme,cli]; risco=médio. Figuras 1–3 da research D9 (Okabe-Ito, legenda, texto
  alternativo); bloco de resultados do README; `report --check`; teste sabotado: mudar um resultado de
  fixture muda figura 3 e bloco.

## Fase 5 — US3 Generalização e ablações (P2)

- [x] Q008 [US3] Ablações e retenções em `src/qnlp_ptbr/models/ablations.py`, `configs/ablations.yaml`,
  `tests/integration/test_ablations.py`. blockedBy=[Q006]; conflictKeys=[models,configs]; risco=médio.
  Estrutura embaralhada (mesmas palavras e parâmetros, ligações permutadas — teste confirma que o circuito
  muda) e ordem ignorada; avaliação em família e léxico retidos com taxa de OOV; bootstrap pareado da
  diferença.

## Fase 6 — US4 Hardware (P3)

- [x] Q009 [US4] Congelamento, ruído e envio em `src/qnlp_ptbr/hardware/`, `hardware/frozen/`,
  `tests/integration/test_hardware.py`. blockedBy=[Q006]; conflictKeys=[hardware]; risco=alto. Escolher e
  congelar 4–8 circuitos de SVO/SV (≤ 3 qubits) com manifesto commitado antes de qualquer execução;
  execução em simulador ruidoso offline com todos os artefatos (plan, decisão 5); `submit_ibm.py` testado
  só em modo `--dry-run` com backend falso; sem `QISKIT_IBM_TOKEN` sai com mensagem clara. **Envio real é
  `critical`: não executar; só o mantenedor libera.**

- [x] Q009b [US4] Segunda rodada em hardware em `hardware/frozen-v2/`, `hardware/runs/`. blockedBy=[Q010];
  conflictKeys=[hardware]; risco=médio. Congelar as 40 frases SVO (3 qubits) com os parâmetros do modelo
  final da Q010 (split padrão, semente 0, `configs/selected_hparams.yaml`), marcando no manifesto quais
  itens eram de treino e quais de teste; manifesto commitado antes de qualquer execução; simulação ruidosa
  do mesmo pacote; envio real feito pelo mantenedor (`critical`). Relatório separa teste e treino, com IC.
  A rodada v1 (`hardware/runs/2026-12-15-hardware`) permanece registrada.

- [x] Q009c [US4] Terceira rodada em hardware, frases maiores, em `hardware/frozen-v3/`. blockedBy=[Q009b];
  conflictKeys=[hardware]; risco=médio. Mesmo modelo final da Q009b (split padrão, semente 0). Congelar
  as famílias adjetivo (4 qubits), locativo (5 qubits), negação simples (7 qubits) e as combinadas de
  8–9 qubits (decisão do mantenedor em 15/12: cota IBM com folga); no máximo 100 circuitos no total, amostrando pares inteiros por família quando houver mais, com
  semente fixa. Partição (treino/val/teste) marcada por item; manifesto commitado antes de qualquer execução;
  simulação ruidosa offline do pacote; envio real pelo mantenedor (`critical`), duas vezes, em dois backends distintos da instância (ex.: `ibm_fez`
  e `ibm_kingston`), com `--run-id hw-v3-<backend>`; relatório compara os backends. Relatório por família e por
  partição, com IC, taxa de pós-seleção e contagem de itens inconclusivos; uma figura `fig_hardware_qubits`
  mostrando acurácia e pós-seleção versus número de qubits, juntando v2 (3 qubits) e v3.

- [x] Q009d [US4] Figuras dos jobs de hardware, geradas por script, em `src/qnlp_ptbr/hardware/job_figures.py`,
  `docs/figures/hardware/`. blockedBy=[Q009b]; relatedTo=[Q009c]; conflictKeys=[hardware-figures]; risco=baixo.
  Pedido do mantenedor em 15/12 após ver as páginas dos jobs na IBM: (1) histograma lado a lado de um par
  mínimo, hardware vs simulação ideal; (2) circuito transpilado que rodou no chip, a partir do QPY salvo,
  ao lado do circuito lógico; (3) mapa do chip com os qubits físicos usados; (4) metadados do job (fila,
  tempo de QPU, uso em RU, calibração no instante da execução) buscados por um comando só de leitura,
  `python -m qnlp_ptbr.hardware.fetch_job_metadata --run-dir ...`, que lê o token só do ambiente e grava
  `ibm_job_metadata.json` na pasta da rodada; figuras saem offline desses arquivos. Sem prints do site da
  IBM. Paleta Okabe-Ito, SVG com título e descrição, para v1, v2 e as rodadas v3 quando existirem.

## Fase 7 — Experimentos e acabamento

- [x] Q010 [US2] [US3] Experimentos completos em `configs/`, `results/`. blockedBy=[Q007,Q008];
  conflictKeys=[results,readme]; risco=alto. 10 sementes, todos os modelos, ablações e splits; árvore
  limpa; `qnlp report` atualiza README e figuras. SC-003, SC-004, SC-006.
- [x] Q011 [US5] Documentação final em `README.md`, `docs/`. blockedBy=[Q010,Q009]; conflictKeys=[readme,docs];
  risco=médio. Resultado principal no topo, exemplo do par, figuras, limites honestos, resumo em inglês;
  3 perguntas de compreensão (SC-007 é com pessoas: `UNVERIFIED` para o agente).
- [x] Q012 Verificação final em `specs/001-qnlp-composicional/verificacao.md`. blockedBy=[Q011];
  conflictKeys=[docs]; risco=alto. SC-001..SC-008 em árvore limpa com saída real; `UNVERIFIED` listados;
  autoria e ausência de segredos (token) no histórico.

## Pós-entrega

- [ ] Q013 Correções achadas após a Q012. blockedBy=[]; conflictKeys=[report]; risco=baixo.
  (1) `docs/figures/fig3_resultados.svg` inclui os 6 resultados de `results/sensitivity/`, que a tabela do
  README exclui (`report/readme.py`); a figura deve usar o mesmo filtro, com teste que falha se um resultado
  `experiment == "sensitivity"` entrar na figura. (2) `qnlp_ptbr.hardware.report` grava o caminho da imagem
  relativo à raiz ao gerar Markdown dentro de `docs/`; gerar relativo ao arquivo de destino, com teste.

## DAG

| ID | blockedBy | conflictKeys | risco |
|---|---|---|---|
| Q001 | — | pyproject, readme, docs, cli | médio |
| Q002 | Q001 | grammar, lexicon, docs | médio |
| Q003 | Q002 | dataset, data | médio |
| Q004 | Q002 | circuits | médio |
| Q005 | Q001 | evaluate, schema | baixo |
| Q006 | Q003, Q004, Q005 | models, cli | alto |
| Q007 | Q004, Q005 | report, readme, cli | médio |
| Q008 | Q006 | models, configs | médio |
| Q009 | Q006 | hardware | alto |
| Q010 | Q007, Q008 | results, readme | alto |
| Q011 | Q010, Q009 | readme, docs | médio |
| Q012 | Q011 | docs | alto |

Ordem: Q001 → {Q002, Q005} → {Q003, Q004} → {Q006, Q007} → {Q008, Q009} → Q010 → Q011 → Q012. Colisões:
Q006/Q007 (cli), Q006/Q008 (models), Q007/Q010/Q011 (readme), Q002/Q011 (docs).

## Rastreabilidade

| Requisito | Tarefas |
|---|---|
| FR-001, FR-002 | Q002 |
| FR-003, FR-004 | Q003 |
| FR-005 | Q004 |
| FR-006, FR-007 | Q005, Q006 |
| FR-008 | Q008 |
| FR-009, FR-012 | Q009 |
| FR-010 | Q005, Q009 |
| FR-011, FR-013 | Q001, Q007, Q011 |
| SC-001 | Q002 |
| SC-002 | Q003 |
| SC-003, SC-004, SC-006 | Q010 |
| SC-005 | Q009 |
| SC-007, SC-008 | Q007, Q011 |
