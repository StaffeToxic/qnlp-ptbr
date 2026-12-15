# Conceitos: da frase em português ao circuito quântico

Este guia explica, sem exigir formação prévia em computação quântica ou linguística formal, como o projeto **qnlp-ptbr** transforma uma frase curta em português brasileiro em um circuito quântico parametrizado.

## 1. Por que a ordem das palavras importa?

Compare as duas frases abaixo:

- **Frase A:** *"Ana ajuda Bia"*
- **Frase B:** *"Bia ajuda Ana"*

Elas têm exatamente as **mesmas três palavras**, mas significados opostos: na primeira, **Ana** faz a ação e **Bia** recebe; na segunda, os papéis se invertem. Um modelo simples que apenas conta palavras (*bag-of-words*) enxerga as duas frases como idênticas.

## 2. A ideia do modelo composicional (DisCoCat)

No modelo **DisCoCat** (*Distributional Compositional Categorical*), cada palavra é um pequeno bloco com "fios" de saída definidos pela sua função gramatical (usando **gramática de pregroup**):

- Um **substantivo** (*Ana*, *Bia*) tem um único fio do tipo `n` (nome).
- Um **verbo transitivo** (*ajuda*) tem três fios: espera um nome à esquerda (`n.r`), produz o significado da frase inteira (`s`), e espera um nome à direita (`n.l`).
- A **negação** (*não*) liga o sujeito ao verbo e inverte/transforma o fio da frase (`n.r @ s @ s.l @ n`).

Quando conectamos o fio `n` de *Ana* ao fio `n.r` de *ajuda*, e o fio `n.l` de *ajuda* ao fio `n` de *Bia*, essas conexões em forma de arco (chamadas de **cups**) deixam sobrar apenas um fio livre no final: o tipo `s` (sentença).

## 3. Do diagrama gramatical ao circuito quântico

Na biblioteca `lambeq`, cada fio do diagrama gramatical vira **1 qubit** (ou mais, conforme o orçamento configurado), cada palavra vira um pequeno bloco de portas quânticas parametrizadas (ansatz **IQP**) cujos ângulos são aprendidos no treino, e as conexões gramaticais (`cups`) viram operações de emaranhamento e medição (ou são dobradas pelo `RemoveCupsRewriter` para reduzir qubits e pós-seleções).

Como os parâmetros pertencem às **palavras** (*Ana*, *ajuda*, *Bia*), *"Ana ajuda Bia"* e *"Bia ajuda Ana"* usam exatamente os mesmos parâmetros de palavra, mas **conectados em posições diferentes** do circuito.

```mermaid
flowchart LR
    F["Frase em PT-BR<br/>Ex.: Ana ajuda Bia"] --> P["Análise de pregroup<br/>Ana(n) ajuda(n.r s n.l) Bia(n)"]
    P --> D["Diagrama de strings<br/>Conexões (cups) entre papéis"]
    D --> R["Reescrita<br/>RemoveCupsRewriter"]
    R --> C["Circuito quântico (IQP)<br/>Parâmetros por palavra"]
    C --> M["Medição do fio s<br/>Probabilidade de classe"]
```

## 4. O que estamos testando (e o que NÃO estamos afirmando)

- **Pergunta científica:** usar a estrutura gramatical na fiação do circuito ajuda o modelo a generalizar para combinações e famílias de frases não vistas, em comparação com versões que embaralham essa fiação ou ignoram a ordem?
- **Sem alegação de vantagem quântica:** todos os modelos quânticos são comparados, no mesmo split de dados, contra baselines clássicos (incluindo *bag-of-words*, um modelo DisCoCat clássico com tensores e uma pequena rede neural sensível à ordem).
- **Transparência de execução:** todo número publicado informa se veio de simulador exato, simulador com shots, simulador ruidoso ou hardware quântico real da IBM, junto da taxa de pós-seleção.
