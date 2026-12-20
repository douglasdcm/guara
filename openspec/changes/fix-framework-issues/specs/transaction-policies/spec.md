# Spec Delta

## Purpose

Defines how application and transaction execution policies are validated, resolved by precedence, and applied to retries, dry runs, disables, exception handling, and rollback behavior.

## ADDED Requirements

### Requirement: Policy values resolve by explicit precedence

For every policy field, a transaction-level value SHALL override the application-level value when it is not `None`. A non-`None` application value SHALL override environment defaults. Falsey but defined values such as `False` or empty tuples SHALL be honored rather than treated as missing.

#### Scenario: Transaction empty retry list disables retries

- **WHEN** a transaction sets `TransactionPolicy(retry_on_exceptions=())` and `do()` raises an exception
- **THEN** the exception is not retried

#### Scenario: Application dry-run false overrides environment

- **WHEN** the environment enables `GUARA_DRY_RUN` and the Application sets `ApplicationPolicy(dry_run=False)`
- **THEN** the transaction executes against the driver instead of being dry-run

#### Scenario: Transaction dry-run overrides application dry-run

- **WHEN** the Application sets `ApplicationPolicy(dry_run=True)` and a transaction sets `TransactionPolicy(dry_run=False)`
- **THEN** that transaction executes against the driver

### Requirement: Continued exceptions preserve chaining and finalize history

When an exception matches `continue_on_exceptions`, `Application.at()` and its aliases SHALL return the Application instance for fluent chaining, log a warning, suppress the exception, and finalize the transaction history entry with a terminal status.

#### Scenario: Fluent chain continues after suppressed exception

- **WHEN** a transaction raises an exception listed in `continue_on_exceptions` and the caller chains `.at(...).expects(...)`
- **THEN** `.at()` returns the Application instance, the chained assertion can execute, and history does not remain in `running` status

### Requirement: Aborted exceptions finalize failure and rollback

When an exception matches `abort_on_exceptions`, the Application SHALL record failure in transaction and application history, invoke rollback when `rollback_on_failure` is enabled, and then re-raise the original exception.

#### Scenario: Aborted transaction still triggers rollback

- **WHEN** a transaction raises an exception listed in `abort_on_exceptions` and `rollback_on_failure` is enabled
- **THEN** the transaction history is marked failed, `undo()` is invoked for the transaction, and the original exception propagates

### Requirement: Policy validation rejects invalid values clearly

Invalid policy values SHALL be reset to `None` with a warning log. Boolean values SHALL be rejected for integer policy fields `retries_on_failure` and `pacing_time`.

#### Scenario: Invalid exception tuple logs warning

- **WHEN** a policy is created with `continue_on_exceptions=("invalid",)` or `(object,)`
- **THEN** the field is reset to `None` and a warning is logged

#### Scenario: Boolean rejected for integer field

- **WHEN** a policy is created with `retries_on_failure=True` or `pacing_time=True`
- **THEN** the field is reset to `None` and a warning is logged

### Requirement: Effective execution state is scoped per transaction

The effective `dry_run` and `disable` state SHALL be computed independently for each transaction execution and SHALL NOT remain stale from an earlier transaction on the same Application instance.

#### Scenario: Previous dry-run does not leak into next transaction

- **WHEN** an Application dry-runs one transaction and then executes a normal transaction
- **THEN** the normal transaction invokes `do()` and its chained assertions and undo behavior are not affected by the earlier dry-run state

#### Scenario: Previous disable does not leak into next transaction

- **WHEN** an Application disables one transaction and then executes a normal transaction
- **THEN** the normal transaction invokes `do()` and its chained assertions execute normally

### Requirement: Disabled transactions are skipped deterministically

A transaction whose resolved `disable` policy is true SHALL not call `do()`, SHALL return the Application instance, and SHALL record a history entry with skipped status.

#### Scenario: Disabled transaction does not execute

- **WHEN** an Application's resolved disable policy is true for a transaction
- **THEN** `do()` is not invoked, the Application is returned, and the transaction history entry is marked skipped

### Requirement: Dry-run policy controls result and side effects

A transaction whose resolved `dry_run` policy is true SHALL not call `do()`. If `return_on_dry_run` is an exception instance, it SHALL be raised; otherwise the Application result SHALL be set to `return_on_dry_run` and the Application returned.

#### Scenario: Dry-run returns configured value

- **WHEN** a transaction has `TransactionPolicy(dry_run=True, return_on_dry_run="expected")`
- **THEN** `do()` is not called and `Application.result` equals `"expected"`

#### Scenario: Dry-run raises configured exception

- **WHEN** a transaction has `TransactionPolicy(dry_run=True, return_on_dry_run=ValueError("stop"))`
- **THEN** the configured exception is raised and `do()` is not called
