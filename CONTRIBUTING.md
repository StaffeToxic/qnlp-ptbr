# Contribuindo

Dúvidas, correções e novas construções gramaticais são bem-vindas. Abra uma [issue](https://github.com/StaffeToxic/qnlp-ptbr/issues) antes de uma mudança grande.

## Ambiente

```bash
uv sync --locked --python 3.12
uv run pytest
```

## Regras

- Não edite à mão o trecho do README entre `results:start` e `results:end`. Ele é gerado por `uv run qnlp report`.
- Relate resultados com várias sementes e com a variação entre elas, inclusive quando o modelo clássico for melhor.
- Informe a origem de cada número: simulador exato, simulador com ruído ou hardware.
- Não inclua credenciais da IBM Quantum.

Use [Conventional Commits](https://www.conventionalcommits.org/pt-br/) em inglês, com uma mudança lógica por pull request.
