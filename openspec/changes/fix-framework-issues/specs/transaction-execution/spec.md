# Spec Delta

## Purpose

Defines the observable lifecycle of synchronous transaction execution, including transactions defined in non-importable modules, rollback result reporting, context-manager exit behavior, and isolation of transaction definition state.

## ADDED Requirements

### Requirement: Transactions from non-importable modules execute

A transaction defined in a module that cannot be resolved by normal import machinery, such as `__main__`, SHALL still execute normally. The execution history SHALL record the transaction as non-replayable and log a warning instead of aborting before `do()` is called.

#### Scenario: Transaction defined in `__main__` runs

- **WHEN** an Application executes a transaction class whose module is `__main__`
- **THEN** the transaction's `do()` executes, its result is returned, and the history entry is present with `replayable` set to false and a warning logged

### Requirement: Rollback results include collected errors

The dictionary representation of a rollback result SHALL include `succeeded`, `failed`, and `errors`, where `errors` maps each failed transaction name to its error description.

#### Scenario: Rollback failure preserves error detail

- **WHEN** `Application.undo()` attempts to revert a transaction and that revert raises an exception
- **THEN** the returned dictionary lists the transaction under `failed` and includes the exception description under `errors`

### Requirement: Context-manager exit uses configured exit message

Leaving an Application context manager SHALL log the message configured through `report_on_exit`, not the initialization message. `__exit__` SHALL return a falsey value so exceptions are not suppressed, and it SHALL NOT perform automatic undo unless explicitly requested through another API.

#### Scenario: Custom exit message is logged

- **WHEN** an Application is initialized with `report_on_init="Started"` and `report_on_exit="Stopped"` and used as a context manager
- **THEN** leaving the context logs `"Stopped"` and does not log `"Started"` as the exit message, and an exception raised inside the block propagates to the caller

### Requirement: Transaction definition defaults are isolated

Mutable transaction definition state SHALL NOT leak between transaction instances. Each transaction instance SHALL receive isolated `requires`, `ensures`, and `execution_policy` state, or immutable defaults, so mutating one instance does not change another instance or future instances.

#### Scenario: Mutating one instance does not affect another

- **WHEN** two instances of the same transaction class are created and one instance's `requires`, `ensures`, or `execution_policy` is mutated
- **THEN** the other instance's corresponding state remains unchanged

### Requirement: Transaction parameter validation precedes execution

Executing a transaction with keyword arguments that do not match the transaction's `do()` signature SHALL raise `TypeError` before any driver side effect or contract execution occurs.

#### Scenario: Unknown transaction parameter is rejected

- **WHEN** `Application.at()` is called with a keyword argument not accepted by the transaction's `do()` signature
- **THEN** `TypeError` is raised and `do()` is not called

### Requirement: Execution entries reach a terminal state

Every transaction execution recorded in history SHALL have a terminal status and `finished_at` timestamp once the `at()` call returns, continues, or raises. A transaction whose exception is suppressed by policy SHALL NOT leave a history entry in `running` status.

#### Scenario: Continued exception finalizes history

- **WHEN** a transaction raises an exception matching `continue_on_exceptions` and the policy suppresses it
- **THEN** the corresponding transaction history entry has a terminal status and a non-empty `finished_at`

### Requirement: Skipped transactions are recorded

Transactions skipped by `disable` or executing as `dry_run` SHALL be recorded in execution history with status `skipped` and a `finished_at` timestamp, while still performing no driver side effects.

#### Scenario: Dry-run transaction is recorded as skipped

- **WHEN** an Application dry-runs a transaction
- **THEN** the transaction history contains an entry with status `skipped` and the `do()` method is not invoked
