import dataclasses
import json
import os
import unittest
from media_server.settings import Settings, SettingsManager


class TestSettingsManager(unittest.TestCase):
    def setUp(self):
        self.test_file = "test_settings.json"

    def tearDown(self):
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_init_creates_default_settings_if_file_does_not_exist(self):
        self.assertFalse(os.path.exists(self.test_file))
        settings_manager = SettingsManager(self.test_file)
        self.assertTrue(os.path.exists(self.test_file))
        self.assertEqual(settings_manager.load(), Settings())

    def test_init_loads_settings_from_existing_file(self):
        settings = Settings(
            rescan_interval_seconds=300,
            tagging_model="Resnet",
            archival_backend="AWS",
            archival_bucket="my-bucket",
        )
        with open(self.test_file, "w") as f:
            json.dump(dataclasses.asdict(settings), f)

        settings_manager = SettingsManager(self.test_file)
        self.assertEqual(settings_manager.load(), settings)

    def test_save_updates_settings_and_file(self):
        settings_manager = SettingsManager(self.test_file)
        new_settings = Settings(
            rescan_interval_seconds=120,
            tagging_model="Mobilenet",
            archival_backend="Google Cloud",
            archival_bucket="gcp-bucket",
        )
        settings_manager.save(new_settings)

        self.assertEqual(settings_manager.load(), new_settings)

        with open(self.test_file, "r") as f:
            saved_settings = json.load(f)
        self.assertEqual(saved_settings, dataclasses.asdict(new_settings))

    def test_init_with_corrupted_file_creates_default_settings(self):
        with open(self.test_file, "w") as f:
            f.write("this is not json")

        settings_manager = SettingsManager(self.test_file)
        self.assertEqual(settings_manager.load(), Settings())


if __name__ == "__main__":
    unittest.main()