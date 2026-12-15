# Implementation Plan: PLN quântico composicional em português brasileiro

**Branch**: `001-qnlp-composicional` | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

Pacote Python `qnlp_ptbr`: léxico e microgramática de pregroup do português (5 construções), analisador
determinístico que rejeita com motivo, gerador de frases rotuladas por regra num micromundo com pares
mínimos, conversão para diagramas e circuitos (lambeq, `IQPAnsatz`), treino em simulador, baselines
clássicos, ablações, pacote congelado para hardware IBM e relatório (README, figuras) gerado dos
resultados. Decisões em [research.md](research.md).

## Technical Context

**Language/Version**: Python 3.12 (`uv`).

**Primary Dependencies**: `lambeq==0.5.0` (sem extras), torch (CPU), pytket, pytket-qiskit, qiskit,
qiskit-aer, scikit-learn, scipy, PyYAML, matplotlib. Grupo `hardware`: qiskit-ibm-runtime (atual). Testes:
pytest. Versões exatas fixadas no Q001 após resolver o conjunto no Windows.

**Storage**: arquivos versionados: `data/lexicon.yaml`, `data/world.yaml`, `data/dataset.jsonl`,
`configs/*.yaml`, `results/**/*.json`, `hardware/frozen/` (QPY + manifesto), `docs/figures/*.svg`.

**Testing**: pytest — `tests/unit` (gramática, gerador, métricas), `tests/integration` (frase → circuito,
treino curto), `tests/contract` (esquemas, README, figuras). Tudo roda em CPU sem rede.

**Target Platform**: Windows 11 e Linux; CPU.

**Project Type**: biblioteca + CLI.

**Performance Goals**: suíte de testes < 5 min; experimento completo (10 sementes, todos os modelos) em
algumas horas num laptop sem GPU.

**Constraints**: ≤ 10 qubits por circuito em simulação (`CircuitConfig(max_qubits=10)` explícito nos configs); ≤ 3 qubits nos circuitos de hardware; token fora do repo. Revisado em 2026-12-15 pela medição da Q004 (research D3a).

## Constitution Check

| Princípio | Como o plano cumpre | Estado |
|---|---|---|
| I. Honest Comparison | baselines e ablações no mesmo split (D6); origem em todo resultado; pós-seleção reportada | ✅ |
| II. Linguistic and Data Integrity | léxico e regras versionados; rótulo com `regra_id`; anti-atalhos testados; splits por família/léxico | ✅ |
| III. Executed Verification | testes em toda história; gabarito de análises; gates sabotados | ✅ |
| IV. Reproducibility | uv.lock, configs, sementes, artefatos de hardware completos | ✅ |
| V. Documentation | README nas seções da US5; 3 figuras geradas; teste de README | ✅ |
| VI. Simplicity and Budget | CPU; hardware congelado e orçado; token por variável de ambiente | ✅ |

## Project Structure

```text
src/qnlp_ptbr/
├── grammar/
│   ├── lexicon.py      # carrega data/lexicon.yaml; traços (categoria, gênero, número)
│   ├── types.py        # tipos de pregroup por categoria (D3)
│   └── parser.py       # frase → análise (sequência de palavras tipadas) ou Rejeição(motivo)
├── dataset/
│   ├── generate.py     # world.yaml + gramática → itens rotulados por regra, pares mínimos
│   ├── checks.py       # anti-atalhos e balanceamento (D4)
│   └── splits.py       # padrão, família retida, léxico retido (D5)
├── circuits.py         # análise → diagrama lambeq → RemoveCups → IQPAnsatz → circuito
├── models/
│   ├── quantum.py      # treino/inferência exata, com shots, ruidosa
│   ├── baselines.py    # bow, ngram, tensor DisCoCat, BiGRU
│   └── ablations.py    # estrutura embaralhada, ordem ignorada
├── evaluate/
│   ├── metrics.py      # acurácia balanceada, por par, F1, log-loss
│   └── bootstrap.py    # IC em bloco por par_id, diferença pareada
├── results.py          # escrita/validação do JSON de resultado
├── hardware/
│   ├── freeze.py       # escolhe e congela circuitos (manifesto antes dos resultados)
│   ├── noisy.py        # simulador ruidoso offline
│   └── submit_ibm.py   # envio real (grupo `hardware`, exige QISKIT_IBM_TOKEN)
├── report/
│   ├── figures.py      # Figuras 1–3 (D9)
│   └── readme.py       # bloco de resultados do README entre marcadores
└── cli.py              # qnlp parse | generate | train | evaluate | freeze | report
data/  configs/  results/  hardware/frozen/  docs/ (conceitos.md, gramatica.md, metodologia.md, figures/)
tests/ unit/ integration/ contract/
```

**Structure Decision**: projeto único; módulos separados por etapa para permitir tarefas paralelas sem
colisão.

## Decisões técnicas fixadas

1. **Análise**: o parser é determinístico sobre as 5 construções: reconhece o padrão pela sequência de
   categorias do léxico; mais de uma análise = rejeição `ambigua`; concordância violada = rejeição
   `concordancia`; palavra fora do léxico = rejeição `lexico`.
2. **Gabarito**: `tests/fixtures/gold.yaml` com ≥ 3 frases por construção, tipos esperados por palavra e
   ≥ 10 frases inválidas com o motivo esperado.
3. **Item** (`data/dataset.jsonl`): `{id, frase, par_id, tipo_contraste, familia, rotulo, regra_id, palavras}`.
4. **Resultado** (`results/<exp>/<modelo>-<split>-seed<k>.json`): `schema_version`, modelo, split, semente,
   origem (`exato|shots|ruidoso|hardware`), backend, shots, métricas globais e por família, IC, taxa de
   pós-seleção, n, versões, `git_commit`, `git_dirty` (ignorando `results/`, `docs/figures/` e o bloco gerado
   do README).
5. **Hardware congelado**: `hardware/frozen/manifest.json` com hash dos circuitos QPY, itens, parâmetros
   treinados, shots e data de congelamento, commitado **antes** de qualquer execução ruidosa ou real; a
   execução grava `hardware/runs/<data>/` com circuitos transpilados, backend, job id, contagens brutas,
   pós-seleção.
6. **README**: seções da US5 na ordem; bloco `<!-- results:start/end -->` gerado.

## Riscos

| Risco | Mitigação |
|---|---|
| lambeq 0.5.0 incompatível com algo no Windows/3.12 | Q001 resolve e fixa; contornar na camada própria |
| Pós-seleção severa | hardware só com 2–3 qubits; denominador sempre reportado |
| Modelos clássicos ganham | publicar (Princípio I); a pergunta é se a estrutura ajuda, respondida pelas ablações |
| Atalhos no corpus | checks anti-atalho como gate, testados com corpus sabotado |

## Complexity Tracking

Nenhuma.
