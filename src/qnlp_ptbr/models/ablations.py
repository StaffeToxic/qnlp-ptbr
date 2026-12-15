"""Structural ablations (scrambled wiring, order-ignored) and holdout evaluation (US3 / Q008)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
import hashlib
import random
from typing import Any, Literal

import numpy as np
from lambeq import AtomicType, IQPAnsatz, PytorchQuantumModel
from lambeq.backend.grammar import Cup, Diagram as GrammarDiagram, Id, Spider, Ty, Word
import torch

from qnlp_ptbr.circuits import (
    CircuitConfig,
    CircuitExclusion,
    CircuitRecord,
    diagram_to_circuit,
    measure_circuit,
)
from qnlp_ptbr.dataset.generate import DatasetItem
from qnlp_ptbr.dataset.splits import (
    DatasetSplit,
    family_holdout_split,
    lexical_holdout_split,
    standard_split,
)
from qnlp_ptbr.evaluate import (
    balanced_accuracy,
    pair_accuracy,
    paired_bootstrap_diff,
)
from qnlp_ptbr.grammar import (
    Lexicon,
    ParseRejection,
    ParseResult,
    ParsedToken,
    parse_sentence,
)
from qnlp_ptbr.models.quantum import (
    QuantumEvaluation,
    QuantumTrainConfig,
    TrainedQuantumModel,
    _binary_ce_from_probs,
    _bind_circuit,
    _exact_survival_rate,
    _model_symbol_map,
    _seed_everything,
    build_result_payload,
    evaluate_quantum_exact,
    train_quantum_model,
)

AblationKind = Literal["scrambled_structure", "order_ignored"]


@dataclass(frozen=True)
class AblationSuiteOutput:
    """Structured results of full model vs. ablations on a single split."""

    split_name: str
    split_metadata: dict[str, Any]
    results: dict[str, dict[str, Any]]
    paired_diffs: dict[str, dict[str, Any]]


def _sentence_seed(base_seed: int, sentence: str) -> int:
    digest = hashlib.sha256(f"{base_seed}:{sentence}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big")


def _np_subdiagram(
    noun_tok: ParsedToken,
    adj_tok: ParsedToken | None,
    lexicon: Lexicon,
) -> GrammarDiagram:
    """Build a lambeq pregroup subdiagram for N or N ADJ reducing to n."""
    n = AtomicType.NOUN
    noun_box = Word(noun_tok.surface, lexicon.type_for(noun_tok.entry.category))
    if adj_tok is None:
        return noun_box
    adj_box = Word(adj_tok.surface, lexicon.type_for(adj_tok.entry.category))
    return (noun_box @ adj_box) >> (Cup(n, n.r) @ Id(n))


def scramble_diagram(
    parse: ParseResult,
    lexicon: Lexicon,
    *,
    seed: int = 42,
    force_different: bool = False,
) -> GrammarDiagram:
    """Build a pregroup diagram with identical Word boxes/types but permuted noun-slot wiring.

    Keeping the exact same Word boxes and pregroup types guarantees that the resulting
    IQPAnsatz circuit has the exact same parameter symbols (`free_symbols`), while
    permuting which noun phrase wires into subject, object, and (optional) locative slots
    destroys grammatical role structure.
    """
    n: Ty = AtomicType.NOUN
    s: Ty = AtomicType.SENTENCE
    by_role: dict[str, ParsedToken] = {tok.role: tok for tok in parse.tokens}

    # Collect noun phrases in canonical role order: [sujeito, (objeto), (locativo)]
    slot_names: list[str] = ["sujeito"]
    np_diags: list[GrammarDiagram] = [
        _np_subdiagram(by_role["sujeito"], by_role.get("adjetivo_sujeito"), lexicon)
    ]
    if "objeto" in by_role:
        slot_names.append("objeto")
        np_diags.append(
            _np_subdiagram(by_role["objeto"], by_role.get("adjetivo_objeto"), lexicon)
        )
    if "locativo" in by_role:
        slot_names.append("locativo")
        np_diags.append(
            _np_subdiagram(
                by_role["locativo"], by_role.get("adjetivo_locativo"), lexicon
            )
        )

    k = len(np_diags)
    rng = random.Random(_sentence_seed(seed, parse.sentence))
    perm = list(range(k))
    if k >= 2:
        if force_different:
            # Deterministic non-identity cyclic shift (derangement)
            shift = 1 + (rng.randrange(k - 1) if k > 2 else 0)
            perm = [(i + shift) % k for i in range(k)]
        else:
            rng.shuffle(perm)

    permuted_slots: dict[str, GrammarDiagram] = {
        slot_names[i]: np_diags[perm[i]] for i in range(k)
    }

    subj_diag = permuted_slots["sujeito"]
    verb_tok = by_role["verbo"]
    verb_box = Word(verb_tok.surface, lexicon.type_for(verb_tok.entry.category))
    obj_diag = permuted_slots.get("objeto")

    if "negacao" in by_role:
        neg_tok = by_role["negacao"]
        neg_box = Word(neg_tok.surface, lexicon.type_for(neg_tok.entry.category))
        if obj_diag is not None:
            core = (
                (subj_diag @ neg_box @ verb_box @ obj_diag)
                >> (Cup(n, n.r) @ Id(s @ s.l) @ Cup(n, n.r) @ Id(s) @ Cup(n.l, n))
                >> (Id(s) @ Cup(s.l, s))
            )
        else:
            core = (
                (subj_diag @ neg_box @ verb_box)
                >> (Cup(n, n.r) @ Id(s @ s.l) @ Cup(n, n.r) @ Id(s))
                >> (Id(s) @ Cup(s.l, s))
            )
    else:
        if obj_diag is not None:
            core = (subj_diag @ verb_box @ obj_diag) >> (
                Cup(n, n.r) @ Id(s) @ Cup(n.l, n)
            )
        else:
            core = (subj_diag @ verb_box) >> (Cup(n, n.r) @ Id(s))

    if "preposicao" in by_role and "locativo" in permuted_slots:
        prep_tok = by_role["preposicao"]
        prep_box = Word(prep_tok.surface, lexicon.type_for(prep_tok.entry.category))
        loc_diag = permuted_slots["locativo"]
        diagram = (core @ prep_box @ loc_diag) >> (
            Cup(s, s.r) @ Id(s) @ Cup(n.l, n)
        )
    else:
        diagram = core

    if diagram.cod != s:
        raise ValueError(
            f"Scrambled diagram for {parse.sentence!r} reduced to {diagram.cod}, expected {s}."
        )
    return diagram


def build_order_ignored_diagram(parse: ParseResult) -> GrammarDiagram:
    """Build a strictly commutative (order-invariant) Spider bag-of-words diagram."""
    s: Ty = AtomicType.SENTENCE
    word_boxes = [Word(tok.surface, s) for tok in parse.tokens]
    if len(word_boxes) == 1:
        return word_boxes[0]
    ten = word_boxes[0]
    for box in word_boxes[1:]:
        ten = ten @ box
    return ten >> Spider(s, len(word_boxes), 1)


def compile_ablated_sentence(
    sentence: str,
    lexicon: Lexicon,
    *,
    ablation: AblationKind,
    config: CircuitConfig | None = None,
    seed: int = 42,
    force_different: bool = False,
) -> CircuitRecord | CircuitExclusion:
    """Parse a sentence and compile it under the specified structural ablation."""
    cfg = config or CircuitConfig()
    parsed = parse_sentence(sentence, lexicon)
    if isinstance(parsed, ParseRejection):
        return CircuitExclusion(
            sentence=sentence,
            construction=None,
            code=f"gramatica:{parsed.code}",
            n_qubits=None,
            max_qubits=cfg.max_qubits,
            reason=parsed.reason,
        )

    if ablation == "scrambled_structure":
        diagram = scramble_diagram(
            parsed, lexicon, seed=seed, force_different=force_different
        )
        rewritten, circuit = diagram_to_circuit(diagram, cfg)
    elif ablation == "order_ignored":
        diagram = build_order_ignored_diagram(parsed)
        rewritten = diagram
        ansatz = IQPAnsatz(
            {AtomicType.SENTENCE: cfg.n_qubits_s},
            n_layers=cfg.n_layers,
            n_single_qubit_params=cfg.n_single_qubit_params,
        )
        circuit = ansatz(rewritten)
    else:
        raise ValueError(f"Unknown ablation kind: {ablation!r}")

    metrics = measure_circuit(circuit)
    if cfg.max_qubits is not None and metrics.n_qubits > cfg.max_qubits:
        return CircuitExclusion(
            sentence=parsed.sentence,
            construction=parsed.construction,
            code="orcamento-qubits",
            n_qubits=metrics.n_qubits,
            max_qubits=cfg.max_qubits,
            reason=(
                f"Circuito ablado ({ablation}) da construção '{parsed.construction}' "
                f"usa {metrics.n_qubits} qubits, acima de max_qubits={cfg.max_qubits}."
            ),
        )

    return CircuitRecord(
        sentence=parsed.sentence,
        parse=parsed,
        diagram=diagram,
        rewritten_diagram=rewritten,
        circuit=circuit,
        metrics=metrics,
    )


def _compile_ablated_items(
    items: Sequence[DatasetItem],
    lexicon: Lexicon,
    circuit_cfg: CircuitConfig,
    *,
    ablation: AblationKind,
    seed: int,
) -> tuple[list[tuple[DatasetItem, CircuitRecord]], int, dict[str, dict[str, int]]]:
    paired: list[tuple[DatasetItem, CircuitRecord]] = []
    excluded = 0
    by_construction: dict[str, list[int]] = defaultdict(list)

    for item in items:
        outcome = compile_ablated_sentence(
            item.frase,
            lexicon,
            ablation=ablation,
            config=circuit_cfg,
            seed=seed,
            force_different=False,
        )
        if isinstance(outcome, CircuitRecord):
            paired.append((item, outcome))
            by_construction[outcome.construction].append(outcome.n_qubits)
        else:
            excluded += 1

    summary = {
        fam: {"min_qubits": min(vals), "max_qubits": max(vals), "count": len(vals)}
        for fam, vals in sorted(by_construction.items())
    }
    return paired, excluded, summary


def train_ablated_quantum_model(
    train_items: Sequence[DatasetItem],
    val_items: Sequence[DatasetItem],
    lexicon: Lexicon,
    *,
    ablation: AblationKind,
    config: QuantumTrainConfig | None = None,
    extra_items_for_symbols: Sequence[DatasetItem] = (),
) -> TrainedQuantumModel:
    """Train a PytorchQuantumModel on circuits generated under an ablation."""
    cfg = config or QuantumTrainConfig()
    _seed_everything(cfg.seed)

    circuit_cfg = cfg.to_circuit_config()
    train_pairs, excluded_train, qubits_summary = _compile_ablated_items(
        train_items, lexicon, circuit_cfg, ablation=ablation, seed=cfg.seed
    )
    if not train_pairs:
        raise ValueError(
            f"Nenhum item de treino coube no orçamento max_qubits={cfg.max_qubits} ({ablation})."
        )

    val_pairs, _, _ = (
        _compile_ablated_items(
            val_items, lexicon, circuit_cfg, ablation=ablation, seed=cfg.seed
        )
        if val_items
        else ([], 0, {})
    )
    extra_pairs, _, _ = (
        _compile_ablated_items(
            extra_items_for_symbols,
            lexicon,
            circuit_cfg,
            ablation=ablation,
            seed=cfg.seed,
        )
        if extra_items_for_symbols
        else ([], 0, {})
    )

    all_circuits = (
        [rec.circuit for _, rec in train_pairs]
        + [rec.circuit for _, rec in val_pairs]
        + [rec.circuit for _, rec in extra_pairs]
    )

    _seed_everything(cfg.seed)
    model = PytorchQuantumModel.from_diagrams(all_circuits)
    model.initialise_weights()

    optimizer = torch.optim.Adam(model.parameters(), lr=cfg.lr)
    rng = random.Random(cfg.seed)

    train_circuits = [rec.circuit for _, rec in train_pairs]
    train_labels = [float(item.rotulo) for item, _ in train_pairs]
    val_circuits = [rec.circuit for _, rec in val_pairs]
    val_labels = torch.tensor(
        [float(item.rotulo) for item, _ in val_pairs], dtype=torch.float64
    )

    train_losses: list[float] = []
    val_losses: list[float] = []
    best_val_loss = float("inf")
    best_state: dict[str, torch.Tensor] | None = None

    indices = list(range(len(train_circuits)))
    for _epoch in range(cfg.epochs):
        model.train()
        rng.shuffle(indices)
        epoch_loss = 0.0
        n_batches = 0

        for start in range(0, len(indices), cfg.batch_size):
            batch_idx = indices[start : start + cfg.batch_size]
            batch_circuits = [train_circuits[i] for i in batch_idx]
            batch_y = torch.tensor(
                [train_labels[i] for i in batch_idx], dtype=torch.float64
            )

            optimizer.zero_grad()
            probs = model(batch_circuits)
            loss = _binary_ce_from_probs(probs, batch_y)
            loss.backward()
            optimizer.step()

            epoch_loss += float(loss.detach().item())
            n_batches += 1

        train_losses.append(epoch_loss / max(1, n_batches))

        if val_circuits:
            model.eval()
            with torch.no_grad():
                v_probs = model(val_circuits)
                v_loss = float(_binary_ce_from_probs(v_probs, val_labels).item())
            val_losses.append(v_loss)
            if v_loss < best_val_loss:
                best_val_loss = v_loss
                best_state = {
                    k: v.detach().clone() for k, v in model.state_dict().items()
                }

    if best_state is not None:
        model.load_state_dict(best_state)

    model.eval()
    with torch.no_grad():
        tr_probs = model(train_circuits)
        tr_y_t = torch.tensor(train_labels, dtype=torch.float64)
        final_tr_loss = float(_binary_ce_from_probs(tr_probs, tr_y_t).item())
        tr_p1 = tr_probs[:, 1].detach().cpu().numpy()
        tr_preds = [1 if float(p) >= 0.5 else 0 for p in tr_p1]
        tr_bacc = balanced_accuracy([int(y) for y in train_labels], tr_preds)

    n_params = sum(p.numel() for p in model.parameters())
    return TrainedQuantumModel(
        model=model,
        config=cfg,
        train_losses=train_losses,
        val_losses=val_losses,
        n_params=int(n_params),
        qubits_by_construction=qubits_summary,
        excluded_train=excluded_train,
        train_balanced_accuracy=float(tr_bacc),
        final_train_loss=final_tr_loss,
    )


def evaluate_ablated_quantum_exact(
    trained: TrainedQuantumModel,
    items: Sequence[DatasetItem],
    lexicon: Lexicon,
    *,
    ablation: AblationKind,
) -> QuantumEvaluation:
    """Evaluate a trained ablated quantum model on the exact simulator."""
    circuit_cfg = trained.config.to_circuit_config()
    pairs, excluded_count, _ = _compile_ablated_items(
        items, lexicon, circuit_cfg, ablation=ablation, seed=trained.config.seed
    )
    if not pairs:
        raise ValueError(
            f"Nenhum item de avaliação coube no orçamento max_qubits={trained.config.max_qubits}."
        )

    circuits = [rec.circuit for _, rec in pairs]
    symbol_map = _model_symbol_map(trained.model)

    trained.model.eval()
    with torch.no_grad():
        probs_tensor = trained.model(circuits).detach().cpu().numpy()

    y_true: list[int] = []
    y_pred: list[int] = []
    y_prob: list[float] = []
    par_ids: list[str] = []
    families: list[str] = []
    surv_by_family: dict[str, list[float]] = defaultdict(list)
    all_surv: list[float] = []

    for (item, rec), row in zip(pairs, probs_tensor, strict=True):
        p1 = float(np.clip(row[1], 0.0, 1.0))
        y_true.append(int(item.rotulo))
        y_prob.append(p1)
        y_pred.append(1 if p1 >= 0.5 else 0)
        par_ids.append(item.par_id)
        families.append(item.familia)

        bound_c = _bind_circuit(rec.circuit, symbol_map)
        rate = _exact_survival_rate(bound_c)
        all_surv.append(rate)
        surv_by_family[item.familia].append(rate)

    ps_by_family = {
        fam: float(np.mean(vals)) for fam, vals in sorted(surv_by_family.items())
    }
    return QuantumEvaluation(
        y_true=y_true,
        y_pred=y_pred,
        y_prob=y_prob,
        par_ids=par_ids,
        families=families,
        origem="exato",
        backend=f"lambeq-pytorch-exact-{ablation}",
        shots=None,
        post_selection_rate=float(np.mean(all_surv)),
        post_selection_by_family=ps_by_family,
        inconclusive_count=0,
        excluded_count=excluded_count,
    )


def compare_model_vs_ablation(
    full_eval: QuantumEvaluation,
    ablation_eval: QuantumEvaluation,
    *,
    ablation_name: str,
    n_resamples: int = 5000,
    confidence: float = 0.95,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute paired block-bootstrap differences (full - ablation) on identical test items."""
    if full_eval.y_true != ablation_eval.y_true or full_eval.par_ids != ablation_eval.par_ids:
        raise ValueError(
            "Paired comparison requires identical y_true and par_ids ordering."
        )

    diff_bacc = paired_bootstrap_diff(
        full_eval.y_true,
        full_eval.y_pred,
        ablation_eval.y_pred,
        full_eval.par_ids,
        metric_fn=balanced_accuracy,
        n_resamples=n_resamples,
        confidence=confidence,
        seed=seed,
    )
    diff_pair = paired_bootstrap_diff(
        full_eval.y_true,
        full_eval.y_pred,
        ablation_eval.y_pred,
        full_eval.par_ids,
        metric_fn=pair_accuracy,
        n_resamples=n_resamples,
        confidence=confidence,
        seed=seed,
    )
    return {
        "model_a": "quantum_exact",
        "model_b": ablation_name,
        "balanced_accuracy_diff": diff_bacc.to_dict(),
        "pair_accuracy_diff": diff_pair.to_dict(),
    }


def build_split_by_name(
    items: list[DatasetItem],
    split_name: str,
    *,
    seed: int = 42,
    held_out_families: Sequence[str] = ("adjetivo+negacao", "locativo+negacao"),
    held_out_words: Sequence[str] = ("engenheiro", "engenheira", "robô"),
) -> DatasetSplit:
    """Create one of the 3 D5 splits by name."""
    if split_name == "standard":
        return standard_split(items, seed=seed)
    if split_name == "family_holdout":
        return family_holdout_split(
            items, held_out_families=frozenset(held_out_families), seed=seed
        )
    if split_name == "lexical_holdout":
        return lexical_holdout_split(
            items, held_out_words=frozenset(held_out_words), seed=seed
        )
    raise ValueError(f"Unknown split name: {split_name!r}")


def run_ablation_suite(
    split: DatasetSplit,
    lexicon: Lexicon,
    *,
    experiment: str = "ablations",
    config: QuantumTrainConfig | None = None,
    bootstrap_resamples: int = 5000,
    bootstrap_confidence: float = 0.95,
) -> AblationSuiteOutput:
    """Train and evaluate full quantum model + both ablations on a split with paired bootstrap."""
    cfg = config or QuantumTrainConfig()

    # Pass test items to symbol registration so OOV words in lexical_holdout
    # receive untrained random-initialised parameters (reported with OOV rate).
    full_trained = train_quantum_model(
        split.train,
        split.val,
        lexicon,
        cfg,
        extra_items_for_symbols=split.test,
    )
    full_eval = evaluate_quantum_exact(full_trained, split.test, lexicon)

    common_meta: dict[str, Any] = {
        "split_metadata": dict(split.metadata),
    }
    if "oov_item_rate" in split.metadata:
        common_meta["oov_item_rate"] = float(split.metadata["oov_item_rate"])
        common_meta["oov_token_rate"] = float(split.metadata["oov_token_rate"])
        common_meta["oov_vocab"] = list(split.metadata.get("oov_vocab", []))
        common_meta["oov_strategy"] = "untrained_initial_weights"

    results: dict[str, dict[str, Any]] = {
        "quantum_exact": build_result_payload(
            full_eval,
            experiment=experiment,
            modelo="quantum_exact",
            split_name=split.name,
            seed=cfg.seed,
            bootstrap_resamples=bootstrap_resamples,
            bootstrap_confidence=bootstrap_confidence,
            extra_metadata={
                **common_meta,
                "n_params": full_trained.n_params,
                "train_balanced_accuracy": full_trained.train_balanced_accuracy,
                "train_loss": full_trained.final_train_loss,
            },
        )
    }
    paired_diffs: dict[str, dict[str, Any]] = {}

    for ablation in ("scrambled_structure", "order_ignored"):
        ablation_model_name = f"ablation_{ablation}"
        ab_trained = train_ablated_quantum_model(
            split.train,
            split.val,
            lexicon,
            ablation=ablation,
            config=cfg,
            extra_items_for_symbols=split.test,
        )
        ab_eval = evaluate_ablated_quantum_exact(
            ab_trained, split.test, lexicon, ablation=ablation
        )
        results[ablation_model_name] = build_result_payload(
            ab_eval,
            experiment=experiment,
            modelo=ablation_model_name,
            split_name=split.name,
            seed=cfg.seed,
            bootstrap_resamples=bootstrap_resamples,
            bootstrap_confidence=bootstrap_confidence,
            extra_metadata={
                **common_meta,
                "ablation": ablation,
                "n_params": ab_trained.n_params,
                "train_balanced_accuracy": ab_trained.train_balanced_accuracy,
                "train_loss": ab_trained.final_train_loss,
            },
        )
        paired_diffs[ablation_model_name] = compare_model_vs_ablation(
            full_eval,
            ab_eval,
            ablation_name=ablation_model_name,
            n_resamples=bootstrap_resamples,
            confidence=bootstrap_confidence,
            seed=cfg.seed,
        )

    return AblationSuiteOutput(
        split_name=split.name,
        split_metadata=dict(split.metadata),
        results=results,
        paired_diffs=paired_diffs,
    )
