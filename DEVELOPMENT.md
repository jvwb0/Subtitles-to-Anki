# Subtitles-to-Anki — Development & Architecture Specification (Single Source of Truth)

**Status:** Authoritative single source of truth for maintainers and coding agents (updated 2026-12-01).  
**Target language (initial):** Contemporary spoken Brazilian Portuguese (São Paulo & Bahia priority lenses, general Brazil-wide coverage; English UI & interpretations; Spanish-ready architecture without claiming finished Spanish Anki schemas).  
**Authority rule:** Everything an agent or contributor needs lives in this document. `DEVELOPMENT.md` is the single source of truth for product direction, architecture, hardware, UI, and engineering rules, with `BR_Language_v1.0_Canonical_Specification.md` as the frozen pedagogical/Anki reference consolidated in §7 (superseding the historical `BR_Language_System_Specification_2026-09-20.pdf`).

---

## 1. Core Product Vision & Engineering Philosophy

Subtitles-to-Anki is a **personal hybrid product**: a bilingual live-subtitle viewer and a contextual Brazilian Portuguese learning tool for watching films/series on Windows via system audio (WASAPI loopback).

> **Core promise:** Watch authentic spoken Brazilian Portuguese, understand the exact meaning of words and chunks in their scene, and selectively preserve what is worth learning in the existing `BR::` Anki system.

> **BR Language v1.0 operating rule:** *Interpret the Portuguese first. Diagnose a specific learning need second. Make a card only when a fair and useful retrieval task exists.* ("Explain only" / no card is always a valid outcome.)

### Non-Negotiable Engineering Principles
1. **Zero dependency on paid/external APIs or subscriptions.** No DeepL, no cloud LLM APIs, no SaaS backends. Relying on DeepL is the easy/cheap way out; the core engineering point of this project is building a **self-hosted, context-aware local/home-server translation and linguistic system** that understands true scene context rather than word-for-word substitution. (Google Translate via `deep-translator` and `freedictionaryapi.com` remain only as legacy stopgaps until replaced.)
2. **Interpret, do not translate.** Every English caption line must be a meaning-faithful interpretation of a *complete finished sentence* using rolling dialogue context—never word-by-word, never Whisper's `translate` task. Preserve slang, colloquialisms, connected-speech reductions, profanity, tone, sarcasm, and regional nuance without sanitizing.
3. **Ultra-fast, RAM/bit-saving, smooth for a whole film.** No PyTorch, no Chromium/`QWebEngineView`, no heavy NLP frameworks that bloat RAM, no unbounded buffers or transcripts, no linear memory growth over 2–3 hours. Responsiveness matters: even 0.5 s of avoidable latency is significant.
4. **Clean MVC + OOP architecture.** Strict layer boundaries, interfaces (`App/interfaces/`) for every provider so local and home-server backends swap cleanly, declarations/constants at the top, `snake_case`, strong logging (`get_logger(__name__)`).
5. **No hallucinated linguistic facts.** Never fabricate lemmas, tenses, morphology, IPA, region tags, or cultural notes. Unknown data stays empty or explicitly marked `inferred=True`.

---

## 2. Hardware Split: Desktop + Home Server Laptop (Qwen)

The architecture runs **standalone on the Windows desktop** and supports optional **distributed inference on the owner's private home server** behind identical provider interfaces.

| Machine | Specs | Role in Subtitles-to-Anki |
|---|---|---|
| **Windows 11 Desktop** (primary) | Python 3.12 (`.venv`), RTX 4070 (verify active GPU; auto CPU fallback) | **Real-time critical path:** Qt Quick (QML) UI, WASAPI loopback capture, Silero VAD (ONNX, ~2 MB, <1 ms), `faster-whisper` ASR (CTranslate2), local SQLite Wiktextract + `br_spoken_lexicon` (<50 ms, 0 VRAM). |
| **Home Server Laptop** (Acer Predator Helios 300 PH315-52) | Intel i7-9750H (6c/12t), **GTX 1660 Ti (6 GB VRAM, no Tensor Cores)**, 16 GB DDR4 RAM, NVMe + SSD + external HDDs | **Self-hosted AI & Linguistic Compute (Pillar II, after Pillar I Digital Library):** Runs **Qwen** (quantized GGUF via `llama.cpp` with kernel-level CUDA/CPU optimization) for context-aware sentence interpretation (Path 2) and deep contextual disambiguation / Anki drafting (Stage 3b), keeping desktop GPU/RAM free for video + live ASR. |

### Hardware Efficiency Rules
- **Respect the GTX 1660 Ti's 6 GB VRAM ceiling (no Tensor Cores):** Do **not** run heavy reasoning models (like DeepSeek-R1 distills that emit slow `<think>` chains) or try to co-load Whisper + large NMT + 8B LLM simultaneously on the 1660 Ti.
- **Target Qwen setup for the Predator server:** A **non-reasoning multilingual Qwen instruct model** (e.g., **Qwen2.5-3B / Qwen3-4B with thinking disabled**, quantized GGUF `Q4_K_M` / `Q5_K_M`, ~2.2–3.0 GB VRAM) served via `llama.cpp` (`llama-server` OpenAI-compatible local HTTP endpoint) with KV-cache reuse / prompt prefix caching for rolling dialogue context.
- **Standalone guarantee:** No interface may assume the home server is online. If unreachable, the desktop degrades gracefully to local providers without breaking live captions.
### Predator Ubuntu Home-Server Setup Contract (For Server Setup Agent)
When setting up **Pillar II (Language Intelligence)** on the Acer Predator Helios 300 (Ubuntu + NVIDIA CUDA + GTX 1660 Ti 6 GB VRAM):
- **Service to run:** `llama-server` from [`ggml-org/llama.cpp`](https://github.com/ggml-org/llama.cpp) (Linux x64 CUDA build). Do **not** install PyTorch or heavy Python inference stacks on the server just for this.
- **Model (fits comfortably in 6 GB VRAM):**
  - Verified baseline: `Qwen/Qwen2.5-3B-Instruct-GGUF` (`qwen2.5-3b-instruct-q4_k_m.gguf`, **2.0 GB**).
  - Optional quality upgrade to benchmark on the 1660 Ti: `Qwen3-4B-Q4_K_M.gguf` (~2.5 GB, thinking disabled) or `Qwen2.5-7B-Instruct-Q4_K_M.gguf` (~4.7 GB — verify VRAM headroom if Pillar I services share the GPU).
- **Recommended `llama-server` launch command (systemd unit or Docker):**
  ```bash
  llama-server \
    -m /path/to/qwen2.5-3b-instruct-q4_k_m.gguf \
    --host 0.0.0.0 --port 8080 \
    -ngl 99 -c 2048 -np 2 --cache-reuse 256
  ```
- **API contract expected by the Windows desktop client (`App/services/qwen_translation_service.py` & `qwen_sense_service.py`):**
  - `GET /health` (or `GET /v1/models`) → HTTP 200 for live status indicator.
  - `POST /v1/chat/completions` (OpenAI-compatible JSON) supporting `cache_prompt: true`, `response_format: {"type": "json_object"}`, and `chat_template_kwargs: {"enable_thinking": false}`.
  - Open TCP port `8080` on LAN firewall (`ufw allow from <lan-subnet> to any port 8080 proto tcp`).
- **Desktop verification commands once server is live:**
  ```powershell
  .\.venv\Scripts\python.exe tools\qwen_server.py status --url http://<predator-ip>:8080
  .\.venv\Scripts\python.exe tools\qwen_server.py benchmark --url http://<predator-ip>:8080 --model qwen2.5-3b-instruct
  ```
  Then enter `http://<predator-ip>:8080` in **Settings → Self-Hosted Qwen Server → Apply & Connect** (or set `SUBTITLES_QWEN_URL`).

### Local Desktop `data/` Layout (Git-Ignored, Reproducible)
- `data/wiktextract_pt.db` (270.6 MB, 446,957 entries, 1,039,301 inflection links) — rebuild via `.\.venv\Scripts\python.exe tools\build_wiktextract_db.py --download`.
- `data/llama/llama-server.exe` (`llama.cpp` Windows x64 CUDA 12.4 + `cudart`).
- `data/models/qwen2.5-3b-instruct-q4_k_m.gguf` (2.0 GB).
- Local desktop run: `.\.venv\Scripts\python.exe tools\qwen_server.py start` (auto-detects `data/llama/` and `data/models/`).

---

## 3. Four-Path Real-Time Architecture

Live subtitles tolerate at most ~500 ms of avoidable delay. Deep linguistic analysis and Anki preparation must never share a queue or thread with live ASR.

```mermaid
flowchart TB
    A[WASAPI Loopback Audio] --> P1

    subgraph P1 [Path 1: Critical Path — Live ASR on Desktop]
        ASR[ICaptionSource\nSilero VAD ONNX + faster-whisper CTranslate2] --> CB[CaptionBuilder\nDisplayCaption <= 2x42 chars]
        ASR --> RB[RollingContextBuffer\nAudioSegment / TranscriptSegment / LinguisticSentence]
    end

    CB --> OVL[SubtitleBar.qml\nQt Quick GPU Overlay]
    RB --> P2
    RB --> P3

    subgraph P2 [Path 2: Fast Contextual Path — Self-Hosted Interpretation]
        TR[IContextTranslationProvider\nQwen llama.cpp on Server / Local CTranslate2 NMT] --> TC[(Context Translation Cache)]
    end

    TR -->|sentence_id + revision| OVL

    subgraph P3 [Path 3: Intelligence Path — Two-Stage Linguistic Analysis]
        S3A[Stage 3a: Fast Deterministic <50ms\nWiktextract SQLite + BrSpokenLexicon + MWE]
        S3B[Stage 3b: Async Deep Context\nQwen GGUF on Predator Server / Local]
        VAL[Structured Validator\nNo-Hallucination Gate]
        S3A --> VAL
        S3B --> VAL
    end

    VAL -->|request_id + progressive update| CARD[WordCardWindow.qml]
    VAL --> KR[(SQLite Cache & User Corrections)]

    subgraph P4 [Path 4: Learning Path — BR Language v1.0 Anki]
        REC[Two-Pass Recommender\nPass A Interpret -> Pass B Diagnose Need]
        DUP[Duplicate Checker\nAnkiConnect findNotes]
        PRV[Editable Card Preview\nUser Confirmation]
        EXP[IBrAnkiGateway\nAnkiConnect Export]
        REC --> DUP --> PRV --> EXP
    end

    VAL --> REC
```

### Path Budgets & Isolation Rules
1. **Path 1 (Critical — Live ASR, Desktop):** Dedicated audio capture + transcription threads. Never waits on translation, dictionary, LLM, or Anki. Target: **< 0.7–1.0 s** mean speech-to-display latency; bounded RAM over 60+ minutes.
2. **Path 2 (Fast Contextual — Sentence Interpretation):** Triggered on completed `LinguisticSentence` with `RollingContextBuffer` context. Bounded queue (depth 1–2); newer sentences supersede stale pending requests. Target: **< 500–800 ms**.
   - **Benchmark direction (100% self-hosted):** Benchmark **Qwen (3B–4B GGUF via `llama.cpp` with short context prompt & prefix caching)** vs. **CTranslate2 INT8 Opus-MT/MarianMT** (~150–250 MB RAM, CPU) on real colloquial Brazilian Portuguese dialogue (slang, reductions, multi-sentence context). **No DeepL or paid APIs.**
3. **Path 3 (Intelligence — Two-Stage Progressive Hover/Click Analysis):**
   - **Stage 3a (Fast deterministic, target < 50–100 ms, 0 VRAM):** Local indexed **Wiktextract SQLite** (lemmas, inflections, attested senses, MWEs) + curated **`br_spoken_lexicon`** (`tava`, `tô`, `pra`, `cê`, `né`, `dar mole`, `tô nem aí`). Delivered immediately to `WordCardWindow.qml`.
     - **RAM discipline:** **Do NOT use Stanza** (pulls in PyTorch, violating the no-torch rule) and **do NOT load spaCy `pt_core_news_lg`** (~700 MB–1.2 GB RAM). Rely on Wiktextract inflection tables + `br_spoken_lexicon` (< 15 MB RAM); only consider `spacy` `pt_core_news_sm` (~100 MB RAM) if dependency parsing proves necessary in benchmarks.
   - **Stage 3b (Deep contextual, async, on-demand — Qwen on Predator server / local):** Triggered on hover/click (cancellable immediately if pointer moves). Strictly scoped to what deterministic lookup cannot solve:
     - Contextual sense disambiguation (`manga` = mango vs. sleeve; `fui` = `ser` vs. `ir`)
     - Idiomatic / pragmatic meaning, register, sarcasm, and tone (`pode deixar`, `pois é`)
     - Generating 1 fresh everyday BR-PT learning example distinct from `source_sentence`
     - Recommending `BR::*` note type + fair `production_cue` (when the user requests Anki drafting)
4. **Path 4 (Learning — BR Anki):** Explicitly user-initiated ("Add to Anki"). Never blocks Paths 1–3; never auto-creates cards without editable preview and confirmation.

---

## 4. UI Architecture (Qt Quick / QML — Three Surfaces)

**Current & target UI stack:** Python 3.12 + **PySide6 Qt Quick (QML)** (`App/views/qml/`: `MainWindow.qml`, `SubtitleBar.qml`, `WordCardWindow.qml`, `Theme.qml`, `StyledComboBox.qml`, `ToggleSwitch.qml`) bridged to Python via `QObject` properties/signals/slots.
- **Keep Qt Quick (QML).** It is GPU-composited and uses **~40–80 MB RAM**. **Do NOT migrate to `QWebEngineView` (Chromium, 250–500+ MB RAM), Electron, or Tkinter.**
- Visual reference for the floating learner card: `Portuguese Learning Overlay on Vale Tudo.png` (dark, rounded, subtly translucent card over video).

### Three Surfaces (Do Not Cram Into One Dashboard)
1. **Watch / Tray Companion (`MainWindow.qml`):** Minimal primary screen—language, English-line toggle, Start/Stop listening, status (distinguishing model loading vs. active listening vs. errors), Anki status, `Preview overlay`, access to Session and Settings. Keep GPU/VRAM/VAD/recording/server controls tucked in Settings.
2. **Floating Subtitle Overlay (`SubtitleBar.qml`) — Highest UX Priority:**
   - Fixed-geometry, frameless, always-on-top, transparent window at bottom-center; **never resizes or wobbles** on partial updates or card hover.
   - Target language visually dominant (up to 2 lines × ~42 chars; split on punctuation, >1.2 s gap, or size; hold `max(1.5 s, 0.05 s/char)`).
   - English line subordinate, only shown for the matching `sentence_id`/`revision`; `"Translating…"` while pending; cleared immediately when stale; late arrivals discarded.
   - Partial text shown promptly and subtly distinguished; committed text authoritative.
3. **Floating Contextual Learner Card (`WordCardWindow.qml`) & Optional Session/Study View:**
   - Separate transparent window positioned above the hovered/clicked word with smooth GPU fade/slide animations.
   - **Hover persistence:** Stays open when moving cursor from word into card; closes on leave unless **Pinned**. Clicking/pinning freezes context even as live subtitles advance.
   - **Progressive rendering:** Displays `stage="fast"` immediately (clicked form, lemma/chunk badge, attested meaning, source sentence), then updates seamlessly when `stage="enriched"` arrives for the matching `request_id`.
   - **Compact card priority:** (1) Exact clicked form or highlighted chunk (`tô a fim de`), (2) Scene-accurate English meaning, (3) Lemma/POS/concise morphology, (4) Single-line primary BR-PT IPA + register/region/spoken-form note only when meaningful, (5) Exact verbatim source sentence + natural English interpretation, (6) Actions: `More details` (bounded scrollable), `Pin`, `Add to Anki`.
   - **Data-driven sections:** Hide empty fields; never dump a full conjugation table by default; never fabricate values.
   - **Session view:** Bounded/virtualized transcript (capped at 20,000 chars), recent lookup history, card preview. Clearing display must never silently delete WAV recordings or Anki notes.

### Qt / PySide6 Rules & Pitfalls
- **Threading:** Background threads **never** touch UI/QML objects. Marshal all callbacks to the GUI thread via Qt `Signal`s, and verify `sentence_id`/`revision`/`request_id` on the GUI thread before rendering.
- **MVC boundaries:** Views talk **only** to `AppController`. Views never import services for behavior (display helpers like `pick_forms` are the sole tolerated exception). Models contain zero Qt or I/O.
- **QWidget dialogs (e.g., `deck_picker.py`):** Keep `setStyle("Fusion")` (native Windows ignores QSS), use `Theme.font_css(...)` in widget QSS, never set `background` on blanket `QWidget`, and use `Theme.rgba(hex, alpha)` (no 8-digit hex in QSS).
- **WinAPI (`native_effects.py`):** Declare `argtypes`/`restype` and check return codes.

---

## 5. Context Reconstruction, Data Models & Provider Interfaces

### Five Separated Entities
| Entity | Purpose | Lifecycle |
|---|---|---|
| `AudioSegment` | 16 kHz mono PCM slice with absolute `start_sec`/`end_sec` | Capped ring buffer in memory |
| `TranscriptSegment` | Raw ASR emission (partial or committed) with `Word` tokens, timestamps, confidence, `revision` | Appended to rolling buffer; partials overwritten |
| `LinguisticSentence` | Reconstructed conversational sentence across pauses/ASR splits | Stored in `RollingContextBuffer` (default 20–50 sentences, max 200); survives overlay expiry |
| `DisplayCaption` | Visual 1–2 line chunk (~42 chars/line) for `SubtitleBar.qml` | Ephemeral; paced for reading |
| `LearningObject` | Canonical reusable linguistic unit (word, chunk, construction) | Persistent in SQLite when saved/referenced |

### Rolling Context Buffer (`ContextWindowConfig` — `App/services/context_buffer.py`)
- Decoupled from `SubtitleOverlay` so sentences leaving the screen retain context for translation and hover lookups.
- Configurable window: `preceding_sentences = 3` (adjustable 1–10), `following_sentences = 1` (when available), `max_context_chars = 1200`, `max_buffer_sentences = 200`.
- Immutable correlation IDs on all async requests: `session_id`, monotonic `sentence_id`, `revision`, and per-hover `request_id`.

### Core Data Models (`App/models/linguistic.py`, `App/models/br_anki_schema.py`, `App/models/word.py`)
- **`FieldProvenance`:** `source`, `confidence`, `inferred: bool`.
- **`Encounter`:** Verbatim `source_sentence`, `source_translation`, `clicked_text`, `clicked_span`, `resolved_span` (may expand to MWE chunk), `preceding_context`, `following_context`, timestamps, optional `media_source` (never fabricated).
- **`ContextualResolution`:** `request_id`, `stage` (`"fast"` | `"enriched"` | `"error"`), surface vs. canonical (`clicked_form`, `canonical_form`, `lemma`, `detected_chunk`, `grammatical_construction`, `part_of_speech`, `grammatical_identity`), contextual meaning (`contextual_meaning`, `literal_meaning`, `alternative_meanings`, `usage_note`), BR-PT metadata (`morphology`, `spoken_form`, `pronunciation`, `register`, `region`, `culture_context`), relations (`collocations`, `synonyms`, `antonyms`, `grammar_note`), strictly separated `source_sentence` vs. `learning_examples`, `existing_anki_note_ids`, `provenance`, `warnings`.
- **`LearningRecommendation` & `AnkiDraftNote`:** Recommended `BR::*` note type, permanent deck, `target_item`, `rationale`, `fields` (strictly matching frozen schema), `tags`, `duplicate_note_ids`.

### Provider Interfaces (`App/interfaces/`)
| Interface | Responsibility | Local / Server Implementations |
|---|---|---|
| `ICaptionSource` | Streaming audio → partial & committed words | `LocalVadWhisperSource` (wraps `VadTranscriber`), future `WhisperLiveSource` / `RemoteAsrSource` |
| `IContextTranslationProvider` | Context-aware sentence interpretation | `QwenTranslationProvider` (`llama.cpp` on Predator server or local), `LocalCTranslate2NmtProvider` (Opus-MT), `GoogleFallbackProvider` (legacy stopgap) |
| `ILexicalResource` | Offline structured lexicon, inflections, MWEs, BR reductions | `WiktextractSqliteResource` + `BrSpokenLexicon`, `FreeDictionaryFallback` (legacy stopgap) |
| `ISenseResolver` | Contextual disambiguation, idiom/tone nuance, learning examples, BR card drafting | `RuleBasedSenseResolver` (lightweight offline), `QwenSenseResolver` (`llama.cpp` on Predator server or local) |
| `IBrAnkiGateway` | Verify live `BR::*` models/fields, duplicate check, export confirmed `AnkiDraftNote` | `AnkiConnectGateway` (`anki_service.py`) |
| `IKnowledgeRepository` | Context-sensitive SQLite cache & user corrections | `SqliteKnowledgeRepository` (`word_cache.db`, WAL mode) |

---

## 6. Validation Gate & Lean SQLite Persistence

### Anti-Hallucination Gate (Deterministic Validator before UI / Anki)
1. **No fabricated metadata:** Unattested `region`, `tense`, `pronunciation`, `culture_context`, `literal_meaning`, `bridge_de` stay `None`/empty.
2. **Verbatim source preservation:** Enrichment/LLM layers may **never** rewrite `source_sentence`.
3. **Separate examples:** `learning_examples` must differ from `source_sentence` (normalized); if none is available, leave `example_pt`/`example_en` empty for user editing.
4. **Schema & tag hygiene:** `AnkiDraftNote.fields` keys must be a strict subset of live AnkiConnect `modelFieldNames`; tags must match `^[a-z0-9_]+(::[a-z0-9_]+)+$` within approved namespaces (§7.4).

### SQLite Cache (`word_cache.db`, WAL mode)
Separate static lexical facts from context-dependent interpretations—never cache translations by isolated word alone:
- `context_translations`: keyed by `(src_lang, tgt_lang, source_hash, context_hash, provider, model_version)`
- `context_resolutions`: keyed by `(src_lang, tgt_lang, clicked_form, sentence_hash, context_hash, provider, resource_version)`
- `user_corrections`: user-confirmed overrides (always take precedence)
- Keep learner state lightweight per BR Language v1.0: **do not** build an invented proficiency score, CEFR tracker, or exhaustive per-word mastery database.

---

## 7. Authoritative BR Language v1.0 Anki System

*Consolidated from `BR_Language_v1.0_Canonical_Specification.md` (FINAL v1.0, 2026-10-25), which supersedes the older September 2026 PDF on all design and pedagogical rules.*

### 7.1 Two-Pass Selection Procedure
1. **Pass A — Interpret the Portuguese:** Identify the meaningful unit (single word, fixed chunk, discourse marker, or productive construction), contextual sense, register, and spoken behavior. *Do not select a card merely because a word was clicked.*
2. **Pass B — Diagnose the unresolved learning need:** Is retrieval practice actually worth the spaced-repetition debt? **"Explain only" (no card) is a valid default.** Never auto-create cards or auto-generate extra morphology/choice/grammar siblings unless the user explicitly opts in.
3. **One review = one primary, gradeable task.** Store rich supporting fields if helpful; test one narrow objective.

### 7.2 `BR::Lexical` vs. `BR::Pattern` Boundary (Frozen v1.0)
- **`BR::Lexical`:** Conventional words, fixed idioms, conversational formulas, and discourse chunks learned as a whole—**even if their verb inflects or takes ordinary complements** (e.g., *pagar mico*, *dar certo*, *deixa eu ver*, *tipo assim*, *mandar bem*, *o jeito*).
- **`BR::Pattern`:** Generalizable **slot relationships / reusable frames** applied across many different fillers (e.g., *ter que + infinitive*, *precisar de + noun*, *acabar de + infinitive*, *ficar + adjective*).
- Surface similarity is not identity (e.g., *é que* has distinct discourse vs. structural uses; do not deduplicate on spelling alone).

### 7.3 Seven Frozen Note Types & Exact Ordered Field Contracts
Field spelling and order are frozen. Never silently rename fields, add new note families, or auto-create the legacy `"Subtitles to Anki"` note type.

| Note Type | Templates | Default Deck | Exact Ordered Fields |
|---|---|---|---|
| **`BR::Lexical`** (16) | Recognition; conditional Production | `01 Nouns` … `07 Interjections & Discourse` | `portuguese`, `meaning_en`, `production_cue`, `word_identity`, `lexical_pattern`, `morphology`, `literal_meaning`, `spoken_form`, `culture_context`, `example_pt`, `example_en`, `bridge_de`, `grammatical_identity`, `register`, `region`, `audio` |
| **`BR::Pattern`** (13) | Recognition; conditional Production | `08 Grammar & Patterns` | `prompt`, `pattern`, `meaning_en`, `usage_note`, `literal_meaning`, `spoken_form`, `culture_context`, `example_pt`, `example_en`, `bridge_de`, `register`, `region`, `audio` |
| **`BR::Choice`** (14) | Choice | Relevant lexical deck or `08` | `prompt`, `options`, `answer`, `meaning_en`, `decision_rule`, `contrast_note`, `spoken_form`, `culture_context`, `example_pt`, `example_en`, `bridge_de`, `register`, `region`, `audio` |
| **`BR::Morphology`** (15) | Morphology | `08 Grammar & Patterns` | `lemma`, `prompt`, `answer`, `meaning_en`, `form_label`, `morphology_rule`, `irregularity_note`, `spoken_form`, `culture_context`, `example_pt`, `example_en`, `bridge_de`, `register`, `region`, `audio` |
| **`BR::Grammar`** (14) | Grammar | `08 Grammar & Patterns` | `topic`, `prompt`, `answer`, `rule`, `why`, `contrast_note`, `spoken_usage`, `culture_context`, `example_pt`, `example_en`, `bridge_de`, `register`, `region`, `audio` |
| **`BR::Listening`** (14) | Listening | `09 Listening` | `audio`, `transcript_pt`, `meaning_en`, `listening_cue`, `spoken_form`, `reduction_note`, `word_identity`, `culture_context`, `example_pt`, `example_en`, `bridge_de`, `register`, `region`, `source` |
| **`BR::Culture`** (13) | Culture | `10 Culture & Context` | `topic`, `prompt`, `answer`, `context`, `why_it_matters`, `language_link`, `region`, `period`, `example_pt`, `example_en`, `source`, `image`, `audio` |

**Permanent Deck Hierarchy (`BR Portuguese::`):**
`01 Nouns`, `02 Verbs`, `03 Adjectives`, `04 Adverbs`, `05 Chunks & Expressions`, `06 Pronouns & Function Words`, `07 Interjections & Discourse`, `08 Grammar & Patterns`, `09 Listening`, `10 Culture & Context`.

### 7.4 Production Eligibility Gate, Taxonomy & Tags
- **Production gate (for all new notes):** A Production card is enabled **only** with a specific, fair, contextual `production_cue` (Lexical) or `prompt` (Pattern) that singles out the target without leaking it. A blank cue must **not** fall back to bare `meaning_en` on new notes.
- **Controlled taxonomy (`taxonomy::` — 0 to 2 tags max, never triggers cards):**
  - Noun: `foundation`, `distinction`, `abstract`, `lexical_pattern`
  - Verb: `simple_action`, `structural`, `high_range`, `irregular`, `support`, `idiomatic`
  - Chunk: `conversational`, `pragmatic`, `idiomatic`, `productive_frame`, `social_formula`
- **Allowed sparse tag namespaces (`dimension::value`, lowercase `snake_case`):** `pos::`, `taxonomy::`, `register::` (`neutral`/`informal`/`slang`/`formal`), `vulgarity::` (`strong`), `region::` (`bahia`/`northeast`/`sao_paulo` — only when materially regional), `spoken::` (`core`), `theme::`, `source::`, `culture::`, `grammar::`. Never emit routine tags for note type, status, CEFR, difficulty, or encounter counts. Display fields (`grammatical_identity`, `register`, `region`) stay human-readable.
- **Non-destructive live-collection policy:** On AnkiConnect startup, verify `modelNames`, `modelFieldNames`, and `deckNames`. Warn and block silent fallback if a `BR::*` model is missing. Never mutate live templates, bulk-reclassify existing `BR::Pattern` notes, or bulk-rewrite legacy tags without explicit backup and owner approval. Always run `findNotes` duplicate checks and show an editable preview before `addNote`.

---

## 8. Current Codebase State, Commands & Known Issues

### Module Map (`App/`)
- `main.py` — Entry point, rotating file logging (`logs/app.log`), `faulthandler` (`logs/faulthandler.log`), Qt application, QML `MainWindow`.
- `models/` — `word.py`, `config.py`, `reference_data.py`, `linguistic.py`, `br_anki_schema.py`.
- `interfaces/` — `transcription_engine.py`, `audio_recorder.py`, `voice_activity_detector.py`, `anki_gateway.py`, `definition_provider.py`, `translation_provider.py`, `cache_repository.py`.
- `services/` — `audio_capture_live.py`, `audio_conversion.py`, `audio_device_service.py`, `vad_service.py` (Silero ONNX), `whisper_service.py` (`faster-whisper` + hallucination guards), `vad_transcriber.py`, `segment_splitter.py`, `partial_stabilizer.py`, `caption_builder.py`, `context_buffer.py`, `br_spoken_lexicon.py`, `recording_store.py`, `definition_service.py`, `translation_service.py`, `cache_service.py`, `anki_service.py`, `anki_note_template.py`.
- `controllers/` — `app_controller.py` (facade), `transcription_controller.py`, `translation_controller.py`, `definition_controller.py`, `anki_controller.py`.
- `views/` — `main_window.py`, `subtitle_overlay.py`, `deck_picker.py`, `theme.py`, `native_effects.py`, and `qml/` (`MainWindow.qml`, `SubtitleBar.qml`, `WordCardWindow.qml`, `Theme.qml`, `StyledComboBox.qml`, `ToggleSwitch.qml`).
- `utils/` — `app_logger.py`, `text_utils.py`.

### Run, Test & Replay Commands (PowerShell — never chain with `&&`)
```powershell
# Run the app (imports are relative to App/)
Set-Location App; ..\.venv\Scripts\python.exe main.py

# Run automated unit tests (80/80 passing as of 2026-12-01)
.\.venv\Scripts\python.exe -m unittest discover -s tests

# Replay a recorded WAV through the real VAD+Whisper pipeline
.\.venv\Scripts\python.exe tools\replay_wav.py recordings\0001_2026-10-25_2142_small_pt_gpu.wav --model small --lang pt
```

### Key Tuning Constants
- Audio buffer cap: `MAX_BUFFER_SECONDS = 300` (`audio_capture_live.py`, deque + monotonic `total_chunks` cursor).
- VAD / segmentation: `SPEECH_THRESHOLD = 0.5`, `PAUSE_FRAMES = 10` (~320 ms; `5` / ~160 ms after 4 s), `MAX_SPEECH_SEC = 8.0` (split via `SegmentSplitter`), `CONTEXT_PROMPT_CHARS = 150`, partial inference every `0.6 s`.
- Captions: `MAX_CHARS_PER_LINE = 42`, `MAX_LINES = 2`, `GAP_NEW_CAPTION_SEC = 1.2`, hold `max(1.5 s, 0.05 s/char)`, `MAX_TRANSCRIPT_CHARS = 20_000`.

### Known Issues & Efficiency Cleanups Pending
1. **Unexplained native crash (historical):** App once exited with code 1 and no Python traceback; if it recurs, inspect `logs/faulthandler.log` first, then `logs/app.log`.
2. **Unverified:** 60-minute continuous film soak test (RAM, CPU, GPU thermals, WER against ground truth) has not yet been run.
3. **Legacy debt:** `Word.startTime`/`endTime` camelCase; `requests` unpinned in `requirements.txt`; loose root files (`live.wav`, personal `.wav`, `.claude/`) must not be deleted without asking.

---

## 9. Roadmap & Current Status (Updated 2026-12-01)

### Phase 1: Specification & Baseline — Done
- [x] Consolidate product, architecture, hardware/Qwen strategy, QML UI, and BR Language v1.0 Anki rules into `DEVELOPMENT.md` as the single source of truth.
- [x] Freeze all 7 `BR::*` note types, exact ordered fields, permanent decks (`BR Portuguese::01..10`), controlled tag validator, and recommender in `App/models/br_anki_schema.py`.
- [x] Capture repeatable baseline ASR metrics on `recordings/0001_...wav` (99 s) and `recordings/0002_...wav` (38 s).

### Phase 2: ASR Efficiency & Provider Proof — Local Efficiency Pass Done (streaming ASR benchmark optional)
- [x] **Benchmarked double-VAD (`vad_filter=True` vs `False` in `WhisperService`):** Kept `vad_filter=True` — measured ~17% **faster** on `0001` (`229 ms` vs `276 ms` mean) because faster-whisper's internal VAD trims silent padding (`CONTEXT_SEC` + pause tails).
- [x] **Greedy live partials (`beam_size=1, best_of=1`) + full-beam finals (`beam_size=5, best_of=2`):** Added `fast: bool` to `ITranscriptionEngine.transcribe` and wired `VadTranscriber._transcribe_partial` to use `fast=True` with identical final transcripts.
- [x] **16 kHz mono ring buffer on ingest + O(k) deque tail slicing:** `AudioCaptureLive` downsamples 48 kHz stereo → 16 kHz mono int16 on ingest via zero-drift block averaging (`AudioConverter.pcm_chunk_to_mono_16k_int16`) and slices tails in O(k) via `itertools.islice(reversed(...))`. Measured on `0001` (99 s): audio buffer RAM **6.0× smaller** (`18.13 → 3.02 MB`; `57.6 → 9.6 MB` at 5-min cap), non-Whisper CPU overhead **2.0× faster** (`1187 → 594 ms`), total Whisper compute **29% faster** (`33.96 → 24.12 s`, mean `235.8 → 166.3 ms`).
- [x] Replaced stray `print()` calls in `whisper_service.py`, `vad_service.py`, and `audio_capture_live.py` with `get_logger(__name__)` (eliminating Windows `cp1252` `UnicodeEncodeError`).
- [ ] Optional: benchmark candidate streaming ASR (e.g., WhisperLive behind `ICaptionSource`) against `VadTranscriber` if needed.

### Phase 3: Bilingual Contextual Interpretation (Self-Hosted) — Core Wiring Done (live Qwen benchmark pending)
- [x] Stable bottom-anchored target-language captions with toggleable English line (`SubtitleBar.qml` + `EN` toggle synced with companion window and tray).
- [x] Thread-safe configurable `RollingContextBuffer` (`App/services/context_buffer.py`) wired into `TranslationController` → `AppController` → `MainWindow` with `(sentence_id, revision)` stale-callback rejection.
- [x] Context-sensitive SQLite translation cache (`context_translations` table in `App/services/cache_service.py`) keyed by `(source_lang, target_lang, source_hash, context_hash, provider, model_version)`.
- [x] Self-hosted Qwen `llama.cpp` adapter (`App/services/qwen_translation_service.py`) with KV-cache prefix reuse (`cache_prompt: true`), thinking disabled, rolling context prompt, and graceful fallback when offline (configured via `SUBTITLES_QWEN_URL` / `SUBTITLES_QWEN_MODEL` or `configure_qwen_translation`).
- [x] **Live Qwen2.5-3B-Instruct Q4_K_M benchmark (RTX 4070, `llama-server` CUDA 12.4, `--cache-reuse 256`):**
  - **Path 2 (20 colloquial BR-PT sentences):** mean **`148.8 ms`**, p50 **`135.9 ms`**, p90 **`222.7 ms`**! Correctly resolved context-dependent homographs (`Olha o tamanho dessa manga!` → *"Wow, look at this mango!"* vs `Olha o rasgo nessa manga!` → *"Check out this rip in the sleeve!"*) and slang (`Beleza, pode deixar comigo.` → *"Sure thing, I got this."*, `Tô a fim de ficar em casa mesmo, tô quebrado.` → *"I want to stay home, I'm broke."*). Note: 3B occasionally misses subtle idioms (`Manda ver`, `Pois é`) — worth comparing Qwen3-4B / Qwen2.5-7B on the Predator server or desktop once tested.
  - **Stage 3b (6 hover sense lookups):** mean **`841.4 ms`**, p50 **`832.3 ms`**; prompt should be tightened slightly so 3B defines the *clicked word* (`manga` = "mango" / "sleeve") rather than summarizing the whole sentence.
  - **Stage 3a (`data/wiktextract_pt.db`):** Built from `kaikki.org` Portuguese dump (**270.6 MB**, **446,957 entries**, **1,039,301 inflection links**); live offline lookups **`0.06–0.29 ms`** with 0 VRAM.

### Phase 4: Floating Dictionary & Linguistic Intelligence — Stage 3b Wired (Offline Wiktextract SQLite next)
- [x] GPU-accelerated Vale Tudo floating card (`WordCardWindow.qml` + `App/views/subtitle_overlay.py`) with hover persistence, click-to-pin, single-line BR-PT IPA, and bounded scrollable `More details`.
- [x] `App/services/br_spoken_lexicon.py` (53 BR-PT spoken reductions/slang/regional forms, MWE chunk detector, Wiktionary valency cleaner, context-aware sense ranker) wired into `SubtitleOverlay`.
- [x] **M1 Stage 3b Contextual Sense Resolver:** Added `ISenseResolver` (`App/interfaces/sense_resolver.py`), `QwenSenseService` (`App/services/qwen_sense_service.py`) with deterministic anti-hallucination gate (blocks source-sentence duplication in `learning_example_pt`, strips `<think>` tags, marks `inferred=True`), `context_resolutions` SQLite cache, progressive `fast` → `enriched` updates with `request_id` staleness guard in `SubtitleOverlay`, and `tools/qwen_server.py` (launcher + health probe + 20-sentence BR-PT benchmark).
- [x] **M2 Offline Stage 3a & Full Chunk Highlighting:** Added `tools/build_wiktextract_db.py` (`kaikki.org` Portuguese JSONL → compact indexed SQLite `data/wiktextract_pt.db` with `entries` + reverse `inflections` index), `App/services/wiktextract_service.py` (offline-first in `DefinitionService` with online fallback), and multi-word chunk span highlighting (`activeChunkWordIds` in `SubtitleOverlay` + `SubtitleBar.qml`).

### Phase 5: BR Language v1.0 Anki Integration — M3 Implemented (live Anki verification pending)
- [x] Frozen `BR::*` schemas, permanent decks, tag validator, and recommender in `App/models/br_anki_schema.py`.
- [x] Live AnkiConnect schema verification (`verify_br_model`, `verify_br_decks`), duplicate check (`find_duplicates`), export-time duplicate recheck (`add_br_note`), and `store_media_file` across `anki_gateway.py`, `anki_service.py`, `anki_controller.py`, and `app_controller.py`.
- [x] **M3 BR Language v1.0 Compliance & Scene Audio:** Added two-pass `has_learning_need=False` ("explain only") support, frozen `BR::Lexical` vs. `BR::Pattern` boundary (`is_productive_pattern`), Production eligibility gate (`validate_production_cue`), controlled taxonomy vocabulary + max-2 limit, in-memory `AudioCaptureLive.extract_wav_clip` (`±150 ms`), Scene Audio bar (Sentence/Word toggle + `▶ Play` preview + AnkiConnect upload) and built-in `"Subtitles to Anki"` fallback for new users without `BR::*` models in `App/views/deck_picker.py`.
- [ ] Verify end-to-end export against the owner's live local Anki collection.

### Phase 6: UI Revamp — Implemented (M4 Study View & Qwen Settings Done)
- [x] GPU-accelerated Qt Quick (QML) companion window (`MainWindow.qml`), system tray icon, async model loading, dirty-config reload, single Settings route, `Preview overlay`, and Win32 dark-brush resize flicker fix (`native_effects.py`).
- [x] **M4 Expanded Study View & Qwen Settings:** Upgraded Session view to a 2-tab virtualized Study view (`Dialogue` bilingual cards with timestamps + `Lookups` history with `In Anki` badges) and added the **Self-Hosted Qwen Server (llama.cpp)** configuration + live `Test` connection panel in Advanced Settings.

### Phase 7: Stability & 60-Minute Proof — Pending
- [x] Automated unit test suite green: 93/93 tests passing (`tests/`).
- [ ] Run a 60-minute continuous film session verifying RAM, VRAM, CPU, thermals, partial→final stability, stale translation removal, hover/pinned card behavior, and live `BR::*` export.

### Non-Goals
- Paid/external translation or LLM APIs (DeepL, OpenAI, SaaS backends)
- PyTorch, Stanza, Chromium (`QWebEngineView`), Electron, or giant spaCy `_lg` models
- Automatic card generation or automatic morphology/choice sibling creation
- Mutating live `BR::*` templates or bulk-migrating existing notes without backup and approval
- Training/fine-tuning an LLM or building a bloated proficiency/CEFR tracker

### Next Session Action Plan (Added 2026-12-01 — Ready for Tomorrow's Agent)

**1. Immediate Bug Fixes (Confirmed in Live YouTube Screenshots):**
- **Fix Study Sidebar `"Loading meanings..."` stall (`App/views/subtitle_overlay.py`):**
  - In `_open_card()`, when `self._sidebar_visible` is `True`, call `_ensure_details_loaded(word_id)` immediately on hover (not only on click/pin).
  - In `_apply_full_details()`, call `self._apply_details_to_view(det_payload)` whenever `self._card_expanded or self._sidebar_visible` (previously gated only on `_card_expanded`).
- **Fix `WiktextractService` POS & Sense Ranking (`App/services/wiktextract_service.py`):**
  - Strongly deprioritize non-lexical POS (`character`, `symbol`, `letter`, `punct`, `name`) and archaic/rare/honorific senses so common words never return garbage (e.g. `o` returned `"CHARACTER: The fifteenth letter of the Portuguese alphabet"` instead of `"ARTICLE: the"`).
  - Merge senses across multiple POS rows for the same word (`entries WHERE word_lower=?`) instead of picking only 1 row, so `Meanings` shows all real grammatical uses (`o` = article *"the"* + pronoun *"him/it"*).
- **Persist & Auto-Connect Qwen Settings (`App/views/main_window.py` + small JSON config):**
  - Save Qwen URL/model (`http://127.0.0.1:8080` or Predator LAN IP) and auto-probe on startup so Stage 3b contextual disambiguation and Path 2 Qwen translation activate automatically whenever `llama-server` is running.

**2. Context-Awareness & Linguistic Quality Upgrades:**
- Pass **all candidate senses from all matching POS entries** in `WiktextractService` + the **rolling dialogue context** from `RollingContextBuffer` into `QwenSenseService` (Stage 3b) so Qwen picks the exact right attested sense for the scene (e.g. `tocar` = *"to play"* in music context vs *"to touch"*; `o` = *"the"* before a noun) rather than guessing blind.
- Ensure `br_spoken_lexicon` entries (`tava`, `tô`, `pra`, `cê`, `né`, MWE chunks) always take priority over raw Wiktionary `"eye dialect"` glosses in both the Glance Card and the Study Sidebar.
- Benchmark `Qwen3-4B-Q4_K_M` (thinking disabled) or `Qwen2.5-7B-Instruct-Q4_K_M` against `Qwen2.5-3B` on `tools/qwen_server.py benchmark` for idiomatic BR-PT accuracy (`Manda ver`, `Pois é`, `Paguei mó mico`).

**3. Language Reactor / Migaku-Grade Learning Features:**
- **Clickable individual words inside the Study Sidebar's Live Dialogue Feed** (`StudySidebar.qml`) so you can click any word in any past sentence directly inside the sidebar without bouncing back to the bottom overlay.
- **Word status highlighting on subtitles & sidebar:** Subtle visual cue for words already exported to Anki (`In Anki`) or marked `Known` vs. `Learning` (stored lightly in SQLite).
- **Keyboard-first watching flow:** `←`/`→` step between words on the subtitle bar, `R` replay real scene audio clip, `S` toggle Study Sidebar, `A` open Anki preview, `Esc` dismiss.
- **Overlay ergonomics:** Draggable subtitle bar position + user-adjustable font size & pill opacity in Settings.
- **Live Anki end-to-end verification:** Test real `BR::*` export + `±150 ms` scene audio upload (`storeMediaFile`) against live Anki Desktop.

**4. Phrases, Idioms, Sayings & Arbitrary Multi-Word Selection:**
- **Wiktextract multi-word n-gram lookup (`App/services/wiktextract_service.py`):** `data/wiktextract_pt.db` already contains thousands of Portuguese multi-word idioms, sayings, and proverbs in `entries.word_lower`; query 2–4 word windows around the hovered token (< 1 ms) in addition to `br_spoken_lexicon` so phrases/sayings are detected automatically offline.
- **Arbitrary phrase selection (`SubtitleBar.qml` & `StudySidebar.qml`):** Support `Shift+Click` or drag-select across 2–6 consecutive words to look up *any* phrase/saying (even ones not in Wiktionary), highlighting the full selected span and sending it to Qwen Stage 3b for natural idiomatic meaning + `literal_meaning` + `BR::Lexical` (`05 Chunks & Expressions`) Anki drafting.

### Verification Gates
No phase is complete until: (1) targeted `unittest` suite passes, (2) real WAV replay or live viewing session confirms behavior, (3) UI is visually verified, (4) memory/thread cleanup is checked, and (5) status is reported honestly.

### Agent Operating Rules
- **Read `DEVELOPMENT.md` first** — it is the single source of truth.
- Never introduce paid/external APIs (DeepL, etc.), PyTorch, or Chromium.
- Never alter `BR::*` fields/templates or auto-create cards without editable preview and user confirmation.
- Views call `AppController` only; background threads emit Qt `Signal`s only.
- Confirm before deleting files, renaming modules, or adding heavyweight dependencies.
- Update `DEVELOPMENT.md` when architecture, schemas, or status change; do not create extra markdown files unless asked.

