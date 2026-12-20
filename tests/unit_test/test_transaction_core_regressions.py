# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import logging
import subprocess
import sys

import pytest

from guara.asynchronous.transaction import (
    AbstractTransaction as AsyncAbstractTransaction,
)
from guara.policy import TransactionPolicy
from guara.transaction import AbstractTransaction, Application


class MainTransaction(AbstractTransaction):
    def do(self):
        return "main-result"


class MainModuleTransaction(AbstractTransaction):
    __module__ = "nonexistent.guara_test_module"

    def do(self):
        return "unimportable-result"


def test_main_module_transactions_execute_in_subprocess():
    script = """
import logging
logging.basicConfig(level=logging.INFO)
from guara.transaction import AbstractTransaction, Application

class MainTransaction(AbstractTransaction):
    def do(self):
        return "main-result"

app = Application(name="main-test")
app.at(MainTransaction)
assert app.result == "main-result", app.result
entry = app.history.transactions[-1]
assert entry.name == "MainTransaction"
assert entry.module == "__main__"
assert entry.replayable is False
print("OK")
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout
    assert "cannot be replayed" in result.stderr


def test_unimportable_module_executes_and_is_marked_non_replayable(caplog):
    caplog.set_level(logging.WARNING)
    app = Application().at(MainModuleTransaction)
    assert app.result == "unimportable-result"
    entry = app.history.transactions[-1]
    assert entry.module == "nonexistent.guara_test_module"
    assert entry.replayable is False
    assert "cannot be replayed" in caplog.text


class FailingUndoTransaction(AbstractTransaction):
    def do(self):
        return "done"

    def undo(self):
        raise RuntimeError("rollback failed for password='s3cr3t'")


class WorkingUndoTransaction(AbstractTransaction):
    def do(self):
        return "done"

    def undo(self):
        return "undone"


def test_undo_returns_failed_names_and_sanitized_error_descriptions():
    app = Application()
    app.at(FailingUndoTransaction).at(WorkingUndoTransaction)

    result = app.undo()

    assert result["succeeded"] == ["WorkingUndoTransaction"]
    assert result["failed"] == ["FailingUndoTransaction"]
    assert "FailingUndoTransaction" in result["errors"]
    error = result["errors"]["FailingUndoTransaction"]
    assert "RuntimeError" in error
    assert "s3cr3t" not in error
    assert "********" in error


class IsolatedTransaction(AbstractTransaction):
    requires = [MainTransaction]
    ensures = [WorkingUndoTransaction]
    execution_policy = TransactionPolicy(pacing_time=1, retry_on_exceptions=())


class AsyncIsolatedTransaction(AsyncAbstractTransaction):
    requires = [MainTransaction]
    ensures = [WorkingUndoTransaction]
    execution_policy = TransactionPolicy(pacing_time=1, retry_on_exceptions=())


def test_sync_transaction_instance_defaults_are_isolated():
    first = IsolatedTransaction()
    second = IsolatedTransaction()

    first.requires.append(MainModuleTransaction)
    first.ensures.clear()
    first.execution_policy.pacing_time = 99

    assert second.requires == [MainTransaction]
    assert second.ensures == [WorkingUndoTransaction]
    assert second.execution_policy.pacing_time == 1
    assert IsolatedTransaction.requires == [MainTransaction]
    assert IsolatedTransaction.ensures == [WorkingUndoTransaction]
    assert IsolatedTransaction.execution_policy.pacing_time == 1

    third = IsolatedTransaction()
    assert third.requires == [MainTransaction]
    assert third.ensures == [WorkingUndoTransaction]
    assert third.execution_policy.pacing_time == 1


def test_async_transaction_instance_defaults_are_isolated():
    first = AsyncIsolatedTransaction()
    second = AsyncIsolatedTransaction()

    first.requires.append(MainModuleTransaction)
    first.ensures.clear()
    first.execution_policy.pacing_time = 99

    assert second.requires == [MainTransaction]
    assert second.ensures == [WorkingUndoTransaction]
    assert second.execution_policy.pacing_time == 1
    assert AsyncIsolatedTransaction.requires == [MainTransaction]
    assert AsyncIsolatedTransaction.ensures == [WorkingUndoTransaction]
    assert AsyncIsolatedTransaction.execution_policy.pacing_time == 1


class TrackingTransaction(AbstractTransaction):
    calls = 0

    def do(self, value="ok"):
        type(self).calls += 1
        return value


def test_unknown_transaction_parameter_is_rejected_before_execution():
    TrackingTransaction.calls = 0
    app = Application()
    with pytest.raises(TypeError):
        app.at(TrackingTransaction, unknown="value")
    assert TrackingTransaction.calls == 0
    assert app.history.transactions == []


class AlwaysFails(AbstractTransaction):
    def do(self):
        raise ValueError("failure")


def test_skipped_and_failed_history_entries_reach_terminal_state():
    app = Application()
    app.at(TrackingTransaction, value="one")
    app._policy.dry_run = True
    app.at(TrackingTransaction, value="two")
    app._policy.dry_run = None
    app._policy.disable = True
    app.at(TrackingTransaction, value="three")
    app._policy.disable = None
    with pytest.raises(ValueError):
        app.at(AlwaysFails)

    statuses = [entry.status for entry in app.history.transactions]
    assert statuses == ["succeeded", "skipped", "skipped", "failed"]
    for entry in app.history.transactions:
        assert entry.finished_at
    assert app.history.transactions[1].attempts == 0
    assert app.history.transactions[3].exception_type == "ValueError"
