# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

"""
The entry point of the package. Importing Guara does not configure logging;
host applications own their logging configuration. Call ``configure_logging``
to opt in to Guara's default log format.
"""

from logging import INFO, Formatter, Logger, StreamHandler, getLogger

from guara.constants import GUARA_DISABLE_LOGS

DEFAULT_LOG_FORMAT = "%(asctime)s.%(msecs)03d %(levelname)s %(message)s"
DEFAULT_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

LOGGER: Logger = getLogger("guara")


def configure_logging(level: int = INFO, force: bool = False) -> Logger:
    """
    Configures Guara's default logging format and level.

    Args:
        level: Logging level applied to the ``guara`` logger.
        force: Replaces Guara-owned handlers when true. Handlers installed by
            the host application are left untouched.

    Returns:
        The configured ``guara`` logger.

    When ``GUARA_DISABLE_LOGS`` is enabled, only the ``guara`` logger is
    disabled; global logging levels and other loggers remain unaffected.
    """
    logger = getLogger("guara")

    if GUARA_DISABLE_LOGS:
        logger.disabled = True
        logger.propagate = False
        return logger

    logger.disabled = False
    logger.setLevel(level)

    guara_handlers = [
        handler
        for handler in logger.handlers
        if getattr(handler, "_guara_default_handler", False)
    ]
    if force:
        for handler in guara_handlers:
            logger.removeHandler(handler)
        guara_handlers = []

    if not guara_handlers:
        handler = StreamHandler()
        handler.setFormatter(
            Formatter(fmt=DEFAULT_LOG_FORMAT, datefmt=DEFAULT_DATE_FORMAT)
        )
        handler._guara_default_handler = True  # type: ignore[attr-defined]
        logger.addHandler(handler)
    else:
        guara_handlers[0].setFormatter(
            Formatter(fmt=DEFAULT_LOG_FORMAT, datefmt=DEFAULT_DATE_FORMAT)
        )

    # Avoid duplicating records through the host root handlers when Guara's
    # own handler is explicitly configured.
    logger.propagate = False
    return logger


__all__ = ["LOGGER", "configure_logging"]
