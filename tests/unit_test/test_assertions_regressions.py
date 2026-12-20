# Copyright (C) 2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import logging
import subprocess
import sys

import pytest

from guara import it
from guara.asynchronous import it as async_it
from guara.asynchronous.transaction import (
    AbstractTransaction as AsyncAbstractTransaction,
)
from guara.asynchronous.transaction import Application as AsyncApplication
from guara.assertion import IAssertion
from guara.asynchronous.assertion import IAssertion as AsyncIAssertion
from guara.policy import ApplicationPolicy, TransactionPolicy
from guara.transaction import AbstractTransaction, Application


def test_failing_assertion_raises_under_python_optimized():
    script = (
        "from guara.it import IsEqualTo\n"
        "try:\n"
        "    IsEqualTo().asserts('actual', 'expected')\n"
        "except AssertionError as exc:\n"
        "    assert 'Expected' in str(exc)\n"
        "    print('RAISED')\n"
        "else:\n"
        "    raise SystemExit('assertion did not fail')\n"
    )
    result = subprocess.run(
        [sys.executable, "-O", "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "RAISED" in result.stdout


def test_sync_assertion_module_has_no_assert_statements():
    import ast
    from pathlib import Path

    source = Path(it.__file__).read_text(encoding="utf-8")
    tree = ast.parse(source)
    assert not any(isinstance(node, ast.Assert) for node in ast.walk(tree))


def test_has_key_value_matches_non_string_values_and_rejects_differences():
    it.HasKeyValue().asserts(
        {"number": 1, "items": [1, 2], "nested": {"a": True}},
        {"number": 1, "items": [1, 2]},
    )
    it.HasKeyValue().asserts({"a": None}, {"a": None})

    with pytest.raises(AssertionError):
        it.HasKeyValue().asserts({"a": 1}, {"a": 1, "b": 2})
    with pytest.raises(AssertionError):
        it.HasKeyValue().asserts({"a": 1}, {"a": 2})


def test_has_subset_supports_unhashable_values_and_ignores_order():
    actual = [{"id": 1}, {"id": 2}, [1, 2], {"id": 1}]
    it.HasSubset().asserts(actual, [[1, 2], {"id": 1}])
    it.HasSubset().asserts(actual, [])

    with pytest.raises(AssertionError):
        it.HasSubset().asserts(actual, [{"id": 3}])


class ReturningTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(dry_run=True, return_on_dry_run="x")

    def do(self):
        return "x"


class NormalTransaction(AbstractTransaction):
    def do(self):
        return "x"


def test_dry_run_suppresses_chained_assertions_but_normal_transaction_validates():
    app = Application()
    assert app.at(ReturningTransaction).expects(it.IsEqualTo, "different") is app

    with pytest.raises(AssertionError):
        Application().at(NormalTransaction).expects(it.IsEqualTo, "different")


class AsyncReturningTransaction(AsyncAbstractTransaction):
    execution_policy = TransactionPolicy(dry_run=True, return_on_dry_run="x")

    async def do(self):
        return "x"


class AsyncNormalTransaction(AsyncAbstractTransaction):
    async def do(self):
        return "x"


@pytest.mark.asyncio
async def test_async_dry_run_suppresses_chained_assertions():
    app = AsyncApplication()
    assert (
        await app.at(AsyncReturningTransaction)
        .expects(async_it.IsEqualTo, "different")
        .perform()
        is app
    )

    with pytest.raises(AssertionError):
        await (
            AsyncApplication()
            .at(AsyncNormalTransaction)
            .expects(async_it.IsEqualTo, "different")
            .perform()
        )


def test_async_assertion_catalog_matches_sync_catalog():
    sync_classes = {
        name
        for name, value in vars(it).items()
        if isinstance(value, type)
        and issubclass(value, IAssertion)
        and value is not IAssertion
    }
    async_classes = {
        name
        for name, value in vars(async_it).items()
        if isinstance(value, type)
        and issubclass(value, AsyncIAssertion)
        and value is not AsyncIAssertion
        and not name.startswith("_")
    }
    assert async_classes == sync_classes
    for name in sync_classes:
        async_class = getattr(async_it, name)
        assert async_class.sync_assertion is getattr(it, name)


class Result:
    def __init__(self, result):
        self.result = result


ASYNC_CATALOG_CASES = [
    ("IsEqualTo", 1, 1, 1, 2),
    ("IsNotEqualTo", 1, 2, 1, 1),
    ("IsTrue", True, None, False, None),
    ("IsFalse", False, None, True, None),
    ("IsNone", None, None, 1, None),
    ("IsNotNone", 1, None, None, None),
    ("IsEmpty", [], None, [1], None),
    ("IsNotEmpty", [1], None, [], None),
    ("HasLength", [1, 2], 2, [1], 2),
    ("Contains", [1, 2], 2, [1], 3),
    ("DoesNotContain", [1], 2, [1, 2], 2),
    ("ContainsAll", [1, 2, 3], [1, 3], [1], [1, 2]),
    ("ContainsAny", [1], [2, 1], [1], [2, 3]),
    ("IsGreaterThan", 2, 1, 1, 2),
    ("IsLessThan", 1, 2, 2, 1),
    ("IsBetween", 2, (1, 3), 4, (1, 3)),
    ("IsCloseTo", 1.05, (1.0, 0.1), 1.5, (1.0, 0.1)),
    ("StartsWith", "guara", "gu", "guara", "ra"),
    ("EndsWith", "guara", "ra", "guara", "gu"),
    ("MatchesRegex", "abc123", r"\d+", "abc", r"\d+"),
    ("IsBlank", "   ", None, "text", None),
    ("IsNotBlank", "text", None, " ", None),
    ("HasChanged", "new", "old", "same", "same"),
    ("HasNotChanged", "same", "same", "new", "old"),
    ("Satisfies", 2, lambda value: value > 1, 0, lambda value: value > 1),
    ("HasSubset", [{"id": 1}], [{"id": 1}], [{"id": 1}], [{"id": 2}]),
    ("IsSortedAs", [1, 2], [1, 2], [1, 2], [2, 1]),
    ("HasKeyValue", {"a": 1}, {"a": 1}, {"a": 1}, {"a": 2}),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "name,pass_actual,pass_expected,fail_actual,fail_expected",
    ASYNC_CATALOG_CASES,
)
async def test_async_assertion_catalog_semantics(
    name, pass_actual, pass_expected, fail_actual, fail_expected
):
    assertion_class = getattr(async_it, name)
    await assertion_class().asserts(Result(pass_actual), pass_expected)
    with pytest.raises(AssertionError):
        await assertion_class().asserts(Result(fail_actual), fail_expected)
