"""Utilities for reading and writing application settings."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict


class TaggingModel(str, Enum):
    """Supported tagging model options."""

    RESNET = "Resnet"
    MOBILENET = "Mobilenet"
    OFF = "Off"


class ArchivalBackend(str, Enum):
    """Supported archival backend options."""

    GOOGLE_CLOUD = "Google Cloud"
    AWS = "AWS"
    OFF = "Off"


@dataclass(frozen=True)
class Settings:
    """Dataclass representing the persisted settings."""

    rescan_interval_seconds: int = 600
    tagging_model: TaggingModel = TaggingModel.OFF
    archival_backend: ArchivalBackend = ArchivalBackend.OFF
    archival_bucket: str = field(default_factory=str)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the settings into a JSON-compatible dict."""

        return {
            "rescan_interval_seconds": self.rescan_interval_seconds,
            "tagging_model": self.tagging_model.value,
            "archival_backend": self.archival_backend.value,
            "archival_bucket": self.archival_bucket,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Settings":
        """Create a ``Settings`` instance from a dictionary."""

        if not isinstance(data, dict):
            raise TypeError("Settings data must be a dictionary")

        return cls(
            rescan_interval_seconds=int(
                data.get("rescan_interval_seconds", cls().rescan_interval_seconds)
            ),
            tagging_model=_coerce_enum(
                TaggingModel, data.get("tagging_model"), default=TaggingModel.OFF
            ),
            archival_backend=_coerce_enum(
                ArchivalBackend,
                data.get("archival_backend"),
                default=ArchivalBackend.OFF,
            ),
            archival_bucket=str(data.get("archival_bucket", "")),
        )


def _coerce_enum(enum_cls: type[Enum], value: Any, *, default: Enum) -> Enum:
    """Attempt to coerce ``value`` into ``enum_cls`` falling back to ``default``."""

    if isinstance(value, enum_cls):
        return value

    if isinstance(value, str):
        for member in enum_cls:
            if member.value == value:
                return member

    return default


class SettingsManager:
    """Persist and retrieve application settings from disk."""

    def __init__(self, path: Path | str):
        self._path = Path(path)
        self._settings = self._load_or_initialize()

    def read(self) -> Settings:
        """Return the in-memory ``Settings`` instance."""

        return self._settings

    def write(self, settings: Settings) -> None:
        """Persist ``settings`` to disk and update the in-memory copy."""

        if not isinstance(settings, Settings):
            raise TypeError("settings must be an instance of Settings")

        self._write_to_file(settings)
        self._settings = settings

    # ---------------------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------------------
    def _load_or_initialize(self) -> Settings:
        if not self._path.exists():
            self._path.parent.mkdir(parents=True, exist_ok=True)
            settings = Settings()
            self._write_to_file(settings)
            return settings

        data = json.loads(self._path.read_text())
        return Settings.from_dict(data)

    def _write_to_file(self, settings: Settings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(json.dumps(settings.to_dict(), indent=2))


__all__ = [
    "ArchivalBackend",
    "Settings",
    "SettingsManager",
    "TaggingModel",
]

