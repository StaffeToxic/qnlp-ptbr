# R5c — Tarefas contrastivas, splits, baselines clássicos, métricas e precedentes

Data da pesquisa: 15/12/2026.

---

## 1. Precedentes da literatura: o que mediram e qual tamanho de dados

| Estudo | Idioma e tarefa | Tamanho dos dados | Arquitetura / Hardware | Métricas e achados principais |
|---|---|---|---|---|
| **Sun et al. (2025)** — *Quantum NLP models on Natural Language Inference* ([arXiv:2510.15972](https://arxiv.org/abs/2510.15972)) | Inglês; NLI (inferência) e similaridade semântica em pares de frases | Regime *few-shot*: **100 pares de frases** (1 qubit/palavra em simulação clássica) | `lambeq` + DisCoCat (circuitos parametrizados por par + proposta de compartilhamento por clusters de palavras) | **MSE**, **F1 macro** e **IGPP** (*Information Gain per Parameter*). Modelos quânticos alcançaram desempenho comparável a baselines clássicos com muito menos parâmetros e superaram transformers inicializados aleatoriamente no regime de poucos dados. |
| **Meichanetzidis et al. (2020 / QMI 2023)** — *Grammar-aware sentence classification on quantum computers* ([arXiv:2012.03756](https://arxiv.org/abs/2012.03756)) | Inglês; classificação binária supervisionada de frases geradas por gramática livre de contexto | Corpora sintéticos pequenos: **$K_{30}$ (30 frases, vocabulário de 7 palavras)** e **$K_{16}$ (vocabulário de 6 palavras)** | DisCoCat compilado com `t\|ket>` em QPUs IBM (**`ibmq_montreal`**, **`ibmq_toronto`**) com máximo de shots suportado | Erro de treino ($e_{\text{tr}}$) e teste ($e_{\text{te}}$); em hardware alcançaram $e_{\text{tr}} = 0$ e até $e_{\text{te}} = 0{,}375$, alinhados à simulação sem ruído. |
| **Mohammed (2026)** — *Quantum Compositional NLP for Arabic: Grammar, Morphology, and Word Sense in Circuit Topology* ([arXiv:2607.14100](https://arxiv.org/abs/2607.14100)) | Árabe; 3 experimentos controlados: ordem de palavras, tempo morfológico e desambiguação de sentido verbal (WSD) | **200 frases** cobrindo **4 verbos**, com pares pareados e pools compartilhados de sujeitos e objetos | Pregroup QNLP (nível 0 só topologia; nível 1 com 1 camada de emaranhamento) vs. BoW, **AraVec** e **AraBERT** | Acurácia média ± DP (10 sementes, 15 folds): na tarefa de ordem de palavras, BoW caiu para **~12,8%**, circuito só-topologia ficou em **50,0%** (variância 0) e com 1 camada parametrizada subiu para **64,9% ± 3,2%** (+15 pp atribuídos ao emaranhamento). |

**Implicação para o nosso escopo:** os precedentes confirmam que um corpus controlado de **120 a 240 itens** (SC-002 pede ≥ 120 itens e ≥ 4 famílias) está plenamente alinhado ao estado da arte experimental em QNLP composicional — desde que seja projetado para **eliminar atalhos lexicais** (como feito em `arXiv:2607.14100`).

---

## 2. Desenho de tarefa contrastiva viável em PT-BR

### Tarefa principal recomendada: **Avaliação de relação / verdade em pares contrastivos (Inversão de papéis + Negação + Modificadores)**

Há duas formulações compatíveis com circuitos de 2–5 qubits:

1. **Formulação A — Classificação de par contrastivo `(premissa, hipótese)` → `{consistente (1), contraditório (0)}` (modelo siamês com pesos compartilhados):**
   - Cada frase do par vira seu próprio circuito pequeno ($C(s_1)$ e $C(s_2)$, 2–5 qubits cada), **compartilhando exatamente os mesmos parâmetros por palavra**.
   - As saídas dos dois circuitos (vetores de estado/probabilidade no espaço de sentença $s$, dimensão $2^{q_s}$) são combinadas classicamente por uma camada fixa sem viés lexical (ex.: produto interno $|\langle \psi(s_1) | \psi(s_2) \rangle|^2$ ou diferença/concatenação linear), mantendo o custo de simulação e de QPU em **≤ 5 qubits por circuito** (em vez de concatenar as duas frases num único circuito de 10 qubits).
   - **Pares mínimos garantidos:**
     - *Inversão de papéis:* `("Ana ajuda Bia", "Bia ajuda Ana")` → `0` (invertida) vs. `("Ana ajuda Bia", "Ana ajuda Bia")` ou paráfrase estrutural `("médica calma ajuda Bia", "médica ajuda Bia")` → `1`.
     - *Negação:* `("Ana ajuda Bia", "Ana não ajuda Bia")` → `0` (contradição); `("Ana não ajuda Bia", "Ana não ajuda Bia")` ou `("Ana não ajuda Bia na clínica", "Ana não ajuda Bia")` → `1`.
2. **Formulação B — Classificação de sentença única em micromundo de papéis (plausibilidade / verdade lógica) → `{verdadeiro (1), falso (0)}`:**
   - Um micromundo explícito define papéis de agentes/pacientes (ex.: `médica` trata `paciente`, `professora` ensina `aluno`, `técnico` conserta `sensor`, etc.).
   - Frases geradas por regra:
     - SVO canônica: *"médica trata paciente"* → `1`
     - **Inversão de papéis:** *"paciente trata médica"* → `0` *(mesmas palavras exatas, rótulo oposto!)*
     - **Negação:** *"médica não trata paciente"* → `0`; *"paciente não trata médica"* → `1` *(impede o atalho trivial `"tem 'não' => classe 0"`!)*
     - **Adjetivo pós-nominal:** *"médica calma trata paciente"* → `1`; *"paciente calmo trata médica"* → `0`
     - **Locativo pós-verbal:** *"médica trata paciente na clínica"* → `1`; *"médica trata paciente na oficina"* → `0` (ou locativo neutro preservando rótulo)

**Recomendação:** adotar a **Formulação B (sentença única em pares mínimos contrastivos no micromundo)** como núcleo do MVP — porque cada exemplo é **um único circuito de 2–5 qubits** executável diretamente na QPU da IBM sem precisar de pós-processamento siamês entre dois jobs — **e** organizar o dataset explicitamente em **pares contrastivos pareados** $(x^+, x^-)$ (troca de sujeito/objeto e inserção/remoção de `"não"`), garantindo 50%/50% de classes e impedindo qualquer atalho de frequência de palavra! Se desejado, a Formulação A (similaridade/implicação de par) pode ser incluída como segunda tarefa usando a mesma gramática.

### Montagem de rótulos por regra e controle de atalhos

- Todo item carrega metadados auditáveis: `id`, `frase`, `par_id`, `tipo_contraste` (`inversao_papeis`, `negacao`, `locativo`, `adjetivo`), `familia`, `rotulo` (`0|1`), `regra_id`.
- **Anti-atalhos obrigatórios:**
  1. Toda palavra de conteúdo aparece igualmente nas classes `0` e `1` no conjunto de treino (via pares invertidos).
  2. A palavra `"não"` aparece em **50% de classe `0`** (negação de frase verdadeira) e **50% de classe `1`** (negação de frase invertida/falsa), eliminando a correlação espúria `não → 0`.
  3. Comprimento da frase balanceado entre classes `0` e `1` em cada família.

---

## 3. Estratégias de split (FR-004)

1. **Split padrão estratificado (por `par_id` e `familia`):** pares contrastivos **nunca** são separados entre treino e teste (ou, alternativamente, reporta-se explicitamente o teste pareado). Proporção sugerida: 60% treino / 20% validação / 20% teste.
2. **Split por família retida (*family holdout* — US3):** treina em 4 famílias (ex.: SVO, SV, negação simples, adjetivo) e avalia em família retida ou **composição inédita** (ex.: negação + adjetivo, ou locativo + inversão), testando generalização composicional real.
3. **Split lexical (*lexical holdout* — US3 / Edge Case OOV):** retém substantivos ou verbos inteiros fora do treino. Como o `lambeq` associa parâmetros por palavra, palavras OOV recebem inicialização não treinada (comportamento de acaso esperado); reportar explicitamente a taxa de OOV e o desempenho em itens com/sem OOV (conforme Edge Case da `spec.md`).

---

## 4. Baselines clássicos e ablações (mesmo split)

| Modelo / Ablação | Implementação sugerida | O que testa |
|---|---|---|
| **Baseline 1: BoW (unigramas TF-IDF) + Regressão Logística** | `scikit-learn` (`TfidfVectorizer(ngram_range=(1,1))` + `LogisticRegression`) | Limite teórico de modelos cegos à ordem (~50% em pares de inversão de papéis). |
| **Baseline 1b: n-gramas (1–2) + Regressão Logística** | `TfidfVectorizer(ngram_range=(1,2))` + `LogisticRegression` | Quanto bigramas locais resolvem sem gramática global (tende a falhar quando adjetivo separa sujeito e verbo). |
| **Baseline 2: DisCoCat clássico (tensores)** | `lambeq` `TensorAnsatz({n: Dim(2), s: Dim(2)})` + `PytorchModel` | **Comparação mais justa:** exatamente a mesma gramática e dimensão `2` por fio, sem restrição unitária quântica. |
| **Baseline 3: Neural pequeno sensível à ordem** | Pequena `BiGRU` ou `1D-CNN` em PyTorch (embedding dim 8–16, ~200–500 parâmetros, treinada do zero no mesmo split) | Comparação clássica moderna sensível à ordem, sem vazamento de pré-treino massivo. |
| **Ablação 1 (US3): Estrutura embaralhada** | Mesmo circuito `IQPAnsatz` e mesmas palavras, mas com ligações/cups permutados aleatoriamente (ou árvore linear fixa `SpidersReader`/`CupsReader` ignorando pregroup) | Isola o ganho real da **topologia gramatical** frente à capacidade pura dos parâmetros. |
| **Ablação 2 (US3): Ordem ignorada** | `BagOfWords` / `SpiderAnsatz` comutativo ou permutação aleatória das palavras na entrada | Mede sensibilidade à ordem no modelo quântico. |

---

## 5. Métricas e quantificação de incerteza

- **Métrica primária (SC-003):** **Acurácia balanceada** (`sklearn.metrics.balanced_accuracy_score`), reportada globalmente e **por família de construção**.
- **Métricas secundárias:** F1 macro, acurácia em **pares completos** (*pair accuracy*: só pontua 1 se o modelo acertar **ambos** $x^+$ e $x^-$ do par contrastivo — métrica rigorosa contra vieses de classe!), e perda logarítmica (*log-loss*).
- **Incerteza (IC 95%):**
  - **Bootstrap estratificado (ou em bloco por `par_id`)** com $B = 2000$–$10000$ reamostragens no conjunto de teste (método percentil ou BCa via `scipy.stats.bootstrap`).
  - **Bootstrap pareado da diferença** ($\Delta = \text{Acc}_{\text{modelo}} - \text{Acc}_{\text{ablação}}$) sobre os mesmos itens de teste, para responder se a diferença entre o modelo completo e a ablação estrutural exclui zero.
  - **Variabilidade entre sementes:** rodar 5 a 10 sementes fixas de inicialização/otimização e reportar média ± DP + IC bootstrap.
