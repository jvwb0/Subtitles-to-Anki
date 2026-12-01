import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "App"))

from models.linguistic import (
    AnkiDraftNote,
    ContextWindowConfig,
    ContextualResolution,
    Encounter,
    FieldProvenance,
    LearningRecommendation,
    validate_resolution,
)
from services.br_spoken_lexicon import (
    BR_SPOKEN_FORMS,
    clean_wiktionary_definition,
    detect_br_chunk,
    lookup_spoken_form,
    rank_senses_for_context,
)
from services.context_buffer import RollingContextBuffer


class RollingContextBufferTests(unittest.TestCase):
    def test_bounded_buffer_evicts_oldest_and_keeps_monotonic_ids(self):
        cfg = ContextWindowConfig(max_buffer_sentences=3)
        buf = RollingContextBuffer("sess-1", config=cfg)

        s1 = buf.add_sentence("Primeira frase.")
        s2 = buf.add_sentence("Segunda frase.")
        s3 = buf.add_sentence("Terceira frase.")
        s4 = buf.add_sentence("Quarta frase.")

        self.assertEqual(len(buf), 3)
        self.assertIsNone(buf.get_sentence(s1.sentence_id))
        self.assertIsNotNone(buf.get_sentence(s2.sentence_id))
        self.assertEqual([s1.sentence_id, s2.sentence_id, s3.sentence_id, s4.sentence_id], [1, 2, 3, 4])

    def test_preceding_and_following_context_window(self):
        cfg = ContextWindowConfig(preceding_sentences=2, following_sentences=1, max_context_chars=1200)
        buf = RollingContextBuffer("sess-2", config=cfg)

        ids = [buf.add_sentence(f"Frase {i}.").sentence_id for i in range(1, 6)]

        prec, foll = buf.get_context_window(ids[3])  # Frase 4
        self.assertEqual(prec, ["Frase 2.", "Frase 3."])
        self.assertEqual(foll, ["Frase 5."])

        self.assertEqual(buf.get_context_window(999), ([], []))

    def test_context_window_respects_max_context_chars(self):
        cfg = ContextWindowConfig(preceding_sentences=3, following_sentences=1, max_context_chars=25)
        buf = RollingContextBuffer("sess-3", config=cfg)

        buf.add_sentence("A" * 15)  # distant preceding
        buf.add_sentence("B" * 12)  # nearest preceding
        target = buf.add_sentence("Alvo.")
        buf.add_sentence("C" * 10)  # nearest following

        prec, foll = buf.get_context_window(target.sentence_id)
        # Nearest preceding (12) + nearest following (10) = 22 <= 25; distant preceding (15) excluded.
        self.assertEqual(prec, ["B" * 12])
        self.assertEqual(foll, ["C" * 10])
        self.assertLessEqual(sum(len(x) for x in prec + foll), 25)

    def test_update_translation_rejects_stale_revision(self):
        buf = RollingContextBuffer("sess-4")
        sent = buf.add_sentence("Eu achei que ela tava lá.", is_committed=False)
        self.assertEqual(sent.revision, 1)

        # Revise the sentence to revision 2.
        buf.update_sentence(sent.sentence_id, "Eu achei que ela tava na reunião.", is_committed=True)
        self.assertEqual(sent.revision, 2)

        # Stale revision 1 must be rejected.
        self.assertFalse(buf.update_translation(sent.sentence_id, 1, "I thought she was there."))
        self.assertIsNone(buf.get_sentence(sent.sentence_id).translation)

        # Matching revision 2 must succeed.
        self.assertTrue(buf.update_translation(sent.sentence_id, 2, "I thought she was in the meeting."))
        self.assertEqual(buf.get_sentence(sent.sentence_id).translation, "I thought she was in the meeting.")

        # Unknown sentence_id returns False.
        self.assertFalse(buf.update_translation(999, 1, "Ghost"))

    def test_clear_empties_buffer_without_reusing_ids(self):
        buf = RollingContextBuffer("sess-5")
        first = buf.add_sentence("Oi.")
        buf.clear()
        self.assertEqual(len(buf), 0)
        second = buf.add_sentence("Tudo bem?")
        self.assertGreater(second.sentence_id, first.sentence_id)


class BrSpokenLexiconTests(unittest.TestCase):
    def test_spoken_forms_coverage_and_tava_lookup(self):
        self.assertGreaterEqual(len(BR_SPOKEN_FORMS), 35)

        tava = lookup_spoken_form("Tava,")
        self.assertIsNotNone(tava)
        self.assertEqual(tava["standard"], "estava")
        self.assertEqual(tava["lemma"], "estar")
        self.assertEqual(tava["spoken_form"], "tava ← estava")
        self.assertEqual(tava["morphology"]["tense"], "imperfect past")

        oxe = lookup_spoken_form("oxe")
        self.assertIsNotNone(oxe)
        self.assertIn("Bahia", oxe["region"])

    def test_detect_br_chunk_dar_mole_inflected(self):
        sentence = "Ele acabou dando mole pra ela."
        chunk = detect_br_chunk(sentence, "dando")

        self.assertIsNotNone(chunk)
        self.assertEqual(chunk["canonical_form"], "dar mole")
        self.assertEqual(chunk["matched_text"], "dando mole")
        self.assertEqual(sentence[chunk["span"][0] : chunk["span"][1]], "dando mole")
        self.assertEqual(chunk["kind"], "chunk")

        # Clicking "acabou" in the same sentence detects the construction.
        construction = detect_br_chunk(sentence, "acabou")
        self.assertIsNotNone(construction)
        self.assertEqual(construction["canonical_form"], "acabar + gerund")

    def test_detect_br_chunk_other_inflections(self):
        self.assertEqual(detect_br_chunk("No final deu certo.", "deu")["canonical_form"], "dar certo")
        self.assertEqual(detect_br_chunk("Tô nem aí pra isso.", "tô")["canonical_form"], "estar nem aí")
        self.assertIsNone(detect_br_chunk("Ele comprou pão.", "comprou"))

    def test_clean_wiktionary_definition_strips_grammar_tags(self):
        raw = "(ditransitive, copulative for the second object) to think, to consider, to suppose"
        self.assertEqual(clean_wiktionary_definition(raw), "to think, to consider, to suppose")

        raw2 = "(transitive) (intransitive) to find, to encounter"
        self.assertEqual(clean_wiktionary_definition(raw2), "to find, to encounter")

    def test_rank_senses_achar_que_ranks_think_first_and_cleans_noise(self):
        senses = [
            {"definition": "(transitive) to find, to encounter, to discover"},
            {"definition": "(transitive, ditransitive) to think, to believe, to suppose"},
        ]
        ranked = rank_senses_for_context(
            lemma="achar",
            senses=senses,
            sentence="Eu achei que ela tava na reunião.",
            clicked_word="achei",
        )
        self.assertEqual(ranked[0]["definition"], "to think, to believe, to suppose")
        self.assertEqual(ranked[1]["definition"], "to find, to encounter, to discover")
        # Original input must not be mutated.
        self.assertTrue(senses[0]["definition"].startswith("(transitive)"))

    def test_rank_senses_ficar_and_manga_context(self):
        ficar_senses = [
            {"definition": "(intransitive) to stay, to remain, to be located"},
            {"definition": "(copulative) to become, to get, to turn"},
        ]
        ranked_become = rank_senses_for_context(
            "ficar", ficar_senses, "Ela ficou muito feliz com a notícia.", "ficou"
        )
        self.assertIn("become", ranked_become[0]["definition"])

        ranked_stay = rank_senses_for_context(
            "ficar", ficar_senses, "A padaria fica na esquina.", "fica"
        )
        self.assertIn("be located", ranked_stay[0]["definition"])

        manga_senses = [
            {"definition": "sleeve of a shirt or garment"},
            {"definition": "mango (tropical fruit)"},
        ]
        ranked_fruit = rank_senses_for_context(
            "manga", manga_senses, "Eu comi uma manga bem doce.", "manga"
        )
        self.assertIn("mango", ranked_fruit[0]["definition"])


class ValidationAndModelsTests(unittest.TestCase):
    def test_validate_resolution_catches_duplicated_source_sentence(self):
        res = ContextualResolution(
            request_id="req-1",
            source_lang="pt-BR",
            target_lang="en",
            stage="enriched",
            clicked_form="dando",
            canonical_form="dar mole",
            lemma="dar",
            source_sentence="Ele acabou dando mole pra ela.",
            learning_examples=[
                {"pt": "Ele acabou dando mole pra ela!", "en": "He ended up slipping up with her."}
            ],
            provenance={"canonical_form": FieldProvenance(source="br_spoken_lexicon", confidence=0.95)},
        )
        warnings = validate_resolution(res)
        self.assertEqual(len(warnings), 1)
        self.assertIn("duplicates source_sentence", warnings[0])
        # Must not mutate the resolution.
        self.assertEqual(len(res.learning_examples), 1)

    def test_validate_resolution_passes_clean_payload_and_models_construct(self):
        res = ContextualResolution(
            request_id="req-2",
            source_lang="pt-BR",
            target_lang="en",
            stage="fast",
            clicked_form="tava",
            canonical_form="estar",
            lemma="estar",
            spoken_form="tava ← estava",
            source_sentence="Eu achei que ela tava na reunião.",
            learning_examples=[
                {"pt": "Ontem eu tava cansado demais.", "en": "Yesterday I was way too tired."}
            ],
        )
        self.assertEqual(
            validate_resolution(res, expected_source_sentence="Eu achei que ela tava na reunião."),
            [],
        )

        # Verify Encounter, LearningRecommendation, AnkiDraftNote instantiate cleanly.
        enc = Encounter(
            encounter_id="enc-1",
            session_id="sess-1",
            sentence_id=1,
            clicked_text="tava",
            clicked_span=(17, 21),
            resolved_span=(17, 21),
            source_sentence="Eu achei que ela tava na reunião.",
        )
        rec = LearningRecommendation(
            note_type="BR::Lexical",
            deck_name="BR Portuguese::02 Verbs",
            target_item="dar mole",
            rationale="Fixed spoken chunk.",
        )
        draft = AnkiDraftNote(
            note_type="BR::Lexical",
            deck_name="BR Portuguese::02 Verbs",
            fields={"portuguese": "dar mole", "meaning_en": "to slip up"},
            tags=["pos::chunk", "register::informal"],
        )
        self.assertEqual(enc.clicked_text, "tava")
        self.assertEqual(rec.note_type, "BR::Lexical")
        self.assertEqual(draft.fields["portuguese"], "dar mole")


class WiktextractAndChunkHighlightTests(unittest.TestCase):
    def test_build_and_query_wiktextract_sqlite_with_inflection_resolution(self):
        import json
        import tempfile

        tools_dir = os.path.join(os.path.dirname(__file__), "..", "tools")
        if tools_dir not in sys.path:
            sys.path.insert(0, tools_dir)

        from build_wiktextract_db import build_database
        from services.definition_service import DefinitionService
        from services.wiktextract_service import WiktextractService

        sample_lines = [
            json.dumps({
                "word": "fazer",
                "pos": "verb",
                "sounds": [{"ipa": "/faˈze(ʁ)/", "tags": ["Brazil"]}],
                "forms": [
                    {"form": "fiz", "tags": ["first-person", "singular", "preterite"]},
                    {"form": "faço", "tags": ["first-person", "singular", "present"]},
                ],
                "senses": [
                    {"glosses": ["to do; to make"], "tags": ["transitive"]},
                ],
            }),
            json.dumps({
                "word": "saudade",
                "pos": "noun",
                "sounds": [{"ipa": "/sawˈdadʒi/", "tags": ["Brazil"]}],
                "senses": [
                    {"glosses": ["deep longing or nostalgia for someone or something"]},
                ],
            }),
        ]

        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "pt.db")
            n_entries, n_infl = build_database(sample_lines, db_path, lang="pt")
            self.assertEqual(n_entries, 2)
            self.assertGreaterEqual(n_infl, 2)

            svc = WiktextractService(db_path=db_path, lang="pt")
            try:
                self.assertTrue(svc.is_available("pt"))
                self.assertFalse(svc.is_available("de"))

                # Direct lookup
                res_direct = svc.fetch_definition("saudade", "pt", "en")
                self.assertIsNone(res_direct["error"])
                self.assertIn("longing", res_direct["definition"])
                self.assertEqual(res_direct["grammar"], "noun")

                # Inflected lookup ("fiz" -> "fazer")
                res_infl = svc.fetch_definition("fiz!", "pt", "en")
                self.assertIsNone(res_infl["error"])
                self.assertIn("Meaning (fazer): to do; to make", res_infl["definition"])

                # Full details carries IPA and forms
                det = svc.fetch_details("fiz", "pt", "en")
                self.assertIsNone(det["error"])
                self.assertEqual(det["details"]["pronunciations"][0]["text"], "/faˈze(ʁ)/")

                # DefinitionService prefers offline DB without hitting network
                facade = DefinitionService(offline_provider=svc)
                offline_hit = facade.fetch_definition("saudade", "pt", "en")
                self.assertEqual(offline_hit.get("source"), "wiktextract_sqlite")
            finally:
                svc.close()

    def test_compute_chunk_word_ids_highlights_full_multiword_chunk(self):
        from views.subtitle_overlay import _compute_chunk_word_ids

        sentence_words = [
            (10, "Ele"),
            (11, "deu"),
            (12, "mole"),
            (13, "ontem."),
        ]
        # Hovering either "deu" or "mole" highlights both tokens of "deu mole"
        self.assertEqual(_compute_chunk_word_ids(sentence_words, 11, "pt"), [11, 12])
        self.assertEqual(_compute_chunk_word_ids(sentence_words, 12, "pt"), [11, 12])
        # Hovering a non-chunk word highlights only itself
        self.assertEqual(_compute_chunk_word_ids(sentence_words, 13, "pt"), [13])
        # Non-Portuguese falls back to single word
        self.assertEqual(_compute_chunk_word_ids(sentence_words, 11, "en"), [11])


if __name__ == "__main__":
    unittest.main()
