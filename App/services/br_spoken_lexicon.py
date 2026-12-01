"""Contemporary Brazilian Portuguese spoken lexicon, chunk detector, and sense ranker.

Covers Brazil-wide colloquial forms as well as São Paulo and Bahia/Northeast
usage without sanitizing slang or profanity.
"""

from __future__ import annotations

import re
from typing import Any

from utils.app_logger import get_logger

logger = get_logger(__name__)

# ── spoken contractions, reductions, slang & regional forms ──────────
BR_SPOKEN_FORMS: dict[str, dict[str, Any]] = {
    # estar reductions
    "tô": {
        "standard": "estou",
        "lemma": "estar",
        "spoken_form": "tô ← estou",
        "pos": "verb",
        "morphology": {"tense": "present", "person": "1sg"},
        "meaning_en": "I am (temporary state / location)",
        "register": "informal",
        "region": None,
        "note": "Ubiquitous spoken Brazilian Portuguese reduction of 'estou'.",
    },
    "to": {
        "standard": "estou",
        "lemma": "estar",
        "spoken_form": "to ← estou",
        "pos": "verb",
        "morphology": {"tense": "present", "person": "1sg"},
        "meaning_en": "I am (temporary state / location)",
        "register": "informal",
        "region": None,
        "note": "Unaccented spelling of 'tô' (from 'estou').",
    },
    "tá": {
        "standard": "está",
        "lemma": "estar",
        "spoken_form": "tá ← está",
        "pos": "verb",
        "morphology": {"tense": "present", "person": "3sg"},
        "meaning_en": "is / okay, got it",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction of 'está'; also used standalone to mean 'okay'.",
    },
    "tão": {
        "standard": "estão",
        "lemma": "estar",
        "spoken_form": "tão ← estão",
        "pos": "verb",
        "morphology": {"tense": "present", "person": "3pl"},
        "meaning_en": "they are (spoken reduction of estão; distinct from adverb 'tão')",
        "register": "informal",
        "region": None,
        "note": "Context distinguishes verb 'tão ← estão' from adverb 'tão' (so).",
    },
    "tamo": {
        "standard": "estamos",
        "lemma": "estar",
        "spoken_form": "tamo ← estamos",
        "pos": "verb",
        "morphology": {"tense": "present", "person": "1pl"},
        "meaning_en": "we are",
        "register": "informal",
        "region": None,
        "note": "Very common in spoken BR-PT (e.g. 'tamo junto').",
    },
    "tamos": {
        "standard": "estamos",
        "lemma": "estar",
        "spoken_form": "tamos ← estamos",
        "pos": "verb",
        "morphology": {"tense": "present", "person": "1pl"},
        "meaning_en": "we are",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction of 'estamos'.",
    },
    "tava": {
        "standard": "estava",
        "lemma": "estar",
        "spoken_form": "tava ← estava",
        "pos": "verb",
        "morphology": {"tense": "imperfect past", "person": "1sg/3sg"},
        "meaning_en": "was / were (ongoing past state or location)",
        "register": "informal",
        "region": None,
        "note": "Standard in everyday Brazilian speech instead of 'estava'.",
    },
    "tavam": {
        "standard": "estavam",
        "lemma": "estar",
        "spoken_form": "tavam ← estavam",
        "pos": "verb",
        "morphology": {"tense": "imperfect past", "person": "3pl"},
        "meaning_en": "they were",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction of 'estavam'.",
    },
    "távamos": {
        "standard": "estávamos",
        "lemma": "estar",
        "spoken_form": "távamos ← estávamos",
        "pos": "verb",
        "morphology": {"tense": "imperfect past", "person": "1pl"},
        "meaning_en": "we were",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction of 'estávamos'.",
    },
    "tivesse": {
        "standard": "estivesse",
        "lemma": "estar",
        "spoken_form": "tivesse ← estivesse",
        "pos": "verb",
        "morphology": {"tense": "imperfect subjunctive", "person": "1sg/3sg"},
        "meaning_en": "were / had (context distinguishes estar vs ter)",
        "register": "informal",
        "region": None,
        "note": "In speech, 'tivesse' can be reduced 'estivesse' or standard 'ter'.",
    },
    "tar": {
        "standard": "estar",
        "lemma": "estar",
        "spoken_form": "tar ← estar",
        "pos": "verb",
        "morphology": {"mood": "infinitive"},
        "meaning_en": "to be (temporary state / location)",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction of infinitive 'estar'.",
    },
    "tando": {
        "standard": "estando",
        "lemma": "estar",
        "spoken_form": "tando ← estando",
        "pos": "verb",
        "morphology": {"mood": "gerund"},
        "meaning_en": "being",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction of gerund 'estando'.",
    },
    # preposition & article contractions
    "pra": {
        "standard": "para",
        "lemma": "para",
        "spoken_form": "pra ← para",
        "pos": "preposition",
        "morphology": {},
        "meaning_en": "to / for",
        "register": "informal",
        "region": None,
        "note": "Default spoken Brazilian Portuguese contraction of 'para'.",
    },
    "pro": {
        "standard": "para o",
        "lemma": "para",
        "spoken_form": "pro ← para o",
        "pos": "preposition",
        "morphology": {"gender": "masculine", "number": "singular"},
        "meaning_en": "to the / for the (masc. sg.)",
        "register": "informal",
        "region": None,
        "note": "Contraction of 'para + o'.",
    },
    "pros": {
        "standard": "para os",
        "lemma": "para",
        "spoken_form": "pros ← para os",
        "pos": "preposition",
        "morphology": {"gender": "masculine", "number": "plural"},
        "meaning_en": "to the / for the (masc. pl.)",
        "register": "informal",
        "region": None,
        "note": "Contraction of 'para + os'.",
    },
    "pras": {
        "standard": "para as",
        "lemma": "para",
        "spoken_form": "pras ← para as",
        "pos": "preposition",
        "morphology": {"gender": "feminine", "number": "plural"},
        "meaning_en": "to the / for the (fem. pl.)",
        "register": "informal",
        "region": None,
        "note": "Contraction of 'para + as'.",
    },
    "num": {
        "standard": "em um / não",
        "lemma": "em",
        "spoken_form": "num ← em um (or não)",
        "pos": "preposition",
        "morphology": {"gender": "masculine", "number": "singular"},
        "meaning_en": "in a / on a (or spoken 'not' before a verb)",
        "register": "informal",
        "region": None,
        "note": "Standard contraction 'em + um'; before a verb in fast speech often represents 'não'.",
    },
    "numa": {
        "standard": "em uma",
        "lemma": "em",
        "spoken_form": "numa ← em uma",
        "pos": "preposition",
        "morphology": {"gender": "feminine", "number": "singular"},
        "meaning_en": "in a / on a (fem. sg.)",
        "register": "informal",
        "region": None,
        "note": "Contraction of 'em + uma'.",
    },
    "nuns": {
        "standard": "em uns",
        "lemma": "em",
        "spoken_form": "nuns ← em uns",
        "pos": "preposition",
        "morphology": {"gender": "masculine", "number": "plural"},
        "meaning_en": "in some / on some (masc. pl.)",
        "register": "informal",
        "region": None,
        "note": "Contraction of 'em + uns'.",
    },
    "numas": {
        "standard": "em umas",
        "lemma": "em",
        "spoken_form": "numas ← em umas",
        "pos": "preposition",
        "morphology": {"gender": "feminine", "number": "plural"},
        "meaning_en": "in some / on some (fem. pl.)",
        "register": "informal",
        "region": None,
        "note": "Contraction of 'em + umas'.",
    },
    "dum": {
        "standard": "de um",
        "lemma": "de",
        "spoken_form": "dum ← de um",
        "pos": "preposition",
        "morphology": {"gender": "masculine", "number": "singular"},
        "meaning_en": "of a / from a (masc. sg.)",
        "register": "informal",
        "region": None,
        "note": "Contraction of 'de + um'.",
    },
    "duma": {
        "standard": "de uma",
        "lemma": "de",
        "spoken_form": "duma ← de uma",
        "pos": "preposition",
        "morphology": {"gender": "feminine", "number": "singular"},
        "meaning_en": "of a / from a (fem. sg.)",
        "register": "informal",
        "region": None,
        "note": "Contraction of 'de + uma'.",
    },
    # pronouns & discourse reductions
    "cê": {
        "standard": "você",
        "lemma": "você",
        "spoken_form": "cê ← você",
        "pos": "pronoun",
        "morphology": {"person": "2sg (3sg verb agreement)"},
        "meaning_en": "you",
        "register": "informal",
        "region": None,
        "note": "Extremely common spoken reduction of 'você'.",
    },
    "cês": {
        "standard": "vocês",
        "lemma": "você",
        "spoken_form": "cês ← vocês",
        "pos": "pronoun",
        "morphology": {"person": "2pl (3pl verb agreement)"},
        "meaning_en": "you all / you guys",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction of 'vocês'.",
    },
    "ocê": {
        "standard": "você",
        "lemma": "você",
        "spoken_form": "ocê ← você",
        "pos": "pronoun",
        "morphology": {"person": "2sg (3sg verb agreement)"},
        "meaning_en": "you",
        "register": "informal",
        "region": "Minas Gerais / Interior / Northeast",
        "note": "Regional spoken reduction of 'você'.",
    },
    "né": {
        "standard": "não é",
        "lemma": "não é",
        "spoken_form": "né ← não é",
        "pos": "discourse marker",
        "morphology": {},
        "meaning_en": "right? / isn't it? / you know?",
        "register": "informal",
        "region": None,
        "note": "Ubiquitous confirmation tag in Brazilian Portuguese.",
    },
    "cadê": {
        "standard": "onde está",
        "lemma": "cadê",
        "spoken_form": "cadê ← que é de",
        "pos": "adverb",
        "morphology": {},
        "meaning_en": "where is / where are",
        "register": "informal",
        "region": None,
        "note": "Colloquial way to ask where someone or something is.",
    },
    "bora": {
        "standard": "vamos embora",
        "lemma": "ir embora",
        "spoken_form": "bora ← embora / vamos embora",
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "let's go / come on",
        "register": "informal",
        "region": None,
        "note": "Used to rally people to leave or start doing something.",
    },
    "vamo": {
        "standard": "vamos",
        "lemma": "ir",
        "spoken_form": "vamo ← vamos",
        "pos": "verb",
        "morphology": {"tense": "present / imperative", "person": "1pl"},
        "meaning_en": "we go / let's",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction dropping final '-s' from 'vamos'.",
    },
    "pera": {
        "standard": "espera",
        "lemma": "esperar",
        "spoken_form": "pera ← espera",
        "pos": "interjection",
        "morphology": {"mood": "imperative"},
        "meaning_en": "wait / hold on",
        "register": "informal",
        "region": None,
        "note": "Spoken reduction of 'espera' (often 'peraí' ← 'espera aí').",
    },
    "peraí": {
        "standard": "espera aí",
        "lemma": "esperar",
        "spoken_form": "peraí ← espera aí",
        "pos": "interjection",
        "morphology": {"mood": "imperative"},
        "meaning_en": "hold on / wait a second",
        "register": "informal",
        "region": None,
        "note": "Spoken contraction of 'espera aí'.",
    },
    # colloquial, slang, regional (SP, Bahia, Brazil-wide), and unfiltered vulgarity
    "valeu": {
        "standard": "valeu",
        "lemma": "valer",
        "spoken_form": "valeu (colloquial thanks)",
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "thanks / appreciate it / see ya",
        "register": "informal",
        "region": None,
        "note": "Everyday friendly way to say 'thanks' in Brazil.",
    },
    "beleza": {
        "standard": "beleza",
        "lemma": "beleza",
        "spoken_form": "beleza (discourse marker)",
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "all good / cool / sounds good / how's it going?",
        "register": "informal",
        "region": None,
        "note": "Literally 'beauty'; used as greeting, confirmation, or 'okay'.",
    },
    "cara": {
        "standard": "cara",
        "lemma": "cara",
        "spoken_form": "cara (vocative / slang)",
        "pos": "noun",
        "morphology": {"gender": "masculine"},
        "meaning_en": "dude / man / guy",
        "register": "informal",
        "region": None,
        "note": "Also means 'face' (fem.); as slang 'o cara' / vocative 'cara' = dude/guy.",
    },
    "mano": {
        "standard": "mano",
        "lemma": "mano",
        "spoken_form": "mano ← irmão",
        "pos": "noun",
        "morphology": {"gender": "masculine"},
        "meaning_en": "bro / dude / man",
        "register": "slang",
        "region": "São Paulo / Brazil-wide",
        "note": "Iconic São Paulo vocative/slang now widely used across Brazil.",
    },
    "véi": {
        "standard": "velho",
        "lemma": "velho",
        "spoken_form": "véi ← velho",
        "pos": "noun",
        "morphology": {},
        "meaning_en": "dude / man / bro",
        "register": "slang",
        "region": None,
        "note": "Spoken reduction of 'velho' used as a friendly vocative.",
    },
    "oxe": {
        "standard": "oxe",
        "lemma": "oxe",
        "spoken_form": "oxe ← oxente",
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "whoa / what?! / wait a second / huh?",
        "register": "informal",
        "region": "Bahia / Northeast",
        "note": "Signature Bahian and Northeastern exclamation of surprise, disbelief, or indignation.",
    },
    "oxente": {
        "standard": "oxente",
        "lemma": "oxente",
        "spoken_form": "oxente ← ó gente",
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "what on earth?! / come on! / whoa!",
        "register": "informal",
        "region": "Bahia / Northeast",
        "note": "Classic Northeastern/Bahian exclamation expressing surprise or emphasis.",
    },
    "massa": {
        "standard": "massa",
        "lemma": "massa",
        "spoken_form": "massa (slang adj.)",
        "pos": "adjective",
        "morphology": {},
        "meaning_en": "awesome / cool / great",
        "register": "slang",
        "region": "Bahia / Brazil-wide",
        "note": "Very characteristic of Bahia and the Northeast, understood nationwide.",
    },
    "tipo": {
        "standard": "tipo",
        "lemma": "tipo",
        "spoken_form": "tipo (discourse filler)",
        "pos": "discourse marker",
        "morphology": {},
        "meaning_en": "like / kind of / sort of",
        "register": "informal",
        "region": None,
        "note": "Everyday spoken filler equivalent to English 'like' (also 'tipo assim').",
    },
    "rolê": {
        "standard": "rolê",
        "lemma": "rolê",
        "spoken_form": "rolê (slang)",
        "pos": "noun",
        "morphology": {"gender": "masculine"},
        "meaning_en": "hangout / outing / party / whole ordeal",
        "register": "slang",
        "region": None,
        "note": "Can mean going out with friends ('dar um rolê') or a complicated situation.",
    },
    "zuar": {
        "standard": "zoar",
        "lemma": "zoar",
        "spoken_form": "zuar ← zoar",
        "pos": "verb",
        "morphology": {"mood": "infinitive"},
        "meaning_en": "to tease / to mess around / to make fun of / to ruin",
        "register": "slang",
        "region": None,
        "note": "Common spoken spelling of 'zoar'.",
    },
    "mó": {
        "standard": "maior",
        "lemma": "maior",
        "spoken_form": "mó ← maior",
        "pos": "adverb",
        "morphology": {},
        "meaning_en": "super / totally / huge / really",
        "register": "slang",
        "region": "São Paulo / Southeast",
        "note": "Intensifier before adjectives or nouns (e.g. 'mó legal', 'mó rolê').",
    },
    "paia": {
        "standard": "palha",
        "lemma": "paia",
        "spoken_form": "paia ← palha",
        "pos": "adjective",
        "morphology": {},
        "meaning_en": "lame / wack / disappointing / uncool",
        "register": "slang",
        "region": None,
        "note": "Common slang for something boring, weak, or disappointing.",
    },
    "sacou": {
        "standard": "entendeu",
        "lemma": "sacar",
        "spoken_form": "sacou (slang ← sacar)",
        "pos": "verb",
        "morphology": {"tense": "preterite", "person": "3sg"},
        "meaning_en": "got it? / did you catch that?",
        "register": "slang",
        "region": None,
        "note": "Colloquial 'sacar' = to get/understand, often used as a check-in tag.",
    },
    "firmeza": {
        "standard": "firmeza",
        "lemma": "firmeza",
        "spoken_form": "firmeza (slang)",
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "all good / solid / cool / we're good",
        "register": "slang",
        "region": "São Paulo",
        "note": "Classic São Paulo slang for 'all good' or describing a trustworthy person.",
    },
    "daora": {
        "standard": "da hora",
        "lemma": "da hora",
        "spoken_form": "daora ← da hora",
        "pos": "adjective",
        "morphology": {},
        "meaning_en": "awesome / cool / dope",
        "register": "slang",
        "region": "São Paulo / Brazil-wide",
        "note": "Very frequent in São Paulo speech.",
    },
    "vixi": {
        "standard": "virgem maria",
        "lemma": "vixe",
        "spoken_form": "vixi / vixe ← virgem",
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "yikes / oh man / whoa",
        "register": "informal",
        "region": None,
        "note": "Exclamation of surprise, worry, or 'oh boy'.",
    },
    "vixe": {
        "standard": "virgem maria",
        "lemma": "vixe",
        "spoken_form": "vixe ← virgem",
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "yikes / oh man / whoa",
        "register": "informal",
        "region": None,
        "note": "Exclamation of surprise, worry, or 'oh boy'.",
    },
    "porra": {
        "standard": "porra",
        "lemma": "porra",
        "spoken_form": None,
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "damn / fuck / shit (strong expletive for frustration or emphasis)",
        "register": "vulgar (strong)",
        "region": None,
        "note": "Very common strong expletive in spoken Brazilian Portuguese.",
    },
    "caralho": {
        "standard": "caralho",
        "lemma": "caralho",
        "spoken_form": None,
        "pos": "interjection",
        "morphology": {},
        "meaning_en": "fuck! / holy shit! (strong expletive; also intensifier 'pra caralho')",
        "register": "vulgar (strong)",
        "region": None,
        "note": "Strong profanity used for shock, anger, or extreme emphasis.",
    },
    "merda": {
        "standard": "merda",
        "lemma": "merda",
        "spoken_form": None,
        "pos": "noun",
        "morphology": {"gender": "feminine"},
        "meaning_en": "shit / crap",
        "register": "vulgar (moderate)",
        "region": None,
        "note": "Common profanity for something bad, a mistake, or an exclamation.",
    },
    "foda": {
        "standard": "foda",
        "lemma": "foda",
        "spoken_form": None,
        "pos": "adjective",
        "morphology": {},
        "meaning_en": "badass / awesome OR tough / fucked up (depends on tone & context)",
        "register": "vulgar (strong)",
        "region": None,
        "note": "Highly context-dependent: can praise ('muito foda') or lament ('é foda').",
    },
}

# ── inflected verb head regex fragments for chunk detection ──────────
_VERB_DAR = r"(?:dar|dou|dá|damos|dão|dei|deu|demos|deram|dava|davam|dávamos|dando|dado|dê|deem|der|derem|desse|dar[ia]\w*)"
_VERB_ESTAR = r"(?:estar|estou|tô|to|está|tá|estamos|tamo|tamos|estão|tão|estava|tava|estavam|tavam|estávamos|távamos|esteve|estive|estando|tando|esteja|estivesse|tivesse|estiver|tiver)"
_VERB_TER = r"(?:ter|tenho|tem|temos|têm|tive|teve|tivemos|tiveram|tinha|tinham|tínhamos|tendo|tido|tenha|tivesse|tiver)"
_VERB_FICAR = r"(?:ficar|fico|fica|ficamos|ficam|fiquei|ficou|ficamos|ficaram|ficava|ficavam|ficando|ficado|fique|ficasse|ficar\w*)"
_VERB_VALER = r"(?:valer|vale|valem|valeu|valeram|valia|valiam|valendo|valido|valha|valesse)"
_VERB_FAZER = r"(?:fazer|faço|faz|fazemos|fazem|fiz|fez|fizemos|fizeram|fazia|faziam|fazendo|feito|faça|fizesse|fizer)"
_VERB_CAIR = r"(?:cair|caio|cai|caímos|caem|caí|caiu|caíram|caía|caíam|caindo|caído|caia|caísse)"
_VERB_QUEBRAR = r"(?:quebrar|quebro|quebra|quebramos|quebram|quebrei|quebrou|quebraram|quebrava|quebravam|quebrando|quebrado|quebre)"
_VERB_ACABAR = r"(?:acabar|acabo|acaba|acabamos|acabam|acabei|acabou|acabaram|acabava|acabavam|acabando|acabado|acabe)"

# Fixed lexical chunks are checked before grammatical constructions so that
# clicking "dando" in "Ele acabou dando mole pra ela." resolves to "dar mole".
_BR_CHUNK_SPECS: list[dict[str, Any]] = [
    {
        "canonical_form": "dar mole",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_DAR}\s+mole\b", re.IGNORECASE),
        "meaning_en": "to slip up / to let one's guard down / to give someone an opening (or flirt)",
        "literal_meaning": "to give soft",
        "register": "informal",
        "note": "Context decides between 'mess up / leave yourself open' and 'flirt / show interest'.",
    },
    {
        "canonical_form": "dar certo",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_DAR}\s+certo\b", re.IGNORECASE),
        "meaning_en": "to work out / to succeed / to go right",
        "literal_meaning": "to give right",
        "register": "neutral",
        "note": "Extremely common everyday Brazilian Portuguese chunk.",
    },
    {
        "canonical_form": "dar errado",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_DAR}\s+errado\b", re.IGNORECASE),
        "meaning_en": "to go wrong / to fail / not to work out",
        "literal_meaning": "to give wrong",
        "register": "neutral",
        "note": "Direct counterpart of 'dar certo'.",
    },
    {
        "canonical_form": "dar conta",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_DAR}\s+conta(?:\s+de)?\b", re.IGNORECASE),
        "meaning_en": "to handle / to cope with / to manage (or to realize, with 'se dar conta')",
        "literal_meaning": "to give account",
        "register": "informal",
        "note": "With 'se' ('se dar conta'), means 'to realize'.",
    },
    {
        "canonical_form": "dar um jeito",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_DAR}\s+(?:um\s+)?jeito\b", re.IGNORECASE),
        "meaning_en": "to find a way / to figure something out / to fix it somehow",
        "literal_meaning": "to give a way",
        "register": "informal",
        "note": "Core Brazilian Portuguese expression for improvising a solution.",
    },
    {
        "canonical_form": "estar nem aí",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b(?:(?:não|num)\s+)?{_VERB_ESTAR}\s+nem\s+aí\b", re.IGNORECASE),
        "meaning_en": "not to care at all / couldn't care less",
        "literal_meaning": "to not even be there",
        "register": "informal",
        "note": "In speech, 'não' is frequently dropped ('tô nem aí').",
    },
    {
        "canonical_form": "estar a fim de",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_ESTAR}\s+a\s+fim(?:\s+de)?\b", re.IGNORECASE),
        "meaning_en": "to feel like / to be in the mood for / to be into someone",
        "literal_meaning": "to be at the end of",
        "register": "informal",
        "note": "Followed by a verb/noun ('feel like') or a person ('have a crush on').",
    },
    {
        "canonical_form": "pois é",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(r"\bpois\s+é\b", re.IGNORECASE),
        "meaning_en": "yeah, indeed / right / that's the thing / I know",
        "literal_meaning": "for it is",
        "register": "informal",
        "note": "Versatile agreement or resigned acknowledgment marker.",
    },
    {
        "canonical_form": "pode deixar",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(r"\bpode\s+deixar\b", re.IGNORECASE),
        "meaning_en": "leave it to me / no worries, I've got it",
        "literal_meaning": "you can leave",
        "register": "informal",
        "note": "Friendly reassurance that you will take care of something.",
    },
    {
        "canonical_form": "ficar sabendo",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_FICAR}\s+sabendo\b", re.IGNORECASE),
        "meaning_en": "to find out / to hear about",
        "literal_meaning": "to become knowing",
        "register": "informal",
        "note": "Standard colloquial way to say 'to find out'.",
    },
    {
        "canonical_form": "valer a pena",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_VALER}\s+a\s+pena\b", re.IGNORECASE),
        "meaning_en": "to be worth it",
        "literal_meaning": "to be worth the trouble",
        "register": "neutral",
        "note": None,
    },
    {
        "canonical_form": "fazer sentido",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_FAZER}\s+sentido\b", re.IGNORECASE),
        "meaning_en": "to make sense",
        "literal_meaning": "to make sense",
        "register": "neutral",
        "note": None,
    },
    {
        "canonical_form": "cair a ficha",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_CAIR}\s+a\s+ficha\b", re.IGNORECASE),
        "meaning_en": "for it to finally sink in / to suddenly realize",
        "literal_meaning": "for the payphone token to drop",
        "register": "informal",
        "note": "Originated from old Brazilian payphones ('orelhões') that used tokens ('fichas').",
    },
    {
        "canonical_form": "quebrar o galho",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(rf"\b{_VERB_QUEBRAR}\s+(?:o|um)\s+galho\b", re.IGNORECASE),
        "meaning_en": "to help someone out / to do a favor / to get by in a pinch",
        "literal_meaning": "to break the branch",
        "register": "informal",
        "note": "Very common idiom for doing a quick favor or temporary fix.",
    },
    {
        "canonical_form": "na moral",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(r"\bna\s+moral\b", re.IGNORECASE),
        "meaning_en": "for real / honestly / seriously / please",
        "literal_meaning": "in the moral",
        "register": "slang",
        "note": "Used to emphasize sincerity or make an earnest request.",
    },
    {
        "canonical_form": "de boa",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(r"\bde\s+boa\b", re.IGNORECASE),
        "meaning_en": "chill / relaxed / no problem / all good",
        "literal_meaning": "of good",
        "register": "informal",
        "note": "Commonly 'tô de boa' (I'm good / I'm chill).",
    },
    {
        "canonical_form": "por aí",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(r"\bpor\s+aí\b", re.IGNORECASE),
        "meaning_en": "around / out and about / approximately / something like that",
        "literal_meaning": "around there",
        "register": "informal",
        "note": None,
    },
    {
        "canonical_form": "até que",
        "kind": "chunk",
        "priority": 9,
        "pattern": re.compile(r"\baté\s+que\b", re.IGNORECASE),
        "meaning_en": "until / actually, surprisingly (e.g. 'até que é bom')",
        "literal_meaning": "until that",
        "register": "informal",
        "note": "Before an adjective/clause, often means 'actually / not bad at all'.",
    },
    {
        "canonical_form": "sei lá",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(r"\bsei\s+lá\b", re.IGNORECASE),
        "meaning_en": "I don't know / beats me / whatever",
        "literal_meaning": "I know there",
        "register": "informal",
        "note": "Everyday casual dismissal or uncertainty marker.",
    },
    {
        "canonical_form": "vai que",
        "kind": "chunk",
        "priority": 10,
        "pattern": re.compile(r"\bvai\s+que\b", re.IGNORECASE),
        "meaning_en": "what if / just in case / you never know",
        "literal_meaning": "it goes that",
        "register": "informal",
        "note": "Used for hypotheticals ('vai que dá certo' = what if it works out).",
    },
    # Grammatical constructions (lower priority than fixed lexical idioms)
    {
        "canonical_form": "ter que",
        "kind": "construction",
        "priority": 5,
        "pattern": re.compile(rf"\b{_VERB_TER}\s+que\b", re.IGNORECASE),
        "meaning_en": "to have to / must",
        "literal_meaning": "to have that",
        "register": "neutral",
        "note": "Standard spoken obligation pattern ('ter que + infinitive').",
    },
    {
        "canonical_form": "acabar + gerund",
        "kind": "construction",
        "priority": 5,
        "pattern": re.compile(rf"\b{_VERB_ACABAR}\s+[a-záàâãéêíóôõúç]+(?:ando|endo|indo)\b", re.IGNORECASE),
        "meaning_en": "to end up doing something",
        "literal_meaning": "to finish + -ing",
        "register": "neutral",
        "note": "Expresses an unintended or eventual outcome ('acabou dando' = ended up giving).",
    },
]

# Leading Wiktionary grammar/valency tags that clutter display definitions.
_GRAMMAR_TAG_KEYWORDS = (
    "transitive",
    "intransitive",
    "ditransitive",
    "ambitransitive",
    "copulative",
    "reflexive",
    "pronominal",
    "auxiliary",
    "impersonal",
    "ergative",
    "unaccusative",
    "stative",
    "takes a",
    "with a",
    "followed by",
    "with preposition",
    "with the preposition",
    "for the second object",
)
_LEADING_PAREN_RE = re.compile(r"^\s*\(([^()]*)\)\s*")
_WORD_TOKEN_RE = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ0-9]+", re.UNICODE)


# ── public API ───────────────────────────────────────────────────────
def lookup_spoken_form(word: str) -> dict[str, Any] | None:
    """Look up a Brazilian Portuguese spoken contraction, reduction, or slang term."""
    if not word:
        return None
    key = _clean_token(word)
    entry = BR_SPOKEN_FORMS.get(key)
    return dict(entry) if entry is not None else None


def detect_br_chunk(sentence: str, clicked_word: str) -> dict[str, Any] | None:
    """Detect a BR-PT multi-word chunk or construction containing clicked_word.

    Returns a dict with canonical_form, matched_text, span, kind, meaning_en,
    literal_meaning, register, and note — or None if no chunk covers clicked_word.
    """
    if not sentence or not clicked_word:
        return None

    target_norm = _clean_token(clicked_word)
    if not target_norm:
        return None

    clicked_spans = [
        (m.start(), m.end())
        for m in _WORD_TOKEN_RE.finditer(sentence)
        if m.group(0).lower() == target_norm
    ]
    if not clicked_spans:
        return None

    matches: list[tuple[int, int, dict[str, Any]]] = []
    for spec in _BR_CHUNK_SPECS:
        for m in spec["pattern"].finditer(sentence):
            m_start, m_end = m.start(), m.end()
            if any(c_start >= m_start and c_end <= m_end for c_start, c_end in clicked_spans):
                result: dict[str, Any] = {
                    "canonical_form": spec["canonical_form"],
                    "matched_text": sentence[m_start:m_end],
                    "span": (m_start, m_end),
                    "kind": spec["kind"],
                    "meaning_en": spec["meaning_en"],
                    "literal_meaning": spec["literal_meaning"],
                    "register": spec["register"],
                    "note": spec["note"],
                }
                if spec["kind"] == "construction":
                    result["grammatical_construction"] = spec["canonical_form"]
                matches.append((spec["priority"], -(m_end - m_start), result))

    if not matches:
        return None

    # Highest priority first (fixed lexical idioms over grammatical constructions),
    # then longest match as tie-breaker.
    matches.sort(key=lambda item: (item[0], -item[1]), reverse=True)
    return matches[0][2]


def clean_wiktionary_definition(text: str) -> str:
    """Strip noisy leading Wiktionary grammar/valency parentheticals while keeping meaning."""
    if not text:
        return ""

    cleaned = text.strip()
    while True:
        match = _LEADING_PAREN_RE.match(cleaned)
        if not match:
            break
        paren_body = match.group(1).strip().lower()
        if _is_grammar_tag_group(paren_body):
            cleaned = cleaned[match.end() :].lstrip(" ,;:-")
        else:
            break

    return re.sub(r"\s+", " ", cleaned).strip()


def rank_senses_for_context(
    lemma: str,
    senses: list[dict[str, Any]],
    sentence: str,
    clicked_word: str = "",
) -> list[dict[str, Any]]:
    """Clean Wiktionary definitions and rank senses for the given sentence context.

    Does not mutate the input list or its dictionaries.
    """
    if not senses:
        return []

    lemma_norm = _clean_token(lemma)
    tokens = [m.group(0).lower() for m in _WORD_TOKEN_RE.finditer(sentence or "")]
    clicked_norm = _clean_token(clicked_word) if clicked_word else ""
    anchor_idx = _find_anchor_index(tokens, clicked_norm, lemma_norm)

    scored: list[tuple[float, int, dict[str, Any]]] = []
    for idx, sense in enumerate(senses):
        item = dict(sense)
        raw_def = item.get("definition")
        if isinstance(raw_def, str):
            item["definition"] = clean_wiktionary_definition(raw_def)
        elif isinstance(item.get("gloss"), str):
            item["gloss"] = clean_wiktionary_definition(item["gloss"])

        gloss_text = (item.get("definition") or item.get("gloss") or "").lower()
        score = _score_sense_for_context(lemma_norm, gloss_text, tokens, anchor_idx, item)
        scored.append((score, idx, item))

    scored.sort(key=lambda entry: (-entry[0], entry[1]))
    return [entry[2] for entry in scored]


# ── private helpers ──────────────────────────────────────────────────
def _clean_token(word: str) -> str:
    match = _WORD_TOKEN_RE.search(word)
    return match.group(0).lower() if match else word.strip().lower()


def _is_grammar_tag_group(paren_body: str) -> bool:
    if not paren_body:
        return True
    parts = [p.strip() for p in re.split(r"[,;/]", paren_body) if p.strip()]
    if not parts:
        return True
    return all(
        any(keyword in part for keyword in _GRAMMAR_TAG_KEYWORDS)
        for part in parts
    )


def _find_anchor_index(tokens: list[str], clicked_norm: str, lemma_norm: str) -> int:
    if clicked_norm:
        for i, tok in enumerate(tokens):
            if tok == clicked_norm:
                return i
    if lemma_norm:
        stem = lemma_norm[:-2] if len(lemma_norm) > 4 else lemma_norm
        for i, tok in enumerate(tokens):
            if tok == lemma_norm or (stem and tok.startswith(stem)):
                return i
    return -1


def _has_any(text: str, needles: tuple[str, ...]) -> bool:
    return any(n in text for n in needles)


def _score_sense_for_context(
    lemma: str,
    gloss: str,
    tokens: list[str],
    anchor_idx: int,
    sense: dict[str, Any],
) -> float:
    score = 0.0

    # Push bare inflection pointers below real definitions when both exist.
    tags = [str(t).lower() for t in sense.get("tags", [])]
    if "inflection" in tags or gloss.startswith("inflection of "):
        score -= 5.0

    if not tokens:
        return score

    following = tokens[anchor_idx + 1 : anchor_idx + 4] if anchor_idx >= 0 else []
    token_set = set(tokens)

    if lemma == "achar":
        score += _score_achar(gloss, following)
    elif lemma == "ficar":
        score += _score_ficar(gloss, following)
    elif lemma == "manga":
        score += _score_manga(gloss, token_set)
    elif lemma == "levar":
        score += _score_levar(gloss, following, token_set)
    elif lemma == "dar":
        score += _score_dar(gloss, following, token_set)
    elif lemma == "passar":
        score += _score_passar(gloss, following, token_set)
    elif lemma == "tirar":
        score += _score_tirar(gloss, following, token_set)

    return score


def _score_achar(gloss: str, following: list[str]) -> float:
    if following and ("que" in following[:2]):
        if _has_any(gloss, ("think", "believe", "suppose", "consider", "opine", "feel", "reckon")):
            return 10.0
        if _has_any(gloss, ("find", "encounter", "discover", "locate")):
            return -3.0
    elif following and following[0] in {"um", "uma", "o", "a", "os", "as", "meu", "minha", "seu", "sua"}:
        if _has_any(gloss, ("find", "discover", "encounter", "locate")):
            return 6.0
    return 0.0


def _score_ficar(gloss: str, following: list[str]) -> float:
    if not following:
        return 0.0
    nxt = following[0]
    if nxt.endswith(("ando", "endo", "indo")):
        if _has_any(gloss, ("keep", "continue", "stay", "remain")):
            return 8.0
    elif nxt in {"em", "no", "na", "nos", "nas", "num", "numa", "aqui", "ali", "lá", "aí", "perto", "longe"}:
        if _has_any(gloss, ("stay", "remain", "be located", "situated", "live")):
            return 8.0
        if _has_any(gloss, ("become", "turn into")):
            return -2.0
    elif nxt == "com":
        if _has_any(gloss, ("keep", "take", "stay with", "hook up", "date", "end up")):
            return 6.0
    elif nxt in {
        "feliz", "triste", "bravo", "brava", "puto", "puta", "louco", "louca",
        "calmo", "calma", "quieto", "quieta", "pronto", "pronta", "doente",
        "cansado", "cansada", "bem", "mal", "melhor", "pior", "fácil", "difícil",
        "claro", "escuro", "caro", "barato", "cheio", "vazio", "bom", "boa", "ruim",
        "muito", "meio", "tão", "mais",
    } or nxt.endswith(("ado", "ada", "ido", "ida")):
        if _has_any(gloss, ("become", "get", "turn", "grow")):
            return 8.0
        if _has_any(gloss, ("be located", "situated")):
            return -2.0
    return 0.0


def _score_manga(gloss: str, token_set: set[str]) -> float:
    food_cues = {
        "comer", "comi", "comeu", "suco", "fruta", "doce", "madura", "verde",
        "salada", "vitamina", "sabor", "gosto", "cortar", "descascar", "feira", "mercado",
    }
    cloth_cues = {
        "camisa", "camiseta", "blusa", "casaco", "jaqueta", "vestido", "roupa",
        "curta", "longa", "comprida", "dobrar", "arregaçar", "rasgou", "pano", "tecido",
    }
    if token_set & food_cues:
        if _has_any(gloss, ("mango", "fruit")):
            return 10.0
        if "sleeve" in gloss:
            return -5.0
    if token_set & cloth_cues:
        if _has_any(gloss, ("sleeve", "garment", "shirt")):
            return 10.0
        if "mango" in gloss:
            return -5.0
    return 0.0


def _score_levar(gloss: str, following: list[str], token_set: set[str]) -> float:
    time_cues = {"hora", "horas", "minuto", "minutos", "dia", "dias", "semana", "semanas", "ano", "anos", "tempo"}
    if token_set & time_cues:
        if _has_any(gloss, ("take", "last", "require", "spend")):
            return 7.0
    if following[:2] == ["a", "sério"] and "serious" in gloss:
        return 10.0
    if following and following[0] in {"pra", "para", "pro", "até", "ao", "à"}:
        if _has_any(gloss, ("take", "bring", "carry", "drive", "escort")):
            return 6.0
    return 0.0


def _score_dar(gloss: str, following: list[str], token_set: set[str]) -> float:
    if following and following[0] in {"pra", "para"}:
        if _has_any(gloss, ("possible", "can", "manage", "suffice", "work")):
            return 8.0
    if token_set & {"medo", "vontade", "raiva", "sono", "fome", "trabalho"}:
        if _has_any(gloss, ("cause", "produce", "give rise", "provoke")):
            return 6.0
    return 0.0


def _score_passar(gloss: str, following: list[str], token_set: set[str]) -> float:
    time_cues = {"tempo", "dia", "dias", "semana", "semanas", "ano", "anos", "hora", "horas", "férias", "noite"}
    if token_set & time_cues:
        if _has_any(gloss, ("spend", "elapse", "pass")):
            return 7.0
    if following and following[0] in {"por", "em", "na", "no"}:
        if _has_any(gloss, ("pass through", "go by", "stop by", "experience", "go through", "pass")):
            return 7.0
    if following and following[0] in {"creme", "protetor", "manteiga", "perfume", "maquiagem", "pano"}:
        if _has_any(gloss, ("apply", "spread", "put on", "wipe")):
            return 8.0
    return 0.0


def _score_tirar(gloss: str, following: list[str], token_set: set[str]) -> float:
    if token_set & {"foto", "fotos", "selfie", "retrato"}:
        if _has_any(gloss, ("photo", "picture", "take")):
            return 9.0
    if token_set & {"nota", "carteira", "passaporte", "documento", "visto", "cópia"}:
        if _has_any(gloss, ("get", "obtain", "earn", "score")):
            return 7.0
    if token_set & {"roupa", "sapato", "tênis", "camisa", "casaco", "óculos", "chapéu", "boné"}:
        if _has_any(gloss, ("take off", "remove", "take out")):
            return 8.0
    return 0.0
