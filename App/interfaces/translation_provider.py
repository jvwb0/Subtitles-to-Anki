"""Contract for asynchronous, debounced sentence translation."""

from abc import ABC, abstractmethod


class ITranslationProvider(ABC):
    @abstractmethod
    def set_source_lang(self, lang_code: str):
        raise NotImplementedError

    @abstractmethod
    def translate_async(
        self,
        text: str,
        callback,
        preceding_context: list[str] | None = None,
        following_context: list[str] | None = None,
    ):
        """Debounced translate; `callback(translated_str)` fires on a BG thread.

        Context-aware providers use `preceding_context` (and optional
        `following_context`) to interpret idioms, pronouns, and tone accurately.
        """
        raise NotImplementedError

    @abstractmethod
    def clear(self):
        """Reset pending/cached state (e.g. when the feature is toggled off)."""
        raise NotImplementedError
