import dataclasses
import json
from typing import IO, Any, Dict, Literal

TaggingModel = Literal["Resnet", "Mobilenet", "Off"]
ArchivalBackend = Literal["Google Cloud", "AWS", "Off"]


@dataclasses.dataclass
class Settings:
    rescan_interval_seconds: int = 600
    tagging_model: TaggingModel = "Off"
    archival_backend: ArchivalBackend = "Off"
    archival_bucket: str = ""


class SettingsManager:
    def __init__(self, path: str) -> None:
        self.path = path
        try:
            with open(self.path, "r") as f:
                self.settings = self._from_dict(json.load(f))
        except (FileNotFoundError, json.JSONDecodeError):
            self.settings = Settings()
            self._save()

    def load(self) -> Settings:
        return self.settings

    def save(self, settings: Settings) -> None:
        self.settings = settings
        self._save()

    def _save(self) -> None:
        with open(self.path, "w") as f:
            json.dump(dataclasses.asdict(self.settings), f, indent=4)

    def _from_dict(self, d: Dict[str, Any]) -> Settings:
        return Settings(**d)