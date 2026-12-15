"""Contrastive dataset generation, anti-shortcut checks, and splitting (research D4-D5)."""

from qnlp_ptbr.dataset.checks import CheckViolation, run_dataset_checks
from qnlp_ptbr.dataset.generate import (
    DatasetItem,
    WorldFact,
    default_dataset_path,
    default_world_path,
    generate_dataset,
    load_dataset,
    load_world,
    save_dataset,
)
from qnlp_ptbr.dataset.splits import (
    DatasetSplit,
    family_holdout_split,
    lexical_holdout_split,
    split_report,
    standard_split,
)

__all__ = [
    "CheckViolation",
    "DatasetItem",
    "DatasetSplit",
    "WorldFact",
    "default_dataset_path",
    "default_world_path",
    "family_holdout_split",
    "generate_dataset",
    "lexical_holdout_split",
    "load_dataset",
    "load_world",
    "run_dataset_checks",
    "save_dataset",
    "split_report",
    "standard_split",
]
