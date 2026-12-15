# Research — 001 PLN quântico composicional em português

Fontes: `research/R4-origem.md` (Codex) e `research/R5a`–`R5d` (agy), 15/12/2026. Conferido por Claude:
versão e dependências do lambeq no PyPI (0.5.0, `requires_python >=3.10`, extras com `jax<0.6`,
`qiskit-ibm-runtime<0.37`, `qiskit-aer<0.17`) e atividade do repositório (550★, último commit 01/09/2026).
Busca própria: nenhum trabalho de QNLP composicional em português.

## D1 — Posicionamento

- **Decision**: primeira microgramática de pregroup e primeiro conjunto contrastivo para QNLP
  composicional em português brasileiro, com comparação honesta contra modelos clássicos e ablações que
  isolam o papel da gramática. Contribuição empírica; nenhuma alegação de vantagem quântica.
- **Rationale**: precedentes em inglês (2012.03756, 2510.15972) e árabe (2607.14100); nada em português.
- **Alternatives**: parser amplo de português para lambeq — fora do escopo (não existe treebank CCG/
  pregroup com licença clara; seria outro projeto).

## D2 — Stack

- **Decision**: Python 3.12 com `uv`; `lambeq==0.5.0` **sem** `[extras]`; PyTorch CPU; `pytket` e
  `pytket-qiskit` para converter circuitos; `qiskit` e `qiskit-aer` para simulação com ruído. O envio à IBM
  fica num grupo de dependências separado (`hardware`) com `qiskit-ibm-runtime` atual, consumindo circuitos
  congelados em QPY/QASM; token só pela variável `QISKIT_IBM_TOKEN`.
- **Rationale**: `lambeq[extras]` prende `jax` e `qiskit-ibm-runtime` antigos; separar evita conflito.
- **Risco**: lambeq tem manutenção lenta (última versão maio/2025). Fixar versões; se algo quebrar,
  registrar e contornar na camada própria, sem fork.

## D3 — Gramática

- **Decision**: dois tipos atômicos (`n`, `s`); 5 construções no MVP: SVO transitivo
  (`n.r @ s @ n.l`), SV intransitivo (`n.r @ s`), negação pré-verbal (`não: n.r @ s @ s.l @ n`), adjetivo
  pós-nominal (`n.r @ n`), locativo pós-verbal (`s.r @ s @ n.l`). Concordância de gênero e número validada
  na camada lexical (traços no léxico), com rejeição e motivo; os circuitos usam só `n` e `s`. Relativa com
  "que" fica fora do MVP.
- **Rationale**: 2–5 qubits por frase com `RemoveCupsRewriter`, dentro do orçamento de CPU e da IBM.
- **Alternatives**: tipos indexados por gênero/número (quadruplica tipos e parâmetros).

## D3a — Orçamento de qubits medido (Q004, 2026-12-15)

- **Medição** (`compile_sentences` sobre as 240 frases, `IQPAnsatz` n=s=1, 1 camada): SVO 3 qubits,
  adjetivo 4, locativo 5, negação 7, adjetivo+negação 8, locativo+negação 9. A estimativa da R5b (4–5
  para negação) estava errada: `não : n.r @ s @ s.l @ n` acrescenta 4 fios.
- **Decision**: teto de simulação sobe de 5 para 10 qubits; o hardware segue só com SVO (3 qubits, D8).
- **Rationale**: aplicar 5 excluiria as 120 frases com negação e desfaria o balanceamento de "não" (D4),
  que é o que impede o atalho; simular 9 qubits custa 512 amplitudes.
- **Custo**: frases com negação têm mais qubits pós-selecionados; na avaliação com shots a taxa de
  sobrevivência cai, e ela é reportada por família (FR-010).
- **Alternatives**: tipo de negação com menos fios (exige reanálise da gramática) — registrado como
  melhoria futura, sem bloquear o MVP.

## D4 — Tarefa

- **Decision**: classificação de **frase única** em um micromundo de papéis (verdadeiro/falso), com o
  conjunto organizado em **pares mínimos** (troca de sujeito e objeto; inserção de "não"). Regras
  anti-atalho verificadas por teste: toda palavra de conteúdo aparece nas duas classes; "não" aparece 50%
  em cada classe; comprimento balanceado por classe e família.
- **Rationale**: um circuito por item (2–5 qubits) roda direto na QPU; pares mínimos tornam BoW incapaz
  de acertar sem ordem.
- **Alternatives**: classificação de par (premissa, hipótese) com modelo siamês — segunda tarefa futura.

## D5 — Dados e splits

- **Decision**: corpus próprio de 120–240 itens, CC BY 4.0, gerado por regra a partir de `world.yaml` e
  `lexicon.yaml`. Splits: (a) padrão 60/20/20 estratificado por família, pares nunca separados;
  (b) família retida (composição inédita); (c) léxico retido, com taxa de palavras fora do vocabulário
  reportada. ASSIN2 fora (licença desconhecida).

## D6 — Modelos, baselines e ablações

- **Decision**: quântico: `IQPAnsatz` com 1 qubit por tipo, 1–2 camadas, `RemoveCupsRewriter`, treino exato
  em `PytorchQuantumModel`; avaliação também com shots e com ruído (modelo de ruído de backend IBM
  simulado offline). Baselines: TF-IDF unigramas + logística, uni+bigramas + logística, DisCoCat clássico
  (`TensorAnsatz` dimensão 2, mesma gramática), BiGRU pequena (200–500 parâmetros). Ablações: estrutura
  embaralhada (mesmas palavras e parâmetros, ligações permutadas) e ordem ignorada (ansatz comutativo).
- **Rationale**: o DisCoCat clássico é a comparação mais justa (mesma estrutura sem restrição unitária).

## D7 — Métricas e incerteza

- **Decision**: primária: acurácia balanceada, global e por família. Secundárias: acurácia por par (acerta
  os dois itens do par), F1 macro, log-loss. IC 95% por bootstrap em bloco por `par_id` (B = 5000);
  bootstrap pareado da diferença modelo × ablação; 10 sementes com média ± DP.

## D7a — Orçamento de treino e escolha de hiperparâmetros (Q010, 2026-12-15)

- **Achado**: com 20 épocas o modelo quântico ficou subtreinado (acurácia balanceada de teste ~0,54);
  com 40 épocas, lr 0,1 e lote 16 foi a 1,00, 0,79 e 0,85 nas sementes 0–2. O DisCoCat tensorial ficou com
  acurácia de treino 0,55–0,64 nas mesmas condições, ou seja, sem convergir.
- **Decision**: cada modelo treinável (quântico, DisCoCat tensorial, BiGRU e as ablações) escolhe lr numa
  grade comum {0,03; 0,1; 0,3} e épocas em {40; 80} pela acurácia balanceada **de validação** do split
  padrão, semente 0; a escolha é gravada em `configs/selected_hparams.yaml` e usada em todos os splits e
  sementes. Teste nunca entra na escolha. Acurácia e perda de treino ficam em todo resultado.
- **Rationale**: Princípio I — mesmo procedimento de ajuste para todos; sem ele, a comparação favorece
  quem recebeu o hiperparâmetro bom.

## D8 — Hardware

- **Decision**: 4–8 circuitos das famílias mais rasas (SVO e SV, 2–3 qubits), escolhidos e gravados em
  arquivo **antes** de ver resultados; mesmo fluxo em simulador ruidoso; artefatos completos salvos. O envio
  real exige conta e token do mantenedor e consome cota gratuita (10 min/28 dias): é ação `critical`,
  executada só com liberação explícita. Sem cota, publica-se o ruidoso com o motivo (SC-005).

## D9 — Figuras

- **Decision**: paleta Okabe-Ito por papel (sujeito, verbo, objeto, negação, modificador). Figura 1: par de
  frases com papéis coloridos em SVG gerado por Python. Figura 2: diagrama de pregroup em SVG próprio
  (o desenho do lambeq não colore palavras) ao lado do circuito (`QuantumCircuit.draw('mpl')` → SVG).
  Figura 3: barras por família com IC e origem (exato, shots, ruidoso, hardware), matplotlib → SVG.

## D10 — Publicação

- **Decision**: repositório público no GitHub após aprovação do plano e com ordem do mantenedor.
