# Verificação final da Q012

Auditoria da branch `t/Q012` a partir de `d349f3aa4a103f6a6dcfcc980d438f4b8d07555b`, em 15/12/2026. Os critérios vêm da [especificação](spec.md). A suíte, a geração e as sabotagens rodaram em um clone local independente, com árvore limpa antes e depois. A auditoria de objetos Git e de links usou a worktree de origem, que contém as refs locais e o reparo de Markdown.

## Clone e ambiente

Comandos executados no PowerShell, a partir da worktree da tarefa:

```powershell
$q012Clone = Join-Path ([IO.Path]::GetTempPath()) ('qnlp-q012-' + [guid]::NewGuid().ToString('N'))
git clone --no-local --branch t/Q012 . $q012Clone
Set-Location -LiteralPath $q012Clone
git status --porcelain
git rev-parse HEAD
uv sync --locked
uv run --no-sync pytest
uv run --no-sync qnlp report --check
git status --porcelain
```

O clone ficou em `C:\Users\User\AppData\Local\Temp\qnlp-q012-943cf7f7652146c0a9c6765ef91d4e73`. O lock resolveu 136 pacotes e instalou 116. A suíte terminou com `84 passed in 119.55s (0:01:59)`, código 0. O relatório retornou `Relatório atualizado (3 figura(s), 246 resultado(s)).`, código 0. As duas consultas de estado tiveram saída vazia.

Ambiente observado em Windows com uv 0.11.12, CPython 3.12.13, PyTorch 2.15.0, lambeq 0.5.0, Qiskit 2.6.3, Runtime 0.52.1, Matplotlib 3.11.2 e pytest 9.2.0. O PyTorch informou `torch.version.cuda = None` e `torch.cuda.is_available() = False`.

## Vereditos

Os comandos com `.git/q012/` usam os scripts do apêndice, salvos dentro do clone. Os demais caminhos partem da raiz do clone.

| Critério | Comando exato | Saída observada, resumida | Veredito |
|---|---|---|---|
| **SC-001** · Todo o gabarito tem a estrutura esperada, todas as frases inválidas são rejeitadas e uma regra sabotada faz o teste falhar. | `uv run --no-sync pytest tests/unit/test_parser.py tests/unit/test_dataset.py tests/integration/test_training.py::test_all_classical_baselines_run_on_same_split tests/integration/test_ablations.py::test_ablation_suite_family_and_lexical_holdout_with_paired_bootstrap` e `uv run --no-sync python .git/q012/criteria.py grammar` | `11 passed in 29.75s` na seleção conjunta. Gabarito com 17 frases válidas e 13 inválidas. A frase de controle passou e remover `n.l` do verbo fez a checagem reprovar com `AssertionError: Sentence 'Ana ajuda Bia': token/type mismatch.`, código 1 esperado. | **PASS** |
| **SC-002** · Pelo menos quatro famílias e 120 itens, cada qual com regra verificável. | `uv run --no-sync python .git/q012/criteria.py corpus` e a seleção de pytest de SC-001. | 240 itens, seis famílias com 40 itens cada, 240 resoluções de regra no micromundo. A seleção de pytest inclui a regeneração determinística e a validação pelo analisador dos 240 itens. | **PASS** |
| **SC-003** · Modelo quântico e baselines no mesmo split, com acurácia balanceada e incerteza publicadas. | `uv run --no-sync python .git/q012/criteria.py models` e o teste de baselines da seleção de SC-001. | No split padrão, oito séries de modelos, dez sementes por série, 48 itens de teste por resultado e a mesma configuração de split. Os 80 valores de acurácia balanceada e IC de 95% conferem com a tabela por semente. | **PASS** |
| **SC-004** · Famílias retidas e ablações publicadas ao lado do modelo completo. | `uv run --no-sync python .git/q012/criteria.py models` e o teste de ablações da seleção de SC-001. | Em `family_holdout`, 80 resultados para oito séries, incluindo o modelo completo e as ablações de ordem ignorada e estrutura embaralhada, sobre 80 frases de teste por resultado. Os 80 IC conferem com a tabela publicada. A checagem também encontrou 80 resultados em `lexical_holdout`. | **PASS** |
| **SC-005** · Pelo menos quatro circuitos em hardware IBM com artefatos brutos, ou justificativa de cota e simulador ruidoso. | `uv run --no-sync python .git/q012/criteria.py hardware` | Quatro jobs de hardware nos registros, com 8, 40, 100 e 100 circuitos. Nos 248 itens, QPY e seus hashes, contagens brutas e 4.096 medições por item conferem. Os IDs, backends e números de medições coincidem entre os registros da rodada, os resultados e a transcrição do painel. | **PASS** |
| **SC-006** · Cada tabela de resultados publicada reproduzível por comando em CPU. | `uv run --no-sync qnlp report --check` e `uv run --no-sync python .git/q012/criteria.py tables` | Relatório principal atualizado com três figuras e 246 resultados. O comando do apêndice reproduziu 50 linhas de tabela do relatório v2/v3 e as cinco linhas de dados da tabela de uso, com total de 248 circuitos, 278 s de QPU e 4,60 RU. A reprodução partiu dos JSON versionados. | **PASS** |
| **SC-007** · Duas pessoas leigas acertam as três perguntas lendo só o README. | `rg -n -A 7 '^### Perguntas de compreensão' README.md` para conferir o roteiro. | Três perguntas nas linhas 141–143. A leitura e as respostas das duas pessoas ainda não foram verificadas. | **UNVERIFIED** |
| **SC-008** · Pelo menos três figuras no README, geradas por script, com legenda e texto alternativo. | `uv run --no-sync qnlp report --check`, `uv run --no-sync python .git/q012/criteria.py figures` e `uv run --no-sync qnlp report --hardware-job-figures --check`. | As três figuras exigidas — par, diagrama/circuito e resultados — conferem com o gerador. Cinco imagens do README têm texto alternativo, legenda e SVG válido. A checagem separada dos jobs verificou 20 SVGs. | **PASS** |

## Sabotagem e restauração

`uv run --no-sync python .git/q012/sabotage.py` alterou apenas no clone a acurácia balanceada de `results/base/quantum_exact-standard-seed0.json`, de `0.9791666666666667` para `0.875`. O `report --check` retornou 1 e apontou `docs/figures/fig3_resultados.svg`, `README.md` e `docs/resultados.md` como divergentes. O script restaurou os bytes originais, confirmou o SHA-256 e repetiu o comando com código 0, três figuras e 246 resultados. `git status --porcelain` ficou vazio. A alteração de métrica nunca saiu do clone.

## Histórico e documentação

- **Histórico.** O comando do apêndice enumerou todos os objetos locais com `git cat-file --batch-all-objects`, incluindo objetos fora de refs, e contou os commits de refs e reflogs com `git rev-list --all --reflog`. Na base, foram 1.271 blobs, 338 árvores e 72 commits. Os 72 autores e os 72 committers gravados eram Anthony Oliveira <staffetoxic@gmail.com>. A busca por padrões de tokens e chaves, trailers de coautoria e atribuição explícita de commits a agentes retornou `findings (object, rule only): []`. Nenhum valor suspeito é impresso pelo auditor. A busca cobre padrões e atribuições, sem autenticar a identidade declarada nos cabeçalhos Git.
- **Links.** O comando do apêndice examinou sete arquivos Markdown, incluindo o README principal e o índice de figuras de hardware. Encontrou 44 links relativos, nove imagens relativas e um link externo fora do escopo. Primeiro apontou uma imagem ausente em [docs/hardware_v3_report.md](../../docs/hardware_v3_report.md). O destino passou de `docs/figures/fig_hardware_qubits.svg` para `figures/fig_hardware_qubits.svg`. A repetição encontrou `broken: 0`. Foram verificados caminhos, âncoras Markdown e a estrutura XML dos SVGs.

## Pendente para o mantenedor

- Aplicar as três perguntas do README a duas pessoas leigas e registrar as respostas para concluir SC-007.
- A auditoria IBM foi offline. A disponibilidade de calibração histórica via API continua **UNVERIFIED**. As quatro rodadas têm metadados transcritos do painel. A reprodução offline gerou os 20 SVGs e avisou que mapa e calibração foram omitidos nessas fontes.
- A ausência de `QISKIT_IBM_TOKEN` no ambiente deixou **UNVERIFIED** a comparação literal com a chave do mantenedor. As regras contextuais de IBM, padrões de tokens e chaves retornaram zero ocorrências. Elas não conseguem identificar um segredo sem formato ou contexto reconhecível.
- Em manutenção futura, corrigir a forma como `qnlp_ptbr.hardware.report` escreve o caminho da imagem ao gerar Markdown dentro de `docs/`. As tabelas regeneradas conferem, mas o gerador ainda insere o caminho relativo à raiz. Na Q012, o ajuste ficou no link do Markdown.
- A renderização publicada no GitHub e uma repetição integral do treino de todas as sementes ficam **UNVERIFIED**. Foram verificadas as fontes locais, as tabelas derivadas dos JSON, os SVGs e a suíte.

## Apêndice de reprodução

Crie `.git/q012` no clone com `New-Item -ItemType Directory -Path .git/q012 -Force`. Salve os dois primeiros blocos abaixo como arquivos UTF-8 dentro desse diretório. Os outros dois blocos são comandos PowerShell executáveis a partir do clone.

### criteria.py

```python
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
import re
from runpy import run_path
import subprocess
import sys
from xml.etree import ElementTree

import yaml


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def table_lines(text):
    return [line for line in text.splitlines() if line.startswith("|")]


if sys.argv[1] == "grammar":
    from qnlp_ptbr.grammar import Lexicon, load_lexicon

    gold = yaml.safe_load(Path("tests/fixtures/gold.yaml").read_bytes())
    lex = load_lexicon(Path("data/lexicon.yaml"))
    wrong = Lexicon(version=lex.version, language=lex.language, entries=list(lex.entries),
                    category_types={**lex.category_types, "transitive_verb": "n.r @ s"})
    check = run_path("tests/unit/test_parser.py")["assert_gold_valid_item"]
    item = next(item for item in gold["valid"] if item["construction"] == "svo")
    check(item, lex)
    print("gold valid:", len(gold["valid"]), "gold invalid:", len(gold["invalid"]))
    print("Control parse accepted; running sabotaged rule:")
    check(item, wrong)

if sys.argv[1] == "corpus":
    corpus = [json.loads(line) for line in Path("data/dataset.jsonl").read_bytes().splitlines()]
    rules = yaml.safe_load(Path("data/world.yaml").read_bytes())["rules"]
    counts = Counter(row["familia"] for row in corpus)
    covered = sum(row["regra_id"] in rules for row in corpus)
    print("items:", len(corpus), "families:", dict(counts), "rules resolved:", covered)
    assert covered == len(corpus) >= 120 and len(counts) >= 4

if sys.argv[1] == "models":
    from qnlp_ptbr.report.figures import load_results

    models = {"quantum_exact", "quantum_shots", "bow_unigram", "ngram_12",
              "discocat_tensor", "bigru", "ablation_order_ignored", "ablation_scrambled_structure"}
    grouped = defaultdict(list)
    published = Path("docs/resultados.md").read_text(encoding="utf-8")
    for row in load_results("results"):
        if row["experiment"] != "sensitivity":
            grouped[row["split"]].append(row)
    assert set(grouped) == {"standard", "family_holdout", "lexical_holdout"}
    for split, rows in sorted(grouped.items()):
        seeds = defaultdict(set)
        splits = set()
        for row in rows:
            model, seed = row["modelo"], row["semente"]
            seeds[model].add(seed)
            splits.add(json.dumps(row["metadata"]["split_metadata"], sort_keys=True))
            ba = row["metricas_globais"]["balanced_accuracy"]
            ci = row["ic"]["balanced_accuracy"]
            assert 0 <= ci["lower"] <= ci["upper"] <= 1 and ci["confidence"] == .95
            assert re.search(rf"(?m)^\| \x60{model}\x60 \| \x60{split}\x60 \| {seed} \| [^\n]*"
                             rf"\| {ba:.3f} \| \[{ci['lower']:.3f}, {ci['upper']:.3f}\] \|", published)
        assert set(seeds) == models and all(seed_set == set(range(10)) for seed_set in seeds.values())
        assert len(rows) == 80 and len(splits) == 1 and len({row["n"] for row in rows}) == 1
        print(split, "rows=", len(rows), "models=", len(seeds), "n=", rows[0]["n"],
              "shared_split=", next(iter(splits)), "published_CI=", len(rows))

if sys.argv[1] == "hardware":
    from qnlp_ptbr.results import read_result

    manifests = {digest(p): p for p in Path("hardware").glob("frozen*/manifest.json")}
    budget = []
    for path in sorted(Path("hardware/runs").glob("*/result.json")):
        result = read_result(path)
        if result["origem"] != "hardware":
            continue
        folder = path.parent
        run = read(folder / "run_metadata.json")
        raw = read(folder / "raw_counts.json")
        panel = read(folder / "ibm_job_metadata.json")
        key = (result["job_id"], result["backend"], result["shots"])
        assert all((obj["job_id"], obj["backend"], obj["shots"]) == key for obj in (run, raw, panel))
        n = result["n"]
        assert run["origem"] == raw["origem"] == "hardware"
        assert run["extra_metadata"]["dry_run"] is False and run["frozen_manifest_committed"]
        assert manifests[run["frozen_manifest_sha256"]].is_file()
        qpy = run["transpiled_circuits"]
        items = raw["items"]
        assert len(qpy) == len(items) == panel["n_items"] == n
        assert len({row["item_id"] for row in qpy}) == n
        assert {row["item_id"] for row in qpy} == {row["item_id"] for row in items}
        assert {row["qpy_path"] for row in qpy} == {
            file.relative_to(folder).as_posix() for file in folder.glob("transpiled/*.qpy")
        }
        assert all(digest(folder / row["qpy_path"]) == row["qpy_sha256"] for row in qpy)
        assert all(sum(row["raw_counts"].values()) == result["shots"] for row in items)
        budget.append(panel)
        print(folder.name, *key, "records/QPY verified:", n)
    assert len(budget) == 4 and sum(row["n_items"] for row in budget) >= 4

if sys.argv[1] == "tables":
    out = Path(".git/q012")
    out.mkdir(exist_ok=True)
    subprocess.run([sys.executable, "-m", "qnlp_ptbr.hardware.report", "--figure-out",
                    str(out / "hardware.svg"), "--report-out", str(out / "hardware.md")], check=True)
    expected = table_lines(Path("docs/hardware_v3_report.md").read_text(encoding="utf-8"))
    actual = table_lines((out / "hardware.md").read_text(encoding="utf-8"))
    assert actual == expected
    print("Hardware v2/v3 report: identical table lines:", len(actual))

    listing = [("v1", "2026-12-15-hardware"), ("v2", "hw-v2"),
               ("v3", "hw-v3-ibm_fez"), ("v3", "hw-v3-ibm_kingston")]
    grid = []
    circuits = seconds = 0
    ru = Decimal(0)
    def usage(amount):
        return f"{amount:.2f}".replace(".", ",")
    for label, name in listing:
        m = read(Path("hardware/runs") / name / "ibm_job_metadata.json")
        grid.append(f"| {label} | \x60{m['backend']}\x60 | \x60{m['job_id']}\x60 | {m['n_items']} | "
                    f"{m['qpu_seconds']} s | {usage(m['usage_ru'])} RU | "
                    f"{m['total_seconds']} s ({m['pending_seconds']} s) |")
        circuits += m["n_items"]
        seconds += m["qpu_seconds"]
        ru += Decimal(str(m["usage_ru"]))
    grid.append(f"| **Total** | — | — | **{circuits}** | **{seconds} s** | **{usage(ru)} RU** | — |")
    published = table_lines(Path("docs/avaliacao.md").read_text(encoding="utf-8"))[2:]
    assert grid == published
    print("QPU usage table: identical data lines:", len(grid), "totals:", circuits, seconds, usage(ru))
    print(*grid, sep="\n")

if sys.argv[1] == "figures":
    text = Path("README.md").read_text(encoding="utf-8")
    images = re.findall(r"(?m)^!\[([^\]]+)\]\(([^)]+)\)\n\n\*([^\n]+?)\*", text)
    for alt, target, caption in images:
        assert alt.strip() and caption.strip()
        assert ElementTree.parse(target).getroot().tag.endswith("}svg")
        print(target, "alt + caption + valid SVG")
    assert {Path(target).name for _, target, _ in images} >= {
        "fig1_par_exemplo.svg", "fig2_diagrama_circuito.svg", "fig3_resultados.svg"
    }
```

### sabotage.py

```python
from pathlib import Path
import hashlib
import json
import subprocess

p = Path("results/base/quantum_exact-standard-seed0.json")
original = p.read_bytes()
corrupt = json.loads(original)
before = corrupt["metricas_globais"]["balanced_accuracy"]
corrupt["metricas_globais"]["balanced_accuracy"] = 0.875
cmd = ["uv", "run", "--no-sync", "qnlp", "report", "--check"]
try:
    p.write_text(json.dumps(corrupt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Sabotagem {p}: {before} -> 0.875", flush=True)
    failed = subprocess.run(cmd).returncode
    print("Exit sabotado:", failed, flush=True)
    assert failed == 1
finally:
    p.write_bytes(original)
assert hashlib.sha256(p.read_bytes()).digest() == hashlib.sha256(original).digest()
print("Bytes restaurados e SHA-256 conferido.", flush=True)
subprocess.run(cmd, check=True)
assert not subprocess.check_output(["git", "status", "--porcelain"]).strip()
print("Árvore restaurada e limpa.")
```

### Auditoria do histórico

```powershell
@'
import collections
import os
import re
import subprocess
import sys

root = sys.argv[1]
def git(*args, **kwargs):
    return subprocess.check_output(["git", "-C", root, *args], **kwargs)

patterns = {
    "hf": rb"(?<![A-Za-z0-9_])hf_[A-Za-z0-9]{20,}\b",
    "github": rb"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b",
    "private-key": rb"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----",
    "aws": rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "other-token-formats": rb"\b(?:AIza[0-9A-Za-z_-]{35}|xox[baprs]-[0-9A-Za-z-]{15,}|sk-(?:proj-)?[0-9A-Za-z_-]{30,})\b",
    "jwt": rb"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{12,}\b",
    "ibm-literal": rb"""(?i)\b(?:QISKIT_IBM_TOKEN|QISKIT_IBM_API_KEY|IBM_CLOUD_API_KEY|IBM_API_KEY|IBM_QUANTUM_TOKEN|IBM_TOKEN)\b["']?\s*[:=]\s*["']?([A-Za-z0-9_-]{20,})\b""",
    "generic-literal": rb"""(?i)\b(?:api[_-]?key|access[_-]?token|client[_-]?secret|password|secret[_-]?key)\b["']?\s*[:=]\s*["']([A-Za-z0-9_./+=-]{24,})["']""",
}
agent = re.compile(rb"(?im)(?:\b(?:co-authored-by|generated-by|assisted-by|written-by|authored-by)\s*:|\b(?:generated|authored|written|assisted|co-authored)\s+(?:by|with)\s+(?:openai|chatgpt|codex|claude|anthropic|copilot|gemini|agent|agy)\b)")
expected = b"Anthony Oliveira <staffetoxic@gmail.com>"
token = os.environ.get("QISKIT_IBM_TOKEN", "").strip().encode()
objects = git("cat-file", "--batch-all-objects", "--batch-check=%(objectname) %(objecttype)").splitlines()
refs = set(git("rev-list", "--all", "--reflog").splitlines())
identities = collections.Counter()
counts = collections.Counter()
findings = []
with subprocess.Popen(["git", "-C", root, "cat-file", "--batch"],
                      stdin=subprocess.PIPE, stdout=subprocess.PIPE) as batch:
    for row in objects:
        oid, kind = row.split()
        batch.stdin.write(oid + b"\n")
        batch.stdin.flush()
        actual, actual_kind, size = batch.stdout.readline().split()
        assert (actual, actual_kind) == (oid, kind)
        data = batch.stdout.read(int(size))
        assert batch.stdout.read(1) == b"\n"
        counts[kind.decode()] += 1
        for name, pattern in patterns.items():
            if re.search(pattern, data):
                findings.append((oid.decode(), name))
        if len(token) >= 12 and token in data:
            findings.append((oid.decode(), "ibm-env-exact"))
        if kind == b"commit":
            identities_at_commit = re.findall(rb"(?m)^(author|committer) (.+>) \d+ [+-]\d{4}$", data.split(b"\n\n", 1)[0])
            if identities_at_commit != [(b"author", expected), (b"committer", expected)]:
                findings.append((oid.decode(), "identity"))
            identities.update(f"{role.decode()}: {person.decode()}" for role, person in identities_at_commit)
            if agent.search(data.split(b"\n\n", 1)[1]):
                findings.append((oid.decode(), "commit-attribution"))
    batch.stdin.close()
    assert batch.wait() == 0
print("objects", dict(sorted(counts.items())), "refs_or_reflogs_commits", len(refs))
print("identities", dict(identities))
print("IBM exact comparison:", "performed" if len(token) >= 12 else "environment absent")
print("findings (object, rule only):", findings)
raise SystemExit(bool(findings))
'@ | python - 'C:/Users/User/Documents/GitHub/qnlp-ptbr-wt-Q012'
```

### Auditoria dos links

```powershell
@'
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from markdown_it import MarkdownIt

root = Path(sys.argv[1]).resolve()
md = MarkdownIt("commonmark")
paths = [root / "README.md", *sorted((root / "docs").rglob("*.md"))]
counts = Counter()
broken = []

class HTMLLinks(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.ids.add(attrs["name"])
        key = {"a": "href", "img": "src"}.get(tag)
        if key and attrs.get(key):
            self.links.append((tag == "img", attrs[key]))

def scan(path):
    parsed = md.parse(path.read_text(encoding="utf-8"))
    html = HTMLLinks()
    headings = Counter()
    anchors = set()
    for idx, node in enumerate(parsed):
        if node.type == "heading_open":
            title = "".join(child.content for child in parsed[idx + 1].children
                            if child.type in ("text", "code_inline"))
            slug = re.sub(r"[^\w\s-]", "", title.lower()).replace(" ", "-")
            serial = headings[slug]
            anchors.add(f"{slug}-{serial}" if serial else slug)
            headings[slug] += 1
    for node in parsed:
        for token in [node, *(node.children or [])]:
            if token.type in ("html_block", "html_inline"):
                html.feed(token.content)
            if token.type in ("link_open", "image"):
                image = token.type == "image"
                yield image, token.attrGet("src" if image else "href")
    yield from html.links
    yield None, anchors | html.ids

for document in paths:
    for image, url in scan(document):
        if image is None:
            continue
        parts = urlsplit(url)
        if parts.scheme or parts.netloc:
            counts["external_ignored"] += 1
            continue
        counts["relative_images" if image else "relative_links"] += 1
        local = unquote(parts.path)
        dest = (document.parent / local).resolve() if local else document
        error = None
        if not dest.is_relative_to(root) or not dest.exists() or (image and not dest.is_file()):
            error = "missing"
        elif dest.suffix == ".md" and parts.fragment:
            anchors = list(scan(dest))[-1][1]
            if unquote(parts.fragment) not in anchors:
                error = "anchor"
        elif image and dest.suffix == ".svg":
            try:
                if not ElementTree.parse(dest).getroot().tag.endswith("}svg"):
                    error = "SVG root"
            except ElementTree.ParseError:
                error = "malformed SVG"
        if error:
            broken.append((document.relative_to(root).as_posix(), url, error))
print("Markdown files:", len(paths), "counts:", dict(counts))
for failure in broken:
    print("BROKEN", *failure)
print("broken:", len(broken))
raise SystemExit(bool(broken))
'@ | .venv/Scripts/python.exe - 'C:/Users/User/Documents/GitHub/qnlp-ptbr-wt-Q012'
```
