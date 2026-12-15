# R5a — Stack técnico: `lambeq`, simuladores, Qiskit e IBM Quantum Platform

Data da pesquisa: 15/12/2026. Pesquisa apenas em fontes primárias (sem instalação ou execução local nesta fase).

---

## 1. `lambeq`: versão atual, Python suportado e instalação no Windows

- **Versão mais recente verificada:** `lambeq 0.5.0`, publicada em 15/05/2025 no repositório oficial da Quantinuum ([GitHub Release 0.5.0](https://github.com/Quantinuum/lambeq/releases/tag/0.5.0), [PyPI lambeq](https://pypi.org/project/lambeq/)).
- **Python suportado:** `python_requires = >=3.10`, com classificadores oficiais para **Python 3.10, 3.11 e 3.12** ([setup.cfg](https://github.com/Quantinuum/lambeq/blob/main/setup.cfg)). O suporte a Python 3.9 foi removido na versão `0.4.2`. Compatibilidade com Python 3.13+ permanece **UNVERIFIED** (não listada nos metadados do pacote).
- **Compatibilidade com Windows:**
  - O pacote declara `Operating System :: OS Independent` ([setup.cfg](https://github.com/Quantinuum/lambeq/blob/main/setup.cfg)) e suas dependências centrais (`matplotlib>=3.8`, `networkx`, `opt-einsum`, `pillow`, `pyyaml`, `spacy>=3.0`, `tensornetwork`, `torch>=1.12.1`, `transformers!=4.51.0`) possuem distribuição multiplataforma.
  - O parser legado `DepCCG` **não** suporta Windows nativamente e não é mais mantido pelo `lambeq` ([README lambeq](https://github.com/Quantinuum/lambeq/blob/main/README.md)); isso não afeta este projeto porque a microgramática PT-BR será construída manualmente sem parser estatístico.
  - **Ponto de atenção no Windows (`lambeq[extras]`):** os extras oficiais em [setup.cfg](https://github.com/Quantinuum/lambeq/blob/main/setup.cfg) fixam `jax < 0.6.0`, `jaxlib < 0.6.0`, `qiskit-aer < 0.17.0`, `qiskit-ibm-runtime < 0.37.0`, `pytket >= 1.31.0`, `pytket-qiskit >= 0.21.0` e `pennylane >= 0.29.1, < 0.37.0`. Como `jaxlib < 0.6.0` historicamente teve suporte limitado/inexistente de wheels oficiais no Windows, **não** recomenda-se `pip install lambeq[extras]` cegamente no Windows; recomenda-se instalar `lambeq` base + `pytket` + `pytket-qiskit` + `qiskit-aer` + `qiskit-ibm-runtime` explicitamente em um ambiente Python 3.11 ou 3.12. A instalação efetiva e a resolução de dependências na máquina Windows local permanecem **UNVERIFIED** até o teste prático da Fase 1.

---

## 2. Construção de diagramas de pregroup **sem parser**

Desde o backend nativo introduzido no `lambeq` (substituindo a dependência obrigatória de `discopy`, que passou a ser extra opcional), a construção manual de diagramas de pregroup usa o módulo `lambeq.backend.grammar` ([grammar.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/backend/grammar.py)) em conjunto com `AtomicType` ([lambeq docs](https://docs.quantinuum.com/lambeq/)).

### Primitivas principais

- `Ty(name)`: tipo atômico (ex.: `Ty('n')`, `Ty('s')`), com adjuntos à esquerda (`.l`) e à direita (`.r`), e produto tensorial (`@`). Em `lambeq`, `AtomicType.NOUN` e `AtomicType.SENTENCE` correspondem aos tipos `n` e `s`.
- `Word(name, cod)`: caixa de palavra sem domínio e com codomínio igual ao seu tipo de pregroup (ex.: verbo transitivo `n.r @ s @ n.l`).
- `Cup(left, right)`: contração (morfismo de avaliação) entre um tipo e seu adjunto (`n` com `n.r`, ou `n.l` com `n`).
- `Id(ty)`: fio identidade que carrega um tipo sem alterá-lo.
- `Spider`, `Swap`, `Cap`: operações estruturais adicionais (ex.: `Spider` para álgebras de Frobenius em pronomes relativos).
- Composição sequencial: operador `>>` (de cima para baixo no diagrama).

### Exemplo mínimo (frase transitiva PT-BR sem parser)

```python
from lambeq.backend.grammar import Cup, Id, Ty, Word

n = Ty('n')
s = Ty('s')

ana = Word('Ana', n)
ajuda = Word('ajuda', n.r @ s @ n.l)
bia = Word('Bia', n)

diagrama = (ana @ ajuda @ bia) >> (Cup(n, n.r) @ Id(s) @ Cup(n.l, n))
```

*(Nota: a assinatura exata de `Cup` e `Id` foi verificada em [grammar.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/backend/grammar.py); a integração direta entre `Ty('n')` manual e `AtomicType.NOUN` no `ob_map` do ansatz deve ser confirmada em teste unitário na Fase 1 — usar `AtomicType.NOUN` / `AtomicType.SENTENCE` diretamente evita qualquer divergência de identidade de tipo.)*

---

## 3. Ansätze disponíveis e orçamento de qubits por tipo

Os ansätze exportados em [lambeq/ansatz/__init__.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/ansatz/__init__.py) dividem-se em duas famílias:

| Família | Classes disponíveis | Uso recomendado no projeto |
|---|---|---|
| **Circuitos quânticos** (`CircuitAnsatz`) | `IQPAnsatz`, `Sim4Ansatz`, `Sim9Ansatz`, `Sim9CxAnsatz`, `Sim14Ansatz`, `Sim15Ansatz`, `StronglyEntanglingAnsatz` | **Principal (MVP):** `IQPAnsatz` (padrão na literatura QNLP/lambeq, portas H + rotações/fases controladas) e, como alternativa comparativa de menor contagem de parâmetros ou maior expressividade, `Sim15Ansatz` / `Sim14Ansatz` (baseados em Sim et al., [arXiv:1905.10876](https://arxiv.org/abs/1905.10876)). |
| **Redes tensoriais clássicas** (`TensorAnsatz`) | `TensorAnsatz`, `MPSAnsatz`, `SpiderAnsatz` | **Baseline clássico composicional (R5c):** `TensorAnsatz` com `Dim(2)` por tipo atômico (equivalente clássico de 1 qubit por fio). |

### Mapeamento de qubits por tipo (`ob_map`)

O argumento `ob_map` mapeia cada tipo atômico para o número de qubits (nos ansätze de circuito) ou dimensão `Dim(d)` (nos ansätze tensoriais), por exemplo:

```python
from lambeq import AtomicType, IQPAnsatz

ansatz = IQPAnsatz(
    ob_map={AtomicType.NOUN: 1, AtomicType.SENTENCE: 1},
    n_layers=1,
    n_single_qubit_rotations=3,
)
```

- Com `1 qubit` para `n` e `1 qubit` para `s`, uma frase SVO transitiva simples (`Ana ajuda Bia`) exige **3 qubits** após `RemoveCupsRewriter` (ou 5 qubits sem remoção de cups, devido aos fios adjuntos do verbo). Para classificação binária de uma frase, `s = 1 qubit` produz 2 amplitudes/probabilidades (classe 0 vs. classe 1).

---

## 4. Simuladores e modelos de treino

Classes disponíveis em [lambeq/training/__init__.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/training/__init__.py):

1. **`PytorchQuantumModel`** (introduzido no `lambeq` 0.4.0/0.5.0): executa autograd do PyTorch diretamente sobre circuitos quânticos simulados exatamente (contração tensorial de statevector), com suporte a `CachedTnPathOptimizer` para acelerar o treino em CPU ([Release 0.5.0](https://github.com/Quantinuum/lambeq/releases/tag/0.5.0)). **Recomendado para treino principal no Windows/CPU**, pois dispensa JAX e converge mais rápido que otimizadores sem gradiente (SPSA).
2. **`NumpyModel`**: simulação exata em NumPy puro (ou com `use_jit=True` via JAX, opcional). Funciona bem com `QuantumTrainer` + `SPSAOptimizer` (sem necessidade de JAX).
3. **`PytorchModel`**: para o baseline clássico composicional (`TensorAnsatz`).
4. **`TketModel`** ([tket_model.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/training/tket_model.py)): avaliação baseada em shots via `pytket` e `pytket-qiskit`, suportando `AerBackend` (ideal com shots ou com `NoiseModel` de backends reais da IBM) e hardware.
5. **`PennyLaneModel`**: alternativa via PennyLane (`pennylane < 0.37.0`), não necessária se usarmos `PytorchQuantumModel` + Qiskit/tket.

---

## 5. Conversão para Qiskit e execução no IBM Quantum Platform (`qiskit-ibm-runtime`)

### Pipeline de conversão

1. **Circuito `lambeq` → `pytket`:** `tk_circ = lambeq_circuit.to_tk()` retorna uma instância de `lambeq.backend.converters.tk.Circuit` (subclasse de `pytket.Circuit`) que preserva o dicionário `tk_circ.post_selection` ([tk.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/backend/converters/tk.py)).
2. **`pytket` → Qiskit:** `qiskit_circ = tk_to_qiskit(tk_circ)` via `pytket-qiskit` ([Quantinuum/pytket-qiskit](https://github.com/Quantinuum/pytket-qiskit)). **Atenção:** `tk_to_qiskit` não transporta o metadado `post_selection` do `lambeq`; o código do projeto deve salvar `tk_circ.post_selection` junto ao circuito congelado e aplicar o filtro sobre as contagens retornadas.
3. **Transpilação ISA e execução com `SamplerV2`:** o `qiskit-ibm-runtime` moderno exige circuitos transpilados para a ISA do backend alvo via `generate_preset_pass_manager(target=backend.target, optimization_level=1)` e submetidos como PUBs ao `SamplerV2(mode=backend)` ([Qiskit Runtime Docs](https://quantum.cloud.ibm.com/docs/en/guides)).

### Plano gratuito atual (IBM Open Plan) e segurança do token

- **Cota do Open Plan:** verificado diretamente na documentação oficial ([IBM Quantum Plans Overview](https://quantum.cloud.ibm.com/docs/en/ibm-quantum-platform/plans-overview)): até **10 minutos de tempo de QPU por janela móvel de 28 dias**, contabilizados em *Resource Units* (RUs, onde `1 RU = 1 min` de QPU padrão desde novembro de 2026). Instâncias do Open Plan só podem ser criadas na região `us-east`.
- **Backends e modos no Open Plan:** o Open Plan dá acesso a QPUs *utility-scale* da frota IBM (exemplos citados na documentação incluem `ibm_kingston`), mas **a lista exata de backends disponíveis na conta do mantenedor, tempos de fila e restrições de modo `session`/`batch` no Open Plan permanecem UNVERIFIED** até consulta autenticada. Usar `mode=backend` (job mode) no `SamplerV2` é o caminho mais seguro para o Open Plan.
- **Uso do token sem gravá-lo no repositório (FR-012):**
  - Opção 1 (recomendada para scripts/CI local): variável de ambiente `QISKIT_IBM_TOKEN` (lida por `QiskitRuntimeService` ou carregada de `.env` listado no `.gitignore`).
  - Opção 2: `QiskitRuntimeService.save_account(channel="ibm_quantum_platform", token=..., plans_preference="['open']", set_as_default=True)`, que grava fora do repositório (no diretório do usuário) e permite instanciar `QiskitRuntimeService(plans_preference="['open']")` sem expor segredos no código ([IBM Plans Overview](https://quantum.cloud.ibm.com/docs/en/ibm-quantum-platform/plans-overview)).
- **Atenção de versionamento:** `lambeq 0.5.0` lista `qiskit-ibm-runtime < 0.37.0` e `qiskit-aer < 0.17.0` em `extras`. Se a versão mais recente da API da IBM Quantum Platform exigir `qiskit-ibm-runtime` mais novo do que `0.37.0`, o projeto deve separar o ambiente ou desacoplar o módulo de submissão IBM (que recebe apenas circuitos Qiskit/OpenQASM congelados e parâmetros já treinados) — compatibilidade exata entre `qiskit-ibm-runtime < 0.37.0` e os endpoints atuais da IBM em dezembro/2026 fica **UNVERIFIED**.

---

## 6. Pós-seleção: quando ocorre, como mitigar e como reportar

- **Quando ocorre:** cada `Cup` no diagrama de pregroup (contração entre um tipo e seu adjunto) traduz-se no circuito quântico em um efeito de Bell seguido de projeção/medição pós-selecionada no estado `|00>` (armazenada em `tk_circ.post_selection: dict[int, int]`, ver [tk.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/backend/converters/tk.py)). Em um circuito com $k$ cups pós-selecionados de 1 qubit cada, a fração de shots válidos escala tipicamente como $\sim 2^{-2k}$ em estados aproximadamente uniformes, podendo descartar a maioria dos shots sob ruído.
- **Como mitigar:** aplicar `RemoveCupsRewriter` (ou `CurryRewriteRule`) do `lambeq` antes de aplicar o ansatz ([lambeq docs](https://docs.quantinuum.com/lambeq/)). A reescrita dobra os fios de volta para o início do circuito, **eliminando cups e reduzindo ou zerando pós-seleções** ao custo de maior profundidade de portas e/ou reorganização dos parâmetros das palavras.
- **Como reportar (FR-010 e Edge Cases da spec):**
  - Sempre registrar e publicar: (a) número de bits pós-selecionados ($m$), (b) total de shots executados ($N_{\text{shots}}$), (c) shots que passaram na pós-seleção ($N_{\text{válidos}}$), e (d) taxa de pós-seleção $r = N_{\text{válidos}} / N_{\text{shots}}$.
  - Reportar as probabilidades estimadas **com o denominador explícito** (ex.: `p(1) = 0,74 (312/420 shots válidos de 4096)`).
  - Definir regra de corte pré-registrada: se $N_{\text{válidos}} < 100$ (ou intervalo de confiança binomial muito largo), marcar o resultado do circuito como **inconclusivo** em vez de reportar uma estimativa ruidosa como válida.
