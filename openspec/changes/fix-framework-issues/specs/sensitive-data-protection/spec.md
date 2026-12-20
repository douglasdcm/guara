# Spec Delta

## Purpose

Defines how Guará protects sensitive parameter values and exception details in execution history, logs, and serialized diagnostics across synchronous and asynchronous execution.

## ADDED Requirements

### Requirement: Sensitive keys are masked recursively

Parameters whose keys contain, case-insensitively, `secret`, `password`, `mask`, `token`, or `api_key` SHALL be replaced with `SECRET_DEFAULT_VALUE` in history and logs. Masking SHALL apply recursively through nested dictionaries, lists, and tuples while the original values passed to the transaction remain unchanged.

#### Scenario: Nested sensitive value is masked in history

- **WHEN** a transaction is called with `{"user": {"password": "s3cr3t"}, "name": "Ada"}`
- **THEN** history and verbose logs contain `SECRET_DEFAULT_VALUE` for `password`, preserve `"Ada"`, and the transaction's `do()` receives the original `"s3cr3t"`

### Requirement: Exception details are sanitized

Exception messages stored in history and written to logs SHALL NOT reveal values of sensitive parameters. When a sensitive value appears in an exception message, it SHALL be replaced with `SECRET_DEFAULT_VALUE` in the recorded `exception_message` and verbose error logs.

#### Scenario: Exception message containing password is sanitized

- **WHEN** a transaction called with `password="s3cr3t"` raises `ValueError("login failed for s3cr3t")`
- **THEN** the history `exception_message` and verbose error log do not contain `"s3cr3t"` and show the mask instead

### Requirement: Non-serializable values are safely represented

When a non-JSON-serializable parameter must be stored as text, its stored representation SHALL redact sensitive key-like assignments and SHALL mark the history entry non-replayable.

#### Scenario: Object representation does not expose secret fields

- **WHEN** a transaction receives a non-serializable object whose printable representation includes `secret='s3cr3t'`
- **THEN** the stored history value is marked non-replayable and does not contain `"s3cr3t"`

### Requirement: Async execution applies equivalent masking

Asynchronous execution SHALL apply the same sensitive-key matching, recursive masking, exception sanitization, and per-transaction log context as synchronous execution.

#### Scenario: Async transaction masks sensitive parameters

- **WHEN** an async transaction is called with `secret`, `password`, or `mask` parameters
- **THEN** async logs and history contain `SECRET_DEFAULT_VALUE` and not the original values
