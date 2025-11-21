"""
Settings module for managing application configuration.

This module provides functionality to read and write settings from/to a JSON file,
with automatic creation of default settings if the file doesn't exist.
"""

import json
import os
from dataclasses import dataclass, asdict
from enum import Enum
from pathlib import Path
from typing import Dict, Any


class TaggingModel(str, Enum):
    """Available tagging models."""
    RESNET = "Resnet"
    MOBILENET = "Mobilenet"
    OFF = "Off"


class ArchivalBackend(str, Enum):
    """Available archival backend services."""
    GOOGLE_CLOUD = "Google Cloud"
    AWS = "AWS"
    OFF = "Off"


@dataclass
class SettingsData:
    """Data class representing application settings."""
    rescan_interval_seconds: int = 600
    tagging_model: str = TaggingModel.OFF.value
    archival_backend: str = ArchivalBackend.OFF.value
    archival_bucket: str = ""

    def validate(self) -> None:
        """Validate the settings values."""
        if self.rescan_interval_seconds <= 0:
            raise ValueError("Rescan interval must be positive")
        
        # Validate tagging model
        valid_tagging_models = [model.value for model in TaggingModel]
        if self.tagging_model not in valid_tagging_models:
            raise ValueError(f"Invalid tagging model. Must be one of: {', '.join(valid_tagging_models)}")
        
        # Validate archival backend
        valid_backends = [backend.value for backend in ArchivalBackend]
        if self.archival_backend not in valid_backends:
            raise ValueError(f"Invalid archival backend. Must be one of: {', '.join(valid_backends)}")

    def to_dict(self) -> Dict[str, Any]:
        """Convert the settings to a dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SettingsData':
        """Create SettingsData from a dictionary."""
        # Only use keys that are defined in the dataclass
        valid_keys = cls.__dataclass_fields__.keys()
        filtered_data = {k: v for k, v in data.items() if k in valid_keys}
        return cls(**filtered_data)


class Settings:
    """
    Settings manager that handles reading and writing configuration to a JSON file.
    
    The settings are stored both in memory and persisted to disk automatically.
    If the settings file doesn't exist, it will be created with default values.
    """
    
    def __init__(self, settings_path: str):
        """
        Initialize the Settings manager.
        
        Args:
            settings_path: Path to the JSON file where settings will be stored.
        """
        self.settings_path = Path(settings_path)
        self._data = self._load_or_create()
    
    def _load_or_create(self) -> SettingsData:
        """
        Load settings from file or create default settings if file doesn't exist.
        
        Returns:
            SettingsData instance with either loaded or default values.
        """
        if self.settings_path.exists():
            try:
                with open(self.settings_path, 'r') as f:
                    data = json.load(f)
                    settings = SettingsData.from_dict(data)
                    settings.validate()
                    return settings
            except (json.JSONDecodeError, ValueError) as e:
                # If the file is corrupted or contains invalid data,
                # backup the old file and create a new one with defaults
                backup_path = Path(str(self.settings_path) + '.bak')
                if self.settings_path.exists():
                    self.settings_path.rename(backup_path)
                    print(f"Warning: Invalid settings file backed up to {backup_path}")
                    print(f"Error was: {e}")
                
                # Create default settings
                settings = SettingsData()
                self._save(settings)
                return settings
        else:
            # File doesn't exist, create it with default settings
            settings = SettingsData()
            self._save(settings)
            return settings
    
    def _save(self, data: SettingsData) -> None:
        """
        Save settings to the JSON file.
        
        Args:
            data: SettingsData instance to save.
        """
        # Ensure the directory exists
        self.settings_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write settings to file with pretty formatting
        with open(self.settings_path, 'w') as f:
            json.dump(data.to_dict(), f, indent=2)
    
    def read(self) -> SettingsData:
        """
        Read the current settings.
        
        Returns:
            SettingsData instance with current settings.
        """
        return self._data
    
    def write(self, data: SettingsData) -> None:
        """
        Write new settings, updating both in-memory and file storage.
        
        Args:
            data: SettingsData instance with new settings.
        
        Raises:
            ValueError: If the settings data is invalid.
        """
        # Validate before saving
        data.validate()
        
        # Update in-memory copy
        self._data = data
        
        # Save to file
        self._save(data)
    
    def update(self, **kwargs) -> SettingsData:
        """
        Update specific settings fields.
        
        Args:
            **kwargs: Field names and values to update.
        
        Returns:
            Updated SettingsData instance.
        
        Raises:
            ValueError: If an invalid field name is provided or values are invalid.
        """
        # Get current data as dict
        current_dict = self._data.to_dict()
        
        # Check for invalid field names
        valid_fields = SettingsData.__dataclass_fields__.keys()
        invalid_fields = set(kwargs.keys()) - valid_fields
        if invalid_fields:
            raise ValueError(f"Invalid field names: {', '.join(invalid_fields)}")
        
        # Update with new values
        current_dict.update(kwargs)
        
        # Create new SettingsData instance
        new_data = SettingsData.from_dict(current_dict)
        
        # Write the updated settings
        self.write(new_data)
        
        return new_data
