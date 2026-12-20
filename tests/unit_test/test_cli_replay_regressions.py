# Copyright (C) 2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import importlib
import json
import logging
import uuid

import pytest

from guara.cli.main import create_parser, main
from guara.constants import SECRET_DEFAULT_VALUE


def _create_target_module(tmp_path, monkeypatch):
    module_name = f"cli_replay_target_{uuid.uuid4().hex}"
    module_path = tmp_path / f"{module_name}.py"
    module_path.write_text(
        "from guara.transaction import AbstractTransaction\n"
        "EXECUTED = []\n"
        "class Record(AbstractTransaction):\n"
        "    def do(self, value=None, secret=None):\n"
        "        EXECUTED.append({'value': value, 'secret': secret})\n"
        "        return value\n",
        encoding="utf-8",
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    module = importlib.import_module(module_name)
    module.EXECUTED.clear()
    return module_name, module


def _history_entry(module_name, identifier, parameters):
    return {
        "id": identifier,
        "policy": {},
        "name": "Record",
        "module": module_name,
        "parameters": parameters,
        "status": "succeeded",
        "started_at": None,
        "finished_at": None,
        "attempts": 1,
        "exception_type": None,
        "exception_message": None,
        "replayable": True,
    }


def _write_history(tmp_path, module_name):
    history = {
        "application": "cli-test",
        "started_at": None,
        "finished_at": None,
        "status": "succeeded",
        "transactions": [
            _history_entry(module_name, "1", {"value": "one"}),
            _history_entry(module_name, "2", {"value": "two"}),
        ],
    }
    path = tmp_path / "history.json"
    path.write_text(json.dumps(history), encoding="utf-8")
    return path


def test_replay_parser_requires_file_and_defaults_resume_to_true():
    parser = create_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["replay"])

    args = parser.parse_args(["replay", "--file", "history.json"])
    assert args.file == "history.json"
    assert args.resume is True
    assert args.parameter_overrides is None

    args = parser.parse_args(
        ["replay", "--file", "history.json", "--no-resume"]
    )
    assert args.resume is False


def test_cli_missing_file_reports_parser_error_without_traceback(capsys):
    with pytest.raises(SystemExit) as exception_info:
        main(["replay", "--file", "does-not-exist.json"])

    assert exception_info.value.code == 2
    captured = capsys.readouterr()
    assert "History file not found" in captured.err
    assert "Traceback" not in captured.err


def test_cli_replay_defaults_to_resume_and_warns_about_trusted_input(
    tmp_path, monkeypatch, caplog
):
    caplog.set_level(logging.WARNING)
    module_name, module = _create_target_module(tmp_path, monkeypatch)
    history_path = _write_history(tmp_path, module_name)

    main(["replay", "--file", str(history_path), "--id", "1"])

    assert module.EXECUTED == [
        {"value": "one", "secret": None},
        {"value": "two", "secret": None},
    ]
    assert "trusted input" in caplog.text


def test_cli_replay_no_resume_only_runs_selected_transaction(
    tmp_path, monkeypatch
):
    module_name, module = _create_target_module(tmp_path, monkeypatch)
    history_path = _write_history(tmp_path, module_name)

    main(
        [
            "replay",
            "--file",
            str(history_path),
            "--id",
            "1",
            "--no-resume",
        ]
    )

    assert module.EXECUTED == [{"value": "one", "secret": None}]


def test_cli_replay_parameter_overrides_restore_masked_values(
    tmp_path, monkeypatch
):
    module_name, module = _create_target_module(tmp_path, monkeypatch)
    history_path = tmp_path / "masked_history.json"
    history_path.write_text(
        json.dumps(
            {
                "transactions": [
                    _history_entry(
                        module_name,
                        "1",
                        {
                            "value": "keep",
                            "secret": SECRET_DEFAULT_VALUE,
                        },
                    )
                ]
            }
        ),
        encoding="utf-8",
    )
    overrides_path = tmp_path / "overrides.json"
    overrides_path.write_text(
        json.dumps({f"{module_name}.Record": {"secret": "replacement"}}),
        encoding="utf-8",
    )

    main(
        [
            "replay",
            "--file",
            str(history_path),
            "--parameter-overrides",
            str(overrides_path),
        ]
    )

    assert module.EXECUTED == [
        {"value": "keep", "secret": "replacement"}
    ]


def test_cli_replay_requires_overrides_for_masked_parameters(
    tmp_path, monkeypatch, capsys
):
    module_name, module = _create_target_module(tmp_path, monkeypatch)
    history_path = tmp_path / "masked_history.json"
    history_path.write_text(
        json.dumps(
            {
                "transactions": [
                    _history_entry(
                        module_name,
                        "1",
                        {"secret": SECRET_DEFAULT_VALUE},
                    )
                ]
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(SystemExit) as exception_info:
        main(["replay", "--file", str(history_path)])

    assert exception_info.value.code == 2
    assert "masked parameters" in capsys.readouterr().err
    assert module.EXECUTED == []


def test_cli_replay_rejects_invalid_overrides_file(tmp_path, capsys):
    history_path = _write_history(tmp_path, "not_used")
    overrides_path = tmp_path / "overrides.json"
    overrides_path.write_text("not json", encoding="utf-8")

    with pytest.raises(SystemExit) as exception_info:
        main(
            [
                "replay",
                "--file",
                str(history_path),
                "--parameter-overrides",
                str(overrides_path),
            ]
        )

    assert exception_info.value.code == 2
    assert "not valid JSON" in capsys.readouterr().err
