# R5d — Geração programática de figuras (diagramas, circuitos e SVG)

Data da pesquisa: 15/12/2026. Verificado diretamente no código-fonte de `lambeq 0.5.0` e na documentação oficial do Qiskit e `pytket`.

---

## 1. Diagrama de string / pregroup (`lambeq.backend.drawing`)

### O que o `lambeq` 0.5.0 suporta nativamente (verificado no código-fonte)

A partir de [lambeq/backend/drawing/drawing.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/backend/drawing/drawing.py), [mat_backend.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/backend/drawing/mat_backend.py) e [drawing_backend.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/backend/drawing/drawing_backend.py):

- **Exportação para SVG:** **SIM.** `diagram.draw(path='saida.svg', show=False)` usa `MatBackend`, que chama `plt.savefig(path)` do Matplotlib. Passar extensão `.svg` gera um arquivo SVG vetorial diretamente por script (sem abrir janela interativa). Também há suporte a LaTeX/TikZ via `to_tikz=True` (`TikzBackend`).
- **Cores individuais por palavra (`{palavra: cor}`):** **NÃO nativamente.**
  - O parâmetro `color` de `draw()` é uma **única string global** aplicada a todas as caixas (`default='white'`), consultada no dicionário fixo `COLORS` em `drawing_backend.py`.
  - Os parâmetros `color_boxes` e `color_wires` foram projetados para diagramas com `Frame` (`diagram.has_frames`, usados no DisCoCirc) e usam paletas cíclicas (`FRAME_COLORS` / `WIRE_COLORS`) por nível/tipo de frame, **não** um mapa de cores por palavra ou papel gramatical.

### Como colorir palavras por papel gramatical no diagrama (100% por script)

Existem duas soluções limpas usando a própria API interna do `lambeq`:

1. **Opção recomendada (mais limpa e de maior qualidade visual no GitHub): renderizador SVG próprio sobre `DrawableDiagram.from_diagram(diagram)`**
   - `DrawableDiagram.from_diagram(diagram)` ([drawable.py](https://github.com/Quantinuum/lambeq/blob/main/lambeq/backend/drawing/drawable.py)) calcula todas as coordenadas exatas `(x, y)` de cada caixa (`BoxNode`, com `node.obj.name` = palavra) e de cada fio (`WireEndpoint`).
   - Um script Python simples percorre `drawable.boxes` e `drawable.wire_endpoints` e emite SVG limpo (`<rect>`, `<path>` Bézier cúbico, `<text>`), aplicando a paleta por papel gramatical (ex.: Sujeito = azul `#0072B2`, Verbo = laranja `#E69F00`, Objeto = verde `#009E73`, Negação = vermelho `#D55E00` — paleta Okabe-Ito acessível para daltonismo).
   - **Vantagem extra:** garante fundo opaco ou compatível com tema claro/escuro do GitHub, fonte legível e zero clipping de texto.
2. **Alternativa via `MatBackend` customizado:** passar `backend=CustomMatBackend(...)` em `draw(diagram, backend=...)` (o parâmetro `backend` é aceito oficialmente em `drawing.py`), sobrescrevendo o preenchimento de caixas com base no nome/índice da palavra e salvando via `plt.savefig('...svg')`.

---

## 2. Circuito quântico (Qiskit vs. `pytket` vs. `lambeq`)

| Ferramenta | Exporta SVG estático por script? | Aceita cores por bloco / porta? | Recomendação |
|---|---|---|---|
| **Qiskit (`QuantumCircuit.draw`)** | **SIM.** `qc.draw(output='mpl', filename='circuito.svg', style=...)` ([Qiskit Visualize Circuits](https://quantum.cloud.ibm.com/docs/en/guides/visualize-circuits)). | **SIM.** O parâmetro `style` aceita um dicionário com `displaycolor` (mapeando nome da porta/instrução para `(cor_fundo, cor_texto)`), além de `backgroundcolor`, `linecolor`, etc. | **Recomendado** para o circuito final transpilado ou agrupado em subcircuitos/portas nomeadas por palavra (ex.: `qc.to_gate(label='Ana')`), mantendo **as mesmas cores** do diagrama gramatical (US5). |
| **`lambeq` (`circuit.draw`)** | **SIM.** Mesma infraestrutura `MatBackend` → `circuit.draw(path='circuito.svg', show=False)`. | Não por palavra nativamente (mesma limitação do diagrama de pregroup). | Útil para depuração rápida e visualização fiel dos `Ket`/`Bra`/pós-seleções do `lambeq`. |
| **`pytket` (`pytket.circuit.display`)** | **NÃO diretamente.** `render_circuit_as_html` e `render_circuit_jupyter` geram HTML/JS interativo para notebooks ([pytket display docs](https://docs.quantinuum.com/tket/api-docs/circuit.html)). | Apenas tema claro/escuro e `zx_style` via `RenderOptions`. | **Não usar** para figuras estáticas do README; converter para Qiskit via `tk_to_qiskit` antes de desenhar. |

*(Nota: a compatibilidade exata da renderização de `displaycolor` para portas compostas/customizadas no `qiskit` instalado no ambiente do projeto deve ser validada na Fase 1 — detalhes de chaves de `style` entre versões do Qiskit ficam **UNVERIFIED** até teste prático.)*

---

## 3. Par de frases com papéis coloridos e composição das 3 figuras do README (US5 / SC-008)

- **Paleta única centralizada:** definir um único arquivo/dicionário de paleta (ex.: Okabe-Ito acessível) consumido pelos scripts de todas as figuras:
  - `sujeito`: `#0072B2` (azul)
  - `verbo`: `#E69F00` (âmbar/laranja)
  - `objeto`: `#009E73` (verde-azulado)
  - `negacao`: `#D55E00` (vermelho-alaranjado)
  - `adjetivo` / `locativo`: `#CC79A7` (magenta suave)
- **Figura 1 — Par contrastivo com papéis coloridos (`fig1_par_exemplo.svg`):**
  - Gerada em Python puro (usando `xml.etree.ElementTree` ou template SVG) diretamente a partir do registro JSON do par (`"Ana ajuda Bia"` vs. `"Bia ajuda Ana"`), com cartões coloridos por papel, setas indicando quem age sobre quem e o rótulo do par. Zero dependência pesada, 100% determinística e renderização nativa nítida no GitHub.
- **Figura 2 — Diagrama gramatical ao lado do circuito (`fig2_diagrama_circuito.svg`):**
  - Painel de duas colunas combinando (esquerda) diagrama de pregroup gerado de `DrawableDiagram` com as cores dos papéis e (direita) circuito Qiskit com portas/caixas coloridas com a mesma paleta (ou dois SVGs compostos em um único SVG via Python / Matplotlib `subplots`).
- **Figura 3 — Resultados por família com incerteza e origem (`fig3_resultados.svg`):**
  - Gerada via Matplotlib (`plt.savefig(..., format='svg')`) diretamente das tabelas JSON/CSV de resultados, com barras de erro (IC 95% bootstrap), separação visual clara entre **simulador ideal**, **simulador ruidoso** e **hardware IBM**, e atualização automática (sem edição manual) sempre que o script de figuras rodar (US5, SC-008).
