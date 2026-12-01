import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "App"))

from controllers.definition_controller import DefinitionController
from controllers.translation_controller import TranslationController
from services.cache_service import CacheService, hash_context
from services.qwen_sense_service import QwenSenseService
from services.qwen_translation_service import QwenTranslationService
from services.translation_service import TranslationService


class EmptyTranslationCache:
    def get_translation(self, text, source, target):
        return None

    def save_translation(self, text, source, target, result):
        pass

    def get_context_translation(self, text, src, tgt, context_hash, provider, model_version):
        return None

    def save_context_translation(self, text, src, tgt, context_hash, provider, model_version, result):
        pass


class TranslationServiceTests(unittest.TestCase):
    @patch("services.cache_service.CacheService.get", return_value=EmptyTranslationCache())
    @patch("services.translation_service.GoogleTranslator")
    def test_translation_failure_is_reported_to_callback(self, translator, _cache):
        translator.return_value.translate.side_effect = RuntimeError("network unavailable")
        results = []
        service = TranslationService()
        service._pending_text = "Olá."
        service._pending_callback = results.append

        service._do_translate()

        self.assertEqual(results, ["Translation unavailable"])

    @patch("services.cache_service.CacheService.get", return_value=EmptyTranslationCache())
    @patch("services.translation_service.GoogleTranslator")
    def test_translation_success_reaches_callback(self, translator, _cache):
        translator.return_value.translate.return_value = "Hello."
        results = []
        service = TranslationService()
        service._pending_text = "Olá."
        service._pending_callback = results.append

        service._do_translate()

        self.assertEqual(results, ["Hello."])


class ContextCacheAndQwenTests(unittest.TestCase):
    def test_context_cache_separates_identical_lines_with_different_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = CacheService(db_path=os.path.join(tmp, "test.db"))
            try:
                ctx_fruit = hash_context(["Comprei frutas na feira."])
                ctx_shirt = hash_context(["Rasguei minha camisa."])
                cache.save_context_translation(
                    "Olha essa manga!", "pt", "en", ctx_fruit, "qwen_llama_cpp", "qwen3-4b", "Look at this mango!"
                )
                cache.save_context_translation(
                    "Olha essa manga!", "pt", "en", ctx_shirt, "qwen_llama_cpp", "qwen3-4b", "Look at this sleeve!"
                )
                self.assertEqual(
                    cache.get_context_translation("Olha essa manga!", "pt", "en", ctx_fruit, "qwen_llama_cpp", "qwen3-4b"),
                    "Look at this mango!",
                )
                self.assertEqual(
                    cache.get_context_translation("Olha essa manga!", "pt", "en", ctx_shirt, "qwen_llama_cpp", "qwen3-4b"),
                    "Look at this sleeve!",
                )
                # Different model version invalidates cleanly
                self.assertIsNone(
                    cache.get_context_translation("Olha essa manga!", "pt", "en", ctx_fruit, "qwen_llama_cpp", "qwen3-8b")
                )
            finally:
                cache._conn.close()

    def test_qwen_strips_think_tags_and_uses_context(self):
        cache = EmptyTranslationCache()
        svc = QwenTranslationService(base_url="http://127.0.0.1:8080", model="qwen3-4b", cache=cache)
        try:
            mock_resp = MagicMock()
            mock_resp.raise_for_status.return_value = None
            mock_resp.json.return_value = {
                "choices": [{"message": {"content": '<think>slang</think>\n"I don\'t care."'}},]
            }
            svc._client.post = MagicMock(return_value=mock_resp)

            results = []
            svc._pending_text = "Tô nem aí."
            svc._pending_preceding = ["Ele ficou bravo com você."]
            svc._pending_following = []
            svc._pending_callback = results.append
            svc._do_translate()

            self.assertEqual(results, ["I don't care."])
            sent_payload = svc._client.post.call_args.kwargs["json"]
            self.assertTrue(sent_payload["cache_prompt"])
            self.assertFalse(sent_payload["chat_template_kwargs"]["enable_thinking"])
            self.assertIn("Ele ficou bravo com você.", sent_payload["messages"][1]["content"])
        finally:
            svc.close()

    def test_qwen_falls_back_gracefully_when_server_offline(self):
        fallback = MagicMock()
        svc = QwenTranslationService(
            base_url="http://127.0.0.1:8080",
            model="qwen3-4b",
            fallback=fallback,
            cache=EmptyTranslationCache(),
        )
        try:
            svc._client.post = MagicMock(side_effect=RuntimeError("connection refused"))
            cb = MagicMock()
            svc._pending_text = "Pode deixar."
            svc._pending_preceding = ["Você resolve isso?"]
            svc._pending_following = []
            svc._pending_callback = cb
            svc._do_translate()

            fallback.translate_async.assert_called_once()
            self.assertEqual(fallback.translate_async.call_args.args[0], "Pode deixar.")
        finally:
            svc.close()

    def test_translation_controller_passes_rolling_context_and_drops_stale_revisions(self):
        fake_provider = MagicMock()

        def immediate_translate(text, callback, preceding_context=None, following_context=None):
            callback(f"EN:{text}|ctx={len(preceding_context or [])}")

        fake_provider.translate_async.side_effect = immediate_translate

        ctrl = TranslationController(provider=fake_provider)
        ctrl.set_enabled(True)

        s1 = ctrl.record_committed_caption("Ele saiu cedo.", restarted=True)
        s2 = ctrl.record_committed_caption("Tô nem aí.", restarted=True)
        s2_rev2 = ctrl.record_committed_caption("Tô nem aí pra isso.", restarted=False)
        self.assertEqual(s2.sentence_id, s2_rev2.sentence_id)
        self.assertEqual(s2_rev2.revision, 2)

        # Stale revision 1 is rejected by buffer
        self.assertFalse(ctrl.accept_translation(s2.sentence_id, 1, "stale"))
        self.assertTrue(ctrl.accept_translation(s2_rev2.sentence_id, 2, "I don't care about that."))

        seen = []
        ctrl.translate_sentence(s2_rev2.sentence_id, 2, "pt", lambda sid, rev, t: seen.append((sid, rev, t)))
        self.assertEqual(seen, [(s2_rev2.sentence_id, 2, "EN:Tô nem aí pra isso.|ctx=1")])
        self.assertEqual(ctrl.get_context_window(s2_rev2.sentence_id), (["Ele saiu cedo."], []))

    def test_qwen_sense_validator_blocks_source_sentence_duplication_and_caches(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = CacheService(db_path=os.path.join(tmp, "sense.db"))
            svc = QwenSenseService(base_url="http://127.0.0.1:8080", model="qwen3-4b", cache=cache)
            try:
                mock_resp = MagicMock()
                mock_resp.raise_for_status.return_value = None
                # Model echoes the source sentence as learning_example_pt -> must be stripped!
                mock_resp.json.return_value = {
                    "choices": [{
                        "message": {
                            "content": (
                                '<think>check</think>{"contextual_meaning": "sleeve", '
                                '"canonical_form": "a manga", '
                                '"usage_note": "clothing sense, not the fruit", '
                                '"learning_example_pt": "Olha o rasgo nessa manga!", '
                                '"learning_example_en": "Look at the tear in this sleeve!"}'
                            )
                        }
                    }]
                }
                svc._client.post = MagicMock(return_value=mock_resp)

                res = svc.resolve(
                    "manga",
                    "Olha o rasgo nessa manga!",
                    "pt",
                    "en",
                    preceding_context=["Rasguei minha camisa."],
                )
                self.assertIsNotNone(res)
                self.assertEqual(res["contextual_meaning"], "sleeve")
                self.assertEqual(res["learning_example_pt"], "")
                self.assertEqual(res["learning_example_en"], "")
                self.assertTrue(res["inferred"])

                # Second call with same context must hit SQLite cache (post still called once)
                res2 = svc.resolve(
                    "manga",
                    "Olha o rasgo nessa manga!",
                    "pt",
                    "en",
                    preceding_context=["Rasguei minha camisa."],
                )
                self.assertEqual(res2["contextual_meaning"], "sleeve")
                self.assertEqual(svc._client.post.call_count, 1)
            finally:
                svc.close()
                cache._conn.close()

    def test_definition_controller_runs_stage3b_enrichment_async(self):
        fake_defs = MagicMock()
        fake_resolver = MagicMock()
        fake_resolver.resolve.return_value = {
            "stage": "enriched",
            "contextual_meaning": "I don't care",
            "usage_note": "informal Brazilian expression",
        }
        ctrl = DefinitionController(fake_defs, sense_resolver=fake_resolver)
        done = []
        import threading
        ev = threading.Event()

        def on_ready(payload):
            done.append(payload)
            ev.set()

        ctrl.enrich_word_in_context("tô", "Tô nem aí.", "pt", "en", on_ready=on_ready)
        self.assertTrue(ev.wait(timeout=2.0))
        self.assertEqual(done[0]["contextual_meaning"], "I don't care")

    def test_qwen_quick_action_strips_think_and_sends_expected_payload(self):
        svc = QwenSenseService(base_url="http://127.0.0.1:8080", model="qwen3-4b")
        try:
            mock_resp = MagicMock()
            mock_resp.raise_for_status.return_value = None
            mock_resp.json.return_value = {
                "choices": [{
                    "message": {
                        "content": (
                            "<think>reasoning here</think>\n"
                            "Used as an informal warning not to slip up or be careless."
                        )
                    }
                }]
            }
            svc._client.post = MagicMock(return_value=mock_resp)

            answer = svc.ask_quick_action(
                "why_here",
                "dar mole",
                "Não dá mole não!",
                "pt",
                preceding_context=["Fica esperto."],
            )
            self.assertEqual(
                answer,
                "Used as an informal warning not to slip up or be careless.",
            )
            sent_payload = svc._client.post.call_args.kwargs["json"]
            self.assertTrue(sent_payload["cache_prompt"])
            self.assertFalse(sent_payload["chat_template_kwargs"]["enable_thinking"])
            self.assertEqual(sent_payload["temperature"], 0.15)
            self.assertEqual(sent_payload["max_tokens"], 140)
            self.assertIn("Fica esperto.", sent_payload["messages"][1]["content"])
        finally:
            svc.close()

    def test_qwen_quick_action_unknown_or_error_returns_none(self):
        svc = QwenSenseService(base_url="http://127.0.0.1:8080", model="qwen3-4b")
        try:
            svc._client.post = MagicMock(side_effect=RuntimeError("offline"))
            self.assertIsNone(
                svc.ask_quick_action("unknown_action", "tô", "Tô indo.", "pt")
            )
            svc._client.post.assert_not_called()

            self.assertIsNone(
                svc.ask_quick_action("fresh_example", "tô", "Tô indo.", "pt")
            )
            svc._client.post.assert_called_once()
        finally:
            svc.close()

    def test_definition_controller_ask_word_quick_action(self):
        import threading

        fake_defs = MagicMock()
        fake_resolver = MagicMock()
        fake_resolver.ask_quick_action.return_value = "Spoken: tô indo\nFormal: estou indo"
        ctrl = DefinitionController(fake_defs, sense_resolver=fake_resolver)

        seen = []
        ev = threading.Event()

        def on_ready(action_id, answer_text):
            seen.append((action_id, answer_text))
            ev.set()

        ctrl.ask_word_quick_action(
            "street_vs_formal",
            "tô",
            "Tô indo.",
            "pt",
            on_ready=on_ready,
            preceding_context=["Cadê você?"],
        )
        self.assertTrue(ev.wait(timeout=2.0))
        self.assertEqual(seen, [("street_vs_formal", "Spoken: tô indo\nFormal: estou indo")])
        fake_resolver.ask_quick_action.assert_called_once_with(
            action_id="street_vs_formal",
            clicked_form="tô",
            source_sentence="Tô indo.",
            src_lang="pt",
            preceding_context=["Cadê você?"],
        )

        # Unconfigured resolver notifies callback with None
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop(DefinitionController.ENV_QWEN_URL, None)
            offline_ctrl = DefinitionController(fake_defs, sense_resolver=None)
        offline_seen = []
        ev2 = threading.Event()
        offline_ctrl.ask_word_quick_action(
            "why_here",
            "tô",
            "Tô indo.",
            "pt",
            on_ready=lambda aid, ans: (offline_seen.append((aid, ans)), ev2.set()),
        )
        self.assertTrue(ev2.wait(timeout=2.0))
        self.assertEqual(offline_seen, [("why_here", None)])


if __name__ == "__main__":
    unittest.main()
