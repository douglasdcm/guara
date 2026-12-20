# Spec Delta

## Purpose

Defines correctness behavior for asynchronous transaction execution, including fluent API parity for core methods, per-transaction state isolation, policy handling, coroutine lifecycle cleanup, error logging, and documented parity boundaries.

## ADDED Requirements

### Requirement: Async application provides core fluent aliases

The asynchronous Application SHALL provide `given`, `execute`, and `expects` with the same behavior as `at`, `at`, and `asserts` respectively. `asserts`, `expects`, and `then` SHALL accept an optional `expected` argument defaulting to `None`, matching the synchronous API.

#### Scenario: Async fluent alias chain works

- **WHEN** a caller builds `AsyncApplication().given(T).execute(T).expects(IsEqualTo, "ok")` and awaits `perform()`
- **THEN** both transactions execute in order and the assertion validates the result of the last transaction

#### Scenario: Async assertion omits expected value

- **WHEN** `AsyncApplication().at(T).expects(IsTrue)` is called without an explicit expected argument
- **THEN** the call is accepted and validation uses `None` as expected

### Requirement: Async per-transaction metadata is isolated

Each queued async transaction SHALL retain its own transaction name, parameters, policy, and masking context. Queuing multiple transactions before `perform()` SHALL NOT cause earlier transactions to log or mask using a later transaction's metadata.

#### Scenario: Multi-transaction chain logs each transaction separately

- **WHEN** an AsyncApplication queues transactions `First(a=1)` and `Second(b=2)` and awaits `perform()`
- **THEN** logs and masking for `First` use `a=1` and the `First` name, and logs for `Second` use `b=2` and the `Second` name

### Requirement: Async dry-run and disable policies are honored

Async execution SHALL honor resolved application and transaction `dry_run`, `disable`, and `return_on_dry_run` policies using explicit `None` precedence. A dry-run transaction SHALL set the Application result to `return_on_dry_run` or raise it when it is an exception, and SHALL not await `do()`. A disabled transaction SHALL return the Application without awaiting `do()`.

#### Scenario: Async dry-run returns configured result

- **WHEN** an async transaction has `TransactionPolicy(dry_run=True, return_on_dry_run="preview")`
- **THEN** `do()` is not awaited and `Application.result == "preview"`

#### Scenario: Async transaction can disable an application dry-run

- **WHEN** an AsyncApplication is configured with `ApplicationPolicy(dry_run=True)` and a transaction sets `TransactionPolicy(dry_run=False)`
- **THEN** that transaction awaits `do()` normally

### Requirement: Async perform cleans up queued coroutines

When awaiting a transaction or assertion fails during `perform()`, the AsyncApplication SHALL clear its queue and close any remaining queued coroutines in a cleanup block before propagating the exception. Subsequent calls on the same instance SHALL NOT await stale coroutines.

#### Scenario: Failure clears remaining coroutine queue

- **WHEN** the first queued async transaction raises during `perform()` and another transaction was also queued
- **THEN** the exception propagates, the queue is empty, the remaining coroutine is closed, and a later `perform()` does not rerun stale work

### Requirement: Async error logging is accurate and sanitized

An async transaction failure SHALL be logged once at ERROR level with the correct transaction metadata and sanitized exception details. Failure details SHALL NOT be logged only at INFO or through nested logging calls that emit `None`.

#### Scenario: Async failure logs one sanitized ERROR record

- **WHEN** an async transaction fails while verbose logging is enabled
- **THEN** one ERROR log contains the transaction name and sanitized error detail, and no log entry contains the literal nested-call artifact `None`

### Requirement: Async parity boundaries are documented

Documentation SHALL state that the async API supports core fluent methods, dry-run/disable policies, fluent assertions, and the full assertion catalog, while contracts, undo, execution history/replay, and full retry/continue/abort/rollback/pacing policy support remain unsupported.

#### Scenario: Async documentation lists supported and unsupported features

- **WHEN** a user reads the async documentation
- **THEN** the documented supported methods match the implemented async API and unsupported sync features are explicitly listed
