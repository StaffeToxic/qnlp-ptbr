"""Command-line interface for qnlp-ptbr."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path
import sys
from typing import Any

import yaml

from qnlp_ptbr import __version__


def _resolve_split(items: list[Any], split_cfg: dict[str, Any]) -> Any:
    from qnlp_ptbr.dataset import (
        family_holdout_split,
        lexical_holdout_split,
        standard_split,
    )

    kind = str(split_cfg.get("kind", "standard"))
    seed = int(split_cfg.get("seed", 42))
    if kind == "standard":
        return standard_split(
            items,
            train_ratio=float(split_cfg.get("train_ratio", 0.6)),
            val_ratio=float(split_cfg.get("val_ratio", 0.2)),
            seed=seed,
        )
    if kind == "family_holdout":
        held_out = split_cfg.get("held_out_families")
        kwargs: dict[str, Any] = {
            "val_ratio": float(split_cfg.get("val_ratio", 0.25)),
            "seed": seed,
        }
        if held_out is not None:
            kwargs["held_out_families"] = frozenset(str(f) for f in held_out)
        return family_holdout_split(items, **kwargs)
    if kind == "lexical_holdout":
        held_out_words = split_cfg.get("held_out_words")
        kwargs = {
            "val_ratio": float(split_cfg.get("val_ratio", 0.25)),
            "seed": seed,
        }
        if held_out_words is not None:
            kwargs["held_out_words"] = frozenset(str(w) for w in held_out_words)
        return lexical_holdout_split(items, **kwargs)
    raise ValueError(f"Unsupported split kind: {kind!r}")


def _run_experiment(
    config_path: Path,
    *,
    models_override: list[str] | None = None,
    seeds_override: list[int] | None = None,
    shots_override: int | None = None,
    out_dir_override: Path | None = None,
) -> list[Path]:
    from qnlp_ptbr.dataset import load_dataset
    from qnlp_ptbr.grammar import load_lexicon
    from qnlp_ptbr.models import (
        BASELINE_NAMES,
        QuantumTrainConfig,
        build_result_payload,
        evaluate_quantum_exact,
        evaluate_quantum_shots,
        run_baseline,
        train_quantum_model,
    )
    from qnlp_ptbr.results import result_path, write_result

    raw_cfg: dict[str, Any] = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw_cfg, dict):
        raise ValueError(f"Invalid experiment config YAML: {config_path}")

    experiment = str(raw_cfg.get("experiment", "base"))
    dataset_path = Path(raw_cfg.get("dataset", "data/dataset.jsonl"))
    lexicon_path = Path(raw_cfg.get("lexicon", "data/lexicon.yaml"))
    results_dir = out_dir_override or Path(raw_cfg.get("results_dir", "results"))

    items = load_dataset(dataset_path)
    lexicon = load_lexicon(lexicon_path)
    split = _resolve_split(items, dict(raw_cfg.get("split", {})))

    circ_cfg = dict(raw_cfg.get("circuit", {}))
    train_cfg = dict(raw_cfg.get("training", {}))
    boot_cfg = dict(raw_cfg.get("bootstrap", {}))

    epochs = int(train_cfg.get("epochs", 40))
    lr = float(train_cfg.get("lr", 0.1))
    baseline_lr = float(train_cfg.get("baseline_lr", 0.05))
    batch_size = int(train_cfg.get("batch_size", 16))
    shots = int(shots_override if shots_override is not None else train_cfg.get("shots", 1024))
    n_resamples = int(boot_cfg.get("n_resamples", 5000))
    confidence = float(boot_cfg.get("confidence", 0.95))

    models = models_override or [str(m) for m in raw_cfg.get("models", ["quantum_exact"])]
    seeds = seeds_override or [int(s) for s in raw_cfg.get("seeds", [42])]

    written: list[Path] = []
    for seed in seeds:
        trained_quantum = None
        if any(m in ("quantum_exact", "quantum_shots") for m in models):
            q_cfg = QuantumTrainConfig(
                n_qubits_n=int(circ_cfg.get("n_qubits_n", 1)),
                n_qubits_s=int(circ_cfg.get("n_qubits_s", 1)),
                n_layers=int(circ_cfg.get("n_layers", 1)),
                n_single_qubit_params=int(circ_cfg.get("n_single_qubit_params", 3)),
                max_qubits=int(circ_cfg.get("max_qubits", 10)),
                epochs=epochs,
                lr=lr,
                batch_size=batch_size,
                seed=seed,
            )
            trained_quantum = train_quantum_model(
                split.train,
                split.val,
                lexicon,
                q_cfg,
                extra_items_for_symbols=split.test,
            )

        for model_name in models:
            if model_name == "quantum_exact":
                assert trained_quantum is not None
                ev = evaluate_quantum_exact(trained_quantum, split.test, lexicon)
                extra = {
                    "n_params": trained_quantum.n_params,
                    "max_qubits": trained_quantum.config.max_qubits,
                    "n_layers": trained_quantum.config.n_layers,
                    "epochs": trained_quantum.config.epochs,
                    "train_balanced_accuracy": trained_quantum.train_balanced_accuracy,
                    "train_loss": trained_quantum.final_train_loss,
                }
            elif model_name == "quantum_shots":
                assert trained_quantum is not None
                ev = evaluate_quantum_shots(
                    trained_quantum, split.test, lexicon, shots=shots, seed=seed
                )
                extra = {
                    "n_params": trained_quantum.n_params,
                    "max_qubits": trained_quantum.config.max_qubits,
                    "n_layers": trained_quantum.config.n_layers,
                    "epochs": trained_quantum.config.epochs,
                    "train_balanced_accuracy": trained_quantum.train_balanced_accuracy,
                    "train_loss": trained_quantum.final_train_loss,
                }
            elif model_name in BASELINE_NAMES:
                ev = run_baseline(
                    model_name,
                    split.train,
                    split.val,
                    split.test,
                    lexicon=lexicon,
                    seed=seed,
                    epochs=epochs,
                    lr=baseline_lr,
                    batch_size=batch_size,
                )
                extra = {"n_params": ev.n_params}
            else:
                raise ValueError(f"Unknown model {model_name!r}")

            payload = build_result_payload(
                ev,
                experiment=experiment,
                modelo=model_name,
                split_name=split.name,
                seed=seed,
                bootstrap_resamples=n_resamples,
                bootstrap_confidence=confidence,
                extra_metadata=extra,
            )
            out_file = result_path(results_dir, experiment, model_name, split.name, seed)
            write_result(payload, out_file)
            written.append(out_file)
            bacc = payload["metricas_globais"]["balanced_accuracy"]
            pacc = payload["metricas_globais"]["pair_accuracy"]
            print(
                f"[{model_name} | split={split.name} | seed={seed} | origem={payload['origem']}] "
                f"bacc={bacc:.3f} pair={pacc:.3f} -> {out_file}"
            )

    return written


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="qnlp",
        description=(
            "Compositional quantum NLP (DisCoCat / lambeq) "
            "for Brazilian Portuguese."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command")
    parse_sub = subparsers.add_parser(
        "parse", help="Show the construction and pregroup type of each word."
    )
    parse_sub.add_argument("sentence", help='Portuguese sentence, e.g. "Ana ajuda Bia".')
    subparsers.add_parser("generate", help="Generate the contrastive dataset and splits.")

    for cmd_name, help_text in (
        ("train", "Train quantum and classical models and write validated result JSONs."),
        ("evaluate", "Evaluate trained models and baselines on the configured split."),
    ):
        sub = subparsers.add_parser(cmd_name, help=help_text)
        sub.add_argument(
            "--config",
            default="configs/base.yaml",
            help="Path to the experiment YAML config (default: configs/base.yaml).",
        )
        sub.add_argument(
            "--model",
            action="append",
            dest="models",
            help="Model name to run (repeatable; defaults to config models).",
        )
        sub.add_argument(
            "--seed",
            action="append",
            type=int,
            dest="seeds",
            help="Random seed to run (repeatable; defaults to config seeds).",
        )
        sub.add_argument(
            "--shots",
            type=int,
            default=None,
            help="Override shot count for shot-based quantum evaluation.",
        )
        sub.add_argument(
            "--out-dir",
            default=None,
            help="Override output directory for result JSON files.",
        )

    subparsers.add_parser("freeze", help="Freeze shallow circuits for hardware demonstration.")
    report_sub = subparsers.add_parser(
        "report",
        help="Generate figures (SVG) and update the README results block.",
    )
    report_sub.add_argument(
        "--check",
        action="store_true",
        help="Fail with exit code 1 if any generated figure or README block is outdated.",
    )
    report_sub.add_argument(
        "--results-dir",
        default="results",
        help="Directory containing validated result JSON files (default: results).",
    )
    report_sub.add_argument(
        "--figures-dir",
        default="docs/figures",
        help="Output directory for generated SVG figures (default: docs/figures).",
    )
    report_sub.add_argument(
        "--readme",
        default="README.md",
        help="Path to README.md to update between results markers (default: README.md).",
    )
    report_sub.add_argument(
        "--lexicon",
        default="data/lexicon.yaml",
        help="Path to lexicon YAML for concept figures (default: data/lexicon.yaml).",
    )
    report_sub.add_argument(
        "--detailed-results",
        default=None,
        help="Path to detailed per-seed Markdown table (default: <readme_dir>/docs/resultados.md).",
    )
    report_sub.add_argument(
        "--hardware-runs-dir",
        default=None,
        help="Directory containing hardware/runs/*/result.json (default: <readme_dir>/hardware/runs).",
    )
    report_sub.add_argument(
        "--hardware-job-figures",
        action="store_true",
        help="Gera somente as figuras offline dos jobs em <figures-dir>/hardware.",
    )
    report_sub.add_argument(
        "--allow-empty-results",
        action="store_true",
        help="Generate concept Figures 1-2 even when results_dir has no JSON files yet.",
    )

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Entry point for the `qnlp` CLI."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")

    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command is None:
        parser.print_help()
        return 0

    if args.command == "parse":
        from qnlp_ptbr.grammar import ParseRejection, load_lexicon, parse_sentence

        result = parse_sentence(args.sentence, load_lexicon())
        if isinstance(result, ParseRejection):
            print(f"{result.code}: {result.reason}", file=sys.stderr)
            return 1

        print(f"Construção: {result.construction}")
        for token in result.tokens:
            print(f"{token.surface}: {token.pregroup_type}")
        return 0

    if args.command in ("train", "evaluate"):
        _run_experiment(
            Path(args.config),
            models_override=args.models,
            seeds_override=args.seeds,
            shots_override=args.shots,
            out_dir_override=Path(args.out_dir) if args.out_dir else None,
        )
        return 0

    if args.command == "report":
        if args.hardware_job_figures:
            from qnlp_ptbr.hardware.job_figures import generate_job_figures

            runs = (Path(args.hardware_runs_dir) if args.hardware_runs_dir
                    else Path(args.readme).parent / "hardware" / "runs")
            try:
                files, outdated = generate_job_figures(
                    runs, Path(args.figures_dir) / "hardware", check=args.check,
                )
            except (OSError, ValueError, KeyError) as exc:
                print(f"Erro nas figuras de hardware: {exc}", file=sys.stderr)
                return 1
            if outdated:
                for path in outdated:
                    print(f"Figura ausente ou desatualizada: {path}", file=sys.stderr)
                return 1
            print(f"Figuras de hardware {'verificadas' if args.check else 'geradas'}: {len(files)}.")
            return 0

        from qnlp_ptbr.report import DirtyResultError, ReportError, generate_report
        from qnlp_ptbr.results import ResultValidationError

        try:
            summary = generate_report(
                results_dir=Path(args.results_dir),
                figures_dir=Path(args.figures_dir),
                readme_path=Path(args.readme),
                lexicon_path=Path(args.lexicon),
                detailed_results_path=Path(args.detailed_results) if args.detailed_results else None,
                hardware_runs_dir=Path(args.hardware_runs_dir) if args.hardware_runs_dir else None,
                check=bool(args.check),
                require_results=not bool(args.allow_empty_results),
            )
        except ResultValidationError as exc:
            print(f"Erro de validação de resultado: {exc}", file=sys.stderr)
            return 2
        except (DirtyResultError, ReportError) as exc:
            print(f"Erro ao gerar relatório: {exc}", file=sys.stderr)
            return 1

        if args.check:
            if summary.is_up_to_date:
                print(
                    f"Relatório atualizado ({len(summary.figures)} figura(s), "
                    f"{summary.n_results} resultado(s))."
                )
                return 0
            print("Relatório desatualizado. Arquivos divergentes ou ausentes:", file=sys.stderr)
            for path in summary.outdated:
                print(f"  - {path}", file=sys.stderr)
            return 1

        print(
            f"Relatório gerado: {len(summary.figures)} figura(s) SVG "
            f"({summary.n_results} resultado(s))."
        )
        return 0

    raise NotImplementedError(
        f"Subcommand '{args.command}' is not implemented yet."
    )


if __name__ == "__main__":
    raise SystemExit(main())
