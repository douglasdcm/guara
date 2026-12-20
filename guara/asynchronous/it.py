# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

"""
The module that deals with the assertion and validation of a
transaction at the runtime for asynchronous applications.
"""

from logging import Logger, getLogger
from typing import Any

from guara import it as _sync_it
from guara.asynchronous.assertion import IAssertion

LOGGER: Logger = getLogger(__name__)


class _DelegatedAssertion(IAssertion):
    """Delegates validation to the equivalent synchronous assertion."""

    sync_assertion: type = None

    async def asserts(self, actual: Any, expected: Any = None) -> None:
        self.sync_assertion().asserts(actual.result, expected)


class IsEqualTo(_DelegatedAssertion):
    """Asserts that the actual result equals the expected value."""

    sync_assertion = _sync_it.IsEqualTo


class IsNotEqualTo(_DelegatedAssertion):
    """Asserts that the actual result differs from the expected value."""

    sync_assertion = _sync_it.IsNotEqualTo


class IsTrue(_DelegatedAssertion):
    """Asserts that the actual result evaluates to True."""

    sync_assertion = _sync_it.IsTrue


class IsFalse(_DelegatedAssertion):
    """Asserts that the actual result evaluates to False."""

    sync_assertion = _sync_it.IsFalse


class IsNone(_DelegatedAssertion):
    """Asserts that the actual result is None."""

    sync_assertion = _sync_it.IsNone


class IsNotNone(_DelegatedAssertion):
    """Asserts that the actual result is not None."""

    sync_assertion = _sync_it.IsNotNone


class IsEmpty(_DelegatedAssertion):
    """Asserts that the actual result is an empty collection."""

    sync_assertion = _sync_it.IsEmpty


class IsNotEmpty(_DelegatedAssertion):
    """Asserts that the actual result is not an empty collection."""

    sync_assertion = _sync_it.IsNotEmpty


class HasLength(_DelegatedAssertion):
    """Asserts that the actual result has the expected length."""

    sync_assertion = _sync_it.HasLength


class Contains(_DelegatedAssertion):
    """Asserts that the expected value is contained in the actual result."""

    sync_assertion = _sync_it.Contains


class DoesNotContain(_DelegatedAssertion):
    """Asserts that the expected value is not contained in the actual result."""

    sync_assertion = _sync_it.DoesNotContain


class ContainsAll(_DelegatedAssertion):
    """Asserts that all expected values are present in the actual result."""

    sync_assertion = _sync_it.ContainsAll


class ContainsAny(_DelegatedAssertion):
    """Asserts that at least one expected value is present in the actual result."""

    sync_assertion = _sync_it.ContainsAny


class IsGreaterThan(_DelegatedAssertion):
    """Asserts that the actual result is greater than the expected value."""

    sync_assertion = _sync_it.IsGreaterThan


class IsLessThan(_DelegatedAssertion):
    """Asserts that the actual result is less than the expected value."""

    sync_assertion = _sync_it.IsLessThan


class IsBetween(_DelegatedAssertion):
    """Asserts that the actual result is between two inclusive values."""

    sync_assertion = _sync_it.IsBetween


class IsCloseTo(_DelegatedAssertion):
    """Asserts that the actual result is within a tolerance of a target."""

    sync_assertion = _sync_it.IsCloseTo


class StartsWith(_DelegatedAssertion):
    """Asserts that the actual result starts with the expected prefix."""

    sync_assertion = _sync_it.StartsWith


class EndsWith(_DelegatedAssertion):
    """Asserts that the actual result ends with the expected suffix."""

    sync_assertion = _sync_it.EndsWith


class MatchesRegex(_DelegatedAssertion):
    """Asserts that the actual result matches a regular expression."""

    sync_assertion = _sync_it.MatchesRegex


class IsBlank(_DelegatedAssertion):
    """Asserts that the actual result is empty or whitespace-only."""

    sync_assertion = _sync_it.IsBlank


class IsNotBlank(_DelegatedAssertion):
    """Asserts that the actual result is not empty or whitespace-only."""

    sync_assertion = _sync_it.IsNotBlank


class HasChanged(_DelegatedAssertion):
    """Asserts that the actual result differs from the previous value."""

    sync_assertion = _sync_it.HasChanged


class HasNotChanged(_DelegatedAssertion):
    """Asserts that the actual result equals the previous value."""

    sync_assertion = _sync_it.HasNotChanged


class Satisfies(_DelegatedAssertion):
    """Asserts that the actual result satisfies a custom condition function."""

    sync_assertion = _sync_it.Satisfies


class HasSubset(_DelegatedAssertion):
    """Asserts that expected items are a subset of the actual result."""

    sync_assertion = _sync_it.HasSubset


class IsSortedAs(_DelegatedAssertion):
    """Asserts that the actual result matches the expected ordered sequence."""

    sync_assertion = _sync_it.IsSortedAs


class HasKeyValue(_DelegatedAssertion):
    """Asserts that the actual result contains the expected key-value pairs."""

    sync_assertion = _sync_it.HasKeyValue
