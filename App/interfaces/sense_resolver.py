"""Contract for async contextual word/chunk sense disambiguation (Stage 3b)."""

from abc import ABC, abstractmethod


class ISenseResolver(ABC):
    @abstractmethod
    def health_check(self, timeout_sec: float = 1.5) -> bool:
        """Return True if the backing inference service is reachable."""
        raise NotImplementedError

    @abstractmethod
    def resolve(
        self,
        clicked_form: str,
        source_sentence: str,
        src_lang: str,
        tgt_lang: str = "en",
        preceding_context: list[str] | tuple[str, ...] = (),
        following_context: list[str] | tuple[str, ...] = (),
        attested_senses: list[str] | tuple[str, ...] = (),
    ) -> dict | None:
        """Resolve contextual meaning, nuance, and a fresh learning example.

        Returns a validated dict or None if unavailable/unparseable.
        """
        raise NotImplementedError
