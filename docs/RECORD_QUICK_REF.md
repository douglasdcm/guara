# Execution History and Replay – Quick Reference

## Overview

Guará records transaction execution history. The history can be used to:

* inspect previous executions;
* dump execution information;
* identify specific transaction IDs;
* replay transactions;
* resume interrupted workflows.

## Execution History

```python
from guara import it
from guara.transaction import Application

app = (
    Application()
    .given(MyTransaction, password="s3cr3t")
    .asserts(it.IsNotNone)
)

app.dump_history("dump.json")
```

Sensitive keys (containing `secret`, `password`, `mask`, `token`, or
`api_key`, case-insensitively) are masked recursively. History entries from
`__main__`, unimportable modules, or non-serializable parameters are stored
with `"replayable": false`.

Example history (excerpt):

```json
{
  "application": null,
  "started_at": "2026-08-14T23:32:48.930791+00:00",
  "finished_at": "2026-08-14T23:32:48.933663+00:00",
  "status": "succeeded",
  "transactions": [
    {
      "id": "e6f3bec4b9604cf69d3b4b97ce7f9941",
      "policy": {
        "retry_on_exceptions": ["builtins.PermissionError"],
        "abort_on_exceptions": null,
        "continue_on_exceptions": null,
        "rollback_on_failure": null,
        "disable": null,
        "dry_run": null,
        "pacing_time": 10,
        "retries_on_failure": null,
        "return_on_dry_run": null
      },
      "name": "MyTransaction",
      "module": "my_app.transactions",
      "parameters": {
        "secret": "********"
      },
      "status": "succeeded",
      "started_at": "2026-08-14T23:32:48.932041+00:00",
      "finished_at": "2026-08-14T23:32:48.932076+00:00",
      "attempts": 1,
      "exception_type": null,
      "exception_message": null,
      "replayable": false
    }
  ]
}
```

## Loading and replay

```python
from guara.transaction import Application, ExecutionHistory

history = ExecutionHistory.load("dump.json")

Application().replay(
    history,
    transaction_id="e6f3bec4b9604cf69d3b4b97ce7f9941",
    resume=True,
    parameter_overrides={
        "my_app.transactions.MyTransaction": {"secret": "replacement"},
    },
)
```

- Replay accepts an `ExecutionHistory`, a JSON string, or a file path.
- Caller-supplied `ExecutionHistory` objects are never mutated by replay.
- Missing paths raise `FileNotFoundError`; malformed JSON preserves
  `JSONDecodeError`; malformed history structure or invalid transaction
  classes raise `ReplayError`.
- Masked parameters require explicit overrides keyed by
  `module.ClassName`; otherwise replay raises `ReplayError`.
- **Trusted input warning:** replay imports modules and resolves classes named
  in the history file. Only replay trusted history files.

## CLI replay

```bash
# Replay all transactions in a history file
guara replay --file dump.json

# Resume from a selected transaction ID (resume is the default)
guara replay --file dump.json --id e6f3bec4b9604cf69d3b4b97ce7f9941

# Replay only the selected transaction
guara replay --file dump.json --id e6f3bec4b9604cf69d3b4b97ce7f9941 --no-resume

# Provide masked parameter overrides from a JSON file
guara replay --file dump.json --parameter-overrides overrides.json

# Provide a runtime driver
guara replay --file dump.json --driver drivers:create_driver
```

`--file` is required. Missing/unreadable files, invalid overrides JSON, and
replay failures are reported as CLI argument errors without tracebacks. The
CLI emits a warning that history files are trusted input.
