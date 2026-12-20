# Spec Delta

## Purpose

Defines execution history serialization and loading, non-mutating replay behavior, replay trust boundaries, and command-line replay options and validation.

## ADDED Requirements

### Requirement: History deserialization reconstructs policies

Loading execution history from JSON SHALL reconstruct each transaction's `policy` as a `TransactionPolicy` instance with equivalent field values. Missing policy or optional fields SHALL fall back to policy defaults.

#### Scenario: Dump and load preserves policy type and values

- **WHEN** execution history containing a transaction with a configured `TransactionPolicy` is dumped to JSON and loaded again
- **THEN** the loaded transaction's `policy` is a `TransactionPolicy` instance with the same field values

#### Scenario: History without policy loads with default policy

- **WHEN** serialized transaction data omits the `policy` field
- **THEN** loading succeeds and assigns a default `TransactionPolicy()`

### Requirement: Replay does not mutate caller history

When replay is given an `ExecutionHistory` instance, filtering by `transaction_id` or executing replay SHALL NOT modify the caller's history object or its transaction list.

#### Scenario: Filtered replay leaves caller history intact

- **WHEN** a caller passes an `ExecutionHistory` with multiple transactions to `replay(..., transaction_id=...)`
- **THEN** the caller's history still contains all original transactions after replay returns

### Requirement: History loading distinguishes paths from JSON

`ExecutionHistory.load()` SHALL parse strings containing JSON independently of length, treat non-JSON strings as file paths, raise `FileNotFoundError` for missing path inputs, and raise `JSONDecodeError` only for malformed JSON content.

#### Scenario: Long JSON string loads without path error

- **WHEN** `ExecutionHistory.load()` receives a valid JSON history string long enough to exceed filesystem path limits
- **THEN** the JSON is parsed successfully

#### Scenario: Missing file path reports file error

- **WHEN** `ExecutionHistory.load()` receives a path string whose file does not exist
- **THEN** `FileNotFoundError` is raised rather than a JSON decoding error

### Requirement: Replay validates recorded sources

Replay SHALL reject malformed history entries and non-transaction classes with `ReplayError`. Documentation SHALL state that replay imports modules and resolves classes named in the history file, so history files MUST be treated as trusted input.

#### Scenario: Invalid recorded class is rejected

- **WHEN** replay resolves a recorded name that is not a class inheriting from `AbstractTransaction`
- **THEN** `ReplayError` is raised before any transaction executes

### Requirement: CLI replay validates its inputs

The CLI replay command SHALL require a history file path, fail with a user-facing argument error when the path is missing or unreadable, and emit a warning that replay executes code from trusted history modules.

#### Scenario: Missing file argument produces CLI error

- **WHEN** `guara replay` is invoked without `--file`
- **THEN** the CLI exits with a validation error and no Python traceback

#### Scenario: Nonexistent history file produces CLI error

- **WHEN** `guara replay --file missing.json` is invoked
- **THEN** the CLI exits with a clear file-not-found message and no traceback

### Requirement: CLI replay aligns resume semantics with the API

The CLI SHALL default to resuming from the selected transaction when a transaction ID is supplied, matching the API default `resume=True`, and SHALL provide a `--no-resume` option to replay only the selected transaction.

#### Scenario: CLI resumes by default when an ID is selected

- **WHEN** `guara replay --file history.json --id <id>` is invoked without a resume flag
- **THEN** replay starts at the selected transaction and continues through subsequent transactions

#### Scenario: CLI replays only selected transaction with no-resume

- **WHEN** `guara replay --file history.json --id <id> --no-resume` is invoked
- **THEN** only the selected transaction is replayed

### Requirement: CLI replay supports parameter overrides

The CLI replay command SHALL accept a JSON file containing parameter overrides keyed by transaction identifier, and SHALL pass the parsed mapping to the replay API.

#### Scenario: Overrides file supplies masked parameters

- **WHEN** replaying a history whose transaction contains masked parameters and the CLI is given an overrides file supplying values for that transaction identifier
- **THEN** replay executes with the supplied values and no masked-parameter error is raised
