"""Deterministic pregroup parser and diagram builder for Brazilian Portuguese."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Literal

from lambeq import AtomicType
from lambeq.backend.grammar import Cup, Diagram, Id, Ty, Word

from qnlp_ptbr.grammar.lexicon import Lexicon, LexicalEntry
from qnlp_ptbr.grammar.types import format_pregroup_type


RejectionCode = Literal["lexico", "concordancia", "ambigua", "fora-da-gramatica"]


@dataclass(frozen=True)
class ParsedToken:
    """Single analyzed token with its lexical entry, role, and pregroup type."""

    surface: str
    entry: LexicalEntry
    role: str
    pregroup_type: str


@dataclass(frozen=True)
class ParseResult:
    """Successful deterministic parse of a Brazilian Portuguese sentence."""

    sentence: str
    tokens: tuple[ParsedToken, ...]
    construction: str
    is_transitive: bool
    has_negation: bool
    has_adjective: bool
    has_locative: bool


@dataclass(frozen=True)
class ParseRejection:
    """Explicit rejection of an invalid, ungrammatical, or ambiguous sentence."""

    sentence: str
    code: RejectionCode
    reason: str


@dataclass(frozen=True)
class _CandidateParse:
    """Internal representation of a structurally valid candidate parse."""

    subj_noun: tuple[str, LexicalEntry]
    subj_adj: tuple[str, LexicalEntry] | None
    neg: tuple[str, LexicalEntry] | None
    verb: tuple[str, LexicalEntry]
    obj_noun: tuple[str, LexicalEntry] | None
    obj_adj: tuple[str, LexicalEntry] | None
    loc_prep: tuple[str, LexicalEntry] | None
    loc_noun: tuple[str, LexicalEntry] | None
    loc_adj: tuple[str, LexicalEntry] | None


def _features_compatible(a: str, b: str) -> bool:
    """Return True if two morphosyntactic feature values agree ('n' is neutral)."""
    return a == "n" or b == "n" or a == b


def _tokenize(sentence: str) -> list[str]:
    """Tokenize a short Portuguese sentence by whitespace, stripping outer punctuation."""
    cleaned = sentence.strip().rstrip(".!?").strip()
    if not cleaned:
        return []
    return cleaned.split()


def _parse_np(
    seq: list[tuple[str, LexicalEntry]], start: int
) -> list[tuple[tuple[str, LexicalEntry], tuple[str, LexicalEntry] | None, int]]:
    """Match a noun phrase: N or N ADJ starting at `start`."""
    results: list[
        tuple[tuple[str, LexicalEntry], tuple[str, LexicalEntry] | None, int]
    ] = []
    if start >= len(seq):
        return results
    noun_tok = seq[start]
    if noun_tok[1].category != "noun":
        return results
    # Option 1: bare noun
    results.append((noun_tok, None, start + 1))
    # Option 2: noun + post-nominal adjective
    if start + 1 < len(seq) and seq[start + 1][1].category == "adjective":
        results.append((noun_tok, seq[start + 1], start + 2))
    return results


def _match_structure(seq: list[tuple[str, LexicalEntry]]) -> list[_CandidateParse]:
    """Match all structural parses for a fixed lexical assignment sequence."""
    candidates: list[_CandidateParse] = []
    n_toks = len(seq)

    for subj_noun, subj_adj, pos in _parse_np(seq, 0):
        # Optional pre-verbal negation
        neg: tuple[str, LexicalEntry] | None = None
        if pos < n_toks and seq[pos][1].category == "negation":
            neg = seq[pos]
            pos += 1

        if pos >= n_toks:
            continue
        verb_tok = seq[pos]
        verb_cat = verb_tok[1].category
        pos_after_verb = pos + 1

        core_options: list[
            tuple[
                tuple[str, LexicalEntry] | None,
                tuple[str, LexicalEntry] | None,
                int,
            ]
        ] = []
        if verb_cat == "intransitive_verb":
            core_options.append((None, None, pos_after_verb))
        elif verb_cat == "transitive_verb":
            for obj_noun, obj_adj, pos_after_obj in _parse_np(seq, pos_after_verb):
                core_options.append((obj_noun, obj_adj, pos_after_obj))
        else:
            continue

        for obj_noun, obj_adj, pos_after_core in core_options:
            if pos_after_core == n_toks:
                candidates.append(
                    _CandidateParse(
                        subj_noun=subj_noun,
                        subj_adj=subj_adj,
                        neg=neg,
                        verb=verb_tok,
                        obj_noun=obj_noun,
                        obj_adj=obj_adj,
                        loc_prep=None,
                        loc_noun=None,
                        loc_adj=None,
                    )
                )
            elif (
                pos_after_core < n_toks
                and seq[pos_after_core][1].category == "locative_prep"
            ):
                prep_tok = seq[pos_after_core]
                for loc_noun, loc_adj, end_pos in _parse_np(seq, pos_after_core + 1):
                    if end_pos == n_toks:
                        candidates.append(
                            _CandidateParse(
                                subj_noun=subj_noun,
                                subj_adj=subj_adj,
                                neg=neg,
                                verb=verb_tok,
                                obj_noun=obj_noun,
                                obj_adj=obj_adj,
                                loc_prep=prep_tok,
                                loc_noun=loc_noun,
                                loc_adj=loc_adj,
                            )
                        )
    return candidates


def _check_agreement(cand: _CandidateParse) -> str | None:
    """Return an error reason if morphosyntactic agreement is violated, else None."""
    # Subject-verb number agreement
    subj_entry = cand.subj_noun[1]
    verb_entry = cand.verb[1]
    if not _features_compatible(subj_entry.number, verb_entry.number):
        return (
            f"Concordância de número sujeito-verbo violada: "
            f"'{cand.subj_noun[0]}' ({subj_entry.number}) com "
            f"'{cand.verb[0]}' ({verb_entry.number})."
        )

    # Noun-adjective gender and number agreement (subject, object, locative)
    for label, noun_pair, adj_pair in (
        ("sujeito", cand.subj_noun, cand.subj_adj),
        ("objeto", cand.obj_noun, cand.obj_adj),
        ("locativo", cand.loc_noun, cand.loc_adj),
    ):
        if noun_pair is None or adj_pair is None:
            continue
        n_ent = noun_pair[1]
        a_ent = adj_pair[1]
        if not _features_compatible(n_ent.gender, a_ent.gender):
            return (
                f"Concordância de gênero substantivo-adjetivo ({label}) violada: "
                f"'{noun_pair[0]}' ({n_ent.gender}) com '{adj_pair[0]}' ({a_ent.gender})."
            )
        if not _features_compatible(n_ent.number, a_ent.number):
            return (
                f"Concordância de número substantivo-adjetivo ({label}) violada: "
                f"'{noun_pair[0]}' ({n_ent.number}) com '{adj_pair[0]}' ({a_ent.number})."
            )

    # Locative preposition-noun gender and number agreement (e.g. na/no)
    if cand.loc_prep is not None and cand.loc_noun is not None:
        p_ent = cand.loc_prep[1]
        l_ent = cand.loc_noun[1]
        if not _features_compatible(p_ent.gender, l_ent.gender):
            return (
                f"Concordância de gênero preposição-locativo violada: "
                f"'{cand.loc_prep[0]}' ({p_ent.gender}) com "
                f"'{cand.loc_noun[0]}' ({l_ent.gender})."
            )
        if not _features_compatible(p_ent.number, l_ent.number):
            return (
                f"Concordância de número preposição-locativo violada: "
                f"'{cand.loc_prep[0]}' ({p_ent.number}) com "
                f"'{cand.loc_noun[0]}' ({l_ent.number})."
            )

    return None


def _classify_construction(cand: _CandidateParse) -> str:
    """Assign the construction family name to a valid candidate parse."""
    modifiers: list[str] = []
    if cand.subj_adj is not None or cand.obj_adj is not None or cand.loc_adj is not None:
        modifiers.append("adjetivo")
    if cand.loc_prep is not None:
        modifiers.append("locativo")
    if cand.neg is not None:
        modifiers.append("negacao")

    if not modifiers:
        return "svo" if cand.obj_noun is not None else "sv"
    if len(modifiers) == 1:
        return modifiers[0]
    return "+".join(sorted(modifiers))


def _materialize_parse(
    sentence: str, cand: _CandidateParse, lexicon: Lexicon
) -> ParseResult:
    """Convert an accepted internal candidate into a public ParseResult."""
    tokens: list[ParsedToken] = []

    def add(pair: tuple[str, LexicalEntry], role: str) -> None:
        surface, entry = pair
        ty_str = format_pregroup_type(lexicon.type_for(entry.category))
        tokens.append(
            ParsedToken(
                surface=surface,
                entry=entry,
                role=role,
                pregroup_type=ty_str,
            )
        )

    add(cand.subj_noun, "sujeito")
    if cand.subj_adj is not None:
        add(cand.subj_adj, "adjetivo_sujeito")
    if cand.neg is not None:
        add(cand.neg, "negacao")
    add(cand.verb, "verbo")
    if cand.obj_noun is not None:
        add(cand.obj_noun, "objeto")
    if cand.obj_adj is not None:
        add(cand.obj_adj, "adjetivo_objeto")
    if cand.loc_prep is not None:
        add(cand.loc_prep, "preposicao")
    if cand.loc_noun is not None:
        add(cand.loc_noun, "locativo")
    if cand.loc_adj is not None:
        add(cand.loc_adj, "adjetivo_locativo")

    has_adj = (
        cand.subj_adj is not None
        or cand.obj_adj is not None
        or cand.loc_adj is not None
    )
    return ParseResult(
        sentence=sentence,
        tokens=tuple(tokens),
        construction=_classify_construction(cand),
        is_transitive=cand.obj_noun is not None,
        has_negation=cand.neg is not None,
        has_adjective=has_adj,
        has_locative=cand.loc_prep is not None,
    )


def parse_sentence(
    sentence: str, lexicon: Lexicon
) -> ParseResult | ParseRejection:
    """Deterministically parse a Portuguese sentence or return a typed ParseRejection."""
    raw_tokens = _tokenize(sentence)
    if not raw_tokens:
        return ParseRejection(
            sentence=sentence,
            code="fora-da-gramatica",
            reason="Frase vazia não pertence à microgramática.",
        )

    # 1. Lexical lookup
    missing_words: list[str] = []
    options_per_token: list[list[tuple[str, LexicalEntry]]] = []
    for tok in raw_tokens:
        entries = lexicon.lookup(tok)
        if not entries:
            missing_words.append(tok)
        else:
            options_per_token.append([(tok, entry) for entry in entries])

    if missing_words:
        return ParseRejection(
            sentence=sentence,
            code="lexico",
            reason=f"Palavras ausentes do léxico: {', '.join(missing_words)}.",
        )

    # 2. Enumerate all structural parses across lexical assignments
    structural_candidates: list[_CandidateParse] = []
    for assignment in product(*options_per_token):
        structural_candidates.extend(_match_structure(list(assignment)))

    if not structural_candidates:
        return ParseRejection(
            sentence=sentence,
            code="fora-da-gramatica",
            reason=(
                "A sequência de categorias não corresponde a nenhuma das "
                "5 construções da microgramática."
            ),
        )

    # 3. Validate morphosyntactic agreement
    valid_candidates: list[_CandidateParse] = []
    agreement_errors: list[str] = []
    for cand in structural_candidates:
        err = _check_agreement(cand)
        if err is None:
            valid_candidates.append(cand)
        else:
            agreement_errors.append(err)

    if not valid_candidates:
        return ParseRejection(
            sentence=sentence,
            code="concordancia",
            reason=agreement_errors[0],
        )

    # 4. Reject ambiguity explicitly
    if len(valid_candidates) > 1:
        constructions = [
            _classify_construction(c) for c in valid_candidates
        ]
        return ParseRejection(
            sentence=sentence,
            code="ambigua",
            reason=(
                f"Frase ambígua: {len(valid_candidates)} análises válidas "
                f"({', '.join(constructions)})."
            ),
        )

    return _materialize_parse(sentence, valid_candidates[0], lexicon)


def _np_diagram(
    noun_tok: ParsedToken,
    adj_tok: ParsedToken | None,
    lexicon: Lexicon,
) -> Diagram:
    """Build a lambeq pregroup subdiagram for N or N ADJ reducing to n."""
    n = AtomicType.NOUN
    noun_box = Word(noun_tok.surface, lexicon.type_for(noun_tok.entry.category))
    if adj_tok is None:
        return noun_box
    adj_box = Word(adj_tok.surface, lexicon.type_for(adj_tok.entry.category))
    return (noun_box @ adj_box) >> (Cup(n, n.r) @ Id(n))


def to_diagram(parse: ParseResult, lexicon: Lexicon) -> Diagram:
    """Convert a ParseResult into a lambeq pregroup Diagram reducing to AtomicType.SENTENCE."""
    n: Ty = AtomicType.NOUN
    s: Ty = AtomicType.SENTENCE

    by_role: dict[str, ParsedToken] = {tok.role: tok for tok in parse.tokens}

    subj_diag = _np_diagram(
        by_role["sujeito"], by_role.get("adjetivo_sujeito"), lexicon
    )
    verb_tok = by_role["verbo"]
    verb_box = Word(verb_tok.surface, lexicon.type_for(verb_tok.entry.category))

    obj_diag: Diagram | None = None
    if "objeto" in by_role:
        obj_diag = _np_diagram(
            by_role["objeto"], by_role.get("adjetivo_objeto"), lexicon
        )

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

    if "preposicao" in by_role and "locativo" in by_role:
        prep_tok = by_role["preposicao"]
        prep_box = Word(prep_tok.surface, lexicon.type_for(prep_tok.entry.category))
        loc_diag = _np_diagram(
            by_role["locativo"], by_role.get("adjetivo_locativo"), lexicon
        )
        diagram = (core @ prep_box @ loc_diag) >> (
            Cup(s, s.r) @ Id(s) @ Cup(n.l, n)
        )
    else:
        diagram = core

    if diagram.cod != s:
        raise ValueError(
            f"Pregroup diagram for {parse.sentence!r} reduced to {diagram.cod}, expected {s}."
        )
    return diagram
