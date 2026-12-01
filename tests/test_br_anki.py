import os
import sys
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "App"))

from controllers.anki_controller import AnkiController
from models.br_anki_schema import (
    BR_DECKS,
    BR_NOTE_FIELDS,
    BR_PRIMARY_FIELD,
    build_br_fields,
    recommend_note_type_and_deck,
    validate_br_note_fields,
    validate_br_tags,
)
from services import anki_service
from services.anki_service import AnkiService


class BrAnkiSchemaTests(unittest.TestCase):
    def test_exact_field_counts_and_names_for_all_seven_note_types(self):
        expected = {
            "BR::Lexical": (
                "portuguese", "meaning_en", "production_cue", "word_identity",
                "lexical_pattern", "morphology", "literal_meaning", "spoken_form",
                "culture_context", "example_pt", "example_en", "bridge_de",
                "grammatical_identity", "register", "region", "audio",
            ),
            "BR::Pattern": (
                "prompt", "pattern", "meaning_en", "usage_note", "literal_meaning",
                "spoken_form", "culture_context", "example_pt", "example_en",
                "bridge_de", "register", "region", "audio",
            ),
            "BR::Choice": (
                "prompt", "options", "answer", "meaning_en", "decision_rule",
                "contrast_note", "spoken_form", "culture_context", "example_pt",
                "example_en", "bridge_de", "register", "region", "audio",
            ),
            "BR::Morphology": (
                "lemma", "prompt", "answer", "meaning_en", "form_label",
                "morphology_rule", "irregularity_note", "spoken_form",
                "culture_context", "example_pt", "example_en", "bridge_de",
                "register", "region", "audio",
            ),
            "BR::Grammar": (
                "topic", "prompt", "answer", "rule", "why", "contrast_note",
                "spoken_usage", "culture_context", "example_pt", "example_en",
                "bridge_de", "register", "region", "audio",
            ),
            "BR::Listening": (
                "audio", "transcript_pt", "meaning_en", "listening_cue",
                "spoken_form", "reduction_note", "word_identity", "culture_context",
                "example_pt", "example_en", "bridge_de", "register", "region", "source",
            ),
            "BR::Culture": (
                "topic", "prompt", "answer", "context", "why_it_matters",
                "language_link", "region", "period", "example_pt", "example_en",
                "source", "image", "audio",
            ),
        }
        self.assertEqual(len(BR_NOTE_FIELDS), 7)
        self.assertEqual(set(BR_NOTE_FIELDS.keys()), set(expected.keys()))
        for note_type, expected_fields in expected.items():
            self.assertEqual(BR_NOTE_FIELDS[note_type], expected_fields)
            self.assertIn(BR_PRIMARY_FIELD[note_type], expected_fields)

        self.assertEqual(len(BR_NOTE_FIELDS["BR::Lexical"]), 16)
        self.assertEqual(len(BR_NOTE_FIELDS["BR::Pattern"]), 13)
        self.assertEqual(len(BR_NOTE_FIELDS["BR::Choice"]), 14)
        self.assertEqual(len(BR_NOTE_FIELDS["BR::Morphology"]), 15)
        self.assertEqual(len(BR_NOTE_FIELDS["BR::Grammar"]), 14)
        self.assertEqual(len(BR_NOTE_FIELDS["BR::Listening"]), 14)
        self.assertEqual(len(BR_NOTE_FIELDS["BR::Culture"]), 13)

    def test_permanent_deck_mapping(self):
        cases = [
            ({"pos": "noun"}, "BR::Lexical", "BR Portuguese::01 Nouns"),
            ({"pos": "verb"}, "BR::Lexical", "BR Portuguese::02 Verbs"),
            ({"pos": "adjective"}, "BR::Lexical", "BR Portuguese::03 Adjectives"),
            ({"pos": "adverb"}, "BR::Lexical", "BR Portuguese::04 Adverbs"),
            ({"is_chunk": True}, "BR::Lexical", "BR Portuguese::05 Chunks & Expressions"),
            ({"pos": "pronoun"}, "BR::Lexical", "BR Portuguese::06 Pronouns & Function Words"),
            ({"pos": "preposition"}, "BR::Lexical", "BR Portuguese::06 Pronouns & Function Words"),
            ({"pos": "interjection"}, "BR::Lexical", "BR Portuguese::07 Interjections & Discourse"),
            ({"is_pattern": True}, "BR::Pattern", "BR Portuguese::08 Grammar & Patterns"),
            ({"is_morphology": True}, "BR::Morphology", "BR Portuguese::08 Grammar & Patterns"),
            ({"is_grammar": True}, "BR::Grammar", "BR Portuguese::08 Grammar & Patterns"),
            ({"is_choice": True, "pos": "noun"}, "BR::Choice", "BR Portuguese::01 Nouns"),
            ({"is_choice": True}, "BR::Choice", "BR Portuguese::08 Grammar & Patterns"),
            ({"is_listening": True}, "BR::Listening", "BR Portuguese::09 Listening"),
            ({"is_culture": True}, "BR::Culture", "BR Portuguese::10 Culture & Context"),
        ]
        for kwargs, expected_type, expected_deck in cases:
            with self.subTest(kwargs=kwargs):
                note_type, deck, rationale = recommend_note_type_and_deck(**kwargs)
                self.assertEqual(note_type, expected_type)
                self.assertEqual(deck, expected_deck)
                self.assertIn(deck, BR_DECKS)
                self.assertTrue(rationale)

    def test_tag_validation(self):
        valid, rejected = validate_br_tags([
            "pos::verb",
            "region::bahia",
            "register::informal",
            "spoken::reduction",
            "card_family::lexical",
            "BadTag",
            "cefr::a2",
            "note_type::lexical",
            "status::review",
            "difficulty::hard",
            "unknown_ns::foo",
        ])
        self.assertEqual(
            valid,
            ["pos::verb", "region::bahia", "register::informal", "spoken::reduction"],
        )
        self.assertEqual(
            rejected,
            [
                "card_family::lexical",
                "BadTag",
                "cefr::a2",
                "note_type::lexical",
                "status::review",
                "difficulty::hard",
                "unknown_ns::foo",
            ],
        )

    def test_build_br_fields_lexical_does_not_copy_source_sentence(self):
        fields = build_br_fields(
            "BR::Lexical",
            {
                "clicked_form": "dando mole",
                "canonical_form": "dar mole",
                "pos": "expression",
                "meaning_en": "to slip up; to miss an opportunity",
                "spoken_form": "dá mole",
                "register": "informal",
                "region": "Brazil (general)",
                "source_sentence": "Ele tava dando mole na reunião.",
                "source_translation": "He was slipping up in the meeting.",
            },
        )
        self.assertEqual(tuple(fields.keys()), BR_NOTE_FIELDS["BR::Lexical"])
        self.assertEqual(fields["portuguese"], "dar mole")
        self.assertEqual(fields["meaning_en"], "to slip up; to miss an opportunity")
        self.assertEqual(fields["spoken_form"], "dá mole")
        self.assertEqual(fields["word_identity"], "expression")
        self.assertEqual(fields["register"], "informal")
        self.assertEqual(fields["region"], "Brazil (general)")
        self.assertEqual(fields["example_pt"], "")
        self.assertEqual(fields["example_en"], "")

    def test_build_br_fields_preserves_explicit_example_pt(self):
        fields = build_br_fields(
            "BR::Lexical",
            {
                "canonical_form": "dar mole",
                "meaning_en": "to slip up",
                "example_pt": "Não dá mole não.",
                "example_en": "Don't slip up.",
                "source_sentence": "Ignored source sentence.",
            },
        )
        self.assertEqual(fields["example_pt"], "Não dá mole não.")
        self.assertEqual(fields["example_en"], "Don't slip up.")

    def test_validate_br_note_fields_detects_errors(self):
        self.assertEqual(
            validate_br_note_fields("BR::Lexical", {"portuguese": "casa", "meaning_en": "house"}),
            [],
        )
        self.assertTrue(validate_br_note_fields("BR::Unknown", {}))
        unknown_err = validate_br_note_fields("BR::Lexical", {"portuguese": "casa", "bogus": "x"})
        self.assertTrue(any("bogus" in e for e in unknown_err))
        type_err = validate_br_note_fields("BR::Lexical", {"portuguese": 123})  # type: ignore[dict-item]
        self.assertTrue(any("portuguese" in e for e in type_err))


class BrAnkiServiceTests(unittest.TestCase):
    def test_verify_br_model_missing_model_and_missing_fields(self):
        with patch.object(anki_service, "_invoke", return_value={"result": ["Basic"]}):
            res = anki_service.verify_br_model("BR::Lexical")
        self.assertFalse(res["ok"])
        self.assertTrue(res["missing_model"])
        self.assertEqual(res["missing_fields"], list(BR_NOTE_FIELDS["BR::Lexical"]))

        partial_fields = list(BR_NOTE_FIELDS["BR::Lexical"])[:-2]

        def fake_invoke(action, **params):
            if action == "modelNames":
                return {"result": ["BR::Lexical"]}
            if action == "modelFieldNames":
                return {"result": partial_fields}
            raise AssertionError(f"Unexpected action: {action}")

        with patch.object(anki_service, "_invoke", side_effect=fake_invoke):
            res = anki_service.verify_br_model("BR::Lexical")
        self.assertFalse(res["ok"])
        self.assertFalse(res["missing_model"])
        self.assertEqual(res["missing_fields"], ["region", "audio"])
        self.assertEqual(res["extra_fields"], [])

    def test_add_br_note_refuses_missing_model_without_creating_model(self):
        called_actions: list[str] = []

        def fake_invoke(action, **params):
            called_actions.append(action)
            if action == "modelNames":
                return {"result": ["Basic"]}
            raise AssertionError(f"Unexpected action: {action}")

        fields = build_br_fields("BR::Lexical", {"canonical_form": "dar mole", "meaning_en": "to slip up"})
        with patch.object(anki_service, "_invoke", side_effect=fake_invoke):
            res = anki_service.add_br_note(
                "BR Portuguese::05 Chunks & Expressions",
                "BR::Lexical",
                fields,
                tags=["register::informal"],
            )
        self.assertFalse(res["success"])
        self.assertIn("missing", res["error"].lower())
        self.assertNotIn("createModel", called_actions)
        self.assertNotIn("addNote", called_actions)

    def test_add_br_note_succeeds_with_exact_payload(self):
        captured: dict = {}

        def fake_invoke(action, **params):
            if action == "modelNames":
                return {"result": ["BR::Lexical"]}
            if action == "modelFieldNames":
                return {"result": list(BR_NOTE_FIELDS["BR::Lexical"])}
            if action == "findNotes":
                return {"result": []}
            if action == "addNote":
                captured.update(params)
                return {"result": 987654321}
            raise AssertionError(f"Unexpected action: {action}")

        fields = build_br_fields("BR::Lexical", {"canonical_form": "dar mole", "meaning_en": "to slip up"})
        with patch.object(anki_service, "_invoke", side_effect=fake_invoke):
            res = anki_service.add_br_note(
                "BR Portuguese::05 Chunks & Expressions",
                "BR::Lexical",
                fields,
                tags=["register::informal", "pos::expression"],
            )
        self.assertTrue(res["success"])
        self.assertEqual(res["note_id"], 987654321)
        note = captured["note"]
        self.assertEqual(note["deckName"], "BR Portuguese::05 Chunks & Expressions")
        self.assertEqual(note["modelName"], "BR::Lexical")
        self.assertEqual(note["tags"], ["register::informal", "pos::expression"])
        self.assertEqual(note["options"], {"allowDuplicate": False, "duplicateScope": "deck"})
        self.assertEqual(tuple(note["fields"].keys()), BR_NOTE_FIELDS["BR::Lexical"])

    def test_find_duplicates_escapes_quotes_and_returns_ids(self):
        captured: dict = {}

        def fake_invoke(action, **params):
            captured["action"] = action
            captured["params"] = params
            return {"result": [101, 202]}

        with patch.object(anki_service, "_invoke", side_effect=fake_invoke):
            ids = anki_service.find_duplicates("BR::Lexical", "portuguese", 'dar "mole"')

        self.assertEqual(ids, [101, 202])
        self.assertEqual(captured["action"], "findNotes")
        self.assertEqual(
            captured["params"]["query"],
            'note:"BR::Lexical" portuguese:"dar \\"mole\\""',
        )

    def test_controller_exposes_br_gateway_methods(self):
        service = AnkiService()
        controller = AnkiController(service)
        done = threading.Event()
        result_box: list = []

        def on_ready(ids):
            result_box.append(ids)
            done.set()

        with patch.object(anki_service, "_invoke", return_value={"result": [42]}):
            controller.find_duplicates("BR::Lexical", "portuguese", "dar mole", on_ready)
            self.assertTrue(done.wait(timeout=3.0))

        self.assertEqual(result_box, [[42]])

    def test_v1_two_pass_and_lexical_vs_pattern_boundary(self):
        from models.br_anki_schema import is_productive_pattern, validate_production_cue

        # Pass B "explain only" outcome
        nt, deck, _ = recommend_note_type_and_deck(pos="verb", has_learning_need=False)
        self.assertIsNone(nt)
        self.assertIsNone(deck)

        # Fixed conventional idioms stay BR::Lexical even when flagged as pattern
        for idiom in ("pagar mico", "dar certo", "deixa eu ver", "tipo assim", "mandar bem"):
            self.assertFalse(is_productive_pattern(idiom))
            nt, deck, _ = recommend_note_type_and_deck(is_pattern=True, expression=idiom)
            self.assertEqual(nt, "BR::Lexical")
            self.assertEqual(deck, "BR Portuguese::05 Chunks & Expressions")

        # Genuine productive slot frames route to BR::Pattern
        for frame in ("ter que + infinitive", "precisar de + noun", "acabar de + infinitive", "ficar + adjective"):
            self.assertTrue(is_productive_pattern(frame))
            nt, deck, _ = recommend_note_type_and_deck(is_pattern=True, expression=frame)
            self.assertEqual(nt, "BR::Pattern")
            self.assertEqual(deck, "BR Portuguese::08 Grammar & Patterns")

        # Production eligibility gate
        blank = validate_production_cue("BR::Lexical", {"portuguese": "dar certo", "meaning_en": "to work out", "production_cue": ""})
        self.assertFalse(blank["enabled"])
        self.assertTrue(blank["ok"])

        leaking = validate_production_cue("BR::Lexical", {"portuguese": "dar certo", "meaning_en": "to work out", "production_cue": "Use dar certo here"})
        self.assertFalse(leaking["ok"])

        bare_gloss = validate_production_cue("BR::Lexical", {"portuguese": "dar certo", "meaning_en": "to work out", "production_cue": "to work out"})
        self.assertFalse(bare_gloss["ok"])

        good_cue = validate_production_cue(
            "BR::Lexical",
            {
                "portuguese": "dar certo",
                "meaning_en": "to work out",
                "production_cue": "Informal BR-PT way to say a plan finally worked out",
            },
        )
        self.assertTrue(good_cue["enabled"])
        self.assertTrue(good_cue["ok"])

    def test_v1_controlled_taxonomy_and_max_two_limit(self):
        valid, rejected = validate_br_tags([
            "taxonomy::verb::irregular",
            "taxonomy::verb::high_range",
            "taxonomy::verb::support",       # 3rd taxonomy tag -> rejected
            "taxonomy::noun::derived",       # non-frozen taxonomy -> rejected
            "pos::verb",
        ])
        self.assertEqual(valid, ["taxonomy::verb::irregular", "taxonomy::verb::high_range", "pos::verb"])
        self.assertEqual(rejected, ["taxonomy::verb::support", "taxonomy::noun::derived"])

    def test_add_br_note_blocks_duplicate_at_export_and_verifies_decks_and_media(self):
        def fake_invoke(action, **params):
            if action == "modelNames":
                return {"result": ["BR::Lexical"]}
            if action == "modelFieldNames":
                return {"result": list(BR_NOTE_FIELDS["BR::Lexical"])}
            if action == "findNotes":
                return {"result": [777]}
            if action == "deckNames":
                return {"result": ["BR Portuguese::01 Nouns", "BR Portuguese::02 Verbs"]}
            if action == "storeMediaFile":
                return {"result": params["filename"]}
            raise AssertionError(f"Unexpected action: {action}")

        fields = build_br_fields("BR::Lexical", {"canonical_form": "dar mole", "meaning_en": "to slip up"})
        with patch.object(anki_service, "_invoke", side_effect=fake_invoke):
            dup_res = anki_service.add_br_note("BR Portuguese::05 Chunks & Expressions", "BR::Lexical", fields)
            self.assertFalse(dup_res["success"])
            self.assertEqual(dup_res["duplicate_ids"], [777])

            deck_check = anki_service.verify_br_decks()
            self.assertFalse(deck_check["ok"])
            self.assertEqual(len(deck_check["present"]), 2)
            self.assertEqual(len(deck_check["missing"]), 8)

            media_res = anki_service.store_media_file("clip.wav", b"RIFF....")
            self.assertTrue(media_res["success"])
            self.assertEqual(media_res["filename"], "clip.wav")

    def test_extract_wav_clip_returns_valid_padded_wav(self):
        import io
        import types
        import wave
        import numpy as np

        sys.modules.setdefault("pyaudiowpatch", types.ModuleType("pyaudiowpatch"))
        from services.audio_capture_live import AudioCaptureLive

        rec = AudioCaptureLive(rate=16000, channels=1, chunk=512)
        chunk = (np.ones(512, dtype=np.int16) * 500).tobytes()
        for _ in range(100):  # 3.2 seconds
            rec.append_chunk(chunk)

        wav_bytes = rec.extract_wav_clip(1.0, 2.0, pad_sec=0.15)
        self.assertIsNotNone(wav_bytes)
        with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
            self.assertEqual(wf.getframerate(), 16000)
            self.assertEqual(wf.getnchannels(), 1)
            dur = wf.getnframes() / wf.getframerate()
            self.assertGreaterEqual(dur, 1.2)
            self.assertLessEqual(dur, 1.4)


if __name__ == "__main__":
    unittest.main()
