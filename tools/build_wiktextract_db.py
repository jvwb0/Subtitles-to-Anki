"""Compile a kaikki.org Portuguese Wiktextract JSONL dump into an indexed SQLite DB.

Produces `data/wiktextract_pt.db` (outside git) for < 20 ms, zero-GPU, < 15 MB RAM
offline Stage 3a dictionary & inflection lookups in `App/services/wiktextract_service.py`.

Usage (from repo root):
    python tools/build_wiktextract_db.py --input path/to/kaikki.org-dictionary-Portuguese.jsonl
    python tools/build_wiktextract_db.py --download --output data/wiktextract_pt.db
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sqlite3
import sys
import time
from pathlib import Path
from typing import Iterable

KAIKKI_PT_URL = (
    "https://kaikki.org/dictionary/Portuguese/kaikki.org-dictionary-Portuguese.jsonl"
)

_SKIP_FORM_TAGS = frozenset({
    "table-tags",
    "inflection-template",
    "class",
    "romanization",
})


def _open_jsonl(path: str):
    if path.endswith(".gz"):
        return gzip.open(path, "rt", encoding="utf-8")
    return open(path, "r", encoding="utf-8")


def _extract_entry(raw: dict) -> tuple[dict | None, list[tuple[str, str, str, str]]]:
    """Convert one kaikki.org Wiktextract JSON object into compact entry + inflections.

    Returns (entry_dict_or_None, [(form_lower, lemma_lower, form_of_desc, pos), ...]).
    """
    word = (raw.get("word") or "").strip()
    if not word:
        return None, []

    pos = (raw.get("pos") or "").strip().lower()
    word_lower = word.lower()
    inflections: list[tuple[str, str, str, str]] = []

    # Pronunciations (keep IPA strings + tags)
    prons: list[dict] = []
    seen_ipa: set[str] = set()
    for snd in raw.get("sounds") or []:
        ipa = (snd.get("ipa") or "").strip()
        if not ipa or ipa in seen_ipa:
            continue
        seen_ipa.add(ipa)
        tags = [str(t) for t in (snd.get("tags") or []) if t]
        prons.append({"text": ipa, "tags": tags})

    # Forms (both for display and for the reverse inflection lookup index)
    forms: list[dict] = []
    seen_forms: set[str] = set()
    for frm in raw.get("forms") or []:
        form_word = (frm.get("form") or "").strip()
        if not form_word or form_word == "-" or form_word == word:
            continue
        tags = [str(t) for t in (frm.get("tags") or []) if t]
        tag_set = {t.lower() for t in tags}
        if tag_set & _SKIP_FORM_TAGS:
            continue
        if form_word not in seen_forms and len(forms) < 16:
            seen_forms.add(form_word)
            forms.append({"word": form_word, "tags": tags})
        # Reverse index: conjugated/inflected form -> lemma
        desc = ", ".join(tags[:4]) if tags else "inflection"
        inflections.append((form_word.lower(), word_lower, f"{desc} of {word}", pos))

    # Senses
    senses: list[dict] = []
    for s in raw.get("senses") or []:
        glosses = [g.strip() for g in (s.get("glosses") or []) if isinstance(g, str) and g.strip()]
        if not glosses:
            continue
        definition = glosses[-1]
        tags = [str(t) for t in (s.get("tags") or []) if t]

        # Record explicit form_of / alt_of pointers into the inflections index
        for ptr_key in ("form_of", "alt_of"):
            for target in s.get(ptr_key) or []:
                base = (target.get("word") or "").strip() if isinstance(target, dict) else ""
                if base and base.lower() != word_lower:
                    inflections.append((word_lower, base.lower(), definition, pos))

        examples = [
            ex.get("text", "").strip()
            for ex in (s.get("examples") or [])[:2]
            if isinstance(ex, dict) and (ex.get("text") or "").strip()
        ]
        synonyms = [
            syn.get("word", "").strip()
            for syn in (s.get("synonyms") or [])[:5]
            if isinstance(syn, dict) and (syn.get("word") or "").strip()
        ]
        antonyms = [
            ant.get("word", "").strip()
            for ant in (s.get("antonyms") or [])[:4]
            if isinstance(ant, dict) and (ant.get("word") or "").strip()
        ]
        senses.append({
            "definition": definition,
            "tags": tags,
            "examples": examples,
            "synonyms": synonyms,
            "antonyms": antonyms,
        })

    if not senses:
        return None, inflections

    entry = {
        "word": word,
        "word_lower": word_lower,
        "pos": pos,
        "payload": {
            "partOfSpeech": pos,
            "senses": senses[:8],
            "forms": forms,
            "pronunciations": prons[:8],
        },
    }
    return entry, inflections


def build_database(lines: Iterable[str], output_db: str, lang: str = "pt") -> tuple[int, int]:
    """Build an indexed SQLite database from Wiktextract JSONL lines.

    Returns (entries_count, inflections_count).
    """
    out_path = Path(output_db)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()

    conn = sqlite3.connect(str(out_path))
    try:
        conn.execute("PRAGMA journal_mode=OFF")
        conn.execute("PRAGMA synchronous=OFF")
        conn.execute("PRAGMA temp_store=MEMORY")
        conn.executescript("""
            CREATE TABLE meta (
                key   TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE entries (
                id         INTEGER PRIMARY KEY,
                word       TEXT NOT NULL,
                word_lower TEXT NOT NULL,
                pos        TEXT NOT NULL,
                entry_json TEXT NOT NULL
            );
            CREATE TABLE inflections (
                form_lower   TEXT NOT NULL,
                lemma_lower  TEXT NOT NULL,
                form_of_desc TEXT NOT NULL,
                pos          TEXT NOT NULL
            );
        """)

        entry_batch: list[tuple[str, str, str, str]] = []
        infl_batch: list[tuple[str, str, str, str]] = []
        n_entries = 0
        n_infl = 0

        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError:
                continue

            entry, inflections = _extract_entry(raw)
            if entry is not None:
                entry_batch.append((
                    entry["word"],
                    entry["word_lower"],
                    entry["pos"],
                    json.dumps(entry["payload"], ensure_ascii=False, separators=(",", ":")),
                ))
                n_entries += 1

            if inflections:
                infl_batch.extend(inflections)
                n_infl += len(inflections)

            if len(entry_batch) >= 5000:
                conn.executemany(
                    "INSERT INTO entries (word, word_lower, pos, entry_json) VALUES (?, ?, ?, ?)",
                    entry_batch,
                )
                entry_batch.clear()
            if len(infl_batch) >= 10000:
                conn.executemany(
                    "INSERT INTO inflections (form_lower, lemma_lower, form_of_desc, pos) VALUES (?, ?, ?, ?)",
                    infl_batch,
                )
                infl_batch.clear()

        if entry_batch:
            conn.executemany(
                "INSERT INTO entries (word, word_lower, pos, entry_json) VALUES (?, ?, ?, ?)",
                entry_batch,
            )
        if infl_batch:
            conn.executemany(
                "INSERT INTO inflections (form_lower, lemma_lower, form_of_desc, pos) VALUES (?, ?, ?, ?)",
                infl_batch,
            )

        conn.execute("INSERT INTO meta (key, value) VALUES ('lang', ?)", (lang,))
        conn.execute("INSERT INTO meta (key, value) VALUES ('source', 'kaikki.org-wiktextract')")
        conn.execute("CREATE INDEX idx_entries_word_lower ON entries(word_lower)")
        conn.execute("CREATE INDEX idx_inflections_form_lower ON inflections(form_lower)")
        conn.commit()
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("ANALYZE")
        conn.commit()
        return n_entries, n_infl
    finally:
        conn.close()


def _download_kaikki(dest_path: str, url: str = KAIKKI_PT_URL) -> str:
    import requests

    out = Path(dest_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} -> {out} ...")
    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        total = 0
        with open(out, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
                    total += len(chunk)
    print(f"Downloaded {total / (1024 * 1024):.1f} MB.")
    return str(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build offline Wiktextract SQLite lexicon")
    parser.add_argument("--input", default="", help="Path to kaikki.org .jsonl or .jsonl.gz dump")
    parser.add_argument("--download", action="store_true", help="Download official kaikki.org PT JSONL first")
    parser.add_argument("--output", default="data/wiktextract_pt.db", help="Output SQLite DB path")
    parser.add_argument("--lang", default="pt", help="Language code stored in meta table")
    args = parser.parse_args()

    input_path = args.input
    if args.download:
        input_path = _download_kaikki("data/kaikki_pt.jsonl")
    if not input_path or not os.path.isfile(input_path):
        print("ERROR: provide --input <path.jsonl> or pass --download.", file=sys.stderr)
        return 2

    t0 = time.perf_counter()
    with _open_jsonl(input_path) as fh:
        n_entries, n_infl = build_database(fh, args.output, lang=args.lang)
    elapsed = time.perf_counter() - t0
    size_mb = os.path.getsize(args.output) / (1024 * 1024)
    print(
        f"Built {args.output} ({size_mb:.1f} MB) in {elapsed:.1f}s: "
        f"{n_entries:,} entries, {n_infl:,} inflection links."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
