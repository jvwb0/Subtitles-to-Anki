# Subtitles-to-Anki Development Plan

## Purpose

This document is the source of truth for product direction and implementation decisions.
It is intended for maintainers and coding agents. When code, tests, UI, or documentation
conflict with this document, this document wins unless the owner explicitly approves a change.

## Product Definition

The first release is a **personal hybrid product**: it is both a bilingual subtitle viewer
and a contextual language-learning tool. It is aimed primarily at the owner's use, with
GitHub usability as a later requirement.

The initial proof is not a public release or installer. It is a complete, stable experience
for watching a film or series, understanding Brazilian Portuguese through an unobtrusive
overlay, and choosing whether to create an existing BR:: Anki card.

The target language is Brazilian Portuguese. The target UI language is English. Brazilian
Portuguese should be presented as contemporary, spoken language, including slang,
colloquialisms, regional usage, reductions, profanity, tone, and culture.

## Core Product Promise

> Watch in Brazilian Portuguese, understand the exact meaning of words and chunks in
> context, and selectively preserve what is worth learning in Anki.

The application does not exist to generate a large generic dictionary. It exists to make
the gap between hearing Portuguese and learning Portuguese as small as possible.

The primary target is the word or chunk the viewer selects. A sentence is supporting
context, not the retrieval objective.

## Experience Pillars

1. **Bilingual subtitles remain primary**
   - The target-language subtitle is visually dominant.
   - The English line is supporting context.
   - English and Portuguese may use a one-key or toolbar toggle.
   - "Translating..." is acceptable while a complete-sentence translation is pending.
   - Stale translations must never appear under a different or newer sentence.

2. **Clicking a word explains it**
   - Clicking or hovering a word must explain the item first.
   - It must not automatically create an Anki card.
   - The exact clicked form and the intended learning item may be different.

3. **Context comes before memorization**
   - General definitions are less important than the meaning of the item in this scene.
   - The exact subtitle sentence and timestamp are retained for context.
   - Source examples and learning examples are separate concepts.

4. **Anki is focused, atomic, and existing-system-aware**
   - Every card has one primary retrieval objective.
   - The existing BR:: note types and fields are authoritative.
   - The app recommends, previews, and allows confirmation before adding a card.
   - Rich dictionary information must not become a giant generic card.

5. **The interface stays out of the video**
   - The overlay is floating, compact, rounded, dark, and slightly translucent.
   - The subtitle remains unobtrusive while normal full-screen viewing continues.
   - A hover card is the default interaction.
   - Moving onto the card keeps it open.
   - Moving away closes it unless it is pinned.
   - An optional expanded study/dashboard mode may exist later.

## Subtitle Dictionary

The subtitle dictionary is a separate information layer from Anki.

When a word or chunk is selected, the interface should initially show:

- Clicked form
- Lemma or canonical form
- Part of speech or chunk type
- Contextual English meaning
- Short pronunciation/spoken-form information
- Original subtitle sentence
- Natural English interpretation
- "More details"
- "Add to Anki"

Expanded details may include:

- Other meanings relevant to the context
- Morphology and conjugation information
- Noun gender, article, and useful forms
- Pronunciation and connected-speech reductions
- Register and regional usage
- Synonyms and meaningful contrasts
- Antonyms only when useful
- Collocations and common constructions
- Idioms, profanity, culture, and context
- Grammar in short contextual sections
- New everyday Brazilian Portuguese examples

The initial lookup must not automatically display a full conjugation table.

Examples are classified as:

- **Source example:** exact subtitle sentence, show, episode, and timestamp when available
- **Learning example:** new natural Brazilian Portuguese and an English interpretation

The source example is not automatically reused as an artificial learning example.

## Expression and Chunk Recognition

Fixed and meaningful chunks must be modeled as chunks, not as separate words with no
relationship. Examples include dar mole, ter que, tava, and saudadade.

Initial implementation should prioritize individual words. Basic multi-word selection may
be added without implementing a full linguistic chunk engine in the first proof.

Do not invent chunk data as a large generic word-by-word translation.

## Recognition Strategy

Recognition is the process of converting audio into accurate, clickable words.

The first proof must benchmark candidate engines using the repository's existing real
audio recordings and a full-session observation. Accuracy, speed, lag, pauses, word
timing, language quality, CPU, GPU, RAM, and long-session stability all matter.

### Candidate directions

- Existing faster-whisper/VAD pipeline
- Collabora WhisperLive
- WhisperLiveKit
- Windows Live Captions as a fallback or fast provider

The default recognition provider must not be selected from repository popularity or
dependency size alone.

The implementation must use a provider abstraction so recognition providers can be
switched without changing UI or card logic.

The provider contract must preserve:

- Partial and committed text
- Clickable word text
- Start/end timestamps where available
- Confidence where available
- Sentence or segment context
- Provider identity
- Session stability

Whisper's English translation task must not be used for the bilingual subtitle path.

## Translation Strategy

The main subtitle translation must translate a complete finished sentence using its
surrounding context. It must not be a word-by-word translation and must not use Whisper
translation task mode.

The first proof should benchmark existing provider quality and context handling:

- Existing Google translation provider
- DeepL API
- LibreTranslate
- A maintained local sentence model if it is genuinely lightweight enough

The first provider is not final. Provider selection must follow real Portuguese-to-English
quality measurements and usage cost.

Translation services implement a common provider interface. The UI and cache depend on
that interface, not on provider-specific behavior.

## Translation Cache

Exact and context-aware completed-sentence translations may be cached in SQLite.

A cache entry must include enough provenance to remain understandable:

- Source language
- Target language
- Source text
- Translated text
- Previous sentence context
- Provider
- Provider/model version if available
- Timestamp
- Optional source context or show identifier

Caching must not slow subtitle rendering or block the GUI thread.

The cache is only a sentence translation cache. It is not a substitute for a learner
dictionary or a source for Anki morphology and sense data.

## Full Dictionary Data

The long-term dictionary source will be a context-aware Brazilian Portuguese learner
resource, not the generic `senses[0]` result from the current online dictionary.

A selected word should be resolved to:

- Exact clicked form
- Lemma
- Conjugation or morphological identity
- Part of speech
- Contextual sense
- Alternative senses
- Register
- Region
- Gender/article where relevant
- Spoken realization
- Collocations
- Relevant examples

A local LLM or improved linguistic model may later assist sense selection and idiom
understanding, but it remains optional and off the live ASR critical path.

No provider may fabricate a lemma, tense, morphology, culture, or form. Unknown
information must remain unknown or be marked as inferred.

## Anki System

The existing BR Language system specification is authoritative:

`BR_Language_System_Specification_2026-09-20.pdf`

The existing note types are:

- `BR::Lexical`
- `BR::Pattern`
- `BR::Choice`
- `BR::Morphology`
- `BR::Grammar`
- `BR::Listening`
- `BR::Culture`

The app must not replace these note types, add fields to them, or invent cards silently.
It must use the existing field schemas and templates.

### BR::Lexical

The normal card for a noun, verb, adjective, adverb, chunk, idiom, slang, proverb,
interjection, discourse marker, or fixed expression.

Fields:

- portuguese
- meaning_en
- production_cue
- word_identity
- lexical_pattern
- morphology
- literal_meaning
- spoken_form
- culture_context
- example_pt
- example_en
- bridge_de
- grammatical_identity
- register
- region
- audio

### Specialist Note Types

- **BR::Pattern:** reusable constructions with slots
- **BR::Choice:** contrasting Portuguese choices in a specific context
- **BR::Morphology:** one exact form retrieval objective
- **BR::Grammar:** reusable grammatical systems
- **BR::Listening:** hearing and recognizing real spoken Portuguese
- **BR::Culture:** culturally or historically significant knowledge

The exact field contracts and template source remain in the PDF specification.

## Card Creation Workflow

Card creation is always user-confirmed in the first release:

1. Identify the selected exact form.
2. Identify the lemma, canonical item, chunk, or construction.
3. Gather relevant linguistic information already available.
4. Recommend the smallest appropriate existing BR:: note type.
5. Recommend a default deck from the permanent deck structure.
6. Populate relevant existing fields.
7. Show an editable card preview.
8. Allow the user to change the note type or learning objective.
9. Check for duplicates.
10. Export to Anki through AnkiConnect.

Do not automatically generate additional cards for morphology, grammar, synonyms,
or contrast unless the user explicitly requests or confirms them.

## User Interface

The visual reference for the first floating dictionary interaction is:

`Portuguese Learning Overlay on Vale Tudo.png`

The reference uses a dark, slightly translucent floating card over a video. It should
be interpreted as an interaction reference, not as a replacement for the existing
BR Anki card templates.

### Viewing Experience

- Full-screen video or application remains unobstructed.
- The subtitle overlay is compact and stable.
- Target-language text is visually dominant.
- English appears below it when enabled.
- The subtitle layout must not wobble on partial text updates.
- Partial text should be visually distinguished if necessary, but final text remains
  authoritative once committed.

### Floating Dictionary Card

- Rounded dark/translucent surface
- Clear clicked-word heading
- Lemma and contextual meaning
- Compact grammatical metadata
- Original or source sentence
- English interpretation
- Pronunciation action when available
- Expandable details
- Pin/add to Anki actions
- Hover persistence when the cursor enters the card
- Pinned state for longer study

The basic card should prioritize essential information. Rich details are expandable.

### Main Window

The main application should be a small tray companion by default:

- Target language
- English-line toggle
- Start/stop
- Recognition mode or status
- Optional study window
- Settings
- Deck and Anki status

The technical model, GPU, WASAPI, and recording controls are advanced settings, not
the primary workflow.

### Expanded Study Window

The later dashboard may show:

- Session transcript
- Recent lookup history
- Selected word details
- Learning example
- Card preview
- Deck and note status

It must not replace the floating viewing experience.

### Theme

The app should follow a stable user-selected light/dark theme and optionally follow
Windows. The first proof does not require a theme switcher to determine behavior.

## Architecture

The application remains MVC/OOP and follows the existing layer boundaries:

- Models contain plain data only.
- Views depend on the AppController facade.
- Views never call ASR or provider implementations directly.
- Controllers orchestrate services.
- Services implement interfaces.
- Background work never touches widgets.
- Qt signals marshal callbacks to the GUI thread.

## Provider Abstraction

Create provider-level abstractions for recognition and translation:

```text
ICaptionSource
  start
  stop
  partial callbacks
  committed callbacks

ITranslationProvider
  translate(full_sentence, previous_context, source_lang, target_lang)
```

Recognition implementations may include:

- Existing faster-whisper/VAD pipeline
- WhisperLive
- WhisperLiveKit
- Windows Live Captions

Translation implementations may include:

- DeepL
- LibreTranslate
- Existing Google provider
- Local sentence model

No service may be imported directly by a view.

## Word and Session Models

Words should remain data objects rather than UI labels.

The minimum `Word` contract should include:

- Exact text
- Sentence membership
- Absolute start/end time where available
- Confidence
- Partial/confirmed/revised state
- Clicked span or chunk span
- Lemma or learning item after lookup
- Contextual meaning
- Detailed lookup result
- Source provenance

Sentence data should include:

- Full source sentence
- English translation
- Previous sentence context
- Partial/committed state
- Start/end timestamps
- Source show/session metadata

## Roadmap

### Phase 1: Specification and baseline

- Preserve this document as the product source of truth.
- Extract the exact Anki schemas and templates already defined in the BR specification.
- Confirm that no existing templates or fields need silent modification.
- Capture baseline results on the existing real WAV recordings.

### Phase 2: ASR integration proof

- Integrate one mature streaming ASR provider behind `ICaptionSource`.
- Feed the existing WASAPI/16 kHz audio pipeline into it.
- Map partial and committed callbacks into existing words and sentences.
- Benchmark delay, stability, accuracy, CPU, GPU, RAM, and long-session behavior.
- Compare against the existing pipeline and candidate providers.
- Keep word timestamps and context intact.

### Phase 3: Bilingual sentence rendering

- Display stable target-language captions.
- Add English as a toggleable second line.
- Translate only complete finished sentences.
- Carry previous 1-2 sentence context into provider requests.
- Add provider and translation caching.
- Drop stale callbacks after the visible sentence changes.

### Phase 4: Floating dictionary

- Replace the generic hover card with the new compact contextual card.
- Resolve exact forms and lemmas.
- Build part-of-speech, morphology, register, region, and spoken-form sections.
- Keep rich details expandable.
- Support hover persistence and pinning.
- Add exact source-sentence context.

### Phase 5: BR Anki integration

- Read existing Anki note types and fields through AnkiConnect.
- Recommend note type and deck by learning objective.
- Produce editable field previews.
- Reuse existing templates rather than defining new cards in Python.
- Check duplicate notes.
- Export only after confirmation.

### Phase 6: UI revamp

- Replace the technical control panel with a tray companion.
- Apply a deliberate dark/translucent overlay design.
- Add a compact settings screen.
- Add a focused session/study window behind the overlay.
- Preserve system theme behavior and Windows-native light/dark compatibility.
- Remove the RAM label and model/recording controls from the default UI.

### Phase 7: Stability and proof

- Run a 60-minute session.
- Verify memory and CPU stability.
- Verify partial-to-final transitions.
- Verify stale translation removal.
- Verify hover/pinned card behavior.
- Verify duplicate Anki detection.
- Verify exact source context and card preview.

## Non-Goals for the First Proof

- A public installer
- A subscription or SaaS backend
- Training or fine-tuning an LLM
- Automatic card generation
- Automatic morphology-card generation
- Giant conjugation tables
- Google as the long-term canonical translation authority
- Replacing the existing BR Anki templates
- Rebuilding Windows Live Captions
- Adding a user marketplace or custom decks
- Microphone recording as the primary source
- Offline/local translation unless it wins measured benchmarks

## Verification Gates

No phase is complete until:

1. The smallest targeted test suite passes.
2. A real WAV or real viewing session confirms the behavior.
3. The UI is visually reviewed.
4. Memory and thread cleanup are verified.
5. Stale callbacks and duplicate text are checked.
6. The behavior is documented and agents can reproduce it.

## Agent Operating Rules

- Read this document before changing product, UI, ASR, translation, or Anki behavior.
- Do not silently change recognition or translation providers.
- Do not alter BR:: fields or templates without explicit review.
- Do not add large generic card fields or invent note types.
- Do not expose implementation settings on the primary screen.
- Do not use direct service imports in views.
- Do not touch widgets from background threads.
- Use Qt signals to move callbacks to the GUI thread.
- Cache translations and learner data in the existing repository conventions.
- Keep source examples and learning examples separate.
- Preserve existing behavior unless the change is explicitly approved.
- Prefer a thin adapter around a maintained library over reimplementing streaming logic.
- Record benchmark results rather than claiming quality from a repository description.

## Design Reference

- Visual overlay: `Portuguese Learning Overlay on Vale Tudo.png`
- BR Anki architecture: `BR_Language_System_Specification_2026-09-20.pdf`
- Existing project context: `PROJECT_CONTEXT.md`
- Existing agent rules: `AGENTS.md`
