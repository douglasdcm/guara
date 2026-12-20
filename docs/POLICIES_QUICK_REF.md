# Policies – Quick Reference

Policies centralize transaction execution configuration. Use
`TransactionPolicy` on transactions and `ApplicationPolicy` (or
`TransactionPolicy`) on `Application`.

## Execution Policy

```python
from guara.policy import TransactionPolicy


class MyTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(
        pacing_time=1,
        retries_on_failure=3,
        retry_on_exceptions=(TimeoutError,),
    )

    def do(self, **kwargs):
        return result
```

Policies can also be configured at the `Application` level:

```python
from guara.policy import ApplicationPolicy


Application(
    execution_policy=ApplicationPolicy(
        dry_run=True,
        retry_on_exceptions=(ConnectionError,),
    )
)
```

Precedence is resolved field by field: transaction value (when not `None`) →
application value (when not `None`) → environment/global default. Explicit
`False` and empty tuples such as `retry_on_exceptions=()` are honored.

## Dry Run

Dry-run mode skips `do()` for the transaction.

```python
class MyTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(
        dry_run=True,
        return_on_dry_run="preview",
    )
```

`return_on_dry_run` is assigned to `Application.result`; when it is an
exception instance, that exception is raised instead. Chained assertions are
suppressed for dry-run and disabled transactions.

Dry run is different from disabling a transaction: disabled transactions are
also skipped and recorded as skipped in history, while dry-run transactions
may provide a configured result.

## Disable Transaction

```python
class MyTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(disable=True)
```

Application-wide disable:

```python
Application(execution_policy=ApplicationPolicy(disable=True))
```

## Pacing

`pacing_time` controls the delay between retry attempts.

```python
class MyTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(
        pacing_time=2,
        retries_on_failure=3,
    )
```

## Retries

Transactions retry failed executions according to their execution policy.

```python
class MyTransaction(AbstractTransaction):
    execution_policy = TransactionPolicy(
        retries_on_failure=3,
        retry_on_exceptions=(TimeoutError,),
    )
```

An empty `retry_on_exceptions=()` explicitly disables retries even when the
application or environment enables them. Retries should generally be used with
idempotent operations.

## Failure Handling

- `continue_on_exceptions`: suppresses matching failures, logs a warning,
  returns the `Application` for chaining, and finalizes history as failed.
- `abort_on_exceptions`: logs an error, finalizes history as failed, runs
  rollback when `rollback_on_failure` is enabled, and re-raises.
- `rollback_on_failure`: calls `undo()` for the failed transaction when
  configured.

## Application-Level Policy

```python
Application(
    execution_policy=ApplicationPolicy(
        retries_on_failure=2,
        retry_on_exceptions=(PermissionError,),
        disable=False,
    )
).given(MyTransaction)
```
