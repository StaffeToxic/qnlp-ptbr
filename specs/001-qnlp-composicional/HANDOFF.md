# Handoff — 001 PLN quântico composicional em português

## Repositório
`C:\Users\User\Documents\GitHub\qnlp-ptbr` (git local, sem remoto). Branch base `001-qnlp-composicional`;
cada tarefa em `t/<ID>` criada da base atualizada.

## Leia antes de codar
1. `.specify/memory/constitution.md` — I, II, III e V são NON-NEGOTIABLE (comparação honesta, integridade
   linguística, verificação executada, README ilustrado).
2. `specs/001-qnlp-composicional/spec.md` — US1–US5, FR-001..013, SC-001..008.
3. `research.md` (D1–D10) e `research/R5a`–`R5d` (detalhes de API, gramática, tarefas, figuras).
4. `plan.md` — estrutura `src/qnlp_ptbr/` e decisões técnicas fixadas.
5. `tasks.md` — sua tarefa; `analysis.md` — achados já tratados.

## Tarefa
Pacote `qnlp_ptbr` (Python 3.12, uv, lambeq 0.5.0 sem extras, CPU): microgramática de pregroup do
português, gerador de pares mínimos, frase → circuito IQP, treino em simulador, baselines e ablações,
pacote congelado para hardware e README/figuras gerados dos resultados. Execute **só a tarefa indicada**.

## Regras inegociáveis
- Não toque em arquivos fora da tarefa; não edite `specs/` nem a constituição.
- Confirme API na documentação oficial (lambeq 0.5.0, pytket, qiskit); não invente função.
- Gate nasce vermelho: mostre o teste reprovando com entrada sabotada e depois passando. Nunca afrouxe,
  pule ou apague teste.
- UTF-8 via Python; nunca `Set-Content`/`Out-File`. Não feche processos.
- Nunca envie nada à IBM nem grave token. Sem push, sem merge, sem publicar.
- Commit autônomo em `t/<ID>`, Conventional Commits em inglês, sem `Co-Authored-By`.

## Verificação e relatório
`uv run pytest` em árvore limpa após o commit. Responda com: branch e hash; arquivos; saída dos testes;
teste sabotado reprovando; checklist FR/SC da tarefa; versões relevantes; `UNVERIFIED`.
