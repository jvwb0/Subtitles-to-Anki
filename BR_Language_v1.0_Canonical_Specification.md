# BR Language v1.0 — Canonical Specification

*Canonical Brazilian Portuguese Learning System Specification*

**Publication date:** 25 October 2026  
**Status:** **FINAL — normative philosophy and Anki architecture.** Live collection conformity is **not certified**.  
**Language:** Contemporary spoken Brazilian Portuguese; São Paulo and Bahia are priority regional lenses, not automatic regional tags.  
**Scope:** Interpretation and teaching principles; Anki note families, fields, tagging, cue standards, and safe compatibility rules.  
**Out of scope:** LLM development, VS Code `AGENTS.md`, Subtitles-to-Anki code changes, and modifying the live Anki collection.

### Document authority

This is the **single authoritative v1.0 design specification**. It consolidates the finalized decisions from *BR Language v1.0 — Part 1: Learning Philosophy* and *Part 2: Anki Architecture* and supersedes conflicting **design guidance** in the 20 September 2026 snapshot. The September PDF remains historical source material, particularly for its original HTML/CSS and migration notes; it is **not** a second active rulebook. The 25 October Anki export is **observational evidence**, not an implementation certification. No written rule alone changes Anki templates, scheduling, or stored notes.

**Interpretation priority if sources differ:** this canonical v1.0 specification → finalized Part 1/Part 2 for explanatory detail → September snapshot as historical reference → exported deck as observed behavior, not normative authority. A concrete mismatch is tracked as an implementation issue instead of quietly redefining the philosophy.

### What “final” means

The **linguistic and pedagogical decisions are frozen for v1.0**: how we interpret an encounter, decide what deserves review, distinguish families, and judge card quality. The **technical state of the user's existing collection is only partially verified**. The safe implementation/migration work has not yet been performed. This is a finished *standard*, not a statement that every old card already complies.

### Core operating rule

> **Interpret the Portuguese first. Diagnose a specific learning need second. Make a card only when a fair and useful retrieval task exists.**


## 1. Purpose and learning success

BR Language is a learner-driven acquisition system whose goal is to move from recognizing Portuguese to **understanding, choosing, and producing it naturally in real speech**. Anki supports memory and retrieval, but is not itself the learning goal.

The intended progression is:

> **Encounter → Understand → Notice patterns → Recognize → Recall → Choose naturally → Produce automatically.**

Successful learning is not merely remembering that a Portuguese word can translate as an English word. It means recognizing its *semantic identity*, knowing which contexts make it natural, hearing it in connected speech, and increasingly using it without mentally translating from English.

**Governing principles**

1. **Brazilian spoken usage is primary.** Prefer the language people actually use over textbook-only formality, while making register distinctions explicit.
2. **Meaning precedes card creation.** Interpret what a speaker means before reducing the utterance to a study object.
3. **Language units are not necessarily single words.** Fixed expressions, discourse markers, social formulas, and reusable constructions can be more meaningful than isolated tokens.
4. **Learning problems determine retrieval tasks.** Linguistic identity alone never dictates which flashcard to create.
5. **Every card must earn its place.** Exposure, curiosity, and comprehensiveness do not automatically justify spaced-repetition debt.
6. **One review, one primary task.** Store rich explanatory knowledge if useful; test only a narrowly defined, gradeable objective at a time.
7. **Learning is progressive, not exhaustive.** Add focused practice when a *new weakness* appears; do not pre-generate every possible card for every expression.
8. **Accuracy and pragmatic force outrank euphemism or forced neatness.** Preserve slang, profanity, sarcasm, cultural nuance, and uncertainty where relevant.
9. **Classification serves learning.** Taxonomies and labels describe language and pedagogical needs; they are not an end in themselves.
10. **Conversation is not automatically a card-generation task.** Respond to the learner's actual request, from a quick meaning check to an extensive cultural explanation.

## 2. Meaning, semantic identity, and interpretation

A Portuguese lexical item is **not equivalent to the set of English words listed in a dictionary**. English gives initial access to meaning. German is optional when it communicates an important distinction more accurately. Neither defines the Portuguese item.

The learning objective is to build an internal network of Portuguese meanings, associations, argument patterns, typical contexts, contrasts, and communicative functions.

### The semantic identity of an item

For a candidate expression, ask:

- **What does it mean or accomplish in this context?** Include the pragmatic function where relevant: explanation, reassurance, teasing, annoyance, dismissal, politeness, and so on.
- **What makes this particular Portuguese form natural?** A conventional phrase, expected complement, collocation, register, situation, or contrast may explain the choice.
- **Where does the English anchor mislead?** Flag ambiguity if a gloss would imply incorrect interchangeability with another Portuguese expression.
- **How does the meaning change across uses?** Distinguish closely related senses, genuinely different meanings, and productive grammatical variations rather than treating identical spellings as identical knowledge.

**Resolution:** *meaning_en* is a pedagogical **access anchor**, not a one-to-one lexical identity or an automatically sufficient production cue. The learner should be able to recognize a Portuguese object's function and use, not just recall an English translation.

### Distinguish semantic identity from lexical choice

Knowing that *jeito* and *forma* can both be translated “way” does not guarantee knowing which would sound natural in a particular utterance. Explanation of their usage boundaries can belong to the semantic knowledge of each item. A **separate retrieval task for choosing between them** is justified only if the learner actually needs that contrast practiced.

Do not generate synonym-comparison cards simply because two dictionary entries share a gloss.

### Preserve genuine uncertainty

If the available phrase is too short to establish one sense, identify the ambiguity. Do not invent a scene, speaker intention, Bahia-specific meaning, or precise grammatical function to fill the gap. A useful explanation can state: “With this context, it could mean A or B; the preceding line would decide.”

## 3. Four independent classification layers

The September document correctly identifies four different layers. They are retained here, with a clearer order of reasoning.

| Layer | Core question | Example | Must not be confused with |
|---|---|---|---|
| **Linguistic object / unit** | *What meaningful Portuguese unit is present?* | *pagar mico* as a conventional expression | A single clicked token or Anki note type |
| **Grammatical identity** | *How does it function linguistically?* | Verb, noun, chunk, discourse marker, construction | Social register or study priority |
| **Learning taxonomy / salient behavior** | *What aspects affect how it should be understood or learned?* | Idiomatic, high-range, distinction-sensitive, productive frame | An exclusive definition of the word or a required card |
| **Retrieval objective / note family** | *What one thing should practice test, if anything?* | Recognize meaning; choose between alternatives; produce a frame | The object's linguistic identity |

A surface form and its context are **evidence used to identify the object**, not an additional mandatory Anki classification field. The same spoken sequence may realize distinct uses. One object may exhibit several pedagogically relevant properties.

**Decision:** Taxonomy values describe *salient learning behavior*. They need not be mutually exclusive as a matter of linguistic theory, and they do not mechanically create card types. Use the smallest set of useful descriptors; the technical policy for multiple tags is defined in the Anki architecture.

**Decision:** Slang and vulgarity are not parts of speech. They describe social/register properties of speech, including words, chunks, and patterns. Regional association is likewise a *use property*, not a substitute for grammatical identity.

## 4. Fixed lexical expressions versus productive patterns

This is the principal philosophical boundary resolved for v1.0.

### Lexical object: learn the conventional unit as a whole

Treat a unit as **lexical** when the learner mainly needs to know a conventional Portuguese item—its meaning, function, use conditions, or collocations—as a retrievable whole. It can be one word or several words; its components may still inflect or accept ordinary complements.

**Examples:**

- **pagar mico** — fixed idiomatic chunk meaning to embarrass oneself or make a fool of oneself. Its verb can inflect (*paguei mico*), but that does **not** convert the idiom into a productive Pattern.
- **dar certo** — a conventional expression meaning to work out or succeed. The construction can appear as *deu certo* or *não deu*, but its conventional meaning is still the central lexical knowledge.
- **deixa eu ver** — often a conventional conversational formula (“let me see / let's see”); the fact that ordinary grammar can vary doesn't automatically make the formula a general pattern-learning task.
- **o jeito** — a noun whose semantic range, contexts, and collocations can be stored with the lexical item; difficult synonym choices may later merit separate practice.

### Productive pattern: learn the reusable relation or slot structure

Treat a target as a **productive pattern** when the key learning objective is a *construction that generalizes across examples*: a slot relation, argument structure, required preposition, or reusable sentence frame. The learner should be able to fill slots correctly in materially different contexts.

**Examples:**

- **ter que + infinitive** — the learner needs a productive necessity/obligation frame: *tenho que sair*, *a gente tem que conversar*.
- **precisar de + noun** — the learner needs the recurring complement relation: *preciso de ajuda*, *ela precisa de tempo*. The exact behavior of *precisar* also belongs in its lexical knowledge when relevant; the frame receives focused practice only if productive use is the objective.

The test is **not** whether an expression contains a plus sign, more than one word, or any variable slot. Ordinary inflection and substitution within a fixed idiom do not prove that its primary identity is a general-purpose pattern.

### Arbitration test for ambiguous cases

Ask, in this order:

1. **Conventional whole:** Would the learner still need to remember this particular word combination and its meaning/function even if they already knew the general grammar? If yes, it likely has an important *lexical* identity.
2. **Generalizable relation:** Is there a meaningful slot relationship that the learner needs to produce with many different fillers, beyond remembering one expression? If yes, it also has a *pattern* dimension.
3. **Actual weakness:** Is the learner failing to recognize the expression, to form the reusable construction, or to choose between alternatives? **Only this last question determines retrieval practice.**

An expression can support **both lexical and structural insights** without forcing two flashcards. A separate structural card is justified only if the reusable relation needs independent practice.

### Surface similarity is not identity

Do not automatically merge learning objects merely because they have identical text. For example, **é que** may serve different discourse or structural functions depending on the surrounding sentence. The relevant function and construction must be identified before judging whether the knowledge is already covered. Conversely, don't duplicate notes just because the same item appears inflected or reduced in another scene.

**Explicit resolution of the September Appendix C conflict:** Its first-match “fixed word/chunk → Lexical, otherwise slot construction → Pattern” branching conflates identification of the unit with selection of a learning task. From v1.0 onward these are **separate passes**. The original fixed-vs-productive distinction remains valid as a description of the material, but **cannot by itself select every future note family**.

## 5. Learner-driven intake and card-worthiness

BR Language is **encounter-driven**, not syllabus-driven. Input can come from conversation, life in Brazil, media, music, books, cultural questions, or something the learner wants to say. A preset noun-first sequence can be used as a preference, but it is never compulsory.

The system has three legitimate outcomes:

1. **Explain only.** Understanding has been achieved; no retrieval burden is needed.
2. **Keep or enrich knowledge without a new review card.** A new example, collocation, nuance, pronunciation, or cultural hint can strengthen existing knowledge.
3. **Create a focused review task.** Repeated failures, desire for active use, a specific confusion, or relevant listening/form difficulty make practice worth its cost.

**Card creation criterion:** *Can we state the precise useful thing that the learner needs to retrieve and why rehearsing it will help?* If not, do not create the card.

High-value reasons include recurring use, a communicative goal, concrete uncertainty in meaning, a reproducible lexical-choice error, recurring inflection error, a listening-specific obstacle, or culture/history that materially changes understanding. Low-value reasons include sheer novelty, exhaustive coverage, every conjugation of a verb, every sentence in a show, or disposable trivia.

This rule applies even if future software makes card generation almost effortless. **Creation cost and review cost are not the same.**

## 6. Retrieval, separate learning abilities, and the information budget

The required order is:

> **Encounter and context → interpret the intended meaning/function → identify the linguistic object → assess existing knowledge and learner need → decide whether retrieval is useful → select one primary retrieval objective → design a gradeable task.**

The approved retrieval families address distinct learning needs; their exact roles and field contracts are defined in sections 9 and 11.

### Recognition, production, and choice are different competencies

Recognizing a Portuguese expression, producing it on demand, and choosing it instead of a plausible alternative are **not interchangeable achievements**. A learner may need one, two, all three, or none as separate retrieval tasks.

The English meaning anchor can be enough for an initial comprehension explanation while being **too ambiguous for an active-production prompt**. A prompt such as “to take” is generally not a fair request for one predetermined Portuguese answer unless the intended situation and construction are specified.

**Philosophical decision:** A production task is justified only if it targets a real production need and the cue identifies an answer—or a principled accepted set of answers—well enough to grade fairly. Where several natural forms remain equally valid, improve the cue, accept justified variants, choose an appropriate contrast task, or do not assign forced production practice.

**Design versus deployment:** Existing exported templates generate recognition and production siblings even when the production cue is blank. Sections 12 and 19 define the binding quality rule for new cards and the separate, non-destructive compatibility policy for existing schedules.

### Learner state remains lightweight and conceptual

The system diagnoses what is missing from *observable errors, questions, and communicative aims*; it does not need a database recording every encounter, an invented proficiency score, CEFR tag, difficulty tag, or a timestamped history of each expression. Existing Anki performance may inform decisions, but classification need not become a complex learner-tracking product.

Progressive release means expanding practice **only as new, distinct needs emerge**. Mastery is increasing automaticity in real use, not completion of a metadata checklist.

### Rich knowledge, lean review

**Complexity belongs in the system, not on the card.**

Understanding a lexical object may require information about natural meaning, literal composition, collocations, morphology, connected speech, regional usage, sociolinguistic force, or cultural background. Those dimensions can enrich knowledge without becoming separate active-recall questions.

A review card should have **one primary task**, a clear front, a defensible answer, and only enough supporting information to strengthen retrieval and use. If information is useful for understanding but not for active retrieval, it belongs in an explanation or on the back—if shown at all.

**Consequences:**

- No mandatory full conjugation table on ordinary lexical reviews; flag a useful exceptional form succinctly, and test exact form recall separately only when warranted.
- No mandatory separate cards for every sense, preposition, pragmatic nuance, slang label, or usage example.
- No automatic production counterpart just to achieve symmetry with a recognition card.
- No split into specialist learning tasks unless they are meaningfully different and individually worth retrieving.
- No forced duplication of explanations that can be learned from a single well-designed task.

This is **cognitive economy**, not minimalism for its own sake. Rich explanations remain appropriate when they resolve a real misunderstanding.

## 7. Spoken Brazilian Portuguese, register, region, culture, and teaching

### Spoken language is not defective written language

Conversational forms and connected-speech reductions (e.g., *tá, tô, cê, pra, pro, né*) are genuine learning material. Teach a more formal/expanded equivalent where it helps, but do not present everyday Brazilian use as inherently wrong. Distinguish the spelling, grammatical source, and actual audible realization **when the difference matters**.

### Region matters when it changes interpretation

São Paulo and Bahia are important reference points, but ordinary widespread Brazilian usage does not need an artificial region label. Note regionality only when grounded in a meaningful difference in pronunciation, lexical selection, social connotation, or learner expectation. Do not infer a speaker's region from a single common slang item.

### Preserve social force, including profanity

Do not soften profanity or slang into misleading English. Represent its **pragmatic force and typical context**, and include a literal composition only when educationally useful. Tone—joking, affectionate, insulting, dismissive, rude, sarcastic—can change interpretation as much as dictionary meaning does.

### Culture supports understanding rather than trivia accumulation

Culture and history should enter a lexical explanation when needed to grasp an idiom, reference, regional identity, social relation, or communicative expectation. A separate cultural recall task is warranted only when remembering the cultural/historical knowledge itself is useful to the learner. Ordinary cultural curiosity can be served by a full explanation without Anki.

### Teaching and high-value example practice

BR Language should adapt the response to the learner's *intent* rather than enforce a ceremonial output format.

- **Quick:** natural meaning and key usage boundary, possibly one short example.
- **Standard:** meaningful decomposition, only the grammar needed to form or interpret the expression, pronunciation/spoken usage if relevant, and varied examples.
- **Deep:** contrasts, sentence formation, dialect/pragmatics, cultural-historical context, and retrieval recommendations if requested.

Grammar should explain **how and why a structure is ordered as it is**, especially where Portuguese differs from English or German. It is introduced through communicative needs; a learner need not master a complete grammar syllabus before speaking.

### Examples must teach something

Prefer **one excellent, new, natural, spoken example** that demonstrates a real usage, collocation, construction, or distinction. A second example is useful when it adds a materially different high-value use, not just more words or an arbitrary travel scenario. Use more varied sentences for teaching sessions when asked; that is separate from how many examples a flashcard needs.

The example should not simply repeat the original submitted phrase. The encountered utterance can remain evidence for interpretation, and an authentic recording/transcript may be essential in a Listening task. Don't erase source language just to satisfy a novelty convention.

The example's English translation should convey **what a Brazilian means in that situation**, rather than mechanical word-by-word substitution. Literal explanation is optional and separate when it improves insight.

### Sentence formation over label accumulation

Prioritize the patterns the learner can reuse: verb–complement relations, natural word order, common collocations, meaningful contrasts, pronoun usage, and conversational formulas. Labels help when they clarify an underlying behavior; they should never crowd out practical production.

## 8. Binding interpretation-to-study decision procedure

This is the **authoritative philosophical procedure** for all later Anki implementation work. It replaces the prematurely branching selection flow in September Appendix C.

### Pass A — Interpret the language (no card decision yet)

**Input:** an encountered utterance, learner question, or communicative goal, plus enough reliable context to understand it.

A1. Preserve the observed Portuguese accurately; distinguish evidence from inference.  
A2. Identify the meaningful unit rather than defaulting to an isolated surface word.  
A3. Determine contextual sense, communicative function, and relevant usage conditions.  
A4. Recognize lexical identity, grammatical structure, and any genuinely productive slots.  
A5. Identify material spoken/register/regional/cultural properties; omit speculative labels.  
A6. Compare with already understood knowledge; do not assume identical spellings are identical senses, or different forms imply different objects.

**Outcome:** a clarified linguistic object/construction and explanation, or an explicit statement of uncertainty.

### Pass B — Diagnose the learning task (no automatic card creation)

B1. Identify the learner's unresolved need, if any: meaning, production, natural choice, exact form, grammar, listening, or culture.  
B2. Ask whether repeated retrieval would materially help. If no: **explain only / enrich existing knowledge / stop**.  
B3. Specify one gradeable objective; distinguish recognition from production.  
B4. Select the smallest fitting family and avoid redundant practice.  
B5. Verify naturalness, specificity, relevance, and a fair answer.  
B6. Present or create the card only when it satisfies those conditions and the learner wants review practice.

**Outcome:** no card, an explanation or enriched record, or **one justified primary card candidate**. Additional cards require additional learning needs.

The procedure is not required to run visibly in every conversation. A natural tutor can apply it implicitly and answer briefly.

### Required output of a decision

For any encounter, the outcome must be one of **(a) explain only**, **(b) enrich an existing knowledge record without another review**, or **(c) propose one focused retrieval task**. If (c), state the precise question to retrieve, the family and direction, why the task is worth scheduling, and how the answer can be graded fairly. Do not convert uncertainty into fabricated precision or a compulsory card.

## 9. Seven note families and boundary rules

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

### Classification boundaries

**`BR::Lexical` versus `BR::Pattern`:** The target is Lexical when the conventional item or its function is learned as a whole, even if it inflects or takes ordinary complements: *pagar mico*, *dar certo*, *deixa eu ver*. The target is Pattern when learning is about a **productive relationship** to apply in new sentences: *ter que + infinitive*, *precisar de + noun*, *acabar de + infinitive*. A plus sign, conjugated verb, or replaceable noun **does not independently establish** Pattern status. A recurring verb+complement relation may appear as `lexical_pattern` supporting a Lexical note even when a separate Pattern note would be possible. Create that specialist note only when the frame itself deserves retrieval.

**`BR::Choice` versus Lexical nuance:** `word_identity` may explain how *jeito* differs from *forma*. Choice is warranted when actively selecting the right form in a specific scene is the weak skill. The Choice front must contain enough context to make one answer best; if alternatives are equally natural, rewrite the prompt or do not generate the card.

**`BR::Morphology` versus lexical `morphology`:** The Lexical field stores relevant object-specific behavior; Morphology tests one form, such as *fazer* + **eu, present** → *faço*. Do not create broad conjugation tables as review tasks.

**`BR::Grammar` versus Pattern:** Pattern tests an actively reusable slot/frame; Grammar tests a general rule not adequately represented by one lexical frame. Prefer concrete applied prompts to abstract grammar trivia when practical.

**`BR::Listening` versus `spoken_form`:** Use Listening if the obstacle is hearing actual connected speech, rather than merely knowing that *cê* is a colloquial form of *você*. A transcript without audio is not a Listening note.

**`BR::Culture` versus `culture_context`:** Lexical/structural context belongs on the relevant note. Standalone Culture is only for cultural/historical understanding that deserves its **own** retrieval task.

**Surface duplicates are not semantic duplicates:** *é que* can fulfill different discourse/structural functions. Inspect function and context before merging or reclassifying; do not deduplicate on spelling alone.


## 10. Permanent decks and placement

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


## 11. Exact ordered note-field contracts

**Field spelling and order are part of the note-type contract.** Do not rename them casually; changes can affect Anki templates, imports, and mappings. This section preserves the field names from September Appendix A. “Minimum” means minimum for a **new, acceptable learning note**, not an instruction to delete or invalidate old notes with missing data.

### `BR::Lexical`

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

### `BR::Pattern`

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

### `BR::Choice`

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

### `BR::Morphology`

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

### `BR::Grammar`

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

### `BR::Listening`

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

### `BR::Culture`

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

### Cross-family field rules

- **Empty optional data stays empty.** Do not fabricate a spoken form, regional association, grammatical explanation, audio, or cultural note simply to populate every field.
- **Exact field semantics matter.** `register` is not a dumping ground for grammar: *“need + de”* belongs in `lexical_pattern`/`usage_note`, not `register`; “phrase (fixed structure)” is not a `region`.
- **Meaning, identity, and recall cue are different.** `meaning_en` is a natural access anchor; `word_identity` / `usage_note` communicate native semantic or constructional behavior; `production_cue`/`prompt` are **purpose-built retrieval questions**.
- **Examples normally come in matched pairs**, demonstrating the same sense/register/structure and natural meanings. One strong example by default; a second only if it adds genuinely distinct reusable knowledge. Multiline or HTML-packed examples in older notes are review cases, not automatically errors.
- **No gratuitous verb tables.** Put essential forms in `morphology`; dedicate `BR::Morphology` cards to genuinely difficult active form retrieval.
- **HTML and formatting:** preserve valid Anki markup when present, but do not require complex HTML to convey an ordinary point. Rendering templates must not leak raw formatting or show empty panels.


## 12. Recognition and production eligibility

This section resolves the largest conflict between the philosophy foundation and the **current exported templates**.

### They are separate retrieval abilities

Recognition asks: **“When I encounter this Portuguese object or structure, do I understand it?”** Production asks: **“Given a specific intended meaning or situation, can I retrieve the right Portuguese object or construction?”** Understanding does not automatically imply production is necessary, fair, or timely.

### Production eligibility gate

For every **new** Lexical/Pattern note, Production is **enabled only when all are true**:

1. Active retrieval is a meaningful learner objective for this item.
2. The front includes a **specific, contextual cue** (`production_cue` or `prompt`) that makes the targeted answer sufficiently identifiable.
3. The prompt does not simply expose the Portuguese answer or allow materially different equally natural answers without accounting for them.
4. The intended answer and any foreseeable alternatives can be graded fairly. Natural variants may be acceptable; the learner must not be penalized for an equally idiomatic answer.
5. The content is accurate and matched to the same sense/function as the recognition side.

If not: **create recognition only, keep an explanation, or make no card**. A blank cue must **not** silently authorize a new English-gloss-to-Portuguese Production card.

**Worked contrast:** A front that merely says “to work out” is not enough to force *dar certo* instead of *funcionar* or other phrases. A cue describing an informal Brazilian response about a plan succeeding, with enough context to distinguish the expression, is more defensible. Even with a strong cue, an equally natural alternative should be accepted or the card redesigned.

### Template design contract — new versus existing

**Target future behavior:** New `BR::Lexical` Production cards depend on a **nonempty, validated `production_cue`**; new `BR::Pattern` Production cards depend on a **nonempty, validated `prompt`**. Recognition remains possible without a production cue. The Anki card-creation condition must actually suppress the unused card rather than render an empty front.

**Existing export behavior:** Both note types currently **always generate two cards**. Their production fronts use a fallback: `meaning_en` when `production_cue`/`prompt` is blank. The export contains **345 of 520 Lexical notes with no `production_cue`** and **34 of 34 Pattern notes with no `prompt`**. These are **legacy states to review**, not proof that 379 cards should be deleted.

**Non-destructive rule:** **Do not blindly edit shared card templates** to suppress fallback cards in the live collection. Anki may mark old cards as empty, omit new cards, or alter review behavior. Preserve scheduling until a copied collection has been tested and individual existing notes reviewed. A **design-level condition** is finalized here; the **safe rollout** requires the verification and migration procedure in section 19.

**Grading principle:** Anki's usual self-grading is not exact-string testing. A correct natural Portuguese alternative should not automatically count as failure merely because it differs from the stored headword. Reword or eliminate cards that produce persistent unfair ambiguity.


## 13. Controlled linguistic taxonomy

The September taxonomy values are retained. They describe salient pedagogical properties and **do not themselves cause cards to be created**.

### Existing noun values (retain)

| Taxonomy tag | Use |
|---|---|
| `taxonomy::noun::foundation` | Concrete/foundational high-value noun |
| `taxonomy::noun::distinction` | Main difficulty is distinguishing near neighbors |
| `taxonomy::noun::abstract` | Abstract, nuanced, or socially complex noun |
| `taxonomy::noun::lexical_pattern` | Collocation/complement structure is central to use |

### Existing verb values (retain)

| Taxonomy tag | Use |
|---|---|
| `taxonomy::verb::simple_action` | Straightforward action/use |
| `taxonomy::verb::structural` | Argument pattern/structural behavior is central |
| `taxonomy::verb::high_range` | Broad, common semantic range |
| `taxonomy::verb::irregular` | Irregular form behavior is pedagogically salient |
| `taxonomy::verb::support` | Light/support-verb combination is central |
| `taxonomy::verb::idiomatic` | Verb-centered conventional/idiomatic sense |

### Existing chunk values (retain)

| Taxonomy tag | Use |
|---|---|
| `taxonomy::chunk::conversational` | Reusable conversational chunk |
| `taxonomy::chunk::pragmatic` | Primary value is discourse or social function |
| `taxonomy::chunk::idiomatic` | Conventional idiom with nontransparent or specialized meaning |
| `taxonomy::chunk::productive_frame` | Generalizable frame with replaceable slots |
| `taxonomy::chunk::social_formula` | Conventional greeting/response/politeness formula |

### Multi-label rule (resolved)

- **Not theoretically exclusive:** An irregular verb may also be high-range; an idiom may also be pragmatic. A single taxonomy forced into mutual exclusivity would misrepresent the learning object.
- **Operational restraint:** Apply **one best descriptor when it adds value**; add a **second only if the second dimension materially improves filtering or teaching**. More than two requires an explicit reason and is unusual. **Zero is acceptable** when taxonomy offers no practical gain.
- **Taxonomy does not encode urgency:** `verb::irregular` does not demand a Morphology card; `chunk::productive_frame` does not demand a Pattern card without a learning need.
- **Do not invent adjective/adverb taxonomy series** for artificial completeness. The recorded `taxonomy::noun::derived` in the export is **not** a frozen value; mark it for review instead of silently deleting it or adding it to the vocabulary.


## 14. Tags, metadata, and display fields

Tags organize and filter; **fields explain**. The canonical syntax is **lowercase snake_case with hierarchical namespace separators `::`**. Values should be short, consistent, and genuinely helpful. Do not create routine tags that mirror note family, scheduling state, learner mastery, difficulty, CEFR level, or every source encounter.

### Allowed namespaces and scope

| Namespace | What it labels | Existing canonical examples |
|---|---|---|
| `pos::` | Grammatical identity (mostly lexical objects) | `pos::noun`, `pos::verb`, `pos::adjective`, `pos::adverb`, `pos::chunk`, `pos::pronoun`, `pos::preposition`, `pos::conjunction`, `pos::interjection`, `pos::discourse_marker` |
| `taxonomy::` | Pedagogically relevant behavior | The controlled noun/verb/chunk values in section 13 |
| `register::` | Social level/register, **not** the mere fact of spoken use | `register::neutral`, `register::informal`, `register::slang`, `register::formal` |
| `vulgarity::` | Profanity force only when material | `vulgarity::strong` (the established example; new scales require evidence and deliberate definition) |
| `region::` | Meaningful geographic association | `region::bahia`, `region::northeast`, `region::sao_paulo` |
| `spoken::` | Particularly salient everyday/spoken-language trait | `spoken::core` |
| `theme::` | An actually useful thematic filter | `theme::kitchen` |
| `source::` | Broad source filtering only when useful | `source::series` |
| `culture::` | Interpretation-critical cultural context | `culture::afro_brazilian` |
| `grammar::` | Specific structure worth filtering | Keep controlled, introduce values only when justified |

**These are namespaces, not a command to tag every note ten times.** `pos::` is a strong default for unambiguous Lexical items; `taxonomy::`, `region::`, `source::`, and theme/culture tags are conditional. A missing optional tag is not an error. The display fields `grammatical_identity`, `register`, and `region` remain human-readable and should not be replaced by raw tag strings on review cards.

### Clarify three commonly confused properties

- **Register:** *neutral*, *informal*, *slang*, *formal*. A phrase can be ordinary conversational Portuguese without being slang. Use readable variants in the `register` field; avoid inconsistent HTML entities or capitalization during future normalization.
- **Spoken usage:** neutral expressions may be very frequent in speech. `spoken::core` tracks a genuinely useful spoken-priority characteristic, not a second register. `spoken_form` holds actual reduction/pronunciation behavior; do **not** enter “spoken” as if it were a sound change.
- **Region:** São Paulo/Bahia are priority lenses for teaching, **not** reasons to label nationwide expressions regional. Use `region` only for supported materially relevant variation, not for all words commonly heard in those places.

### Legacy tags: preserve before mapping

The export still contains **28 distinct tags**, among them `verb`, `spoken`, `slang`, `noun`, `verb_pattern`, `marked`, `a1`, `daily`, and `Phrase`. It also contains `taxonomy::noun::derived`, not frozen in September's taxonomy. **No automatic global search/replace** is authorized by this specification.

**Future normalization protocol:** back up → inventory by note ID and current tag → determine actual meaning → map only unambiguous cases (e.g., verified `verb` for verb notes to `pos::verb`) → manually review ambiguous cases → dry run → check counts/notes → perform approved changes. **Preserve legacy strings until migration is explicitly approved.** Do not infer `register::slang` from every occurrence of a colloquial word or `region::bahia` from the learner's target region.


## 15. Knowledge placement and information budget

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


## 16. Card construction and acceptance criteria

### Front-side requirements

An acceptable front should be:

- **Atomic**: one primary retrieval request, not “translate, conjugate, explain its history, and write a sentence.”
- **Answerable**: enough context for the intended response, without giving the answer away.
- **Fair**: no false one-to-one English equivalence; legitimate natural alternatives accepted or ambiguity eliminated.
- **Consistent**: cue and expected answer refer to the same grammatical identity, tense, sense, register, and communicative function.
- **Short enough for review**: the detail belongs on the back or in supporting fields.

### Back-side requirements

The back presents the **expected answer** and the minimum explanation needed for learning: natural meaning, semantic/structural decision rule, high-value collocation, and ideally a natural fresh Portuguese example with English meaning. A longer explanation can exist in the fields but should not bury the answer.

### Example policy

**Default: one excellent novel usage example**, ideally short, contemporary, and genuinely spoken. It demonstrates the precise sense, word order, complement, colloquial tone, or contrast being taught. Use **two** only when each demonstrates a materially different and reusable use. Avoid generic repetitive sentences chosen only because they're about travel. Keep authentic source text when relevant to a Listening task, but do not confuse source utterance with the **new example** field. Match Portuguese and English examples faithfully.

### Production prompts that work

| Weak/ambiguous | Better design target |
|---|---|
| `to work out` → *dar certo* | Scenario and register in which a speaker says a plan **worked out**; acceptable alternatives considered |
| `need` → *precisar de* | “Say you need **help** using the verb + required noun complement” → *preciso de ajuda*; tests **de**, not generic “need” |
| `past of fazer` → *fez* | “*fazer*, **ele/ela**, **pretérito perfeito**” → *fez* |
| “way” → *jeito* | Use Choice if the specific objective is selecting *jeito* over a plausible alternative in an utterance |

These are **design illustrations**, not orders to replace existing notes. The production task should correspond to the note family: a Lexical cue retrieves a conventional lexical expression; a Pattern cue retrieves a reusable relationship; Morphology retrieves a specific form.


## 17. Worked decisions and legacy boundary cases

These checks illustrate the adopted philosophy. They are **not** orders to reclassify or alter existing notes.

| Encounter / object | Linguistic interpretation | What practice would depend on |
|---|---|---|
| *pagar mico* | Conventional idiomatic chunk; **lexical identity** | Recognizing/using the idiom; no Pattern merely because *pagar* inflects |
| *ter que + infinitive* | Productive necessity construction | Forming new sentences using its slot relationship |
| *dar certo* / *não deu* | Conventional expression; surface may be inflected or reduced in context | Contextual meaning first; form or listening only if separately troublesome |
| *precisar de + noun* | Recurring verb–complement relation | Pattern practice if the preposition/argument relation is the actual weakness |
| *o jeito* | Noun with semantic range and collocations | Lexical knowledge initially; Choice if a demonstrated contrast is hard |
| *é que* | Surface string with context-sensitive discourse/structural uses | Identify use before deciding whether existing knowledge covers it |
| *ser* | Verb with conventional uses and nontrivial morphology | Lexical understanding is separate from producing *sou/é/foi*, etc. |
| *cê* | Everyday spoken realization linked to *você* | Recognition of colloquial speech; Listening only if the audio itself is the obstacle |
| *o trampo* | Informal/slang noun, not a “slang part of speech” | Natural social context and force where useful |

### Exported cases requiring case-by-case review

These are **classification recommendations to review**, not edits or retroactive judgments about scheduling.

| Existing entry | Current exported location/type | v1.0 interpretation / action |
|---|---|---|
| *pagar mico* | `BR::Pattern` | **Lexical fixed idiom** by the philosophy foundation; review note conversion case-by-case, not bulk |
| *dar certo* | `BR::Pattern` | **Lexical conventional expression**; separate Pattern only if a genuine productive generalization is the target |
| *ir levando* | `BR::Pattern` | Likely conventional lexical expression in this use; inspect context and actual card before any move |
| *tipo assim* | `BR::Pattern` | Conversational/pragmatic chunk rather than slot frame in common filler use; review as Lexical |
| *deixa eu ver* | `BR::Pattern` | Formulaic conversational unit; Lexical in the use described in the philosophy foundation |
| *mandar bem* / *mandar mal* | `BR::Pattern` | Conventional idiomatic combinations; likely Lexical; inspect specific learning need |
| *ter que + infinitive* | `BR::Pattern` | **Retain as productive Pattern** |
| *acabar de + infinitive* | `BR::Pattern` | **Retain as productive Pattern** |
| *precisar + de* / *precisar de* | Two Pattern strings | Check whether same noun-complement frame was recorded twice; standardize slot notation only after distinguishing intended use |
| *ficar + adjective* | `BR::Pattern` | Productive change-of-state relationship; Pattern fits; individual colloquial adjective combinations may separately be Lexical |
| *é que* | Both Lexical and Pattern | Inspect discourse/function and construction; the shared string alone does not justify merging |
| *o jeito* | `BR::Lexical` | Useful positive reference for native identity, contextual cue, and relevant collocations |

**Borderline warning:** *ficar puto*, *dar risada*, *não dar*, and *vamos ver* may have generalizable grammar and conventional phrase behavior. Classify based on their **specific target sense and intended retrieval objective**, not a universal rule that every multiword unit must be Lexical.


## 18. Actual Anki export inventory and verification limits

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

### What the export does *not* establish

- Whether `BR::Choice`, `BR::Morphology`, `BR::Grammar`, `BR::Listening`, and `BR::Culture` exist in the **full live collection** with zero notes or were never created.
- Whether the three absent subdecks exist in the live collection but were not included in this export.
- Whether every existing note conforms to our qualitative meaning, pronunciation, and example standards.
- How Anki will handle scheduling if the card templates or note types are changed in the live installation.

**Therefore:** the statement in the September snapshot that all seven were “Built” is **a historical project claim**, not independently verified by this exported package. this specification treats those historical status claims as unverified against the full live collection.


## 19. Non-destructive reconciliation policy and implementation checklist

1. **No schema rewrites from the document alone.** Preserve existing note type names, field order, note IDs, card IDs, tags, and scheduling until an explicit reviewed migration exists.
2. **No bulk conversion of Pattern notes just because the philosophy classifies their target as lexical.** Existing review history matters. A classification exception can be documented until a safe move is tested.
3. **No blanket disabling/deleting of production siblings** with missing cues. The future cue gate is binding for **new authoring**; implementation requires backup and template-by-template verification in a **copy** of the collection.
4. **No blind tag normalization.** Every mapping must retain traceability; keep uncertain legacy tags for manual classification.
5. **No deduction that absent note types/decks were never implemented** based on this limited export alone.
6. **No automated creation of specialist cards** simply because the rich fields contain grammar, spoken, cultural, or synonym information.
7. **Keep the existing visual language** (gray background, white rounded panels, readable target, mobile-safe restrained layout); review changes only to support quality and card eligibility.

### Existing-template behavior that must change *eventually*, not immediately

The current exported production cards fall back to `meaning_en`. That was a documented **migration convenience**, not the final teaching standard. For **future new notes**, lack of a fair `production_cue` / `prompt` must mean **no active Production task**. Implement that only after a duplicate-collection test confirms recognition cards survive, existing production scheduling is protected or explicitly migrated, and no “empty card” cleanup inadvertently removes material.

---

### Explicit reconciliation register

This checklist is **not unfinished philosophy**: it records implementation actions intentionally not performed while finalizing documentation.

| Area | Normative decision now fixed | Implementation verification still needed |
|---|---|---|
| Seven families | Retain exact schemas in section 11 | Check unused live note types and their actual fields/templates |
| Recognition/production | Distinct tasks, specific cues, conditional creation for **new** notes | Dry-run card-generation behavior on a copy; preserve old schedules |
| Lexical vs Pattern | Conventional unit vs productive relationship | Review individual exported candidate notes |
| Taxonomy | Retain documented values; normally 0–2 salient descriptors | Review old tags including `taxonomy::noun::derived` |
| Tags | Namespaced, sparse, meaningful; register/spoken/region separate | Audit and map legacy tags non-destructively |
| Field content | Conform to semantic contracts, matched examples | Fix misplaced register/region values and missing examples with context |
| Decks | Ten canonical partitions | Confirm actual live deck inventory |
| Styling | Keep established understated mobile layout | Recheck each of seven templates and optional-field rendering |
| Documentation | This section is the v1.0 Anki architecture baseline | Integrate the philosophy foundation + the Anki architecture and clean superseded snapshot claims |

**This publication is a documentation consolidation, not a mandate to alter the Anki collection.** Technical integration with the separate subtitle application remains out of scope.


## 20. Frozen rules and publication checklist

These rules are **normative and complete for the v1.0 design**:

1. **Meaning before memorization:** natural spoken meaning, contextual function, and semantic identity outrank dictionary-substitution equivalences.
2. **Meaningful units first:** a subtitle token, inflection, idiom, discourse formula, and slot construction must not be treated as interchangeable classifications.
3. **Two passes:** identifying the linguistic object is distinct from selecting (or declining) retrieval practice.
4. **Lexical ≠ Pattern:** conventional words/chunks belong to lexical knowledge; a Pattern is justified by the independent need to use a transferable slot relationship.
5. **Seven families only:** `BR::Lexical`, `BR::Pattern`, `BR::Choice`, `BR::Morphology`, `BR::Grammar`, `BR::Listening`, and `BR::Culture`; recognition/production are *cards*, not further note families.
6. **A no-card outcome is valid:** novelty or the technical ability to create a card is not sufficient justification.
7. **Fair production is conditional:** an active card requires a deliberate need, a discriminating cue, and natural-answer grading; English fallback is not a new-note authoring standard.
8. **One main retrieval question per card:** supporting knowledge may be rich; a review must be focused.
9. **Exact fields and stable decks:** note-type field names/order and the established ten-category hierarchy are preserved until an expressly approved migration.
10. **Sparse controlled tags:** meaningful `dimension::value` labels; register, spoken behavior, region, grammatical identity, and taxonomy are separate concepts.
11. **Authentic examples:** one new natural, high-value spoken example per new note by default, accurately translated; another only for distinct generalizable value.
12. **Accurate social context:** colloquial reductions, vulgarity, register, and regional variation are represented without unnecessary sanitization or manufactured locality.
13. **Protect the live collection:** no silent changes to existing schedules, note IDs, templates, or note-family assignments.
14. **Honest implementation status:** the export directly verifies two families; the existence and implementation of five others in the full live installation still require verification.
15. **No premature feature expansion:** agent integrations, subtitle workflows, and LLM ideas are not architectural requirements of BR Language v1.0.

### Release validation checklist

The document is internally ready if a reader can determine, **without consulting prior drafts**: (1) how to interpret a conventional item or construction, (2) why a card is or is not worthwhile, (3) which single family/direction tests the actual weakness, (4) the exact field contract and correct deck/tags, (5) what makes the front fair and the example useful, and (6) which operations on the existing deck remain unapproved. The answers to these six questions are all contained in this specification.

### Design completion versus deployment completion

| Item | Status at publication | Interpretation |
|---|---|---|
| Philosophy and acquisition priorities | **Finalized v1.0** | Binding pedagogical principles |
| Lexical/Pattern arbitration; two-pass selection | **Finalized v1.0** | Binding decision standard |
| Seven families, fields, taxonomy, tags, decks | **Finalized v1.0** | Target design contracts |
| New recognition/production eligibility | **Finalized v1.0** | Authoring rule; migration not performed |
| Two note types present in supplied export | **Verified in export** | `BR::Lexical` and `BR::Pattern` only |
| Other five note types in live installation | **Not verified** | Do not assert absence or successful implementation |
| Old-card classification, cue, tag cleanups | **Not performed** | Non-destructive review/migration still required |
| HTML/CSS template update and device testing | **Not performed** | Preserve historical templates until separately validated |
| Subtitles-to-Anki or AI integration | **Out of scope** | May use v1.0 later; does not redefine it |

---

## Appendix A. Historical sources, exact scope, and precedence

**Primary historical source:** *BR Language — Brazilian Portuguese Learning System, Canonical Documentation and Anki Implementation Specification* (20 September 2026, 34 pages). Retained contributions include: acquisition progression; semantic-network philosophy; four classification layers; baseline noun/verb/chunk taxonomies; spoken-language authenticity; seven note-family names; ten permanent decks; exact ordered fields; naming/tag conventions; lean mobile-oriented styling; and non-destructive migration principles.

**Finalized interim source A:** *BR Language v1.0 — Part 1: Learning Philosophy and Linguistic Decision Principles* (25 October 2026). Resolved separating classification from retrieval selection, fixed versus productive distinction, no-card outcomes, and contextual production fairness.

**Finalized interim source B:** *BR Language v1.0 — Part 2: Anki Architecture and Card Standards* (25 October 2026). Settled family/field/tag/deck contracts, cue eligibility, sparse taxonomy, content placement, and migration-safety policy.

**Observed collection evidence:** `BR Portuguese.apkg` (supplied 25 October 2026). Includes 554 notes and 1,108 cards. Only directly establishes the models, fields, cards, media and tags **present in the exported material**; cannot certify all models, decks, or behavior in the user's full live Anki installation.

**Superseded interpretations:** The one-pass decision tree of September Appendix C is replaced by section 8 here. “Built” status claims from September §7.14 are historical rather than current verification. A blank production cue falling back to `meaning_en` is recognized as a **legacy behavior**, not permission to generate ambiguous new production cards. Unreviewed template code in September Appendix E is a **historical implementation reference, not a revalidated executable v1.0 artifact**; the current canonical design contract for front/back behavior is in sections 11–12 and 16. Old migration roadmaps and unfinished card cleanup predictions are not restated as current facts.

**Future amendment rule:** A change to note family, ordered fields, study-deck structure, tag namespace, or the two-pass philosophy is a **versioned architecture change**, not a silent edit justified by a new technology or an unusual sentence. Examples and content improvements can be made within this standard without inventing new categories.

## Appendix B. Compact decision examples

| Encounter or need | Meaningful unit and decision | Reason |
|---|---|---|
| *Paguei mico na festa.* | Understand *pagar mico* as Lexical; optionally recognition if needed | Inflection of *pagar* does not turn the fixed idiom into Pattern |
| *Acho que vai dar certo.* | Conventional Lexical sense *dar certo* | The expression's conventional meaning is central |
| *A gente tem que sair.* | Pattern *ter que + infinitive*, if productive frame is the weak skill | Distinct fillers generalize the obligation relationship |
| *Preciso de ajuda.* | Pattern *precisar de + noun* only if the *de* relation itself needs retrieval | Otherwise enrich lexical usage; no automatic duplicate |
| “Which sounds natural, *jeito* or *forma*?” | Choice only for a context yielding one best answer | Shared English meaning does not prove interchangeability |
| *Ele fez isso ontem.* | Morphology if the actual weakness is `fazer → fez` | Exact form and person/tense are testable |
| Hearing *cê tá bem?* | Listening with real audio if the obstacle is acoustic decoding | Knowing the written reduction is not a listening test |
| Asking about a cultural reference | Explain first; Culture card only if independent recall matters | Culture is not obligatory trivia |
| Hearing *é que* in distinct functions | Analyze meaning/function before merging notes | Identical spelling does not establish identical knowledge |
| A familiar item heard again | Explain or enrich; no new card by default | Encounter frequency alone is not a new learning need |

## Appendix C. Implementation boundary

This specification is written for a **human learner and the maintainer of an Anki-centered learning system**. It deliberately makes no demands about LLMs, external dictionary vendors, VS Code agents, film subtitle pipelines, or new storage services. Such software may later implement this standard, but it does not have authority to redefine its philosophy, create new note families, invent tags, or bypass the card-quality and migration rules without an explicit versioned decision.

**End of canonical BR Language v1.0 design specification.**
