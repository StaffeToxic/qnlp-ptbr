# Brief R5 — Fase 0 do PLN quântico composicional em português (pesquisa, sem código)

Você é pesquisador. NÃO escreva código de produção, NÃO faça commit nem push. Grave cada relatório em
UTF-8 via Python (`open(path, 'w', encoding='utf-8')`). Português do Brasil. Toda afirmação com link de
fonte primária (documentação, GitHub, arXiv). O que não confirmar: `UNVERIFIED`. Pasta de saída:
`C:/Users/User/Documents/GitHub/qnlp-ptbr/specs/001-qnlp-composicional/research/`

Leia antes `spec.md` (uma pasta acima) e `research/R4-origem.md` (seção 1).

1. `R5a-stack.md` — lambeq: versão atual, Python suportado, instala no Windows? Como construir diagramas
   **sem parser**, definindo tipos de pregroup à mão (API atual de `lambeq.backend.grammar` ou equivalente,
   com exemplo da documentação). Ansätze disponíveis (IQP, Sim14/15, etc.), qubits por tipo, simuladores
   (NumPy/JAX, tket, Qiskit Aer), conversão para Qiskit e execução no IBM Quantum Platform via
   qiskit-ibm-runtime (plano gratuito atual: minutos, backends, como usar token sem gravá-lo). Pós-seleção:
   quando ocorre e como reportar.
2. `R5b-gramatica.md` — Proposta de microgramática do português com tipos de pregroup: SVO transitivo,
   intransitivo, negação ("não"), adjetivo (posição pós-nominal típica do PT), preposição/locativo,
   pronome relativo "que", e tratamento de concordância de gênero/número. Literatura de gramáticas
   categoriais/pregroup para português ou línguas românicas (com links). Recomende 4–6 construções para o
   MVP, com orçamento de qubits estimado por frase.
3. `R5c-tarefas-e-baselines.md` — Tarefas de classificação viáveis com pares contrastivos (ex.: "quem faz a
   ação" / mesma-relação vs. relação-invertida, frase com e sem negação, plausibilidade), como montar
   rótulos por regra, splits por família e por léxico. Baselines clássicos: bag-of-words + logística,
   modelo composicional clássico (tensores DisCoCat clássicos no lambeq), e um pequeno modelo neural
   sensível à ordem. Métricas e incerteza (bootstrap). Precedentes: arXiv 2510.15972, 2012.03756,
   2607.14100 — o que mediram e qual tamanho de dados.
4. `R5d-figuras.md` — Como gerar por script: diagrama de string/pregroup (lambeq/DisCoPy draw), circuito
   (Qiskit/tket draw), par de frases com papéis coloridos (SVG). Se os desenhos de lambeq aceitam cores por
   palavra e exportam SVG.

Ao terminar, crie `R5-RESUMO.md` (recomendação por tema em 1 linha, `UNVERIFIED`, riscos que mudam o
escopo). Responda no terminal só: `R5 PRONTO` + caminhos.
