# /speckit.analyze — 001 (2026-12-15)

| ID | Severidade | Achado | Correção |
|---|---|---|---|
| A1 | HIGH | FR-009 pede execução em hardware real, mas o envio usa conta, token e cota do mantenedor (ação externa). Um agente travado nesse gate tenderia a simular e chamar de "hardware". | Q009 só congela, roda o ruidoso e testa `--dry-run`; envio real é `critical` (research D8); SC-005 aceita o ruidoso com motivo registrado. Resultado de hardware só com `origem: hardware` e job id. |
| A2 | MEDIUM | Estimativas de qubits da R5b são `UNVERIFIED`; o orçamento de ≤ 5 qubits poderia excluir famílias em silêncio. | Q004 mede e registra qubits por construção; exclusão sempre com motivo. |
| A2b | HIGH | Medição da Q004: negação usa 7–9 qubits; com o teto de 5 do plano, 120 itens seriam excluídos em silêncio (o padrão do código é sem teto). | Teto de simulação 10, explícito em config (research D3a); hardware segue ≤ 3. |
| A3 | MEDIUM | SC-007 depende de leitores humanos. | Q011 prepara as perguntas e marca `UNVERIFIED`. |
| A4 | LOW | Spec citava concordância como decisão pendente. | Resolvido em research D3 (camada lexical). |

Cobertura: todo FR e SC tem tarefa (rastreabilidade em tasks.md). Constitution Check sem violação; DAG sem
ciclos; contratos de resultado (Q005) antes dos consumidores.
