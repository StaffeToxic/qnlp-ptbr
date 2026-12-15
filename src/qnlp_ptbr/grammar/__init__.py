"""Pregroup microgrammar for Brazilian Portuguese (research D3)."""

from qnlp_ptbr.grammar.lexicon import Lexicon, LexicalEntry, load_lexicon
from qnlp_ptbr.grammar.parser import (
    ParseRejection,
    ParseResult,
    ParsedToken,
    parse_sentence,
    to_diagram,
)
from qnlp_ptbr.grammar.types import (
    DEFAULT_CATEGORY_TYPES,
    format_pregroup_type,
    parse_pregroup_type,
)

__all__ = [
    "DEFAULT_CATEGORY_TYPES",
    "LexicalEntry",
    "Lexicon",
    "ParseRejection",
    "ParseResult",
    "ParsedToken",
    "format_pregroup_type",
    "load_lexicon",
    "parse_pregroup_type",
    "parse_sentence",
    "to_diagram",
]
