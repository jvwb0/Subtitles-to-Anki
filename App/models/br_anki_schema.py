"""Authoritative BR Language System Anki schema, recommender, and validators.

Frozen against BR_Language_System_Specification_2026-09-20.pdf (Appendices A, B, C).
Plain data and pure functions only — no Qt, no I/O.
"""

import re

# ── Frozen Appendix A note types and field schemas ────────────────────────────
BR_NOTE_FIELDS: dict[str, tuple[str, ...]] = {
    "BR::Lexical": (
        "portuguese",
        "meaning_en",
        "production_cue",
        "word_identity",
        "lexical_pattern",
        "morphology",
        "literal_meaning",
        "spoken_form",
        "culture_context",
        "example_pt",
        "example_en",
        "bridge_de",
        "grammatical_identity",
        "register",
        "region",
        "audio",
    ),
    "BR::Pattern": (
        "prompt",
        "pattern",
        "meaning_en",
        "usage_note",
        "literal_meaning",
        "spoken_form",
        "culture_context",
        "example_pt",
        "example_en",
        "bridge_de",
        "register",
        "region",
        "audio",
    ),
    "BR::Choice": (
        "prompt",
        "options",
        "answer",
        "meaning_en",
        "decision_rule",
        "contrast_note",
        "spoken_form",
        "culture_context",
        "example_pt",
        "example_en",
        "bridge_de",
        "register",
        "region",
        "audio",
    ),
    "BR::Morphology": (
        "lemma",
        "prompt",
        "answer",
        "meaning_en",
        "form_label",
        "morphology_rule",
        "irregularity_note",
        "spoken_form",
        "culture_context",
        "example_pt",
        "example_en",
        "bridge_de",
        "register",
        "region",
        "audio",
    ),
    "BR::Grammar": (
        "topic",
        "prompt",
        "answer",
        "rule",
        "why",
        "contrast_note",
        "spoken_usage",
        "culture_context",
        "example_pt",
        "example_en",
        "bridge_de",
        "register",
        "region",
        "audio",
    ),
    "BR::Listening": (
        "audio",
        "transcript_pt",
        "meaning_en",
        "listening_cue",
        "spoken_form",
        "reduction_note",
        "word_identity",
        "culture_context",
        "example_pt",
        "example_en",
        "bridge_de",
        "register",
        "region",
        "source",
    ),
    "BR::Culture": (
        "topic",
        "prompt",
        "answer",
        "context",
        "why_it_matters",
        "language_link",
        "region",
        "period",
        "example_pt",
        "example_en",
        "source",
        "image",
        "audio",
    ),
}

BR_NOTE_TYPES: tuple[str, ...] = tuple(BR_NOTE_FIELDS.keys())

# ── Permanent deck structure ──────────────────────────────────────────────────
BR_DECKS: tuple[str, ...] = (
    "BR Portuguese::01 Nouns",
    "BR Portuguese::02 Verbs",
    "BR Portuguese::03 Adjectives",
    "BR Portuguese::04 Adverbs",
    "BR Portuguese::05 Chunks & Expressions",
    "BR Portuguese::06 Pronouns & Function Words",
    "BR Portuguese::07 Interjections & Discourse",
    "BR Portuguese::08 Grammar & Patterns",
    "BR Portuguese::09 Listening",
    "BR Portuguese::10 Culture & Context",
)

# ── Primary lookup field per note type for duplicate detection ────────────────
BR_PRIMARY_FIELD: dict[str, str] = {
    "BR::Lexical": "portuguese",
    "BR::Pattern": "pattern",
    "BR::Choice": "answer",
    "BR::Morphology": "answer",
    "BR::Grammar": "topic",
    "BR::Listening": "transcript_pt",
    "BR::Culture": "topic",
}

# ── Approved Appendix B tag namespaces ────────────────────────────────────────
BR_APPROVED_TAG_NAMESPACES: frozenset[str] = frozenset({
    "pos",
    "taxonomy",
    "register",
    "vulgarity",
    "region",
    "spoken",
    "theme",
    "source",
    "culture",
    "grammar",
})

BR_FORBIDDEN_TAG_NAMESPACES: frozenset[str] = frozenset({
    "card_family",
    "note_type",
    "status",
    "difficulty",
    "cefr",
})

# Controlled BR Language v1.0 taxonomy values (max 2 per note; never triggers cards)
BR_TAXONOMY_VALUES: frozenset[str] = frozenset({
    # Noun
    "taxonomy::noun::foundation",
    "taxonomy::noun::distinction",
    "taxonomy::noun::abstract",
    "taxonomy::noun::lexical_pattern",
    # Verb
    "taxonomy::verb::simple_action",
    "taxonomy::verb::structural",
    "taxonomy::verb::high_range",
    "taxonomy::verb::irregular",
    "taxonomy::verb::support",
    "taxonomy::verb::idiomatic",
    # Chunk
    "taxonomy::chunk::conversational",
    "taxonomy::chunk::pragmatic",
    "taxonomy::chunk::idiomatic",
    "taxonomy::chunk::productive_frame",
    "taxonomy::chunk::social_formula",
})

MAX_TAXONOMY_TAGS = 2

# Conventional fixed chunks that are ALWAYS BR::Lexical (never BR::Pattern) per v1.0 §4/§17
_FIXED_LEXICAL_CHUNKS: frozenset[str] = frozenset({
    "pagar mico",
    "dar certo",
    "deixa eu ver",
    "tipo assim",
    "mandar bem",
    "mandar mal",
    "dar mole",
    "tô nem aí",
    "to nem ai",
    "pois é",
    "pode deixar",
    "ir levando",
    "deixar pra lá",
})

_SLOT_PATTERN_RE = re.compile(
    r"\+\s*(infinitive|inf|noun|adjective|adj|gerund|verb|clause|pronoun|\[[^\]]+\])",
    re.IGNORECASE,
)

_BR_TAG_RE = re.compile(r"^[a-z0-9_]+(::[a-z0-9_]+)+$")

_POS_TO_DECK: dict[str, str] = {
    # 01 Nouns
    "noun": "BR Portuguese::01 Nouns",
    "nouns": "BR Portuguese::01 Nouns",
    "n": "BR Portuguese::01 Nouns",
    "propn": "BR Portuguese::01 Nouns",
    "proper noun": "BR Portuguese::01 Nouns",
    "substantivo": "BR Portuguese::01 Nouns",
    # 02 Verbs
    "verb": "BR Portuguese::02 Verbs",
    "verbs": "BR Portuguese::02 Verbs",
    "v": "BR Portuguese::02 Verbs",
    "aux": "BR Portuguese::02 Verbs",
    "auxiliary": "BR Portuguese::02 Verbs",
    "verbo": "BR Portuguese::02 Verbs",
    # 03 Adjectives
    "adj": "BR Portuguese::03 Adjectives",
    "adjective": "BR Portuguese::03 Adjectives",
    "adjectives": "BR Portuguese::03 Adjectives",
    "adjetivo": "BR Portuguese::03 Adjectives",
    # 04 Adverbs
    "adv": "BR Portuguese::04 Adverbs",
    "adverb": "BR Portuguese::04 Adverbs",
    "adverbs": "BR Portuguese::04 Adverbs",
    "adverbio": "BR Portuguese::04 Adverbs",
    "advérbio": "BR Portuguese::04 Adverbs",
    # 05 Chunks & Expressions
    "chunk": "BR Portuguese::05 Chunks & Expressions",
    "expression": "BR Portuguese::05 Chunks & Expressions",
    "idiom": "BR Portuguese::05 Chunks & Expressions",
    "phrase": "BR Portuguese::05 Chunks & Expressions",
    "mwe": "BR Portuguese::05 Chunks & Expressions",
    "locucao": "BR Portuguese::05 Chunks & Expressions",
    "locução": "BR Portuguese::05 Chunks & Expressions",
    # 06 Pronouns & Function Words
    "pron": "BR Portuguese::06 Pronouns & Function Words",
    "pronoun": "BR Portuguese::06 Pronouns & Function Words",
    "pronouns": "BR Portuguese::06 Pronouns & Function Words",
    "pronome": "BR Portuguese::06 Pronouns & Function Words",
    "det": "BR Portuguese::06 Pronouns & Function Words",
    "determiner": "BR Portuguese::06 Pronouns & Function Words",
    "article": "BR Portuguese::06 Pronouns & Function Words",
    "artigo": "BR Portuguese::06 Pronouns & Function Words",
    "prep": "BR Portuguese::06 Pronouns & Function Words",
    "preposition": "BR Portuguese::06 Pronouns & Function Words",
    "preposicao": "BR Portuguese::06 Pronouns & Function Words",
    "preposição": "BR Portuguese::06 Pronouns & Function Words",
    "adp": "BR Portuguese::06 Pronouns & Function Words",
    "conj": "BR Portuguese::06 Pronouns & Function Words",
    "cconj": "BR Portuguese::06 Pronouns & Function Words",
    "sconj": "BR Portuguese::06 Pronouns & Function Words",
    "conjunction": "BR Portuguese::06 Pronouns & Function Words",
    "conjuncao": "BR Portuguese::06 Pronouns & Function Words",
    "conjunção": "BR Portuguese::06 Pronouns & Function Words",
    "num": "BR Portuguese::06 Pronouns & Function Words",
    "numeral": "BR Portuguese::06 Pronouns & Function Words",
    "part": "BR Portuguese::06 Pronouns & Function Words",
    "particle": "BR Portuguese::06 Pronouns & Function Words",
    "function": "BR Portuguese::06 Pronouns & Function Words",
    "function word": "BR Portuguese::06 Pronouns & Function Words",
    # 07 Interjections & Discourse
    "intj": "BR Portuguese::07 Interjections & Discourse",
    "interjection": "BR Portuguese::07 Interjections & Discourse",
    "interjections": "BR Portuguese::07 Interjections & Discourse",
    "interjeicao": "BR Portuguese::07 Interjections & Discourse",
    "interjeição": "BR Portuguese::07 Interjections & Discourse",
    "discourse": "BR Portuguese::07 Interjections & Discourse",
    "discourse marker": "BR Portuguese::07 Interjections & Discourse",
    "filler": "BR Portuguese::07 Interjections & Discourse",
    "exclamation": "BR Portuguese::07 Interjections & Discourse",
}


# ── Tag validation ────────────────────────────────────────────────────────────
def validate_br_tags(tags: list[str]) -> tuple[list[str], list[str]]:
    """Split tags into (valid_tags, rejected_tags) per BR Language v1.0 rules.

    Enforces approved namespaces, controlled `taxonomy::` vocabulary, and
    the operational limit of at most 2 `taxonomy::` tags per note.
    """
    valid: list[str] = []
    rejected: list[str] = []
    seen_valid: set[str] = set()
    taxonomy_count = 0

    for tag in tags:
        if not isinstance(tag, str) or not _BR_TAG_RE.match(tag):
            rejected.append(str(tag))
            continue
        namespace = tag.split("::", 1)[0]
        if namespace in BR_FORBIDDEN_TAG_NAMESPACES or namespace not in BR_APPROVED_TAG_NAMESPACES:
            rejected.append(tag)
            continue
        if namespace == "taxonomy":
            if tag not in BR_TAXONOMY_VALUES:
                rejected.append(tag)
                continue
            if tag not in seen_valid and taxonomy_count >= MAX_TAXONOMY_TAGS:
                rejected.append(tag)
                continue
        if tag not in seen_valid:
            valid.append(tag)
            seen_valid.add(tag)
            if namespace == "taxonomy":
                taxonomy_count += 1

    return valid, rejected


def is_productive_pattern(expression: str) -> bool:
    """True only when expression is a reusable slot frame, never a fixed lexical idiom."""
    norm = _clean(expression).lower()
    if not norm or norm in _FIXED_LEXICAL_CHUNKS:
        return False
    return bool(_SLOT_PATTERN_RE.search(norm))


def validate_production_cue(note_type: str, fields: dict[str, str]) -> dict:
    """BR Language v1.0 Production eligibility gate for new Lexical/Pattern notes.

    Returns {"enabled": bool, "ok": bool, "warning": str}.
    Blank cue means Recognition-only (never falls back to bare meaning_en).
    """
    if note_type == "BR::Lexical":
        cue_field, target_field = "production_cue", "portuguese"
    elif note_type == "BR::Pattern":
        cue_field, target_field = "prompt", "pattern"
    else:
        return {"enabled": False, "ok": True, "warning": ""}

    cue = _clean(fields.get(cue_field))
    if not cue:
        return {
            "enabled": False,
            "ok": True,
            "warning": f"Recognition only — add a specific {cue_field} to enable Production.",
        }

    target = _clean(fields.get(target_field)).lower()
    meaning = _clean(fields.get("meaning_en")).lower()
    cue_low = cue.lower()

    if target and len(target) >= 3 and target in cue_low:
        return {
            "enabled": True,
            "ok": False,
            "warning": f"{cue_field} leaks the Portuguese answer ({target!r}).",
        }
    if meaning and cue_low == meaning and len(cue.split()) <= 3:
        return {
            "enabled": True,
            "ok": False,
            "warning": f"{cue_field} is just a bare English gloss — add scene/register context.",
        }
    return {"enabled": True, "ok": True, "warning": ""}


# ── Two-pass note-type & deck recommendation (BR Language v1.0) ──────────────
def recommend_note_type_and_deck(
    pos: str = "",
    is_chunk: bool = False,
    is_pattern: bool = False,
    is_morphology: bool = False,
    is_choice: bool = False,
    is_grammar: bool = False,
    is_listening: bool = False,
    is_culture: bool = False,
    expression: str = "",
    has_learning_need: bool = True,
) -> tuple[str | None, str | None, str]:
    """Two-pass recommender: Pass A interprets unit; Pass B checks learning need.

    Returns (None, None, rationale) when `has_learning_need=False` ("explain only").
    Enforces the v1.0 Lexical vs. Pattern boundary so fixed idioms (e.g. `pagar mico`,
    `dar certo`) are never misclassified as `BR::Pattern`.
    """
    if not has_learning_need:
        return (
            None,
            None,
            "Explain only — no unresolved retrieval need warrants a new Anki card.",
        )

    if is_culture:
        return (
            "BR::Culture",
            "BR Portuguese::10 Culture & Context",
            "Cultural or historical knowledge that deserves its own retrieval card.",
        )
    if is_listening:
        return (
            "BR::Listening",
            "BR Portuguese::09 Listening",
            "Spoken audio decoding or phonetic reduction practice.",
        )
    if is_grammar:
        return (
            "BR::Grammar",
            "BR Portuguese::08 Grammar & Patterns",
            "Reusable sentence-level grammatical rule or system.",
        )
    if is_morphology:
        return (
            "BR::Morphology",
            "BR Portuguese::08 Grammar & Patterns",
            "Active recall of one exact inflected or irregular form.",
        )
    if is_choice:
        deck = _deck_for_pos(
            pos,
            is_chunk=is_chunk,
            fallback="BR Portuguese::08 Grammar & Patterns",
        )
        return (
            "BR::Choice",
            deck,
            "Portuguese-vs-Portuguese lexical selection contrast.",
        )

    norm_expr = _clean(expression).lower()
    if norm_expr in _FIXED_LEXICAL_CHUNKS:
        is_pattern = False
        is_chunk = True
    elif is_pattern and norm_expr and not is_productive_pattern(norm_expr):
        # Conventional multi-word expressions without a slot relation stay Lexical
        is_pattern = False
        is_chunk = True

    if is_pattern:
        return (
            "BR::Pattern",
            "BR Portuguese::08 Grammar & Patterns",
            "Reusable construction with replaceable slots.",
        )
    if is_chunk:
        return (
            "BR::Lexical",
            "BR Portuguese::05 Chunks & Expressions",
            "Fixed multi-word chunk, idiom, or expression.",
        )

    deck = _deck_for_pos(pos, is_chunk=False, fallback="BR Portuguese::05 Chunks & Expressions")
    norm_pos = _clean(pos).lower()
    if norm_pos in _POS_TO_DECK:
        rationale = f"Lexical item classified as {norm_pos}."
    else:
        rationale = "General lexical item; defaulted to Chunks & Expressions."
    return ("BR::Lexical", deck, rationale)


# ── Field mapping & validation ────────────────────────────────────────────────
def build_br_fields(note_type: str, data: dict) -> dict[str, str]:
    """Map a clean linguistic dict into the exact Appendix A field dict for note_type.

    Unknown or missing fields remain empty strings. Never fabricates data and never
    copies source_sentence/source_translation into example_pt/example_en.
    """
    if note_type not in BR_NOTE_FIELDS:
        raise ValueError(f"Unknown BR note type: {note_type!r}")

    expected = BR_NOTE_FIELDS[note_type]
    fields: dict[str, str] = {name: "" for name in expected}
    if not isinstance(data, dict):
        return fields

    for name in expected:
        if name in data:
            fields[name] = _clean(data.get(name))

    clicked = _clean(data.get("clicked_form"))
    canonical = _clean(data.get("canonical_form")) or _clean(data.get("lemma")) or clicked
    lemma = _clean(data.get("lemma"))
    pos = _clean(data.get("pos"))
    usage_note = _clean(data.get("usage_note"))
    spoken_form = _clean(data.get("spoken_form"))
    morphology = _clean(data.get("morphology"))
    culture_context = _clean(data.get("culture_context"))
    lexical_pattern = _clean(data.get("lexical_pattern"))

    if note_type == "BR::Lexical":
        _fill_if_empty(fields, "portuguese", canonical)
        _fill_if_empty(fields, "word_identity", pos)
    elif note_type == "BR::Pattern":
        _fill_if_empty(fields, "pattern", canonical or lexical_pattern)
    elif note_type == "BR::Choice":
        _fill_if_empty(fields, "answer", canonical)
        _fill_if_empty(fields, "contrast_note", usage_note)
    elif note_type == "BR::Morphology":
        _fill_if_empty(fields, "lemma", lemma or _clean(data.get("canonical_form")))
        _fill_if_empty(fields, "answer", clicked or canonical)
        _fill_if_empty(fields, "form_label", morphology)
    elif note_type == "BR::Grammar":
        _fill_if_empty(fields, "topic", canonical)
        _fill_if_empty(fields, "rule", usage_note)
        _fill_if_empty(fields, "spoken_usage", spoken_form)
    elif note_type == "BR::Listening":
        _fill_if_empty(fields, "transcript_pt", clicked or canonical)
        _fill_if_empty(fields, "word_identity", pos)
    elif note_type == "BR::Culture":
        _fill_if_empty(fields, "topic", canonical)
        _fill_if_empty(fields, "context", culture_context or usage_note)

    return fields


def validate_br_note_fields(note_type: str, fields: dict[str, str]) -> list[str]:
    """Return a list of schema validation errors for note_type and fields."""
    if note_type not in BR_NOTE_FIELDS:
        return [f"Unknown BR note type: {note_type!r}"]
    if not isinstance(fields, dict):
        return ["Fields must be a dictionary."]

    expected_set = set(BR_NOTE_FIELDS[note_type])
    errors: list[str] = []

    unknown = sorted(set(fields.keys()) - expected_set)
    if unknown:
        errors.append(
            f"Unknown field(s) for {note_type}: {', '.join(unknown)}"
        )

    for key, value in fields.items():
        if key in expected_set and not isinstance(value, str):
            errors.append(
                f"Field {key!r} for {note_type} must be a string, got {type(value).__name__}"
            )

    return errors


# ── Private helpers ───────────────────────────────────────────────────────────
def _clean(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _fill_if_empty(fields: dict[str, str], key: str, value: str) -> None:
    if value and not fields.get(key):
        fields[key] = value


def _deck_for_pos(pos: str, is_chunk: bool, fallback: str) -> str:
    if is_chunk:
        return "BR Portuguese::05 Chunks & Expressions"
    norm = _clean(pos).lower()
    return _POS_TO_DECK.get(norm, fallback)
