# Copyright (C) 2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import json

import pytest

from guara.constants import SECRET_DEFAULT_VALUE
from guara.policy import TransactionPolicy
from guara.transaction import (
    AbstractTransaction,
    Application,
    ExecutionHistory,
    ReplayError,
    TransactionExecution,
)


class RecordedTransaction(AbstractTransaction):
    def do(self, value=None, secret=None):
        return {"value": value, "secret": secret}


class PolicyTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(
        retry_on_exceptions=(PermissionError,),
        abort_on_exceptions=(KeyError,),
        continue_on_exceptions=(),
        rollback_on_failure=True,
        disable=False,
        dry_run=False,
        pacing_time=2,
        retries_on_failure=1,
        return_on_dry_run="preview",
    )

    def do(self):
        return "ok"


def test_dump_and_load_reconstructs_transaction_policy():
    app = Application().at(PolicyTransaction)
    dumped = app.dump_history()

    history = ExecutionHistory.load(dumped)

    assert len(history.transactions) == 1
    policy = history.transactions[0].policy
    assert isinstance(policy, TransactionPolicy)
    assert policy.retry_on_exceptions == (PermissionError,)
    assert policy.abort_on_exceptions == (KeyError,)
    assert policy.continue_on_exceptions == ()
    assert policy.rollback_on_failure is True
    assert policy.disable is False
    assert policy.dry_run is False
    assert policy.pacing_time == 2
    assert policy.retries_on_failure == 1
    assert policy.return_on_dry_run == "preview"


def test_missing_policy_defaults_to_transaction_policy():
    execution = TransactionExecution.from_dict(
        {"id": "1", "name": "RecordedTransaction", "module": "builtins"}
    )
    assert isinstance(execution.policy, TransactionPolicy)

    history = ExecutionHistory.load(
        json.dumps(
            {
                "transactions": [
                    {
                        "id": "1",
                        "name": "RecordedTransaction",
                        "module": "builtins",
                    }
                ]
            }
        )
    )
    assert isinstance(history.transactions[0].policy, TransactionPolicy)


def test_load_handles_long_json_string_and_file_paths(tmp_path):
    payload = "x" * 10000
    app = Application().at(RecordedTransaction, value=payload)
    dumped = app.dump_history()
    assert len(dumped) > 4096

    loaded = ExecutionHistory.load(dumped)
    assert loaded.transactions[0].parameters["value"] == payload

    path = tmp_path / "history.json"
    path.write_text(dumped, encoding="utf-8")
    assert ExecutionHistory.load(path).transactions[0].parameters["value"] == payload
    assert ExecutionHistory.load(str(path)).transactions[0].parameters["value"] == payload


def test_load_reports_missing_file_and_malformed_json(tmp_path):
    missing = tmp_path / "missing.json"
    with pytest.raises(FileNotFoundError):
        ExecutionHistory.load(str(missing))
    with pytest.raises(FileNotFoundError):
        ExecutionHistory.load(missing)

    with pytest.raises(json.JSONDecodeError):
        ExecutionHistory.load("{")

    malformed_file = tmp_path / "bad.json"
    malformed_file.write_text("not json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        ExecutionHistory.load(str(malformed_file))


@pytest.mark.parametrize(
    "payload",
    [
        "[]",
        '{"transactions": "not-a-list"}',
        '{"transactions": ["bad-entry"]}',
        '{"transactions": [{"id": "1", "name": "T"}]}',
    ],
)
def test_load_rejects_malformed_history_structure(payload):
    with pytest.raises(ReplayError):
        ExecutionHistory.load(payload)


@pytest.mark.parametrize("resume", [True, False])
def test_replay_filtering_does_not_mutate_caller_history(resume):
    app = (
        Application()
        .at(RecordedTransaction, value=1)
        .at(RecordedTransaction, value=2)
    )
    history = app.history
    original_ids = [entry.id for entry in history.transactions]
    first_id = original_ids[0]

    replay_app = Application()
    replay_app.replay(history, transaction_id=first_id, resume=resume)

    assert len(history.transactions) == 2
    assert [entry.id for entry in history.transactions] == original_ids
    assert [entry.status for entry in history.transactions] == [
        "succeeded",
        "succeeded",
    ]
    assert len(replay_app.history.transactions) == (2 if resume else 1)


def test_replay_without_filter_does_not_mutate_caller_history():
    app = Application().at(RecordedTransaction, value=1)
    history = app.history
    original = list(history.transactions)

    Application().replay(history)

    assert history.transactions == original


def test_replay_rejects_invalid_source_and_recorded_classes():
    with pytest.raises(ReplayError):
        Application().replay(123)

    invalid_class_history = ExecutionHistory(
        transactions=[
            TransactionExecution(
                id="1",
                policy=TransactionPolicy(),
                name="len",
                module="builtins",
            )
        ]
    )
    with pytest.raises(ReplayError):
        Application().replay(invalid_class_history)

    not_subclass_history = ExecutionHistory(
        transactions=[
            TransactionExecution(
                id="2",
                policy=TransactionPolicy(),
                name="dict",
                module="builtins",
            )
        ]
    )
    with pytest.raises(ReplayError):
        Application().replay(not_subclass_history)

    invalid_entry_history = ExecutionHistory(transactions=[object()])
    with pytest.raises(ReplayError):
        Application().replay(invalid_entry_history)

    valid_history = ExecutionHistory(
        transactions=[
            TransactionExecution(
                id="3",
                policy=TransactionPolicy(),
                name="RecordedTransaction",
                module=__name__,
            )
        ]
    )
    with pytest.raises(ReplayError):
        Application().replay(valid_history, transaction_id="missing")


def test_replay_requires_overrides_for_masked_parameters_and_preserves_history():
    app = Application().at(RecordedTransaction, secret="s3cr3t", value="keep")
    history = app.history
    identifier = history.transactions[0].identifier
    assert history.transactions[0].parameters["secret"] == SECRET_DEFAULT_VALUE

    with pytest.raises(ReplayError, match="masked parameters"):
        Application().replay(history)

    replay_app = Application()
    replay_app.replay(
        history,
        parameter_overrides={identifier: {"secret": "replacement"}},
    )
    assert replay_app.result == {"value": "keep", "secret": "replacement"}
    assert history.transactions[0].parameters["secret"] == SECRET_DEFAULT_VALUE
