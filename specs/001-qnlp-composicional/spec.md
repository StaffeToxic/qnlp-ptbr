# Feature Specification: PLN quântico composicional em português brasileiro

**Feature Branch**: `001-qnlp-composicional`

**Created**: 2026-12-15

**Status**: Clarified — decisões em `research.md` (D1–D10)

**Input**: User description: "Projeto de computação quântica inédito para o currículo: transformar a
gramática de frases em português em circuitos quânticos (modelo composicional DisCoCat, biblioteca
lambeq), com uma microgramática brasileira e um conjunto de pares contrastivos (troca de papéis,
negação), treinar no simulador, rodar alguns circuitos no computador quântico da IBM e comparar com
modelos clássicos. Página principal bem explicada, com figuras."

## Contexto

No modelo composicional (DisCoCat), cada palavra é um pequeno bloco e a gramática diz como os blocos se
ligam; o diagrama resultante vira um circuito quântico parametrizado. "Ana ajuda Bia" e "Bia ajuda Ana"
usam as mesmas palavras, mas geram circuitos diferentes, porque a gramática liga as palavras em posições
diferentes. Há trabalhos em inglês e árabe; a pesquisa (R4, conferida em 15/12/2026) não encontrou nada
em português. Não existe parser de português pronto para essa biblioteca: a gramática é escrita à mão e é
parte da contribuição.

## Clarifications

### Session 2026-12-15

- Q: Quais construções? → A: SVO, SV, negação pré-verbal, adjetivo pós-nominal, locativo pós-verbal; relativa "que" fora do MVP (D3).
- Q: Concordância? → A: validada na camada lexical com rejeição e motivo; circuitos só com `n` e `s` (D3).
- Q: Qual tarefa? → A: frase única verdadeira/falsa num micromundo, em pares mínimos com regras anti-atalho (D4).
- Q: Envio à IBM? → A: só com liberação do mantenedor; sem cota, publica-se o simulador ruidoso (D8).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Microgramática e conjunto de pares em português (Priority: P1)

O pesquisador define uma gramática pequena e explícita do português (sujeito, verbo transitivo, objeto,
negação, adjetivo, e outras construções escolhidas na pesquisa) e gera, a partir dela, um conjunto de
frases e pares rotulados por regras verificáveis, separado em famílias de construção.

**Why this priority**: sem dados e gramática corretos, nenhum circuito tem significado; é a contribuição
original.

**Independent Test**: gerar o conjunto, conferir que cada frase é analisada pela gramática, que cada
rótulo é derivado de uma regra documentada, que não há duplicatas e que o split por famílias deixa
famílias ou palavras inteiras fora do treino quando o experimento pede.

**Acceptance Scenarios**:

1. **Given** a gramática, **When** uma frase válida é analisada, **Then** sai a estrutura esperada (tipos de
   cada palavra) igual à de um gabarito escrito à mão.
2. **Given** uma frase fora da gramática, **When** é analisada, **Then** é rejeitada com o motivo, nunca
   analisada de forma errada em silêncio.
3. **Given** o conjunto gerado, **When** é inspecionado, **Then** cada par tem rótulo, regra que o justifica
   e família; o relatório mostra contagens por família e por rótulo.

---

### User Story 2 - Da frase ao circuito e treino no simulador (Priority: P1)

O pesquisador converte cada frase em diagrama e circuito parametrizado, treina os parâmetros no simulador
e mede o desempenho no teste, comparando com os baselines clássicos no mesmo split.

**Why this priority**: é o núcleo quântico do projeto.

**Independent Test**: converter frases com estrutura conhecida e conferir número de qubits, parâmetros
compartilhados por palavra e estrutura do circuito; treinar num conjunto pequeno e conferir que supera o
acaso e que os resultados ficam registrados com semente e versões.

**Acceptance Scenarios**:

1. **Given** "Ana ajuda Bia" e "Bia ajuda Ana", **When** são convertidas, **Then** os circuitos usam os mesmos
   parâmetros de palavra ligados em posições diferentes.
2. **Given** o treino concluído, **When** o teste roda, **Then** o relatório traz acurácia balanceada do
   modelo quântico e dos baselines clássicos, no mesmo split, com intervalo de incerteza.
3. **Given** a mesma configuração e semente, **When** o treino é repetido, **Then** o resultado é o mesmo
   dentro da tolerância declarada.

---

### User Story 3 - A estrutura importa? Generalização e ablações (Priority: P2)

O pesquisador testa se o modelo usa a gramática: avalia em famílias e palavras não vistas e compara com
versões em que a estrutura do circuito é embaralhada ou a ordem das palavras é ignorada.

**Why this priority**: é o que transforma "funciona" em "aprendeu composição"; é a pergunta científica.

**Independent Test**: rodar as ablações num conjunto pequeno e conferir que cada uma gera resultado
registrado ao lado do modelo completo.

**Acceptance Scenarios**:

1. **Given** famílias retidas do treino, **When** o modelo é avaliado nelas, **Then** o desempenho é
   reportado separado do teste comum.
2. **Given** a ablação com estrutura embaralhada, **When** é avaliada, **Then** o relatório mostra a
   diferença para o modelo completo, com incerteza.

---

### User Story 4 - Demonstração no computador quântico real (Priority: P3)

O pesquisador escolhe, antes de ver resultados, um pequeno conjunto de circuitos já treinados, roda no
hardware gratuito da IBM e compara com o simulador ideal e o ruidoso.

**Why this priority**: dá o "rodou num computador quântico de verdade"; depende de cota e fila.

**Independent Test**: gerar o pacote congelado de circuitos, executar num simulador ruidoso com o mesmo
fluxo e conferir que contagens, IDs e análise ficam salvos; a execução real é opcional ao teste.

**Acceptance Scenarios**:

1. **Given** o conjunto congelado, **When** roda no hardware, **Then** ficam salvos circuitos transpilados,
   shots, backend, data, ID do job, contagens brutas e taxa de pós-seleção.
2. **Given** resultados de hardware, **When** o relatório é gerado, **Then** eles aparecem separados e
   rotulados como hardware, ao lado de simulador ideal e ruidoso.
3. **Given** cota esgotada ou fila indisponível, **When** a execução é tentada, **Then** o fluxo para com
   mensagem clara e o restante do projeto continua válido.

---

### User Story 5 - Página principal explicada e ilustrada (Priority: P1)

Um visitante sem formação em computação quântica ou linguística entende, só pelo README, a pergunta do
projeto, como uma frase vira circuito, o que foi medido e os limites.

**Why this priority**: projeto de portfólio; o README é a vitrine. Evolui com as histórias.

**Independent Test**: pessoa leiga lê o README e responde 3 perguntas (o que o projeto faz, por que "Ana
ajuda Bia" e "Bia ajuda Ana" viram circuitos diferentes, qual o principal resultado); conferir que as
figuras renderizam no GitHub e são regeneradas por script.

**Acceptance Scenarios**:

1. **Given** o repositório, **When** o visitante abre a página, **Then** encontra, nesta ordem: resumo com o
   resultado principal, a pergunta, a ideia em linguagem simples, o exemplo do par, como a frase vira
   circuito, resultados, como reproduzir, limites, como citar, licença.
2. **Given** a página, **When** exibida, **Then** traz ao menos: o par de exemplo com papéis coloridos; o
   diagrama gramatical ao lado do circuito, com as mesmas cores; o gráfico de resultados por família com
   incerteza e origem (simulador ou hardware).
3. **Given** novos resultados, **When** o script de figuras roda, **Then** gráfico e tabela do README mudam
   sem edição manual.

### Edge Cases

- Frase ambígua na gramática (mais de uma análise): rejeitada ou desambiguada por regra explícita, nunca
  escolhida em silêncio.
- Palavra do teste ausente do treino: o modelo precisa de estratégia declarada (ex.: parâmetros não
  treinados geram resultado de acaso) e isso é reportado.
- Circuito grande demais para o orçamento de qubits: a frase é excluída com o motivo registrado.
- Pós-seleção que descarta quase todos os shots: resultado marcado como inconclusivo, com o denominador.
- Concordância de gênero e número em português: tratada pela gramática ou fora do escopo, decidido na
  pesquisa.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O sistema MUST definir a gramática (tipos por categoria) e o léxico em arquivos versionados e
  legíveis.
- **FR-002**: O sistema MUST analisar frases da gramática em diagramas e rejeitar, com motivo, frases fora
  dela ou ambíguas.
- **FR-003**: O sistema MUST gerar o conjunto de pares a partir de regras, com rótulo, regra e família por
  item, sem duplicatas.
- **FR-004**: O sistema MUST oferecer splits configuráveis, incluindo retenção de famílias e de itens
  lexicais inteiros.
- **FR-005**: O sistema MUST converter diagramas em circuitos parametrizados com parâmetros compartilhados
  por palavra e orçamento de qubits configurável.
- **FR-006**: O sistema MUST treinar no simulador e avaliar com acurácia balanceada e incerteza.
- **FR-007**: O sistema MUST treinar e avaliar os baselines clássicos no mesmo split.
- **FR-008**: O sistema MUST executar as ablações definidas (estrutura embaralhada, ordem ignorada).
- **FR-009**: O sistema MUST preparar e executar um conjunto congelado de circuitos em hardware real,
  salvando todos os artefatos brutos, e o mesmo fluxo em simulador ruidoso.
- **FR-010**: Cada resultado MUST registrar origem (simulador exato, com shots, ruidoso, hardware), backend,
  data, sementes, versões e taxa de pós-seleção.
- **FR-011**: O sistema MUST gerar figuras e tabela do README por script, a partir dos resultados.
- **FR-012**: O token de acesso à IBM MUST ficar fora do repositório.
- **FR-013**: README e `docs/` MUST seguir a US5 e ser atualizados a cada mudança visível.

### Key Entities

- **Gramática**: categorias, tipos, regras de composição, versão.
- **Léxico**: palavra, categoria, traços (gênero, número, se usados).
- **Item**: frase ou par, rótulo, regra, família.
- **Split**: treino/validação/teste, critério de retenção.
- **Modelo**: quântico (ansatz, qubits por tipo, camadas) ou clássico (baseline).
- **Execução**: origem, backend, shots, ID do job, contagens, pós-seleção.
- **Resultado**: métricas por modelo, split e família, com incerteza.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% das frases do gabarito são analisadas com a estrutura esperada; frases fora da gramática
  são rejeitadas em 100% dos casos de teste, e o teste reprova quando uma regra é sabotada.
- **SC-002**: Conjunto com ao menos 4 famílias de construção e 120 itens, cada um com regra verificável.
- **SC-003**: Modelo quântico e baselines avaliados no mesmo split, com acurácia balanceada e intervalo de
  incerteza publicados, ganhe quem ganhar.
- **SC-004**: Resultados em famílias retidas e nas ablações publicados ao lado do modelo completo.
- **SC-005**: Ao menos 4 circuitos executados em hardware real da IBM com artefatos brutos salvos, ou,
  se a cota não permitir, o motivo registrado e a execução em simulador ruidoso publicada.
- **SC-006**: Qualquer tabela publicada é reproduzida com um comando, num laptop sem GPU.
- **SC-007**: 2 pessoas leigas, lendo só o README, acertam as 3 perguntas da US5.
- **SC-008**: README com ao menos 3 figuras geradas por script, com legenda e texto alternativo.

## Assumptions

- Biblioteca, ansatz, tamanho da gramática, construções e baselines vêm da pesquisa (`research/R5*`);
  decisões em `research.md`.
- Treino em simulador de CPU; hardware só para a demonstração (plano gratuito da IBM, minutos limitados).
- Conjunto próprio sob CC BY 4.0; ASSIN2 só como extensão exploratória se a licença permitir.
- Repositório público no GitHub do mantenedor quando o plano estiver aprovado.
