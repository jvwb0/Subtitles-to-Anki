# AGENTS.md — Subtitles-to-Anki

Briefing for AI coding agents. **Read [DEVELOPMENT.md](DEVELOPMENT.md) before changing anything** — it is the **single consolidated source of truth** for product vision, 4-path local/Qwen home-server architecture, Qt Quick (QML) UI, data models, BR Language v1.0 Anki contracts, codebase map, known issues, and roadmap.

## Quick Rules (Details in `DEVELOPMENT.md`)

1. **Zero external/paid API dependency:** No DeepL, no cloud LLM APIs. Target is self-hosted local + home-server **Qwen** (quantized GGUF via `llama.cpp` on the Predator GTX 1660 Ti laptop) + local offline Wiktextract SQLite + `faster-whisper` (CTranslate2).
2. **Keep it ultra-lean:** UI is **Qt Quick (QML)** (`App/views/qml/`). Never introduce PyTorch (no Stanza), Chromium (`QWebEngineView`), or `spacy` `_lg` models.
3. **MVC + OOP boundaries:** Views call `AppController` only; controllers depend on `App/interfaces/`; models have zero Qt or I/O; background threads never touch UI objects (marshal via Qt `Signal`s with `sentence_id`/`revision`/`request_id` guards).
4. **BR Language v1.0 Anki rules:** Never alter the 7 frozen `BR::*` note types/fields or auto-create cards without editable preview and user confirmation. Never fabricate linguistic metadata.
5. **Conventions:** Declarations/constants at top of class, snake_case, `get_logger(__name__)` (never `print()`), PowerShell commands chained with `;` (never `&&`). Confirm before deleting files, renaming modules, or adding heavyweight dependencies.
6. **Run & test:**
   - App: `Set-Location App; ..\.venv\Scripts\python.exe main.py`
   - Tests: `.\.venv\Scripts\python.exe -m unittest discover -s tests`
   - Logs: `logs/app.log`, native crashes: `logs/faulthandler.log`
7. **Keep docs consolidated:** Update [DEVELOPMENT.md](DEVELOPMENT.md) when architecture, schemas, or status change. Do not create extra markdown files unless asked.

