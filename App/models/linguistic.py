"""Core linguistic data models and validation helpers.

Plain Python dataclasses with no Qt or I/O dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any

VALID_STAGES = frozenset({"fast", "enriched", "error"})


@dataclass(frozen=True)
class FieldProvenance:
    """Attestation and confidence metadata for a single resolved field."""

    source: str
    confidence: float | None = None
    inferred: bool = False


@dataclass(frozen=True)
class ContextWindowConfig:
    """Configuration for the rolling dialogue context buffer."""

    preceding_sentences: int = 3
    following_sentences: int = 1
    max_context_chars: int = 1200
    max_buffer_sentences: int = 200


@dataclass
class LinguisticSentence:
    """Reconstructed sentence stored independently of overlay display expiry."""

    session_id: str
    sentence_id: int
    revision: int
    text: str
    words: list[Any] = field(default_factory=list)
    start_sec: float | None = None
    end_sec: float | None = None
    translation: str | None = None
    is_committed: bool = False
    speaker: str | None = None


@dataclass(frozen=True)
class Encounter:
    """Authentic dialogue instance where the learner inspected a word or chunk."""

    encounter_id: str
    session_id: str
    sentence_id: int
    clicked_text: str
    clicked_span: tuple[int, int]
    resolved_span: tuple[int, int]
    source_sentence: str
    source_translation: str | None = None
    preceding_context: tuple[str, ...] = ()
    following_context: tuple[str, ...] = ()
    start_sec: float | None = None
    end_sec: float | None = None
    speaker: str | None = None
    media_source: str | None = None
    created_at: str = ""


@dataclass
class ContextualResolution:
    """Structured hover-card and study payload separating surface, canonical, and context."""

    request_id: str
    source_lang: str
    target_lang: str
    stage: str

    # Surface vs. Canonical
    clicked_form: str
    canonical_form: str | None = None
    lemma: str | None = None
    detected_chunk: str | None = None
    grammatical_construction: str | None = None
    part_of_speech: str | None = None
    grammatical_identity: str | None = None

    # Contextual Meaning
    contextual_meaning: str | None = None
    literal_meaning: str | None = None
    alternative_meanings: list[str] = field(default_factory=list)
    usage_note: str | None = None

    # Morphology & Spoken Brazilian Portuguese
    morphology: dict[str, str] = field(default_factory=dict)
    spoken_form: str | None = None
    pronunciation: str | None = None
    register: str | None = None
    region: str | None = None
    culture_context: str | None = None

    # Relations (expandable)
    collocations: list[str] = field(default_factory=list)
    synonyms: list[dict[str, str]] = field(default_factory=list)
    antonyms: list[str] = field(default_factory=list)
    grammar_note: str | None = None

    # Examples (strictly separated)
    source_sentence: str = ""
    source_translation: str | None = None
    learning_examples: list[dict[str, str]] = field(default_factory=list)

    # History & Provenance
    prior_encounter_count: int = 0
    existing_anki_note_ids: list[int] = field(default_factory=list)
    provenance: dict[str, FieldProvenance] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


@dataclass
class LearningRecommendation:
    """Recommended BR Anki note type, deck, and learning objective."""

    note_type: str
    deck_name: str
    target_item: str
    rationale: str
    alternative_objectives: list[str] = field(default_factory=list)


@dataclass
class AnkiDraftNote:
    """Editable Anki note payload verified against the frozen BR::* schema."""

    note_type: str
    deck_name: str
    fields: dict[str, str] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    duplicate_note_ids: list[int] = field(default_factory=list)


def _normalize_for_comparison(text: str) -> str:
    """Lowercase, strip punctuation, and collapse whitespace for duplicate checks."""
    cleaned = re.sub(r"[^\w\s]", "", text.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def validate_resolution(
    res: ContextualResolution,
    expected_source_sentence: str | None = None,
) -> list[str]:
    """Validate a ContextualResolution without mutating it.

    Returns a list of human-readable warning messages; an empty list means valid.
    """
    warnings: list[str] = []

    if res.stage not in VALID_STAGES:
        warnings.append(f"Invalid resolution stage: {res.stage!r}")

    if not res.clicked_form or not res.clicked_form.strip():
        warnings.append("clicked_form must not be empty")

    if not res.source_sentence or not res.source_sentence.strip():
        warnings.append("source_sentence must not be empty")
    elif expected_source_sentence is not None and res.source_sentence != expected_source_sentence:
        warnings.append("source_sentence was modified and does not match the verbatim source")

    norm_source = _normalize_for_comparison(res.source_sentence) if res.source_sentence else ""
    for idx, example in enumerate(res.learning_examples):
        example_pt = (example.get("pt") or "").strip()
        if not example_pt:
            warnings.append(f"learning_examples[{idx}] is missing target-language text ('pt')")
            continue
        if norm_source and _normalize_for_comparison(example_pt) == norm_source:
            warnings.append(
                f"learning_examples[{idx}] duplicates source_sentence; learning examples must be distinct"
            )

    for field_name, prov in res.provenance.items():
        if prov.confidence is not None and not (0.0 <= prov.confidence <= 1.0):
            warnings.append(
                f"provenance[{field_name!r}] confidence {prov.confidence} is outside [0.0, 1.0]"
            )

    return warnings
