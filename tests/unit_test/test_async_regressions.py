# Copyright (C) 2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import inspect
import logging
from unittest.mock import patch

import pytest

from guara.asynchronous import it as async_it
from guara.asynchronous.transaction import (
    AbstractTransaction as AsyncAbstractTransaction,
)
from guara.asynchronous.transaction import Application as AsyncApplication
from guara.constants import SECRET_DEFAULT_VALUE
from guara.policy import ApplicationPolicy, TransactionPolicy


class FirstAsync(AsyncAbstractTransaction):
    received = None

    async def do(self, **kwargs):
        type(self).received = kwargs
        return "first"


class SecondAsync(AsyncAbstractTransaction):
    received = None

    async def do(self, **kwargs):
        type(self).received = kwargs
        return "second"


@pytest.mark.asyncio
async def test_async_multi_transaction_logs_use_each_transaction_metadata(caplog):
    caplog.set_level(logging.INFO)
    FirstAsync.received = None
    SecondAsync.received = None
    app = AsyncApplication()

    with patch("guara.asynchronous.transaction.GUARA_VERBOSE", True):
        await (
            app.at(FirstAsync, a=1, password="first-secret")
            .at(SecondAsync, b=2, token="second-secret")
            .perform()
        )

    assert FirstAsync.received == {"a": 1, "password": "first-secret"}
    assert SecondAsync.received == {"b": 2, "token": "second-secret"}
    detail_records = [
        record.msg
        for record in caplog.records
        if isinstance(record.msg, dict) and "transaction" in record.msg
    ]
    assert len(detail_records) == 2
    assert detail_records[0] == {
        "transaction": "FirstAsync",
        "parameters": {"a": 1, "password": SECRET_DEFAULT_VALUE},
    }
    assert detail_records[1] == {
        "transaction": "SecondAsync",
        "parameters": {"b": 2, "token": SECRET_DEFAULT_VALUE},
    }
    assert "first-secret" not in caplog.text
    assert "second-secret" not in caplog.text
    assert "Transaction 'FirstAsync' succeeded." in caplog.text
    assert "Transaction 'SecondAsync' succeeded." in caplog.text


class AsyncDryRunResult(AsyncAbstractTransaction):
    execution_policy = TransactionPolicy(dry_run=True, return_on_dry_run="preview")
    calls = 0

    async def do(self):
        type(self).calls += 1
        return "actual"


class AsyncDryRunException(AsyncAbstractTransaction):
    execution_policy = TransactionPolicy(
        dry_run=True, return_on_dry_run=ValueError("stop dry run")
    )
    calls = 0

    async def do(self):
        type(self).calls += 1


class AsyncDisabled(AsyncAbstractTransaction):
    execution_policy = TransactionPolicy(disable=True)
    calls = 0

    async def do(self):
        type(self).calls += 1


class AsyncLegacyReturnOnDryRun(AsyncAbstractTransaction):
    execution_policy = TransactionPolicy(dry_run=True)
    return_on_dry_run = "legacy-preview"
    calls = 0

    async def do(self):
        type(self).calls += 1


class AsyncNormal(AsyncAbstractTransaction):
    execution_policy = TransactionPolicy(dry_run=False)
    calls = 0

    async def do(self):
        type(self).calls += 1
        return "ran"


class AsyncPlain(AsyncAbstractTransaction):
    calls = 0

    async def do(self):
        type(self).calls += 1
        return "plain"


@pytest.mark.asyncio
async def test_async_dry_run_returns_configured_result_without_running():
    AsyncDryRunResult.calls = 0
    app = AsyncApplication()
    returned = app.at(AsyncDryRunResult)
    assert returned is app
    assert app.result == "preview"
    await app.perform()
    assert AsyncDryRunResult.calls == 0


@pytest.mark.asyncio
async def test_async_dry_run_raises_configured_exception_without_running():
    AsyncDryRunException.calls = 0
    app = AsyncApplication()
    with pytest.raises(ValueError, match="stop dry run"):
        app.at(AsyncDryRunException)
    assert AsyncDryRunException.calls == 0


@pytest.mark.asyncio
async def test_async_disabled_transaction_does_not_run():
    AsyncDisabled.calls = 0
    app = AsyncApplication()
    returned = app.at(AsyncDisabled)
    assert returned is app
    await app.perform()
    assert AsyncDisabled.calls == 0
    assert app._coroutines == []


@pytest.mark.asyncio
async def test_async_legacy_return_on_dry_run_is_used_as_fallback():
    AsyncLegacyReturnOnDryRun.calls = 0
    app = AsyncApplication()
    app.at(AsyncLegacyReturnOnDryRun)
    assert app.result == "legacy-preview"
    assert AsyncLegacyReturnOnDryRun.calls == 0


@pytest.mark.asyncio
async def test_async_transaction_dry_run_false_overrides_application_dry_run():
    AsyncNormal.calls = 0
    app = AsyncApplication(
        execution_policy=ApplicationPolicy(dry_run=True)
    )
    app.at(AsyncNormal)
    await app.perform()
    assert AsyncNormal.calls == 1
    assert app.result == "ran"


@pytest.mark.asyncio
async def test_async_legacy_dry_run_and_disable_constructor_args_are_honored():
    AsyncPlain.calls = 0

    dry_app = AsyncApplication(dry_run=True)
    dry_app.at(AsyncPlain)
    await dry_app.perform()
    assert AsyncPlain.calls == 0

    disabled_app = AsyncApplication(disable=True)
    disabled_app.at(AsyncPlain)
    await disabled_app.perform()
    assert AsyncPlain.calls == 0


class AsyncFail(AsyncAbstractTransaction):
    async def do(self, password):
        raise ValueError(f"async failed for {password}")


@pytest.mark.asyncio
async def test_async_failure_logs_single_sanitized_error_record(caplog):
    caplog.set_level(logging.INFO)
    with pytest.raises(ValueError):
        await (
            AsyncApplication()
            .at(AsyncFail, password="s3cr3t")
            .perform()
        )

    guara_records = [
        record
        for record in caplog.records
        if record.name == "guara.asynchronous.transaction"
    ]
    error_records = [record for record in guara_records if record.levelno == logging.ERROR]
    assert len(error_records) == 1
    details = error_records[0].msg
    assert details["transaction"] == "AsyncFail"
    assert details["parameters"] == {"password": SECRET_DEFAULT_VALUE}
    assert details["status"] == "failed"
    assert "ValueError" in details["return"]
    assert SECRET_DEFAULT_VALUE in details["return"]
    assert "s3cr3t" not in caplog.text
    assert all(str(record.msg) != "None" for record in caplog.records)


class AsyncFailsFirst(AsyncAbstractTransaction):
    calls = 0

    async def do(self):
        type(self).calls += 1
        raise RuntimeError("first failed")


class AsyncNeverRuns(AsyncAbstractTransaction):
    calls = 0

    async def do(self):
        type(self).calls += 1
        return "never"


@pytest.mark.asyncio
async def test_async_perform_failure_clears_queue_and_closes_remaining_coroutines():
    AsyncFailsFirst.calls = 0
    AsyncNeverRuns.calls = 0
    app = AsyncApplication()
    app.at(AsyncFailsFirst).at(AsyncNeverRuns)
    remaining_coroutine = app._coroutines[1]["transaction"]
    assert inspect.getcoroutinestate(remaining_coroutine) == "CORO_CREATED"

    with pytest.raises(RuntimeError, match="first failed"):
        await app.perform()

    assert app._coroutines == []
    assert inspect.getcoroutinestate(remaining_coroutine) == "CORO_CLOSED"
    assert AsyncFailsFirst.calls == 1
    assert AsyncNeverRuns.calls == 0

    await app.perform()
    assert AsyncFailsFirst.calls == 1
    assert AsyncNeverRuns.calls == 0


class AsyncAdd(AsyncAbstractTransaction):
    async def do(self, value):
        return value


class AsyncReturnsTrue(AsyncAbstractTransaction):
    async def do(self):
        return True


@pytest.mark.asyncio
async def test_async_given_execute_and_expects_aliases_chain():
    app = AsyncApplication()
    returned = await (
        app.given(AsyncAdd, value=1)
        .execute(AsyncAdd, value=2)
        .expects(async_it.IsEqualTo, 2)
        .perform()
    )
    assert returned is app
    assert app.result == 2


@pytest.mark.asyncio
async def test_async_expects_accepts_omitted_expected_argument():
    app = AsyncApplication()
    await app.at(AsyncReturnsTrue).expects(async_it.IsTrue).perform()
    assert app.result is True
