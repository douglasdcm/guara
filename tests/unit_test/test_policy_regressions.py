# Copyright (C) 2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import logging
from unittest.mock import patch

import pytest

from guara import it
from guara.policy import (
    ApplicationPolicy,
    TransactionPolicy,
    resolve_policy_value,
)
from guara.transaction import AbstractTransaction, Application


class RetryProbe(AbstractTransaction):
    calls = 0
    execution_policy = TransactionPolicy(retry_on_exceptions=())

    def do(self):
        type(self).calls += 1
        raise PermissionError("no retry")


def test_empty_transaction_retry_tuple_disables_retries():
    RetryProbe.calls = 0
    app = Application(
        execution_policy=ApplicationPolicy(
            retries_on_failure=3,
            retry_on_exceptions=(Exception,),
        )
    )
    with pytest.raises(PermissionError):
        app.at(RetryProbe)
    assert RetryProbe.calls == 1


class RanTransaction(AbstractTransaction):
    calls = 0

    def do(self):
        type(self).calls += 1
        return "ran"


@patch("guara.transaction.GUARA_DRY_RUN", True)
def test_application_dry_run_false_overrides_environment():
    RanTransaction.calls = 0
    app = Application(execution_policy=ApplicationPolicy(dry_run=False))
    app.at(RanTransaction)
    assert app.result == "ran"
    assert RanTransaction.calls == 1


class DisableDryRunTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(dry_run=False)

    def do(self):
        return "ran"


def test_transaction_dry_run_false_overrides_application_dry_run():
    app = Application(execution_policy=ApplicationPolicy(dry_run=True))
    app.at(DisableDryRunTransaction)
    assert app.result == "ran"


def test_resolve_policy_value_honors_false_and_empty_tuple():
    app_policy = ApplicationPolicy(
        dry_run=True,
        retry_on_exceptions=(Exception,),
        disable=True,
    )
    tx_policy = TransactionPolicy(
        dry_run=False,
        retry_on_exceptions=(),
        disable=False,
    )
    assert (
        resolve_policy_value(
            tx_policy, app_policy, "dry_run", True
        )
        is False
    )
    assert (
        resolve_policy_value(
            tx_policy, app_policy, "retry_on_exceptions", (Exception,)
        )
        == ()
    )
    assert (
        resolve_policy_value(tx_policy, app_policy, "disable", False)
        is False
    )


class ContinueTransaction(AbstractTransaction):
    def do(self):
        raise PermissionError("ignored")


def test_continue_on_exceptions_returns_application_and_finalizes_history(caplog):
    caplog.set_level(logging.WARNING)
    app = Application(
        execution_policy=ApplicationPolicy(
            continue_on_exceptions=(PermissionError,)
        )
    )
    returned = app.at(ContinueTransaction)
    assert returned is app
    entry = app.history.transactions[-1]
    assert entry.status == "failed"
    assert entry.finished_at
    assert "continued" in caplog.text
    with pytest.raises(AssertionError):
        app.expects(it.IsEqualTo, "unreachable")


class AbortTransaction(AbstractTransaction):
    calls = 0
    undo_calls = 0

    def do(self):
        type(self).calls += 1
        raise PermissionError("aborted")

    def undo(self):
        type(self).undo_calls += 1


def test_abort_on_exceptions_finalizes_history_rolls_back_and_reraises(caplog):
    caplog.set_level(logging.ERROR)
    AbortTransaction.calls = 0
    AbortTransaction.undo_calls = 0
    app = Application(
        execution_policy=ApplicationPolicy(
            abort_on_exceptions=(PermissionError,),
            rollback_on_failure=True,
            retries_on_failure=3,
        )
    )
    with pytest.raises(PermissionError, match="aborted"):
        app.at(AbortTransaction)
    assert AbortTransaction.calls == 1
    assert AbortTransaction.undo_calls == 1
    entry = app.history.transactions[-1]
    assert entry.status == "failed"
    assert entry.finished_at
    assert app.history.status == "failed"
    assert "aborted" in caplog.text


class DryRunOne(AbstractTransaction):
    execution_policy = TransactionPolicy(dry_run=True, return_on_dry_run="dry")
    calls = 0

    def do(self):
        type(self).calls += 1
        return "actual"


class DisabledOne(AbstractTransaction):
    execution_policy = TransactionPolicy(disable=True)
    calls = 0

    def do(self):
        type(self).calls += 1
        return "actual"


class NormalAfterMode(AbstractTransaction):
    calls = 0

    def do(self):
        type(self).calls += 1
        return "normal"


def test_dry_run_and_disable_state_do_not_leak_to_next_transaction():
    DryRunOne.calls = 0
    DisabledOne.calls = 0
    NormalAfterMode.calls = 0
    app = Application()

    app.at(DryRunOne).expects(it.IsEqualTo, "wrong")
    app.at(DisabledOne).expects(it.IsEqualTo, "wrong")
    app.at(NormalAfterMode).expects(it.IsEqualTo, "normal")

    assert DryRunOne.calls == 0
    assert DisabledOne.calls == 0
    assert NormalAfterMode.calls == 1
    assert app.result == "normal"
    result = app.undo()
    assert result["succeeded"] == ["NormalAfterMode"]


class DryRunResult(AbstractTransaction):
    execution_policy = TransactionPolicy(
        dry_run=True, return_on_dry_run="expected"
    )
    calls = 0

    def do(self):
        type(self).calls += 1


class DryRunRaise(AbstractTransaction):
    execution_policy = TransactionPolicy(
        dry_run=True, return_on_dry_run=ValueError("stop dry run")
    )
    calls = 0

    def do(self):
        type(self).calls += 1


def test_dry_run_returns_configured_value_and_records_skipped_history():
    DryRunResult.calls = 0
    app = Application()
    returned = app.at(DryRunResult)
    assert returned is app
    assert app.result == "expected"
    assert DryRunResult.calls == 0
    entry = app.history.transactions[-1]
    assert entry.status == "skipped"
    assert entry.finished_at


def test_dry_run_raises_configured_exception_and_records_skipped_history():
    DryRunRaise.calls = 0
    app = Application()
    with pytest.raises(ValueError, match="stop dry run"):
        app.at(DryRunRaise)
    assert DryRunRaise.calls == 0
    entry = app.history.transactions[-1]
    assert entry.status == "skipped"
    assert entry.finished_at


def test_disabled_transaction_is_skipped_and_recorded():
    DisabledOne.calls = 0
    app = Application()
    returned = app.at(DisabledOne)
    assert returned is app
    assert DisabledOne.calls == 0
    entry = app.history.transactions[-1]
    assert entry.status == "skipped"
    assert entry.finished_at


@pytest.mark.parametrize(
    "field_name,invalid_value",
    [
        ("continue_on_exceptions", "invalid"),
        ("continue_on_exceptions", ("invalid",)),
        ("abort_on_exceptions", (object,)),
        ("retry_on_exceptions", 123),
        ("retries_on_failure", True),
        ("pacing_time", True),
    ],
)
def test_invalid_policy_values_are_reset_with_warning(
    field_name, invalid_value, caplog
):
    caplog.set_level(logging.WARNING)
    policy = TransactionPolicy(**{field_name: invalid_value})
    assert getattr(policy, field_name) is None
    assert "Invalid value" in caplog.text
    assert "Resetting to 'None'" in caplog.text
