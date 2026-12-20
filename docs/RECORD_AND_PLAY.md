# Execution History and Replay

Guará records transaction execution history.

The history provides information about what was executed and supports
operational capabilities such as:

* inspecting previous executions;
* dumping execution history;
* filtering transactions;
* replaying previous executions;
* resuming workflows.

Conceptually:

```text
Application
    │
    ├── Transaction A
    ├── Transaction B
    ├── Transaction C
    └── Transaction D
             │
             ↓
       Execution History
```

The history becomes an execution record of the application narrative.

## Non-replayable transactions

Transaction classes defined in `__main__` or in a module that cannot be
resolved by normal import machinery still execute normally, but their history
entry is recorded with `"replayable": false` and a warning is logged. Replay
rejects those entries with `ReplayError`.

A history entry is also marked `replayable=False` when a parameter cannot be
serialized to JSON. Non-serializable values are stored as sanitized text
representations, with sensitive key-like assignments redacted.

## Sensitive parameters

History masks parameter values whose keys contain, case-insensitively,
`secret`, `password`, `mask`, `token`, or `api_key` (including inside nested
dictionaries, lists, and tuples). Masked values use `SECRET_DEFAULT_VALUE`
(`"********"`), while the transaction receives the original values.

Because masked parameters cannot be restored automatically, replay requires
explicit overrides for entries containing masked placeholders.

## Dump

Execution history can be dumped to a persistent JSON representation:

```python
app.dump_history("execution.json")
```

The history API also accepts paths or JSON strings:

```python
from guara.transaction import ExecutionHistory

history = ExecutionHistory.load("execution.json")
```

Loading a missing path raises `FileNotFoundError`; malformed JSON raises
`json.JSONDecodeError`; malformed history structure raises `ReplayError`.
Serialized policies are reconstructed as `TransactionPolicy` instances when
loaded.

Example history:

```json
{
  "application": null,
  "started_at": "2026-08-14T02:33:31.001386+00:00",
  "finished_at": "2026-08-14T02:33:31.030245+00:00",
  "status": "succeeded",
  "transactions": [
    {
      "id": "b1d22238e487488ea370a2762d7cfa17",
      "policy": {
        "retry_on_exceptions": null,
        "abort_on_exceptions": null,
        "continue_on_exceptions": null,
        "rollback_on_failure": null,
        "disable": null,
        "dry_run": null,
        "pacing_time": null,
        "retries_on_failure": null,
        "return_on_dry_run": null
      },
      "name": "ListUsers",
      "module": "bakery.backend.transactions",
      "parameters": {},
      "status": "succeeded",
      "started_at": "2026-08-14T02:33:31.027050+00:00",
      "finished_at": "2026-08-14T02:33:31.029926+00:00",
      "attempts": 1,
      "exception_type": null,
      "exception_message": null,
      "replayable": true
    }
  ]
}
```

## Replay

Guará supports replaying previously dumped executions.

```python
Application(driver).replay("execution.json")
```

Replay also accepts an `ExecutionHistory` instance or a JSON string. Replay
operates on a local copy of the transactions, so passing an `ExecutionHistory`
instance never mutates the caller's history for any `transaction_id` or
`resume` combination.

Replay can target a specific recorded transaction ID:

```python
Application().replay(
    "execution.json",
    transaction_id="b1d22238e487488ea370a2762d7cfa17",
    resume=True,
)
```

With `resume=True` (the default), replay starts at the selected transaction and
continues through subsequent transactions. With `resume=False`, only the
selected transaction is replayed.

### Trusted input

Replay imports modules and resolves transaction classes named in the history.
History files **must be treated as trusted input**; replaying an untrusted
history file can import and execute arbitrary code. Replay also validates that
resolved objects are `AbstractTransaction` subclasses and raises `ReplayError`
for invalid history entries, classes, or missing transaction IDs.

### Parameter overrides

Overrides are keyed by the transaction identifier (`module.ClassName`):

```python
Application().replay(
    "execution.json",
    parameter_overrides={
        "my_module.CreateOrder": {"customer_id": 10, "secret": "replacement"},
    },
)
```

If a stored parameter is masked and no override is supplied, replay raises
`ReplayError` listing the masked parameters.

## Driver Injection During Replay

Replay supports providing a driver to the `Application`.

This is important for executions whose transactions depend on external
infrastructure.

The replay architecture therefore separates:

```text
Execution history
        │
        ├── transaction information
        ├── parameters
        └── execution metadata
                │
                ↓
          Application
                │
                └── Driver
                      ↓
                Infrastructure
```

The driver is an execution dependency and should not be serialized as part of
the execution history. Instead, it is supplied when replay starts.

```python
from selenium import webdriver


def create_driver():
    driver = webdriver.Chrome()
    driver.get("https://myapplication.com")
```
