# Microgramática de pregroup para o português brasileiro

Este documento descreve a microgramática formal de **pregroup** implementada em `src/qnlp_ptbr/grammar/` e versionada em `data/lexicon.yaml` (decisão **D3** de `specs/001-qnlp-composicional/research.md`).

## 1. Tipos atômicos e categorias

A gramática usa apenas **dois tipos atômicos** (`n` para sintagma nominal e `s` para sentença), mantendo o orçamento de qubits enxuto nos circuitos quânticos:

| Categoria (`lexicon.yaml`) | Tipo de pregroup | Papel | Exemplo |
|---|---|---|---|
| `noun` | `n` | Substantivo / nome próprio | *Ana*, *médica*, *sensor*, *clínica* |
| `transitive_verb` | `n.r @ s @ n.l` | Verbo transitivo | *ajuda*, *trata*, *conserta* |
| `intransitive_verb` | `n.r @ s` | Verbo intransitivo | *corre*, *estuda*, *trabalha* |
| `negation` | `n.r @ s @ s.l @ n` | Negação pré-verbal | *não* |
| `adjective` | `n.r @ n` | Adjetivo pós-nominal (típico do PT-BR) | *calma*, *antigo*, *atenta* |
| `locative_prep` | `s.r @ s @ n.l` | Preposição / contração locativa pós-verbal | *em*, *na*, *no* |

## 2. As 5 construções do MVP

1. **SVO transitivo (`svo`):** `N V_tr N` → `n · (n.r @ s @ n.l) · n → s`
   - Ex.: *"Ana ajuda Bia"*, *"médica trata paciente"*
2. **SV intransitivo (`sv`):** `N V_intr` → `n · (n.r @ s) → s`
   - Ex.: *"Ana corre"*, *"aluna estuda"*
3. **Negação pré-verbal (`negacao`):** `N não V_tr N` ou `N não V_intr` → `n · (n.r @ s @ s.l @ n) · V · [N] → s`
   - O mesmo tipo `n.r @ s @ s.l @ n` funciona para verbos transitivos e intransitivos.
   - Ex.: *"Ana não ajuda Bia"*, *"Ana não corre"*
4. **Adjetivo pós-nominal (`adjetivo`):** `N ADJ` reduz a `n` (`n · (n.r @ n) → n`), podendo ocorrer no sujeito, no objeto ou no complemento locativo.
   - Diferentemente do inglês (`n @ n.l`), no português a posição canônica é pós-nominal (`n.r @ n`).
   - Ex.: *"médica calma trata paciente"*, *"técnico conserta sensor antigo"*
5. **Locativo pós-verbal (`locativo`):** `CORE PREP NP_loc` → `s · (s.r @ s @ n.l) · n → s`
   - Evita introduzir um terceiro tipo atômico `p`.
   - Ex.: *"Ana ajuda Bia na clínica"*, *"aluna estuda em casa"*

O analisador também aceita **composições** dessas construções (ex.: `adjetivo+negacao` em *"médica calma não trata paciente"*, `locativo+negacao` em *"Ana não ajuda Bia na clínica"*), usadas nos testes de generalização fora da família.

## 3. Concordância de gênero e número (camada lexical)

Para evitar a explosão de tipos atômicos nos circuitos quânticos, a concordância morfossintática é validada **na camada lexical** usando os traços `gender` (`m`, `f`, `n`) e `number` (`sg`, `pl`, `n`) de `data/lexicon.yaml`:

- **Sujeito–verbo (número):** *"médicas trata paciente"* e *"médica tratam paciente"* são rejeitadas com código `concordancia`.
- **Substantivo–adjetivo (gênero e número):** *"médica calmo trata paciente"* é rejeitada com código `concordancia`.
- **Preposição–locativo (gênero e número):** *"Ana ajuda Bia no clínica"* é rejeitada com código `concordancia`, enquanto *"na clínica"* e *"em casa"* são aceitas.

Após a validação lexical, os diagramas de pregroup e circuitos usam apenas os tipos unificados `n` e `s`.

## 4. Rejeições explícitas (sem falhas silenciosas)

O analisador (`parse_sentence`) é determinístico e nunca escolhe uma análise em silêncio:

| Código | Quando ocorre | Exemplo |
|---|---|---|
| `lexico` | Uma ou mais palavras não constam em `data/lexicon.yaml` | *"astronauta ajuda Bia"* |
| `fora-da-gramatica` | Palavras conhecidas, mas sequência não casa nenhuma construção | *"Ana ajuda"*, *"calma médica trata paciente"* |
| `concordancia` | Padrão estrutural válido, mas todas as análises violam gênero/número | *"médica calmo trata paciente"* |
| `ambigua` | Mais de uma análise estrutural e morfossintaticamente válida | *"médica limpa cura"* (`N ADJ V_intr` vs. `N V_tr N`) |

## 5. Limites intencionais do MVP

- **Fora do MVP:** orações relativas com *"que"* (exigem spiders de Frobenius e mais qubits), artigos definidos soltos, clíticos pronominais e tempo/aspecto verbal complexo.
