import copy
import json

from kai_application_tracker.config import DEFAULT_SETTINGS, SETTINGS_FILE


def load_settings():
    if not SETTINGS_FILE.exists():
        save_settings(DEFAULT_SETTINGS)
        return copy.deepcopy(DEFAULT_SETTINGS)

    with SETTINGS_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    settings = copy.deepcopy(DEFAULT_SETTINGS)
    settings.update(data)
    return settings


def save_settings(settings):
    with SETTINGS_FILE.open("w", encoding="utf-8") as file:
        json.dump(settings, file, indent=2)
