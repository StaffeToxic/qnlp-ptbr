# Como ler a avaliação

## O que foi comparado

As 240 frases foram construídas a partir dos fatos de um [mundo fictício](../data/world.yaml). Na divisão padrão, os dois itens de cada par ficam juntos no treino, na validação ou no teste. Em outras divisões, famílias de construções ou palavras inteiras ficam de fora do treino para testar a generalização.

A comparação inclui modelos clássicos que contam palavras ou sequências curtas, um modelo clássico que usa o mesmo diagrama gramatical e uma BiGRU, rede que leva em conta a ordem das palavras. O estudo também testa versões do modelo quântico com as ligações embaralhadas ou com a ordem ignorada para investigar o papel da estrutura. Na divisão padrão, a BiGRU e o modelo quântico em simulador exato empatam na prática, com diferença entre médias menor que a variação entre sementes. Nas famílias retidas, o DisCoCat clássico e o quântico ficam acima da BiGRU na média, com o DisCoCat clássico à frente do quântico e alta variação entre sementes. Consulte a [tabela final](../README.md#resultados) para os agregados de cada divisão.

## Como interpretar as medidas

- **Acurácia balanceada.** É a média das taxas de acerto das frases verdadeiras e das falsas.
- **Acurácia por par.** Um par só é contado como correto se as duas frases forem classificadas corretamente.
- **Intervalo de confiança.** Indica a incerteza da estimativa ao reamostrar pares inteiros. Uma amostra pequena limita a precisão.
- **Pós-seleção.** É a quantidade de repetições aceitas dividida pelo total de repetições. Ela mede quanto das medições contribuiu para a previsão. A coluna `n` informa quantas frases foram avaliadas.

A [tabela e o gráfico gerados no README](../README.md#resultados) identificam a origem de cada medida. O simulador exato calcula as probabilidades do circuito. O simulador por amostragem imita repetições individuais, e o simulador ruidoso acrescenta um modelo de erros. As duas execuções em hardware estão registradas nos arquivos abaixo.

## Execuções na IBM

Em 15 de dezembro de 2026, a IBM executou duas amostras de frases com sujeito, verbo e objeto (SVO), com circuitos de 3 qubits por frase antes da adaptação ao processador.

- **v1 — `ibm_fez`, job `dcgn180o52fc73849gf0`.** Foram 8 frases com parâmetros congelados antes do treino final. A classificação ficou acima do acaso. [Acurácia balanceada e pós-seleção da v1](../hardware/runs/2026-12-15-hardware/result.json).
- **v2 — `ibm_kingston`, job `dcgngmoo52fc7384a5n0`.** Foram 40 frases com o modelo final, semente 0: 24 de treino, 8 de validação e 8 de teste. O modelo acertou todas as frases em cada partição. Cerca de um quarto das repetições passou pela pós-seleção. [Métricas globais e por partição da v2](../hardware/runs/hw-v2/result.json).

As 8 frases de teste da v2 são uma amostra pequena. As duas rodadas demonstram a execução desses circuitos em hardware.

Os diretórios das [rodadas v1](../hardware/runs/2026-12-15-hardware) e [v2](../hardware/runs/hw-v2) guardam os metadados, os circuitos adaptados a cada processador e as contagens brutas por frase.

Para gerar as figuras offline, use `uv run qnlp report --hardware-job-figures`. Em cada rodada, `ibm_job_metadata.json` registra `fonte` (`api` ou `painel_web`), `job_id`, `backend`, `status`, `created`, `in_progress`, `completed`, `pending_seconds`, `qpu_seconds`, `usage_ru`, `total_seconds`, `n_items`, `shots` e `lido_em`. A API acrescenta métricas, topologia, qubits usados e calibração histórica quando disponível.

## Reprodução local

Depois da instalação descrita no [README](../README.md#como-reproduzir), estes comandos executam as configurações de simulação disponíveis nesta revisão:

```bash
uv run qnlp train --config configs/base.yaml
uv run qnlp train --config configs/ablations.yaml
```

As configurações especificam modelos, divisões e sementes. Os experimentos de simulação rodam em CPU. Para gerar o relatório a partir dos resultados versionados, use `uv run qnlp report` na raiz do projeto.
