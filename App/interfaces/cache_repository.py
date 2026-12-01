"""Contract for the persistent definition/translation cache."""

from abc import ABC, abstractmethod


class ICacheRepository(ABC):
    # ── definitions ──────────────────────────────────────────────────
    @abstractmethod
    def get_definition(self, word: str, lang: str) -> tuple:
        raise NotImplementedError

    @abstractmethod
    def save_simple(self, word: str, lang: str, result: dict):
        raise NotImplementedError

    @abstractmethod
    def save_detail(self, word: str, lang: str, result: dict):
        raise NotImplementedError

    # ── translations ─────────────────────────────────────────────────
    @abstractmethod
    def get_translation(self, text: str, src: str, tgt: str) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def save_translation(self, text: str, src: str, tgt: str, result: str):
        raise NotImplementedError

    @abstractmethod
    def get_context_translation(
        self,
        text: str,
        src: str,
        tgt: str,
        context_hash: str,
        provider: str,
        model_version: str,
    ) -> str | None:
        raise NotImplementedError

    @abstractmethod
    def save_context_translation(
        self,
        text: str,
        src: str,
        tgt: str,
        context_hash: str,
        provider: str,
        model_version: str,
        result: str,
    ):
        raise NotImplementedError

    # ── context resolutions (Stage 3b) ───────────────────────────────
    @abstractmethod
    def get_context_resolution(
        self,
        clicked_form: str,
        sentence: str,
        src: str,
        tgt: str,
        context_hash: str,
        provider: str,
        model_version: str,
    ) -> dict | None:
        raise NotImplementedError

    @abstractmethod
    def save_context_resolution(
        self,
        clicked_form: str,
        sentence: str,
        src: str,
        tgt: str,
        context_hash: str,
        provider: str,
        model_version: str,
        payload: dict,
    ):
        raise NotImplementedError
