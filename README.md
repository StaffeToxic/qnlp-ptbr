# qnlp-ptbr — PLN quântico composicional em português brasileiro

## Resumo

O projeto transforma frases curtas em português em circuitos quânticos para testar se a gramática ajuda um modelo a identificar **quem fez o quê**. Cada frase recebe um rótulo de verdadeiro ou falso pelas regras de um mundo fictício.

Na divisão padrão, a BiGRU, uma rede neural clássica que considera a ordem das palavras, empatou com o modelo quântico. O computador quântico da IBM demonstrou o fluxo de classificação em uma pequena amostra. As medidas estão em [Resultados](#resultados).

### English Summary

qnlp-ptbr turns short Brazilian Portuguese sentences into quantum circuits whose connections reflect grammatical roles. The task is to decide whether a sentence matches a fact in a controlled dataset of 240 sentences. A classical BiGRU tied the quantum model on the standard split. An IBM hardware run demonstrated the workflow on a small, preselected sample. The study makes no claim of quantum advantage.

## A pergunta

Ligar as palavras de acordo com seus papéis gramaticais ajuda o modelo a distinguir quem faz a ação de quem a recebe? A estrutura também ajuda quando o teste traz construções ou palavras que ficaram de fora do treino?

## A ideia em linguagem simples

Pense em cada palavra como um bloco com pontos de ligação. O verbo *ajuda* tem uma ligação para quem ajuda e outra para quem recebe a ajuda. A gramática indica onde encaixar cada nome. O modelo aprende ajustes para os blocos durante o treino e os reaproveita quando as palavras aparecem em outras frases.

## O exemplo do par

- **Ana ajuda Bia.** Ana faz a ação e Bia recebe a ajuda. A frase é verdadeira no mundo fictício do projeto.
- **Bia ajuda Ana.** Bia faz a ação e Ana recebe a ajuda. A frase é falsa pelas regras desse mundo.

As palavras são as mesmas. Um modelo que apenas conta palavras recebe a mesma informação nas duas frases. No circuito, os blocos de Ana e Bia trocam de ligação com o verbo, pois as duas trocaram de papel.

![Ana ajuda Bia e Bia ajuda Ana, com sujeito em azul, verbo em laranja e objeto em verde.](docs/figures/fig1_par_exemplo.svg)

*Repare que o azul acompanha quem ajuda e o verde acompanha quem recebe a ajuda.*

## Como a frase vira circuito

1. O programa consulta um vocabulário e usa regras para identificar o sujeito, o verbo e o objeto.
2. Ele desenha as ligações entre esses papéis. Uma saída representa a frase inteira.
3. O programa simplifica o diagrama e o traduz em operações sobre qubits, as unidades de informação de um circuito quântico. Os ajustes das operações de cada palavra são aprendidos em um simulador.
4. A saída do circuito estima a classe da frase. Em execuções por amostragem, o circuito é repetido e a estimativa vem das medições aceitas.

```mermaid
flowchart LR
    F["Ana ajuda Bia"] --> D["Diagrama com sujeito, verbo e objeto"]
    D --> C["Circuito com operações para as palavras"]
    C --> M["Saída para classificar a frase"]
```

![Diagrama gramatical de Ana ajuda Bia ao lado do circuito, com as mesmas cores para sujeito, verbo e objeto.](docs/figures/fig2_diagrama_circuito.svg)

*Compare as cores das palavras à esquerda com os blocos de operações à direita.* Para acompanhar a conversão em mais detalhe, veja o [guia de conceitos](docs/conceitos.md).

## Resultados

Os modelos foram comparados nas mesmas divisões de dados. A **acurácia balanceada** dá o mesmo peso às taxas de acerto das frases verdadeiras e falsas. A **acurácia por par** só conta um par como correto quando o modelo acerta as duas frases. O gráfico por família separa as origens das medições e mostra a incerteza.

Em 15 de dezembro de 2026, os circuitos da amostra foram executados no processador **`ibm_fez`** da IBM, job **`dcgn180o52fc73849gf0`**. Consulte a linha de origem `hardware` na tabela gerada para ver o tamanho da amostra, a acurácia e a taxa de pós-seleção. **Pós-seleção** é a fração de repetições cujas medições atendem aos critérios do circuito e entram no cálculo da previsão. O [registro da execução](hardware/runs/2026-12-15-hardware) guarda as contagens brutas e os circuitos executados.

<!-- results:start -->
*Resultados ainda não gerados. Esta seção será atualizada automaticamente por `qnlp report` a partir de `results/`.*
<!-- results:end -->

## Como reproduzir

Com Python 3.12 e `uv`, rode a partir da raiz do repositório:

```bash
uv sync --locked --python 3.12
uv run pytest
uv run qnlp report
```

O último comando recria o gráfico e a tabela a partir dos resultados versionados. Ele roda em CPU, sem reservar tempo no computador quântico. Para rodar os experimentos em simulador, veja o [guia de avaliação](docs/avaliacao.md).

## Limites

- **Dados controlados.** São 240 frases feitas com um vocabulário pequeno e regras explícitas de um mundo fictício. O desempenho nesse conjunto tem alcance limitado para textos do cotidiano.
- **Comparação clássica.** A BiGRU empatou na divisão padrão. As comparações com novas construções e palavras são feitas em divisões próprias. O estudo não sustenta uma alegação de vantagem quântica.
- **Hardware como demonstração.** A IBM executou uma pequena amostra de frases com sujeito, verbo e objeto, escolhida antes da execução. Só parte das repetições passou pela pós-seleção. O resultado descreve essa amostra.

### Perguntas de compreensão

1. O que o projeto tenta descobrir ao transformar frases em circuitos?
2. Por que “Ana ajuda Bia” e “Bia ajuda Ana” viram circuitos diferentes?
3. Qual foi o resultado da comparação com a BiGRU na divisão padrão e o que a execução na IBM demonstrou?

**SC-007 — UNVERIFIED.** Falta aplicar as perguntas a duas pessoas leigas que tenham lido apenas este README.

## Como citar

Se utilizar este código, a microgramática ou o conjunto contrastivo, cite o repositório:

```bibtex
@software{oliveira2026qnlpptbr,
  author = {Oliveira, Anthony},
  title  = {qnlp-ptbr: Compositional Quantum NLP for Brazilian Portuguese},
  year   = {2026},
  license = {MIT (code), CC-BY-4.0 (dataset and reports)}
}
```

## Licença

- **Código-fonte:** [MIT License](LICENSE) (Copyright © 2026 Anthony Oliveira).
- **Conjunto de dados próprio e relatórios:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
