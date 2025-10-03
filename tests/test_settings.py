"""Tests for the settings module."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from media_server.settings import (
    Settings,
    SettingsData,
    TaggingModel,
    ArchivalBackend
)


class TestSettingsData(unittest.TestCase):
    """Test the SettingsData dataclass."""
    
    def test_default_values(self):
        """Test that default values are set correctly."""
        settings = SettingsData()
        self.assertEqual(settings.rescan_interval_seconds, 600)
        self.assertEqual(settings.tagging_model, "Off")
        self.assertEqual(settings.archival_backend, "Off")
        self.assertEqual(settings.archival_bucket, "")
    
    def test_custom_values(self):
        """Test creating settings with custom values."""
        settings = SettingsData(
            rescan_interval_seconds=1200,
            tagging_model="Resnet",
            archival_backend="AWS",
            archival_bucket="my-bucket"
        )
        self.assertEqual(settings.rescan_interval_seconds, 1200)
        self.assertEqual(settings.tagging_model, "Resnet")
        self.assertEqual(settings.archival_backend, "AWS")
        self.assertEqual(settings.archival_bucket, "my-bucket")
    
    def test_validate_valid_settings(self):
        """Test validation with valid settings."""
        settings = SettingsData(
            rescan_interval_seconds=300,
            tagging_model="Mobilenet",
            archival_backend="Google Cloud",
            archival_bucket="test-bucket"
        )
        # Should not raise
        settings.validate()
    
    def test_validate_invalid_rescan_interval(self):
        """Test validation with invalid rescan interval."""
        settings = SettingsData(rescan_interval_seconds=0)
        with self.assertRaises(ValueError) as cm:
            settings.validate()
        self.assertIn("Rescan interval must be positive", str(cm.exception))
        
        settings = SettingsData(rescan_interval_seconds=-10)
        with self.assertRaises(ValueError) as cm:
            settings.validate()
        self.assertIn("Rescan interval must be positive", str(cm.exception))
    
    def test_validate_invalid_tagging_model(self):
        """Test validation with invalid tagging model."""
        settings = SettingsData(tagging_model="InvalidModel")
        with self.assertRaises(ValueError) as cm:
            settings.validate()
        self.assertIn("Invalid tagging model", str(cm.exception))
    
    def test_validate_invalid_archival_backend(self):
        """Test validation with invalid archival backend."""
        settings = SettingsData(archival_backend="InvalidBackend")
        with self.assertRaises(ValueError) as cm:
            settings.validate()
        self.assertIn("Invalid archival backend", str(cm.exception))
    
    def test_to_dict(self):
        """Test converting settings to dictionary."""
        settings = SettingsData(
            rescan_interval_seconds=900,
            tagging_model="Resnet",
            archival_backend="AWS",
            archival_bucket="bucket-name"
        )
        result = settings.to_dict()
        
        self.assertIsInstance(result, dict)
        self.assertEqual(result["rescan_interval_seconds"], 900)
        self.assertEqual(result["tagging_model"], "Resnet")
        self.assertEqual(result["archival_backend"], "AWS")
        self.assertEqual(result["archival_bucket"], "bucket-name")
    
    def test_from_dict(self):
        """Test creating settings from dictionary."""
        data = {
            "rescan_interval_seconds": 1800,
            "tagging_model": "Mobilenet",
            "archival_backend": "Google Cloud",
            "archival_bucket": "gcs-bucket"
        }
        settings = SettingsData.from_dict(data)
        
        self.assertEqual(settings.rescan_interval_seconds, 1800)
        self.assertEqual(settings.tagging_model, "Mobilenet")
        self.assertEqual(settings.archival_backend, "Google Cloud")
        self.assertEqual(settings.archival_bucket, "gcs-bucket")
    
    def test_from_dict_with_extra_fields(self):
        """Test that extra fields in dict are ignored."""
        data = {
            "rescan_interval_seconds": 300,
            "tagging_model": "Off",
            "archival_backend": "Off",
            "archival_bucket": "",
            "extra_field": "should_be_ignored"
        }
        settings = SettingsData.from_dict(data)
        
        self.assertEqual(settings.rescan_interval_seconds, 300)
        self.assertFalse(hasattr(settings, "extra_field"))


class TestSettings(unittest.TestCase):
    """Test the Settings class."""
    
    def setUp(self):
        """Create a temporary directory for test files."""
        self.temp_dir = tempfile.mkdtemp()
        self.settings_path = os.path.join(self.temp_dir, "settings.json")
    
    def tearDown(self):
        """Clean up temporary files."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_create_new_settings_file(self):
        """Test that a new settings file is created with defaults."""
        self.assertFalse(os.path.exists(self.settings_path))
        
        settings = Settings(self.settings_path)
        
        # File should now exist
        self.assertTrue(os.path.exists(self.settings_path))
        
        # Should have default values
        data = settings.read()
        self.assertEqual(data.rescan_interval_seconds, 600)
        self.assertEqual(data.tagging_model, "Off")
        self.assertEqual(data.archival_backend, "Off")
        self.assertEqual(data.archival_bucket, "")
        
        # Check file contents
        with open(self.settings_path, 'r') as f:
            file_data = json.load(f)
        self.assertEqual(file_data["rescan_interval_seconds"], 600)
        self.assertEqual(file_data["tagging_model"], "Off")
        self.assertEqual(file_data["archival_backend"], "Off")
        self.assertEqual(file_data["archival_bucket"], "")
    
    def test_load_existing_settings_file(self):
        """Test loading settings from an existing file."""
        # Create a settings file manually
        test_data = {
            "rescan_interval_seconds": 1200,
            "tagging_model": "Resnet",
            "archival_backend": "AWS",
            "archival_bucket": "my-bucket"
        }
        with open(self.settings_path, 'w') as f:
            json.dump(test_data, f)
        
        # Load settings
        settings = Settings(self.settings_path)
        data = settings.read()
        
        self.assertEqual(data.rescan_interval_seconds, 1200)
        self.assertEqual(data.tagging_model, "Resnet")
        self.assertEqual(data.archival_backend, "AWS")
        self.assertEqual(data.archival_bucket, "my-bucket")
    
    def test_write_settings(self):
        """Test writing new settings."""
        settings = Settings(self.settings_path)
        
        # Write new settings
        new_data = SettingsData(
            rescan_interval_seconds=900,
            tagging_model="Mobilenet",
            archival_backend="Google Cloud",
            archival_bucket="gcs-bucket"
        )
        settings.write(new_data)
        
        # Check in-memory copy
        read_data = settings.read()
        self.assertEqual(read_data.rescan_interval_seconds, 900)
        self.assertEqual(read_data.tagging_model, "Mobilenet")
        self.assertEqual(read_data.archival_backend, "Google Cloud")
        self.assertEqual(read_data.archival_bucket, "gcs-bucket")
        
        # Check file was updated
        with open(self.settings_path, 'r') as f:
            file_data = json.load(f)
        self.assertEqual(file_data["rescan_interval_seconds"], 900)
        self.assertEqual(file_data["tagging_model"], "Mobilenet")
        self.assertEqual(file_data["archival_backend"], "Google Cloud")
        self.assertEqual(file_data["archival_bucket"], "gcs-bucket")
    
    def test_write_invalid_settings(self):
        """Test that writing invalid settings raises an error."""
        settings = Settings(self.settings_path)
        
        # Try to write invalid settings
        invalid_data = SettingsData(
            rescan_interval_seconds=-100,
            tagging_model="Off",
            archival_backend="Off",
            archival_bucket=""
        )
        
        with self.assertRaises(ValueError):
            settings.write(invalid_data)
        
        # Original settings should be unchanged
        data = settings.read()
        self.assertEqual(data.rescan_interval_seconds, 600)
    
    def test_update_settings(self):
        """Test updating specific settings fields."""
        settings = Settings(self.settings_path)
        
        # Update specific fields
        updated = settings.update(
            rescan_interval_seconds=1800,
            archival_backend="AWS"
        )
        
        # Check returned data
        self.assertEqual(updated.rescan_interval_seconds, 1800)
        self.assertEqual(updated.tagging_model, "Off")  # Unchanged
        self.assertEqual(updated.archival_backend, "AWS")
        self.assertEqual(updated.archival_bucket, "")  # Unchanged
        
        # Check in-memory copy
        data = settings.read()
        self.assertEqual(data.rescan_interval_seconds, 1800)
        self.assertEqual(data.archival_backend, "AWS")
        
        # Check file was updated
        with open(self.settings_path, 'r') as f:
            file_data = json.load(f)
        self.assertEqual(file_data["rescan_interval_seconds"], 1800)
        self.assertEqual(file_data["archival_backend"], "AWS")
    
    def test_update_with_invalid_field(self):
        """Test that updating with invalid field raises an error."""
        settings = Settings(self.settings_path)
        
        with self.assertRaises(ValueError) as cm:
            settings.update(invalid_field="value")
        self.assertIn("Invalid field names: invalid_field", str(cm.exception))
    
    def test_corrupted_file_recovery(self):
        """Test that corrupted settings files are backed up and replaced."""
        # Create a corrupted settings file
        with open(self.settings_path, 'w') as f:
            f.write("this is not valid json")
        
        # Should recover and create default settings
        settings = Settings(self.settings_path)
        data = settings.read()
        
        # Should have default values
        self.assertEqual(data.rescan_interval_seconds, 600)
        self.assertEqual(data.tagging_model, "Off")
        
        # Backup file should exist
        backup_path = self.settings_path + ".bak"
        self.assertTrue(os.path.exists(backup_path))
        
        # Backup should contain the corrupted content
        with open(backup_path, 'r') as f:
            backup_content = f.read()
        self.assertEqual(backup_content, "this is not valid json")
    
    def test_invalid_values_in_file(self):
        """Test that invalid values in file are handled gracefully."""
        # Create a settings file with invalid values
        test_data = {
            "rescan_interval_seconds": -50,  # Invalid
            "tagging_model": "InvalidModel",  # Invalid
            "archival_backend": "Off",
            "archival_bucket": ""
        }
        with open(self.settings_path, 'w') as f:
            json.dump(test_data, f)
        
        # Should recover and create default settings
        settings = Settings(self.settings_path)
        data = settings.read()
        
        # Should have default values
        self.assertEqual(data.rescan_interval_seconds, 600)
        self.assertEqual(data.tagging_model, "Off")
        
        # Backup file should exist
        backup_path = self.settings_path + ".bak"
        self.assertTrue(os.path.exists(backup_path))
    
    def test_directory_creation(self):
        """Test that parent directories are created if they don't exist."""
        nested_path = os.path.join(self.temp_dir, "subdir", "nested", "settings.json")
        
        self.assertFalse(os.path.exists(os.path.dirname(nested_path)))
        
        settings = Settings(nested_path)
        
        # Directory structure should be created
        self.assertTrue(os.path.exists(nested_path))
        
        # Should have default values
        data = settings.read()
        self.assertEqual(data.rescan_interval_seconds, 600)


class TestEnums(unittest.TestCase):
    """Test the enum classes."""
    
    def test_tagging_model_values(self):
        """Test TaggingModel enum values."""
        self.assertEqual(TaggingModel.RESNET.value, "Resnet")
        self.assertEqual(TaggingModel.MOBILENET.value, "Mobilenet")
        self.assertEqual(TaggingModel.OFF.value, "Off")
    
    def test_archival_backend_values(self):
        """Test ArchivalBackend enum values."""
        self.assertEqual(ArchivalBackend.GOOGLE_CLOUD.value, "Google Cloud")
        self.assertEqual(ArchivalBackend.AWS.value, "AWS")
        self.assertEqual(ArchivalBackend.OFF.value, "Off")


if __name__ == '__main__':
    unittest.main()