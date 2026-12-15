# Como ler a avaliação

## O que foi comparado

As 240 frases foram construídas a partir dos fatos de um [mundo fictício](../data/world.yaml). Na divisão padrão, os dois itens de cada par ficam juntos no treino, na validação ou no teste. Em outras divisões, famílias de construções ou palavras inteiras ficam de fora do treino para testar a generalização.

A comparação inclui modelos clássicos que contam palavras ou sequências curtas, um modelo clássico que usa o mesmo diagrama gramatical e uma BiGRU, rede que leva em conta a ordem das palavras. O estudo também testa versões do modelo quântico com as ligações embaralhadas ou com a ordem ignorada para investigar o papel da estrutura. A BiGRU empatou com o modelo quântico na divisão padrão.

## Como interpretar as medidas

- **Acurácia balanceada.** É a média das taxas de acerto das frases verdadeiras e das falsas.
- **Acurácia por par.** Um par só é contado como correto se as duas frases forem classificadas corretamente.
- **Intervalo de confiança.** Indica a incerteza da estimativa ao reamostrar pares inteiros. Uma amostra pequena limita a precisão.
- **Pós-seleção.** É a quantidade de repetições aceitas dividida pelo total de repetições. Ela mede quanto das medições contribuiu para a previsão. A coluna `n` informa quantas frases foram avaliadas.

A [tabela e o gráfico gerados no README](../README.md#resultados) identificam a origem de cada medida. O simulador exato calcula as probabilidades do circuito. O simulador por amostragem imita repetições individuais, e o simulador ruidoso acrescenta um modelo de erros. A linha de hardware vem de medições em um processador quântico real.

## Execução na IBM

Em 15 de dezembro de 2026, o processador `ibm_fez` executou os circuitos congelados de uma amostra de frases com sujeito, verbo e objeto. O identificador do job é `dcgn180o52fc73849gf0`. Consulte a linha `hardware` do [bloco de resultados](../README.md#resultados) para a acurácia balanceada, a pós-seleção e o tamanho da amostra.

O [registro da execução](../hardware/runs/2026-12-15-hardware) contém os metadados, os circuitos adaptados ao processador e as contagens brutas por frase. A execução demonstra o fluxo em hardware com uma amostra pequena.

## Reprodução local

Depois da instalação descrita no [README](../README.md#como-reproduzir), estes comandos executam as configurações de simulação disponíveis nesta revisão:

```bash
uv run qnlp train --config configs/base.yaml
uv run qnlp train --config configs/ablations.yaml
```

As configurações especificam modelos, divisões e sementes. Os experimentos de simulação rodam em CPU. Para gerar o relatório a partir dos resultados versionados, use `uv run qnlp report` na raiz do projeto.
