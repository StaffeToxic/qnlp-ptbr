# Da frase em português ao circuito quântico

## Quem ajuda quem?

Em “Ana ajuda Bia”, Ana é quem ajuda. Em “Bia ajuda Ana”, esse papel passa para Bia. O [mundo fictício](../data/world.yaml) registra a primeira ação como verdadeira e a inversão como falsa. Esse par permite testar se o modelo distingue os papéis mesmo quando as palavras e o comprimento da frase são iguais.

## Como a gramática vira um desenho

A [microgramática](gramatica.md) descreve as construções aceitas. No exemplo, cada nome tem um ponto de ligação e o verbo tem três. O verbo se liga a quem faz a ação à esquerda e a quem a recebe à direita. O terceiro ponto fica livre e representa a saída da frase inteira.

O projeto usa DisCoCat, uma abordagem composicional em que o diagrama gramatical define como juntar as representações das palavras.

## Como o desenho vira um circuito

Um qubit é a unidade de informação sobre a qual o circuito opera. O programa simplifica o diagrama e usa a biblioteca lambeq para expressá-lo em operações sobre qubits. A receita de operações se chama IQP. Durante o treino em simulador, o modelo ajusta valores como os ângulos de certas operações. Uma palavra mantém seus ajustes em outra frase, mas a gramática pode mudar onde suas operações entram no circuito.

```mermaid
flowchart LR
    F["Ana ajuda Bia"] --> G["Ana ligada como sujeito, Bia como objeto"]
    G --> C["Operações sobre os qubits"]
    C --> M["Medição da saída da frase"]
```

![Diagrama de Ana ajuda Bia ao lado do circuito, com sujeito, verbo e objeto nas mesmas cores.](figures/fig2_diagrama_circuito.svg)

*Compare as cores do diagrama à esquerda com as operações correspondentes no circuito à direita.*

Nas avaliações por amostragem, cada repetição produz medições da saída e de qubits auxiliares. Só as repetições em que os auxiliares têm os valores esperados entram na estimativa da classe. Esse filtro se chama **pós-seleção**. O [guia de avaliação](avaliacao.md) explica como interpretar as medidas.
