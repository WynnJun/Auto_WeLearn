"""File logging setup for the application."""
import logging
import sys
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from core.app_paths import get_log_dir, get_log_path


_LOG_PATH: Optional[Path] = None
_CONFIGURED = False


def configure_logging(log_dir: Optional[Path] = None) -> Path:
    """Configure a rotating log file and return its path."""
    global _LOG_PATH, _CONFIGURED

    if _CONFIGURED and log_dir is None and _LOG_PATH is not None:
        return _LOG_PATH

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(threadName)s | %(name)s | %(message)s"
    )

    candidate_dirs = [Path(log_dir) if log_dir else get_log_dir()]
    if log_dir is None:
        candidate_dirs.append(Path(tempfile.gettempdir()) / "Auto_WeLearn" / "logs")

    last_error = None
    for candidate in candidate_dirs:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            log_path = candidate / "Auto_WeLearn.log"
            file_handler = RotatingFileHandler(
                log_path,
                maxBytes=2 * 1024 * 1024,
                backupCount=5,
                encoding="utf-8",
            )
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)
            break
        except OSError as exc:
            last_error = exc
    else:
        raise RuntimeError(f"Unable to create log file: {last_error}")

    if sys.stderr is not None and not any(
        isinstance(handler, logging.StreamHandler)
        and not isinstance(handler, RotatingFileHandler)
        for handler in root_logger.handlers
    ):
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    _LOG_PATH = log_path
    _CONFIGURED = True
    return log_path


def get_configured_log_path() -> Optional[Path]:
    return _LOG_PATH or get_log_path()


def shutdown_logging():
    """Close and remove handlers. Intended for tests."""
    global _CONFIGURED, _LOG_PATH
    root_logger = logging.getLogger()
    for handler in list(root_logger.handlers):
        handler.close()
        root_logger.removeHandler(handler)
    _CONFIGURED = False
    _LOG_PATH = None
