# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

"""
The module that has the interface for the implementation of
the assertion logic to be used for validation and testing.
"""

from logging import Logger, getLogger
from typing import Any

from guara.constants import GUARA_DRY_RUN, GUARA_VERBOSE
from guara.masking import sanitize_exception_message, sanitize_repr

LOGGER: Logger = getLogger(__name__)


class IAssertion:
    """
    It is the base class for implementing assertion logic which
    is used for validation and testing.
    """

    def asserts(self, actual: Any, expected: Any = None) -> None:
        """
        It defines the assertion logic by comparing the actual data
        against the expected data.

        Args:
            actual: (Any): The actual data
            expected: (Any): The expected data

        Returns:
            (None)

        Raises:
            NotImplementedError: The method is not implemented in the subclass.
        """
        raise NotImplementedError

    def validates(self, actual: Any, expected: Any = None) -> None:
        """
        Executing the assertion logic.

        Args:
            actual: (Any): The actual data
            expected: (Any): The expected data

        Returns:
            (None)

        Raises:
            Exception: An assertion exception
        """
        log_info = {
            "assertion": self.__class__.__name__,
            "actual": sanitize_repr(actual),
            "expected": sanitize_repr(expected),
        }
        if GUARA_DRY_RUN:
            if GUARA_VERBOSE:
                LOGGER.info(log_info)
            return

        try:
            self.asserts(actual, expected)
            if GUARA_VERBOSE:
                LOGGER.info(log_info)
        except Exception as e:
            if GUARA_VERBOSE:
                log_info["error"] = sanitize_exception_message(e)
                LOGGER.error(log_info)
            raise
