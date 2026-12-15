"""Pregroup type definitions and parser for lambeq.backend.grammar."""

from __future__ import annotations

from lambeq import AtomicType
from lambeq.backend.grammar import Ty


ATOMIC_TYPE_MAP: dict[str, Ty] = {
    "n": AtomicType.NOUN,
    "s": AtomicType.SENTENCE,
}

DEFAULT_CATEGORY_TYPES: dict[str, str] = {
    "noun": "n",
    "transitive_verb": "n.r @ s @ n.l",
    "intransitive_verb": "n.r @ s",
    "negation": "n.r @ s @ s.l @ n",
    "adjective": "n.r @ n",
    "locative_prep": "s.r @ s @ n.l",
}


def parse_pregroup_type(spec: str) -> Ty:
    """Parse a pregroup type specification such as 'n.r @ s @ n.l' into a lambeq Ty."""
    if not spec or not spec.strip():
        raise ValueError("Pregroup type specification cannot be empty.")

    factors: list[Ty] = []
    for raw_factor in spec.split("@"):
        token = raw_factor.strip()
        if not token:
            raise ValueError(f"Empty factor in pregroup type specification: {spec!r}")
        parts = token.split(".")
        base_name = parts[0]
        if base_name not in ATOMIC_TYPE_MAP:
            raise ValueError(
                f"Unknown atomic type {base_name!r} in {spec!r}. "
                f"Allowed: {sorted(ATOMIC_TYPE_MAP)}"
            )
        ty = ATOMIC_TYPE_MAP[base_name]
        for adjoint in parts[1:]:
            if adjoint == "l":
                ty = ty.l
            elif adjoint == "r":
                ty = ty.r
            else:
                raise ValueError(
                    f"Invalid adjoint {adjoint!r} in {spec!r}. Expected 'l' or 'r'."
                )
        factors.append(ty)

    result = factors[0]
    for factor in factors[1:]:
        result = result @ factor
    return result


def format_pregroup_type(ty: Ty) -> str:
    """Format a lambeq Ty into canonical string form (e.g. 'n.r @ s @ n.l')."""
    return str(ty)
