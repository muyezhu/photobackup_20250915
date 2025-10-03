import json
from pathlib import Path

import pytest

from media_server.settings import (
    ArchivalBackend,
    Settings,
    SettingsManager,
    TaggingModel,
)


def test_initializes_with_defaults_when_file_missing(tmp_path: Path) -> None:
    settings_path = tmp_path / "settings.json"

    manager = SettingsManager(settings_path)

    assert settings_path.exists()
    settings = manager.read()

    assert settings.rescan_interval_seconds == 600
    assert settings.tagging_model is TaggingModel.OFF
    assert settings.archival_backend is ArchivalBackend.OFF
    assert settings.archival_bucket == ""

    with settings_path.open() as fp:
        persisted = json.load(fp)

    assert persisted == settings.to_dict()


def test_write_updates_file_and_memory(tmp_path: Path) -> None:
    settings_path = tmp_path / "settings.json"
    manager = SettingsManager(settings_path)

    updated_settings = Settings(
        rescan_interval_seconds=1200,
        tagging_model=TaggingModel.MOBILENET,
        archival_backend=ArchivalBackend.GOOGLE_CLOUD,
        archival_bucket="photos",
    )

    manager.write(updated_settings)

    assert manager.read() == updated_settings

    persisted = json.loads(settings_path.read_text())
    assert persisted == updated_settings.to_dict()


def test_reads_existing_settings(tmp_path: Path) -> None:
    settings_path = tmp_path / "settings.json"
    initial = Settings(
        rescan_interval_seconds=300,
        tagging_model=TaggingModel.RESNET,
        archival_backend=ArchivalBackend.AWS,
        archival_bucket="archive",
    )

    settings_path.write_text(json.dumps(initial.to_dict()))

    manager = SettingsManager(settings_path)

    assert manager.read() == initial


def test_write_validates_input_type(tmp_path: Path) -> None:
    manager = SettingsManager(tmp_path / "settings.json")

    with pytest.raises(TypeError):
        manager.write("not settings")  # type: ignore[arg-type]

