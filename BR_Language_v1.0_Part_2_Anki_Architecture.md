# BR Language v1.0 — Part 2: Anki Architecture and Card Standards

**Status:** Finalized **normative design specification** for BR Language v1.0, 25 October 2026. **Not an implementation-change report.**  
**Scope:** Note families, schema contracts, deck placement, tag policy, card creation and review behavior, quality gates, and safe reconciliation with the exported Anki collection.  
**Depends on:** *BR Language v1.0 — Part 1: Learning Philosophy and Linguistic Decision Principles*.  
**Baseline:** *BR Language — Canonical System Specification*, 20 September 2026, §§6–7 and Appendices A–E; `BR Portuguese.apkg` and its non-destructive audit, 25 October 2026.

## Authority and precise meaning of “finalized”

This document **settles how BR Language is designed to work**. Its normative rules supersede conflicting Anki-level guidance in the September 20 snapshot, while preserving the philosophical conclusions of Part 1. It does **not** certify that every rule has been applied to the live deck, change any Anki templates, or report a completed migration. **A documented design is not the same as a verified implementation.**

The export proves that `BR::Lexical` and `BR::Pattern` exist in the exported material; it does **not** prove that five other note types are absent from the full live Anki installation. Likewise, field-presence gaps in existing notes do not invalidate the intended design. The migration/verification work is tracked separately in §14.

---

## 1. Governing model: unit → learning need → note → review

The binding order is the two-pass framework from Part 1:

1. **Pass A: interpret the Portuguese.** Identify the meaningful word, conventional expression, or productive construction; establish contextual sense, usage, grammar, and any material spoken properties. **Do not select a card merely because the object is a word or chunk.**
2. **Pass B: diagnose the unresolved learning need.** Is the learner missing recognition, production, lexical choice, inflection, general grammar, listening discrimination, or cultural knowledge? Could retrieval practice usefully address it? **“No card” remains a correct outcome.**
3. **Choose the minimum fitting note family and retrieval direction.** One primary, fair-to-grade objective per card. Do not automatically generate all possible task types.
4. **Store rich supporting information; display only what serves that review.** A note's fields are its structured learning record, not a demand to display every nonempty field during every review.
5. **Use an existing note when it already covers the intended object and learning question.** A new sense, contrast, or genuinely different learning objective may justify a new record or specialist note.

### 1.1 Terms that must remain distinct

| Term | Meaning | Example |
|---|---|---|
| **Encounter** | Observed input or communicative intention | Hearing *não deu* in a conversation |
| **Linguistic object** | Conventional meaningful unit or construction | *dar certo*, not necessarily the clicked token *deu* |
| **Grammatical identity** | Linguistic type/function | Verb, noun, chunk, discourse marker, construction |
| **Learning taxonomy** | Salient pedagogical behavior | `taxonomy::verb::high_range` or `taxonomy::chunk::idiomatic` |
| **Note** | Anki record with the corresponding named fields | One `BR::Lexical` note for a distinct use |
| **Card** | A particular retrieval task rendered from a note | Recognition of that expression; optional production of it |
| **Deck** | Broad, stable study partition | `BR Portuguese::05 Chunks & Expressions` |
| **Tag** | Controlled filtering label | `register::slang`, `region::bahia` |

**Hard rule:** The note family is **not** a part of speech, a register, or a subtype of vocabulary. A lexical item may be assessed through Choice or Listening. A verb may have a Lexical note and a distinct Morphology note only if the second task is worth studying.

---

## 2. The seven note families are retained

These **seven** families and their retrieval functions remain the canonical v1.0 design. **Recognition and production are separate card templates inside two of the families, not extra families.**

| Note type | Primary tested ability | Template(s) | Typical home |
|---|---|---|---|
| `BR::Lexical` | Recognize a conventional word/chunk and, when justified, retrieve it for a specific communicative meaning | Recognition; optional Production | Lexical deck 01–07 |
| `BR::Pattern` | Recognize and/or actively apply a generalizable construction with slots | Recognition; optional Production | 08 Grammar & Patterns |
| `BR::Choice` | Choose between competing Portuguese alternatives in a defined context | Choice | Relevant lexical deck; 08 when structural |
| `BR::Morphology` | Retrieve one exact required form of a known lemma | Morphology | 08 Grammar & Patterns |
| `BR::Grammar` | Retrieve/apply one transferable grammatical principle | Grammar | 08 Grammar & Patterns |
| `BR::Listening` | Decode actual spoken Portuguese from sound | Listening | 09 Listening |
| `BR::Culture` | Recall a culturally important fact/relationship needed for interpretation | Culture | 10 Culture & Context |

**Do not add families** for “slang,” “travel,” “idioms,” “verbs,” “a movie,” or “sentence mining.” Those are linguistic identities, tags, sources, or presentation contexts, not new retrieval objectives.

### 2.1 Classification boundaries

**`BR::Lexical` versus `BR::Pattern`:** The target is Lexical when the conventional item or its function is learned as a whole, even if it inflects or takes ordinary complements: *pagar mico*, *dar certo*, *deixa eu ver*. The target is Pattern when learning is about a **productive relationship** to apply in new sentences: *ter que + infinitive*, *precisar de + noun*, *acabar de + infinitive*. A plus sign, conjugated verb, or replaceable noun **does not independently establish** Pattern status. A recurring verb+complement relation may appear as `lexical_pattern` supporting a Lexical note even when a separate Pattern note would be possible. Create that specialist note only when the frame itself deserves retrieval.

**`BR::Choice` versus Lexical nuance:** `word_identity` may explain how *jeito* differs from *forma*. Choice is warranted when actively selecting the right form in a specific scene is the weak skill. The Choice front must contain enough context to make one answer best; if alternatives are equally natural, rewrite the prompt or do not generate the card.

**`BR::Morphology` versus lexical `morphology`:** The Lexical field stores relevant object-specific behavior; Morphology tests one form, such as *fazer* + **eu, present** → *faço*. Do not create broad conjugation tables as review tasks.

**`BR::Grammar` versus Pattern:** Pattern tests an actively reusable slot/frame; Grammar tests a general rule not adequately represented by one lexical frame. Prefer concrete applied prompts to abstract grammar trivia when practical.

**`BR::Listening` versus `spoken_form`:** Use Listening if the obstacle is hearing actual connected speech, rather than merely knowing that *cê* is a colloquial form of *você*. A transcript without audio is not a Listening note.

**`BR::Culture` versus `culture_context`:** Lexical/structural context belongs on the relevant note. Standalone Culture is only for cultural/historical understanding that deserves its **own** retrieval task.

**Surface duplicates are not semantic duplicates:** *é que* can fulfill different discourse/structural functions. Inspect function and context before merging or reclassifying; do not deduplicate on spelling alone.

---

## 3. Deck hierarchy and placement rules

The canonical study partitions from the September 20 specification are unchanged:

```text
BR Portuguese
├── 01 Nouns
├── 02 Verbs
├── 03 Adjectives
├── 04 Adverbs
├── 05 Chunks & Expressions
├── 06 Pronouns & Function Words
├── 07 Interjections & Discourse
├── 08 Grammar & Patterns
├── 09 Listening
└── 10 Culture & Context
```

1. **Lexical notes** live in 01–07 according to the principal identity of the **meaningful unit**, not where a clicked word originally appeared. Multiword lexical idioms normally belong in 05; conversational discourse markers in 07; stand-alone common nouns in 01; verbs in 02.
2. **Pattern, Morphology, and Grammar** usually live in 08, including productive verb frames.
3. **Choice** is placed near the lexical category being contrasted or in 08 if primarily a grammatical decision; choose one sensible home and avoid duplicate copies in multiple decks.
4. **Listening** lives in 09; **Culture** lives in 10.
5. **Slang, Bahia, profanity, sources, and themes are properties**, not permanent deck branches. Use tags only when they add actual retrieval/filtering value.
6. New cards should not default to the top-level `BR Portuguese` deck unless explicitly intended; treat existing root-level cards as audit cases, not grounds for deletion.

**Verified export:** seven of these ten subdecks occur in the supplied package, alongside six cards at the parent level. `06 Pronouns & Function Words`, `09 Listening`, and `10 Culture & Context` were **not included** in that export. They remain part of the documented target hierarchy; their actual status in the full installation is **not verified**.

---

## 4. Exact note-field contracts

**Field spelling and order are part of the note-type contract.** Do not rename them casually; changes can affect Anki templates, imports, and mappings. This section preserves the field names from September Appendix A. “Minimum” means minimum for a **new, acceptable learning note**, not an instruction to delete or invalidate old notes with missing data.

### 4.1 `BR::Lexical`

**Exact ordered fields (16):**

```text
portuguese
meaning_en
production_cue
word_identity
lexical_pattern
morphology
literal_meaning
spoken_form
culture_context
example_pt
example_en
bridge_de
grammatical_identity
register
region
audio
```

**New-note minimum:** `portuguese`, `meaning_en`, and normally a matched `example_pt` + `example_en`. The semantic anchor must correspond to an identified sense/function. If a real example cannot be established reliably, **hold the candidate for clarification** rather than invent one. `production_cue` is **required only when a Production card is intentionally enabled**.

**Field placement:** `portuguese` stores a headword/chunk (nouns with a fitting article; lexical verbs in infinitive; fixed chunks intact). `word_identity` describes native semantic boundaries and nuance; `lexical_pattern` stores object-linked complements/collocations; `morphology` stores only salient object-specific form information; `literal_meaning` contains useful compositional insight; `spoken_form` contains reductions/connected speech; `culture_context` contains a relevant compact cultural note. `grammatical_identity`, `register`, and `region` are **human-readable display** fields; tags are for filtering. `bridge_de` is supplemental, not mixed indiscriminately into `meaning_en`.

**Recognition front:** Portuguese object (optional audio) → recall natural meaning/function and relevant use. **Production front:** an intentionally constructed, contextual/conceptual cue → retrieve the target Portuguese lexical object. A bare English gloss that admits many acceptable forms **fails the production-quality gate** unless additional context genuinely singles out the target.

### 4.2 `BR::Pattern`

**Exact ordered fields (13):**

```text
prompt
pattern
meaning_en
usage_note
literal_meaning
spoken_form
culture_context
example_pt
example_en
bridge_de
register
region
audio
```

**New-note minimum:** `pattern`, `meaning_en`, `usage_note`, and normally matched `example_pt` + `example_en`. The `pattern` must name a genuinely **generalizable relationship** and clearly indicate slot types where needed (e.g., **noun** versus **infinitive**). `prompt` is required **only for enabled Pattern Production** and must specify a communicative scenario or slot-retrieval task, not simply restate the English translation.

**Recognition front:** Portuguese construction → recall its function and how slots behave. **Production front:** a sufficiently specific situation/frame cue → produce the target structure. `usage_note` contains why/where the construction works, not a spare register field.

### 4.3 `BR::Choice`

**Exact ordered fields (14):**

```text
prompt
options
answer
meaning_en
decision_rule
contrast_note
spoken_form
culture_context
example_pt
example_en
bridge_de
register
region
audio
```

**New-note minimum:** `prompt`, `options`, `answer`, `decision_rule` and normally `example_pt` + `example_en`. `options` contain the real Portuguese alternatives; `answer` must be among them; `decision_rule` explains why the selected answer is **best in this specific context**. `contrast_note` explains how the other choices differ. A Choice card with multiple equally defensible answers **must not be used** as a single-answer recall task.

### 4.4 `BR::Morphology`

**Exact ordered fields (15):**

```text
lemma
prompt
answer
meaning_en
form_label
morphology_rule
irregularity_note
spoken_form
culture_context
example_pt
example_en
bridge_de
register
region
audio
```

**New-note minimum:** `lemma`, an **exact** `prompt`, `answer`, `form_label`, and normally matched examples. Specify person/number/tense/mood or other relevant dimensions; do not use a vague cue like “past of *dar*” when several past forms are possible. `morphology_rule` and `irregularity_note` support the answer when useful but should not turn the review into a chart. The lemma's basic lexical meaning belongs in Lexical knowledge, not repeatedly restated in Morphology.

### 4.5 `BR::Grammar`

**Exact ordered fields (14):**

```text
topic
prompt
answer
rule
why
contrast_note
spoken_usage
culture_context
example_pt
example_en
bridge_de
register
region
audio
```

**New-note minimum:** `topic`, `prompt`, `answer`, `rule`, and normally matched examples. Test one portable distinction or application. `why` contains the helpful structural explanation, especially in comparison to English/German where material; `spoken_usage` records how Brazilians actually realize the rule in conversation. Do not turn a Grammar card into an encyclopedic explanation quiz.

### 4.6 `BR::Listening`

**Exact ordered fields (14):**

```text
audio
transcript_pt
meaning_en
listening_cue
spoken_form
reduction_note
word_identity
culture_context
example_pt
example_en
bridge_de
register
region
source
```

**New-note minimum:** **playable audio**, accurate `transcript_pt`, and a natural `meaning_en` sufficient to judge comprehension. Optional `listening_cue` can provide non-spoiling context. The **front** must preserve the sound-decoding task; do not reveal the full transcript or translation before playback. The **back** reveals actual words and the pronunciation/reduction feature worth noticing. `example_pt`/`example_en` are optional secondary examples, not replacements for the actual source transcript. `source` is lightweight and useful only as needed; no encounter-history database.

### 4.7 `BR::Culture`

**Exact ordered fields (13):**

```text
topic
prompt
answer
context
why_it_matters
language_link
region
period
example_pt
example_en
source
image
audio
```

**New-note minimum:** `topic`, `prompt`, `answer`, `context`, and `why_it_matters`; `language_link` when applicable. Create a culture note for worthwhile interpretive knowledge, not isolated trivia. `region` and `period` describe relevant setting, not guesses. `example_pt`/`example_en`, source, image, audio are conditional.

### 4.8 Cross-family field rules

- **Empty optional data stays empty.** Do not fabricate a spoken form, regional association, grammatical explanation, audio, or cultural note simply to populate every field.
- **Exact field semantics matter.** `register` is not a dumping ground for grammar: *“need + de”* belongs in `lexical_pattern`/`usage_note`, not `register`; “phrase (fixed structure)” is not a `region`.
- **Meaning, identity, and recall cue are different.** `meaning_en` is a natural access anchor; `word_identity` / `usage_note` communicate native semantic or constructional behavior; `production_cue`/`prompt` are **purpose-built retrieval questions**.
- **Examples normally come in matched pairs**, demonstrating the same sense/register/structure and natural meanings. One strong example by default; a second only if it adds genuinely distinct reusable knowledge. Multiline or HTML-packed examples in older notes are review cases, not automatically errors.
- **No gratuitous verb tables.** Put essential forms in `morphology`; dedicate `BR::Morphology` cards to genuinely difficult active form retrieval.
- **HTML and formatting:** preserve valid Anki markup when present, but do not require complex HTML to convey an ordinary point. Rendering templates must not leak raw formatting or show empty panels.

---

## 5. Recognition versus production: final eligibility rules

This section resolves the largest conflict between Part 1 and the **current exported templates**.

### 5.1 They are separate retrieval abilities

Recognition asks: **“When I encounter this Portuguese object or structure, do I understand it?”** Production asks: **“Given a specific intended meaning or situation, can I retrieve the right Portuguese object or construction?”** Understanding does not automatically imply production is necessary, fair, or timely.

### 5.2 Production eligibility gate

For every **new** Lexical/Pattern note, Production is **enabled only when all are true**:

1. Active retrieval is a meaningful learner objective for this item.
2. The front includes a **specific, contextual cue** (`production_cue` or `prompt`) that makes the targeted answer sufficiently identifiable.
3. The prompt does not simply expose the Portuguese answer or allow materially different equally natural answers without accounting for them.
4. The intended answer and any foreseeable alternatives can be graded fairly. Natural variants may be acceptable; the learner must not be penalized for an equally idiomatic answer.
5. The content is accurate and matched to the same sense/function as the recognition side.

If not: **create recognition only, keep an explanation, or make no card**. A blank cue must **not** silently authorize a new English-gloss-to-Portuguese Production card.

**Worked contrast:** A front that merely says “to work out” is not enough to force *dar certo* instead of *funcionar* or other phrases. A cue describing an informal Brazilian response about a plan succeeding, with enough context to distinguish the expression, is more defensible. Even with a strong cue, an equally natural alternative should be accepted or the card redesigned.

### 5.3 Template design contract — new versus existing

**Target future behavior:** New `BR::Lexical` Production cards depend on a **nonempty, validated `production_cue`**; new `BR::Pattern` Production cards depend on a **nonempty, validated `prompt`**. Recognition remains possible without a production cue. The Anki card-creation condition must actually suppress the unused card rather than render an empty front.

**Existing export behavior:** Both note types currently **always generate two cards**. Their production fronts use a fallback: `meaning_en` when `production_cue`/`prompt` is blank. The export contains **345 of 520 Lexical notes with no `production_cue`** and **34 of 34 Pattern notes with no `prompt`**. These are **legacy states to review**, not proof that 379 cards should be deleted.

**Non-destructive rule:** **Do not blindly edit shared card templates** to suppress fallback cards in the live collection. Anki may mark old cards as empty, omit new cards, or alter review behavior. Preserve scheduling until a copied collection has been tested and individual existing notes reviewed. A **design-level condition** is finalized here; the **safe rollout** is deferred to the implementation audit (§14).

**Grading principle:** Anki's usual self-grading is not exact-string testing. A correct natural Portuguese alternative should not automatically count as failure merely because it differs from the stored headword. Reword or eliminate cards that produce persistent unfair ambiguity.

---

## 6. Taxonomy: controlled descriptors, not competing card families

The September taxonomy values are retained. They describe salient pedagogical properties and **do not themselves cause cards to be created**.

### 6.1 Existing noun values (retain)

| Taxonomy tag | Use |
|---|---|
| `taxonomy::noun::foundation` | Concrete/foundational high-value noun |
| `taxonomy::noun::distinction` | Main difficulty is distinguishing near neighbors |
| `taxonomy::noun::abstract` | Abstract, nuanced, or socially complex noun |
| `taxonomy::noun::lexical_pattern` | Collocation/complement structure is central to use |

### 6.2 Existing verb values (retain)

| Taxonomy tag | Use |
|---|---|
| `taxonomy::verb::simple_action` | Straightforward action/use |
| `taxonomy::verb::structural` | Argument pattern/structural behavior is central |
| `taxonomy::verb::high_range` | Broad, common semantic range |
| `taxonomy::verb::irregular` | Irregular form behavior is pedagogically salient |
| `taxonomy::verb::support` | Light/support-verb combination is central |
| `taxonomy::verb::idiomatic` | Verb-centered conventional/idiomatic sense |

### 6.3 Existing chunk values (retain)

| Taxonomy tag | Use |
|---|---|
| `taxonomy::chunk::conversational` | Reusable conversational chunk |
| `taxonomy::chunk::pragmatic` | Primary value is discourse or social function |
| `taxonomy::chunk::idiomatic` | Conventional idiom with nontransparent or specialized meaning |
| `taxonomy::chunk::productive_frame` | Generalizable frame with replaceable slots |
| `taxonomy::chunk::social_formula` | Conventional greeting/response/politeness formula |

### 6.4 Multi-label rule (resolved)

- **Not theoretically exclusive:** An irregular verb may also be high-range; an idiom may also be pragmatic. A single taxonomy forced into mutual exclusivity would misrepresent the learning object.
- **Operational restraint:** Apply **one best descriptor when it adds value**; add a **second only if the second dimension materially improves filtering or teaching**. More than two requires an explicit reason and is unusual. **Zero is acceptable** when taxonomy offers no practical gain.
- **Taxonomy does not encode urgency:** `verb::irregular` does not demand a Morphology card; `chunk::productive_frame` does not demand a Pattern card without a learning need.
- **Do not invent adjective/adverb taxonomy series** for artificial completeness. The recorded `taxonomy::noun::derived` in the export is **not** a frozen value; mark it for review instead of silently deleting it or adding it to the vocabulary.

---

## 7. Tags and metadata: one clear purpose each

Tags organize and filter; **fields explain**. The canonical syntax is **lowercase snake_case with hierarchical namespace separators `::`**. Values should be short, consistent, and genuinely helpful. Do not create routine tags that mirror note family, scheduling state, learner mastery, difficulty, CEFR level, or every source encounter.

### 7.1 Allowed namespaces and scope

| Namespace | What it labels | Existing canonical examples |
|---|---|---|
| `pos::` | Grammatical identity (mostly lexical objects) | `pos::noun`, `pos::verb`, `pos::adjective`, `pos::adverb`, `pos::chunk`, `pos::pronoun`, `pos::preposition`, `pos::conjunction`, `pos::interjection`, `pos::discourse_marker` |
| `taxonomy::` | Pedagogically relevant behavior | The noun/verb/chunk values from §6 |
| `register::` | Social level/register, **not** the mere fact of spoken use | `register::neutral`, `register::informal`, `register::slang`, `register::formal` |
| `vulgarity::` | Profanity force only when material | `vulgarity::strong` (the established example; new scales require evidence and deliberate definition) |
| `region::` | Meaningful geographic association | `region::bahia`, `region::northeast`, `region::sao_paulo` |
| `spoken::` | Particularly salient everyday/spoken-language trait | `spoken::core` |
| `theme::` | An actually useful thematic filter | `theme::kitchen` |
| `source::` | Broad source filtering only when useful | `source::series` |
| `culture::` | Interpretation-critical cultural context | `culture::afro_brazilian` |
| `grammar::` | Specific structure worth filtering | Keep controlled, introduce values only when justified |

**These are namespaces, not a command to tag every note ten times.** `pos::` is a strong default for unambiguous Lexical items; `taxonomy::`, `region::`, `source::`, and theme/culture tags are conditional. A missing optional tag is not an error. The display fields `grammatical_identity`, `register`, and `region` remain human-readable and should not be replaced by raw tag strings on review cards.

### 7.2 Clarify three commonly confused properties

- **Register:** *neutral*, *informal*, *slang*, *formal*. A phrase can be ordinary conversational Portuguese without being slang. Use readable variants in the `register` field; avoid inconsistent HTML entities or capitalization during future normalization.
- **Spoken usage:** neutral expressions may be very frequent in speech. `spoken::core` tracks a genuinely useful spoken-priority characteristic, not a second register. `spoken_form` holds actual reduction/pronunciation behavior; do **not** enter “spoken” as if it were a sound change.
- **Region:** São Paulo/Bahia are priority lenses for teaching, **not** reasons to label nationwide expressions regional. Use `region` only for supported materially relevant variation, not for all words commonly heard in those places.

### 7.3 Legacy tags: preserve before mapping

The export still contains **28 distinct tags**, among them `verb`, `spoken`, `slang`, `noun`, `verb_pattern`, `marked`, `a1`, `daily`, and `Phrase`. It also contains `taxonomy::noun::derived`, not frozen in September's taxonomy. **No automatic global search/replace** is authorized by this specification.

**Future normalization protocol:** back up → inventory by note ID and current tag → determine actual meaning → map only unambiguous cases (e.g., verified `verb` for verb notes to `pos::verb`) → manually review ambiguous cases → dry run → check counts/notes → perform approved changes. **Preserve legacy strings until migration is explicitly approved.** Do not infer `register::slang` from every occurrence of a colloquial word or `region::bahia` from the learner's target region.

---

## 8. Content-placement and information budget

This table is the **normative location for the same fact**. Specialist note families are justified when a separate recall task is required, not simply because a rich base note mentions them.

| Knowledge or weakness | Store / teach primarily in | Add specialist note only when… |
|---|---|---|
| Natural meaning anchor | `meaning_en` | No extra note merely for a synonym gloss |
| Native semantic identity/limits | Lexical `word_identity` | Choice needed to practice a consequential alternative |
| Object-bound collocation, complement, habitual partner | Lexical `lexical_pattern` | Productive frame itself needs retrieval → Pattern |
| Object-specific form behavior | Lexical `morphology` | Exact form repeatedly fails → Morphology |
| Connected-speech reduction or pronunciation | `spoken_form`; Listening `reduction_note` | Hearing is the actual weakness → Listening |
| Literal composition of idiom/profanity | `literal_meaning` | Only when it improves understanding, not as another routine card |
| Sociocultural context of word/phrase | `culture_context` | Cultural fact/relationship deserves active retrieval → Culture |
| Generalizable syntactic principle | Grammar `rule` / `why` | A Grammar card would usefully test it |
| Portuguese-versus-Portuguese lexical competition | `word_identity` explanation; Choice `decision_rule` | Learner needs actual discrimination practice |
| Existing specific encounter/source | Context attached to interpretation; `source` when family supports it | Do not build a history of every occurrence |

**Keep reviews visually lean:** clear large retrieval target; compact relevant answer; supplemental sections only when populated. Preserve the restrained gray/white, mobile-friendly style established by September Appendix E. This section defines design behavior; it does **not** silently replace or claim to have retested HTML/CSS across all seven note types.

---

## 9. Card-construction standard

### 9.1 Front-side requirements

An acceptable front should be:

- **Atomic**: one primary retrieval request, not “translate, conjugate, explain its history, and write a sentence.”
- **Answerable**: enough context for the intended response, without giving the answer away.
- **Fair**: no false one-to-one English equivalence; legitimate natural alternatives accepted or ambiguity eliminated.
- **Consistent**: cue and expected answer refer to the same grammatical identity, tense, sense, register, and communicative function.
- **Short enough for review**: the detail belongs on the back or in supporting fields.

### 9.2 Back-side requirements

The back presents the **expected answer** and the minimum explanation needed for learning: natural meaning, semantic/structural decision rule, high-value collocation, and ideally a natural fresh Portuguese example with English meaning. A longer explanation can exist in the fields but should not bury the answer.

### 9.3 Example policy

**Default: one excellent novel usage example**, ideally short, contemporary, and genuinely spoken. It demonstrates the precise sense, word order, complement, colloquial tone, or contrast being taught. Use **two** only when each demonstrates a materially different and reusable use. Avoid generic repetitive sentences chosen only because they're about travel. Keep authentic source text when relevant to a Listening task, but do not confuse source utterance with the **new example** field. Match Portuguese and English examples faithfully.

### 9.4 Production prompts that work

| Weak/ambiguous | Better design target |
|---|---|
| `to work out` → *dar certo* | Scenario and register in which a speaker says a plan **worked out**; acceptable alternatives considered |
| `need` → *precisar de* | “Say you need **help** using the verb + required noun complement” → *preciso de ajuda*; tests **de**, not generic “need” |
| `past of fazer` → *fez* | “*fazer*, **ele/ela**, **pretérito perfeito**” → *fez* |
| “way” → *jeito* | Use Choice if the specific objective is selecting *jeito* over a plausible alternative in an utterance |

These are **design illustrations**, not orders to replace existing notes. The production task should correspond to the note family: a Lexical cue retrieves a conventional lexical expression; a Pattern cue retrieves a reusable relationship; Morphology retrieves a specific form.

---

## 10. Note selection procedure (operational version of Part 1)

**Step 1 — Identify meaningful target.** Full word? Fixed chunk? Discourse function? Inflected form? Generalizable relation? Clarify context first; do not presume a single subtitle token is a lexical object.

**Step 2 — Check knowledge.** Does the existing deck already represent **this meaning/function, construction, and learning objective**? Do not deduplicate merely on written form or create new notes for every inflection. Conversely, two uses spelled the same may be distinct.

**Step 3 — Ask the review-debt question.** Is there a demonstrated or explicitly desired learning need worth recalling? If no, **explain only**.

**Step 4 — Choose primary retrieval objective** rather than choosing by part of speech:

| If the central unresolved question is… | Select… |
|---|---|
| “What does this conventional word/phrase mean or do?” | Lexical Recognition |
| “Can I retrieve this conventional item for a specific intention?” | Lexical Production, **if cue is fair** |
| “How does this reusable construction work?” | Pattern Recognition or Production as appropriate |
| “Which of these Portuguese expressions fits this precise context?” | Choice |
| “What exact inflected form should I say?” | Morphology |
| “What reusable grammar distinction governs the sentence?” | Grammar |
| “What did I actually hear in this audio?” | Listening |
| “What culturally important connection do I need to remember?” | Culture |

**Step 5 — Build and validate** the smallest acceptable record. Reject poor examples, contradictory use notes, hallucinated regional claims, misplaced data, or unusable production prompts.

**Step 6 — Only then create/save**, and only as requested/approved. Extra cards require separate needs; richness of the original encounter is not enough.

---

## 11. Concrete boundary cases from the exported deck

These are **classification recommendations to review**, not edits or retroactive judgments about scheduling.

| Existing entry | Current exported location/type | v1.0 interpretation / action |
|---|---|---|
| *pagar mico* | `BR::Pattern` | **Lexical fixed idiom** by Part 1; review note conversion case-by-case, not bulk |
| *dar certo* | `BR::Pattern` | **Lexical conventional expression**; separate Pattern only if a genuine productive generalization is the target |
| *ir levando* | `BR::Pattern` | Likely conventional lexical expression in this use; inspect context and actual card before any move |
| *tipo assim* | `BR::Pattern` | Conversational/pragmatic chunk rather than slot frame in common filler use; review as Lexical |
| *deixa eu ver* | `BR::Pattern` | Formulaic conversational unit; Lexical in the use described in Part 1 |
| *mandar bem* / *mandar mal* | `BR::Pattern` | Conventional idiomatic combinations; likely Lexical; inspect specific learning need |
| *ter que + infinitive* | `BR::Pattern` | **Retain as productive Pattern** |
| *acabar de + infinitive* | `BR::Pattern` | **Retain as productive Pattern** |
| *precisar + de* / *precisar de* | Two Pattern strings | Check whether same noun-complement frame was recorded twice; standardize slot notation only after distinguishing intended use |
| *ficar + adjective* | `BR::Pattern` | Productive change-of-state relationship; Pattern fits; individual colloquial adjective combinations may separately be Lexical |
| *é que* | Both Lexical and Pattern | Inspect discourse/function and construction; the shared string alone does not justify merging |
| *o jeito* | `BR::Lexical` | Useful positive reference for native identity, contextual cue, and relevant collocations |

**Borderline warning:** *ficar puto*, *dar risada*, *não dar*, and *vamos ver* may have generalizable grammar and conventional phrase behavior. Classify based on their **specific target sense and intended retrieval objective**, not a universal rule that every multiword unit must be Lexical.

---

## 12. Existing implementation inventory — observed, not inferred

The **supplied export** contains:

| Measure | Observed |
|---|---:|
| Notes | **554** |
| Cards | **1,108** |
| `BR::Lexical` notes | **520** |
| `BR::Pattern` notes | **34** |
| Other included note-type records | **0** |
| Lexical notes with nonempty `production_cue` | **175** |
| Lexical notes with empty `production_cue` | **345** |
| Pattern notes with nonempty `prompt` | **0** |
| Lexical notes without `example_pt` | **11** |
| Notes with no tags | **67** |
| Distinct tag strings | **28** |
| Embedded media entries | **0** |

The exported Lexical and Pattern **field names and field order match** September Appendix A; each has Recognition and Production templates. All 554 notes produce two cards in the export. This is not evidence that recognition/production have both been intentionally chosen for each note.

### 12.1 What the export does *not* establish

- Whether `BR::Choice`, `BR::Morphology`, `BR::Grammar`, `BR::Listening`, and `BR::Culture` exist in the **full live collection** with zero notes or were never created.
- Whether the three absent subdecks exist in the live collection but were not included in this export.
- Whether every existing note conforms to our qualitative meaning, pronunciation, and example standards.
- How Anki will handle scheduling if the card templates or note types are changed in the live installation.

**Therefore:** the statement in the September snapshot that all seven were “Built” is **a historical project claim**, not independently verified by this exported package. Part 3 must word the current implementation inventory accordingly.

---

## 13. Compatibility and non-destructive change policy

1. **No schema rewrites from the document alone.** Preserve existing note type names, field order, note IDs, card IDs, tags, and scheduling until an explicit reviewed migration exists.
2. **No bulk conversion of Pattern notes just because the philosophy classifies their target as lexical.** Existing review history matters. A classification exception can be documented until a safe move is tested.
3. **No blanket disabling/deleting of production siblings** with missing cues. The future cue gate is binding for **new authoring**; implementation requires backup and template-by-template verification in a **copy** of the collection.
4. **No blind tag normalization.** Every mapping must retain traceability; keep uncertain legacy tags for manual classification.
5. **No deduction that absent note types/decks were never implemented** based on this limited export alone.
6. **No automated creation of specialist cards** simply because the rich fields contain grammar, spoken, cultural, or synonym information.
7. **Keep the existing visual language** (gray background, white rounded panels, readable target, mobile-safe restrained layout); review changes only to support quality and card eligibility.

### 13.1 Existing-template behavior that must change *eventually*, not immediately

The current exported production cards fall back to `meaning_en`. That was a documented **migration convenience**, not the final teaching standard. For **future new notes**, lack of a fair `production_cue` / `prompt` must mean **no active Production task**. Implement that only after a duplicate-collection test confirms recognition cards survive, existing production scheduling is protected or explicitly migrated, and no “empty card” cleanup inadvertently removes material.

---

## 14. Reconciliation checklist for Part 3 and later execution

This checklist is **not unfinished philosophy**: it records implementation actions intentionally not performed while finalizing documentation.

| Area | Normative decision now fixed | Implementation verification still needed |
|---|---|---|
| Seven families | Retain exact schemas in §4 | Check unused live note types and their actual fields/templates |
| Recognition/production | Distinct tasks, specific cues, conditional creation for **new** notes | Dry-run card-generation behavior on a copy; preserve old schedules |
| Lexical vs Pattern | Conventional unit vs productive relationship | Review individual exported candidate notes |
| Taxonomy | Retain documented values; normally 0–2 salient descriptors | Review old tags including `taxonomy::noun::derived` |
| Tags | Namespaced, sparse, meaningful; register/spoken/region separate | Audit and map legacy tags non-destructively |
| Field content | Conform to semantic contracts, matched examples | Fix misplaced register/region values and missing examples with context |
| Decks | Ten canonical partitions | Confirm actual live deck inventory |
| Styling | Keep established understated mobile layout | Recheck each of seven templates and optional-field rendering |
| Documentation | This section is the v1.0 Anki architecture baseline | Integrate Part 1 + Part 2 and clean superseded snapshot claims |

**Part 3 is a documentation consolidation task**, not a mandate to alter the Anki collection. Future technical integration with the separate subtitle application remains **out of scope**.

---

## 15. Frozen decisions — Part 2 completion record

| Decision area | Final v1.0 rule |
|---|---|
| **Anki families** | Exactly seven approved note families, with Lexical/Pattern recognition and **eligible** production as separate card tasks |
| **Selection** | Object interpretation first; retrieval need second; **no-card** remains allowed |
| **Lexical vs Pattern** | Conventional whole vs reusable construction; ordinary inflection never alone makes something a Pattern |
| **Fields** | Preserve September exact field names and order, with minimum-content gates for new records |
| **Production** | No new production card without useful practice need and a specific, fair cue; do not silently force ambiguous English prompts |
| **Taxonomy** | Retain existing noun/verb/chunk labels; nonexclusive but sparse (usually one, exceptionally two) |
| **Tags** | `dimension::value`, lowercase; tags filter and fields teach; no automatic completeness tagging |
| **Examples** | One new natural high-value example by default, two only when materially different; reliable matching EN |
| **Decks** | Ten stable study partitions; no proliferation of source/slang/region decks |
| **Duplicate review** | Same spelling does not prove same function; related inflection does not itself justify another Lexical note |
| **Migration safety** | No destructive action, automatic reclassification, mass renaming, card deletion, or loss of scheduling history |
| **Implementation honesty** | Two note types are export-verified; status of the remaining five requires live verification |

**Completion test:** Given a properly interpreted Portuguese object and a defined learner need, this document now specifies a **single justified review objective**, its family, required fields, cue-quality criteria, tags/deck placement, and rejection criteria—without inventing a new taxonomy or touching existing cards. **Part 2 is complete at the normative architecture level.**

---

## Source/decision trace and document boundaries

**Carried forward unchanged:** Seven note-type names; ten study decks; field names and order from September §§7 and Appendix A; `dimension::value` tag architecture and known noun/verb/chunk labels from Appendix B; the established design language and non-destructive migration principle.

**Clarified/superseded:** Appendix C's one-pass note selection; conflation of note and card; automatic production fallback as a permanent pedagogical strategy; uncertainty about multi-label taxonomy, register versus spoken, and field-versus-tag responsibilities. Explicit **new-note content gates** have been added as authoring standards rather than as automatic legacy-note deletion rules.

**Export observations, not requirements:** Counts, missing cues, legacy tags, dubious Pattern placements, and incomplete optional fields from `BR Portuguese.apkg`. The export is evidence of the current supplied data, **not a certification of the entire live Anki installation**.

**Reserved for Part 3:** unify Part 1 and Part 2 into one coherent canonical document; retire repetitive or obsolete status/migration instructions without losing historical records; cross-check all section and field counts; make the source-of-truth hierarchy unambiguous. **No LLM, VS Code, or subtitle integration design is included.**
