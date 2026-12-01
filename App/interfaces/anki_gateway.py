"""Contract for talking to a running Anki instance via AnkiConnect."""

from abc import ABC, abstractmethod


class IAnkiGateway(ABC):
    # ── connection lifecycle ──────────────────────────────────────────
    @abstractmethod
    def is_available(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def ensure_running(self, timeout: float = 15.0) -> bool:
        """Launch Anki if needed and wait until AnkiConnect responds."""
        raise NotImplementedError

    # ── deck CRUD ──────────────────────────────────────────────────────
    @abstractmethod
    def get_deck_names(self) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def create_deck(self, deck_name: str) -> dict:
        raise NotImplementedError

    # ── model inspection & verification ───────────────────────────────
    @abstractmethod
    def get_model_names(self) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def get_model_field_names(self, model_name: str) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def verify_br_model(self, note_type: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def verify_br_decks(self) -> dict:
        raise NotImplementedError

    # ── media & note CRUD ────────────────────────────────────────────
    @abstractmethod
    def store_media_file(self, filename: str, data: bytes) -> dict:
        raise NotImplementedError

    @abstractmethod
    def find_duplicates(self, note_type: str, primary_field: str, value: str) -> list[int]:
        raise NotImplementedError

    @abstractmethod
    def add_br_note(
        self,
        deck_name: str,
        note_type: str,
        fields: dict[str, str],
        tags: list[str] | None = None,
        allow_duplicate: bool = False,
    ) -> dict:
        raise NotImplementedError

    @abstractmethod
    def add_note(self, deck_name: str, fields: dict) -> dict:
        raise NotImplementedError
