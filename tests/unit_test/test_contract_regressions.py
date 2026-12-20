# Copyright (C) 2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import logging

import pytest

from guara.policy import TransactionPolicy
from guara.transaction import (
    AbstractTransaction,
    Application,
    ContractError,
    PosconditionError,
    PreconditionError,
)


class ContractFailure(Exception):
    pass


class TrackingMain(AbstractTransaction):
    calls = 0

    def do(self, value=None):
        type(self).calls += 1
        return value


class FailingRequires(AbstractTransaction):
    def do(self, value=None):
        raise ValueError("missing state")


class RequiresTransaction(AbstractTransaction):
    requires = [FailingRequires]

    def do(self, value=None):
        TrackingMain.calls += 1
        return value


class FailingEnsures(AbstractTransaction):
    def do(self, result=None, **kwargs):
        raise AssertionError("invalid result")


class PostconditionTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(
        retries_on_failure=3,
        rollback_on_failure=True,
    )
    ensures = [FailingEnsures]
    calls = 0
    undo_calls = 0

    def do(self, value=None):
        type(self).calls += 1
        return "ok"

    def undo(self):
        type(self).undo_calls += 1


class CheckingEnsures(AbstractTransaction):
    def do(self, result=None, value=None, **kwargs):
        if result != "ok" or value != "expected":
            raise AssertionError("unexpected contract arguments")


class EnsuredTransaction(AbstractTransaction):
    ensures = [CheckingEnsures]

    def do(self, value=None):
        return "ok"

    def undo(self):
        return "undone"


class BoundContract(AbstractTransaction):
    calls = 0

    def do(self, required):
        type(self).calls += 1


class MainWithBoundContract(AbstractTransaction):
    requires = [BoundContract]
    calls = 0

    def do(self, required):
        type(self).calls += 1


def test_precondition_failure_wraps_cause_records_history_and_skips_do(caplog):
    caplog.set_level(logging.INFO)
    TrackingMain.calls = 0
    app = Application()

    with pytest.raises(PreconditionError) as exception_info:
        app.at(RequiresTransaction, value="x")

    error = exception_info.value
    assert isinstance(error, ContractError)
    assert isinstance(error.__cause__, ValueError)
    assert str(error.__cause__) == "missing state"
    assert TrackingMain.calls == 0
    entry = app.history.transactions[-1]
    assert entry.status == "failed"
    assert entry.finished_at
    assert entry.attempts == 0
    assert sum("Initiating Application" in r.message for r in caplog.records) == 1


def test_postcondition_failure_does_not_retry_marks_failed_and_rolls_back():
    PostconditionTransaction.calls = 0
    PostconditionTransaction.undo_calls = 0
    app = Application()

    with pytest.raises(PosconditionError) as exception_info:
        app.at(PostconditionTransaction, value="x")

    error = exception_info.value
    assert isinstance(error, ContractError)
    assert isinstance(error.__cause__, AssertionError)
    assert PostconditionTransaction.calls == 1
    assert PostconditionTransaction.undo_calls == 1
    assert app._undo_stack == []
    entry = app.history.transactions[-1]
    assert entry.status == "failed"
    assert entry.finished_at
    assert entry.attempts == 1
    assert app.history.status == "failed"


def test_ensures_runs_after_do_receives_result_and_kwargs_and_undo_is_recorded():
    app = Application()
    app.at(EnsuredTransaction, value="expected")

    entry = app.history.transactions[-1]
    assert entry.status == "succeeded"
    assert entry.finished_at
    assert len(app._undo_stack) == 1
    undo_result = app.undo()
    assert undo_result["succeeded"] == ["EnsuredTransaction"]


def test_contract_signature_error_is_type_error_before_contract_or_do():
    BoundContract.calls = 0
    MainWithBoundContract.calls = 0
    app = Application()

    with pytest.raises(TypeError):
        app.at(MainWithBoundContract)

    assert BoundContract.calls == 0
    assert MainWithBoundContract.calls == 0
