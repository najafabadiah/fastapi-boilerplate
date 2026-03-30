"""
Logging configuration initialization from application config.

This module provides a bridge between app config and the logging system.
"""

import logging
from typing import TYPE_CHECKING

from app.utils.logger import LogBackend, setup_logging

if TYPE_CHECKING:
    from app.config import Settings


def init_logging_from_config(config: "Settings") -> None:
    """
    Initialize logging system from application configuration.

    Args:
        config: Application configuration object.

    Example:
        >>> from app.config import get_settings
        >>> from app.utils.logging_config import init_logging_from_config
        >>>
        >>> config = get_settings()
        >>> init_logging_from_config(config)
    """
    # Parse backends from comma-separated string
    backend_names = [b.strip() for b in config.LOG_BACKENDS.split(",")]
    backends = []

    for backend_name in backend_names:
        try:
            # Convert string to LogBackend enum
            backend = LogBackend(backend_name.lower())
            backends.append(backend)
        except ValueError:
            # Warn loudly — a typo in LOG_BACKENDS would silently disable logging.
            # Uses stdlib logging directly because the structured logger isn't set up yet.
            logging.warning(
                "Invalid log backend %r — skipping. Check LOG_BACKENDS config.", backend_name
            )

    setup_logging(
        log_level=config.LOG_LEVEL,
        log_format=config.LOG_FORMAT,
        backends=backends,
        enable_async=config.LOG_ENABLE_ASYNC,
        log_file_path=config.LOG_FILE_PATH if LogBackend.FILE in backends else None,
    )
