"""Example logger helpers used in documentation and examples.

This module provides a tiny helper to obtain named loggers. It
replaces a placeholder file that caused CI/linters to fail.
"""

from __future__ import annotations

import logging


def get_logger(name: str) -> logging.Logger:

    """Return a logger with the given name.

    This is a minimal replacement so the module is a valid Python
    file and passes formatting checks.
    """

    return logging.getLogger(name)
