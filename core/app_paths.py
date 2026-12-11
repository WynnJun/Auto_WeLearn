"""Application data and log path helpers."""
import os
from pathlib import Path


APP_NAME = "Auto_WeLearn"


def get_app_data_dir() -> Path:
    """Return the per-user application data directory."""
    if os.name == "nt":
        base = os.environ.get("APPDATA")
        if base:
            return Path(base) / APP_NAME
        return Path.home() / "AppData" / "Roaming" / APP_NAME

    base = os.environ.get("XDG_DATA_HOME")
    if base:
        return Path(base) / APP_NAME
    return Path.home() / ".local" / "share" / APP_NAME


def get_accounts_path() -> Path:
    return get_app_data_dir() / "accounts.json"


def get_log_dir() -> Path:
    return get_app_data_dir() / "logs"


def get_log_path() -> Path:
    return get_log_dir() / "Auto_WeLearn.log"
