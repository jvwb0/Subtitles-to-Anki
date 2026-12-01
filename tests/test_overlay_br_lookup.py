import os
import sys
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "App"))

from models.word import Word
from views.subtitle_overlay import (
    SubtitleOverlay,
    _clean_display_word,
    _filter_sense_tags,
    _pick_primary_and_extra_prons,
)


class _OverlayStub:
    """Headless test double binding SubtitleOverlay lookup/payload methods without Qt windows."""

    _active_sentence_text = SubtitleOverlay._active_sentence_text
    _build_definition_payload = SubtitleOverlay._build_definition_payload
    _build_details_payload = SubtitleOverlay._build_details_payload
    _build_linguistic_data = SubtitleOverlay._build_linguistic_data
    _request_definition = SubtitleOverlay._request_definition

    def __init__(self, sentence: str, src_lang: str = "pt", translation: str = ""):
        tokens = sentence.split()
        self._active_sentence_words = [(i + 1, tok) for i, tok in enumerate(tokens)]
        self._active_sentence_translation = translation
        self._get_src_lang = lambda: src_lang
        self._get_tgt_lang = lambda: "en"
        self._def_cache = {}
        self._details_cache = {}
        self._word_lookup = {}
        self._active_word_id = -1
        self._card_expanded = False
        self._controller = MagicMock()
        self._refresh_card_content = MagicMock()
        self._apply_details_to_view = MagicMock()
        self._hover_ready_signal = MagicMock()


def _make_overlay_stub(sentence: str, src_lang: str = "pt", translation: str = ""):
    return _OverlayStub(sentence, src_lang=src_lang, translation=translation)


class OverlayBrLookupTests(unittest.TestCase):
    def test_tava_resolves_cleanly_even_when_api_errors(self):
        sentence = "Eu achei que ela tava na reunião."
        overlay = _make_overlay_stub(sentence, src_lang="pt")
        word = Word("tava", 0.0, 0.4)
        word.simple_result = {"error": "No definition found"}

        payload = overlay._build_definition_payload(word, word.id, "pt")

        self.assertIsNone(payload["error"])
        self.assertEqual(payload["text"], "tava")
        self.assertEqual(payload["baseForm"], "estar")
        self.assertEqual(payload["spokenForm"], "tava ← estava")
        self.assertEqual(payload["pos"], "verb")
        self.assertEqual(payload["register"], "informal")
        self.assertIn("imperfect past", payload["morphology"])
        self.assertIn("was", payload["definition"].lower())
        self.assertNotEqual(payload["definition"], "No definition found.")

    def test_request_definition_seeds_tava_immediately(self):
        sentence = "Eu achei que ela tava na reunião."
        overlay = _make_overlay_stub(sentence, src_lang="pt")
        word = Word("tava", 0.0, 0.4)
        overlay._word_lookup[word.id] = word
        overlay._active_word_id = word.id

        overlay._request_definition(word.id)

        self.assertIn(word.id, overlay._def_cache)
        seeded = overlay._def_cache[word.id]
        self.assertIsNone(seeded["error"])
        self.assertEqual(seeded["baseForm"], "estar")
        self.assertEqual(seeded["spokenForm"], "tava ← estava")
        overlay._refresh_card_content.assert_called_once()
        overlay._controller.fetch_hover_definition.assert_called_once()

    def test_achei_ranks_think_ahead_of_find_and_strips_wiktionary_noise(self):
        sentence = "Eu achei que ela tava na reunião."
        overlay = _make_overlay_stub(sentence, src_lang="pt")
        word = Word("achei", 0.0, 0.4)
        word.simple_result = {
            "definition": 'inflection of "achar"\n\nMeaning (achar): (transitive) to find, to locate',
            "grammar": "verb",
        }
        word.detail_result = {
            "details": {
                "partOfSpeech": "verb",
                "senses": [
                    {
                        "definition": "(transitive) to find, to locate",
                        "tags": ["transitive"],
                        "examples": ["Achei minhas chaves."],
                    },
                    {
                        "definition": "(transitive, ditransitive, copulative for the second object) to think; to believe; to suppose",
                        "tags": ["transitive", "ditransitive", "informal", "Brazil"],
                        "examples": ["Eu achei que ela estava aqui."],
                    },
                ],
                "pronunciations": [],
                "forms": [],
            }
        }

        def_payload = overlay._build_definition_payload(word, word.id, "pt")
        det_payload = overlay._build_details_payload(word, word.id, "pt")

        self.assertEqual(def_payload["baseForm"], "achar")
        self.assertIn("think", def_payload["definition"].lower())
        self.assertNotIn("(transitive)", def_payload["definition"])
        self.assertNotIn("ditransitive", def_payload["definition"])
        self.assertIn("think", det_payload["topRankedDefinition"].lower())

        # Remaining sense in More details has (transitive) noise stripped from definition and tags
        self.assertEqual(len(det_payload["senses"]), 1)
        self.assertEqual(det_payload["senses"][0]["definition"], "to find, to locate")
        self.assertEqual(det_payload["senses"][0]["tags"], [])

        # Useful tags preserved while syntactic valency tags stripped
        self.assertEqual(
            _filter_sense_tags(["transitive", "ditransitive", "copulative", "informal", "Brazil"]),
            ["informal", "Brazil"],
        )

    def test_reuniao_strips_trailing_punct_and_caps_compact_pronunciation(self):
        sentence = "Eu achei que ela tava na reunião."
        overlay = _make_overlay_stub(sentence, src_lang="pt")
        word = Word("reunião.", 0.0, 0.5)
        word.simple_result = {"definition": "meeting, gathering", "grammar": "noun"}

        self.assertEqual(_clean_display_word(word.text), "reunião")
        payload = overlay._build_definition_payload(word, word.id, "pt")
        self.assertEqual(payload["text"], "reunião")

        prons = [
            {"text": "[ʁe.u.niˈɐ̃w̃]", "tags": ["Brazil"]},
            {"text": "/ʁe.u.niˈɐ̃w̃/", "tags": ["Brazil"]},
            {"text": "[he.u.niˈɐ̃w̃]", "tags": ["São Paulo"]},
            {"text": "[ʁi.u.niˈɐ̃w̃]", "tags": ["Rio de Janeiro"]},
            {"text": "/ʁju.niˈɐ̃w̃/", "tags": ["Portugal"]},
            {"text": "[ʁe.u.njˈɐ̃w̃]", "tags": ["Southern Brazil"]},
            {"text": "[he.u.njˈɐ̃w̃]", "tags": ["Northeast"]},
        ]
        primary, extras = _pick_primary_and_extra_prons(prons, "pt")
        self.assertEqual(primary, "/ʁe.u.niˈɐ̃w̃/")
        self.assertNotIn("Brazil", primary)
        self.assertLessEqual(len(extras), 4)
        self.assertNotIn(primary, extras)

    def test_chunk_detection_and_linguistic_data_for_dar_mole(self):
        sentence = "Ele tá dando mole."
        overlay = _make_overlay_stub(
            sentence, src_lang="pt", translation="He's slipping up."
        )
        word = Word("mole.", 0.0, 0.4)
        word.simple_result = {"definition": "soft", "grammar": "adjective"}
        word.detail_result = {"details": {"partOfSpeech": "adjective", "senses": []}}

        def_payload = overlay._build_definition_payload(word, word.id, "pt")
        det_payload = overlay._build_details_payload(word, word.id, "pt")
        overlay._def_cache[word.id] = def_payload
        overlay._details_cache[word.id] = det_payload

        self.assertIn("dar mole", def_payload["usageNote"])
        self.assertTrue(any("dar mole" in c for c in det_payload["collocations"]))

        ling = overlay._build_linguistic_data(word, word.id)
        self.assertTrue(ling["is_chunk"])
        self.assertEqual(ling["canonical_form"], "dar mole")
        self.assertEqual(ling["source_sentence"], sentence)
        self.assertEqual(ling["source_translation"], "He's slipping up.")


if __name__ == "__main__":
    unittest.main()
