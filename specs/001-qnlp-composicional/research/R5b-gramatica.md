# R5b — Microgramática de pregroup para o português brasileiro (PT-BR)

Data da pesquisa: 15/12/2026.

---

## 1. Literatura de gramáticas categoriais e de pregroup para português e línguas românicas

- **Fundação de pregroups e DisCoCat:** Joachim Lambek introduziu as gramáticas de pregroup (1999) como cálculo algébrico de tipos com adjuntos à esquerda ($a^l$) e à direita ($a^r$) satisfazendo $a^l a \le 1$ e $a a^r \le 1$. Coecke, Sadrzadeh e Clark (2010) ligaram pregroups à semântica vetorial distribucional no modelo DisCoCat ([arXiv:1003.4394](https://arxiv.org/abs/1003.4394)).
- **Pronomes relativos com álgebras de Frobenius:** Sadrzadeh, Clark e Coecke formalizaram pronomes relativos de sujeito e objeto via spiders de Frobenius em [arXiv:1404.5278](https://arxiv.org/abs/1404.5278) (e possessivos em [arXiv:1406.4690](https://arxiv.org/abs/1406.4690)).
- **Línguas românicas em gramáticas de pregroup:**
  - **Francês:** Bargelli & Lambek (2001), *"An algebraic approach to French sentence structure"* (LACL 2001, Springer LNCS 2099), modelam ordem SVO, negação e clíticos pré-verbais franceses com pregroups ([referência bibliográfica](https://link.springer.com/chapter/10.1007/3-540-48199-0_4) — acesso completo ao texto não verificado: detalhes internos de tipos específicos para negação francesa ficam **UNVERIFIED**).
  - **Italiano e Latim:** Casadio & Lambek (2001, 2005) e Casadio (2010, *"Agreement and Cliticization in Italian: A Pregroup Analysis"*, LATA 2010) modelam clíticos, ordem de palavras e concordância em italiano usando tipos básicos indexados ou dois pregroups em paralelo ([referência LATA/arXiv](https://arxiv.org/search/?query=Casadio+pregroup+Italian&searchtype=all)).
- **Português:** existem estudos acadêmicos brasileiros (UFPR, USP, UNICAMP) aplicando Gramática Categorial / cálculo de Lambek a fenômenos sintáticos do português, e esforços isolados de conversão/parsing semântico (ex.: AMR/CCG). Contudo, **não foi encontrada nenhuma gramática de pregroup publicada e implementada para QNLP/DisCoCat em português brasileiro** (ausência de equivalente público permanece **UNVERIFIED**, consistente com R4).

---

## 2. Proposta de tipos de pregroup para construções do PT-BR

Usando apenas **dois tipos atômicos** — `n` (sintagma nominal) e `s` (sentença) — maximizamos o compartilhamento de parâmetros e mantemos o número de qubits compatível com simulação rápida em CPU e execução no IBM Open Plan.

| Construção PT-BR | Exemplo | Tipos de pregroup (`lambeq.backend.grammar`) | Redução para `s` (ou `n`) |
|---|---|---|---|
| **1. SVO transitivo** | *Ana ajuda Bia* | `Ana`: `n`<br>`ajuda`: `n.r @ s @ n.l`<br>`Bia`: `n` | `n · (n.r @ s @ n.l) · n → s` |
| **2. SV intransitivo** | *Ana corre* | `Ana`: `n`<br>`corre`: `n.r @ s` | `n · (n.r @ s) → s` |
| **3. Negação pré-verbal ("não")** | *Ana não ajuda Bia*<br>*Ana não corre* | `não`: `n.r @ s @ s.l @ n` | Transitivo: `n · (n.r @ s @ s.l @ n) · (n.r @ s @ n.l) · n → s`<br>Intransitivo: `n · (n.r @ s @ s.l @ n) · (n.r @ s) → s` |
| **4. Adjetivo pós-nominal** *(típico do PT)* | *médica calma trata paciente* | `médica`: `n`<br>`calma`: `n.r @ n` | `n · (n.r @ n) → n` (diferente do inglês `n @ n.l`, que é pré-nominal!) |
| **5. Preposição / locativo pós-verbal** | *Ana ajuda Bia na clínica* | `na` (ou `em`): `s.r @ s @ n.l`<br>`clínica`: `n` | `s · (s.r @ s @ n.l) · n → s` (evita criar 3º tipo atômico `p`) |
| **6. Pronome relativo "que"** *(extensão)* | *médica que ajuda Bia* (relativa de sujeito) | `que`: `n.r @ n @ s.l @ n` (ou `Spider` de Frobenius com `n` copiado, cf. [arXiv:1404.5278](https://arxiv.org/abs/1404.5278)) | `n · (n.r @ n @ s.l @ n) · (n.r @ s @ n.l) · n → n` |

### Por que `não : n.r @ s @ s.l @ n` é vantajoso no PT-BR

No português, a negação canônica é **pré-verbal simples** (*"Ana não ajuda Bia"*), sem auxiliar obrigatório como o *"does not"* do inglês. Atribuir o tipo único `n.r @ s @ s.l @ n` à palavra `não`:
1. Funciona **com o mesmo tipo** tanto para verbos transitivos (`n.r @ s @ n.l`) quanto para intransitivos (`n.r @ s`), mantendo um único conjunto de parâmetros para `não`.
2. Evita tipos de ordem superior com 6 fios (`n.r @ s @ n.l @ n.l.l @ s.l @ n.r.l`).
3. Permite compor negação + adjetivo + locativo sem criar regras ad hoc.

*(Nota sobre relativa de objeto, ex. "Bia que Ana ajuda": exigiria adjunto duplo `n.r @ n @ n.l.l @ s.l`, elevando a contagem de fios/qubits e o risco de pós-seleção; por isso fica fora do MVP.)*

---

## 3. Tratamento de concordância de gênero e número

Na literatura de pregroups para línguas românicas (Bargelli & Lambek 2001; Casadio 2010), há duas estratégias clássicas:
1. **Tipos indexados no pregroup** (`n_ms`, `n_fs`, `n_mp`, `n_fp`, além de versões flexionadas de adjetivos e verbos): garante que *"\*médica calmo"* seja rejeitada pelo próprio cálculo de pregroup, mas **quadruplica o número de tipos atômicos** e fragmenta o léxico, aumentando parâmetros e reduzindo dados por categoria no circuito quântico.
2. **Arquitetura em duas camadas (recomendada para o MVP — inspirada nos dois pregroups de Casadio):**
   - **Camada 1 (Validador morfossintático e gerador lexical):** o arquivo de léxico versionado (FR-001) armazena traços explícitos (`categoria`, `genero: m|f|n`, `numero: sg|pl`, `pessoa: 3`) para substantivos, adjetivos, artigos/contrações e verbos. O analisador da microgramática **rejeita com motivo explícito** qualquer frase com violação de concordância (ex.: *"a médica calmo"*, *"Ana ajudam Bia"*), satisfazendo FR-002 e o Edge Case da `spec.md`.
   - **Camada 2 (Diagrama de pregroup / circuito):** frases válidas são projetadas para os tipos unificados `n` e `s`, compartilhando os mesmos espaços de Hilbert (`q_n = 1`, `q_s = 1`) e evitando explosão de qubits/parâmetros.

---

## 4. Construções recomendadas para o MVP e orçamento de qubits

**Recomendação: 5 construções no MVP** (superando o mínimo de 4 famílias da SC-002, mantendo todos os circuitos pequenos e inspecionáveis). A relativa com *"que"* fica como 6ª construção opcional (extensão pós-MVP).

Assumindo `ob_map = {n: 1, s: 1}` (1 qubit por fio atômico) e uso de `RemoveCupsRewriter` (que reduz o número de qubits simultâneos ao eliminar cups redundantes, embora o número exato após transpilação dependa do ansatz e da ordem das contrações):

| # | Família de construção (MVP) | Exemplo PT-BR | Fios/qubits (diagrama bruto*) | Qubits estimados após `RemoveCupsRewriter`** | Adequado para IBM Open Plan? |
|---|---|---|---|---|---|
| 1 | **SVO transitivo** | *Ana ajuda Bia* | 5 fios (`1+3+1`) | **3 qubits** | Sim (ideal) |
| 2 | **SV intransitivo** | *Ana corre* | 3 fios (`1+2`) | **2 qubits** | Sim (ideal) |
| 3 | **Negação pré-verbal (SVO/SV)** | *Ana não ajuda Bia* | 9 fios (`1+4+3+1`) | **4–5 qubits** | Sim |
| 4 | **Adjetivo pós-nominal + SVO** | *médica calma ajuda paciente* | 7 fios (`1+2+3+1`) | **4 qubits** | Sim |
| 5 | **Locativo pós-verbal + SVO** | *Ana ajuda Bia na clínica* | 9 fios (`1+3+1+3+1`) | **4–5 qubits** | Sim |
| *(6)* | *(Opcional) Relativa de sujeito "que"* | *médica que ajuda paciente corre* | 11 fios | **5–6 qubits** | Marginal (maior profundidade) |

*\*Contagem bruta = soma dos fios de saída de todas as caixas `Word` sem dobrar cups.*  
*\*\*A contagem exata de qubits e a profundidade em portas CNOT/ECR após `RemoveCupsRewriter` + `IQPAnsatz` + transpilação `tket`/Qiskit dependem da versão do rewriter e do backend; valores pós-rewriter acima são estimativas estruturais e permanecem **UNVERIFIED** até execução no `lambeq` na Fase 1.*

**Conclusão do orçamento:** com `q_n = 1, q_s = 1` e `RemoveCupsRewriter`, as **5 construções do MVP** ficam dentro da faixa-alvo de **2 a 5 qubits** (bem abaixo do teto de 8 qubits previsto em R4), permitindo treino rápido em CPU e demonstração limpa na QPU da IBM.
