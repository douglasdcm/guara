# Proposal

## Why

A code and test audit found verified correctness, security, and sync/async parity defects across Guará's execution engine, contracts, policies, history/replay, assertions, CLI, and logging setup. Several defects break normal usage (transactions defined in `__main__`, assertions under `python -O`, sensitive data leaks, corrupted history/replay, async state overwrites) and are currently untested because the existing unit suite passes.

This change fixes all audited issues in dependency and criticality order so the framework is reliable, safe, and consistent before further 0.0.26 work.

## What Changes

- **Execution reliability**: allow transactions defined in `__main__` or other non-importable modules to execute while recording them as non-replayable; fix context-manager exit reporting, mutable class defaults, `RollbackResult` serialization, and execution-history status/skip recording.
- **Contracts**: run `ensures` once after a successful transaction instead of inside the retry loop; **BREAKING** raise the existing `ContractError` hierarchy (`PreconditionError`/`PosconditionError`) wrapping contract failures; preserve documented parameter validation behavior.
- **Policies**: use explicit `None` precedence for all policy fields, apply application `dry_run=False` overrides, validate exception tuples with warnings, reject booleans for integer fields, and eliminate stale per-transaction `_dry_run`/`_disable` state; fix `continue_on_exceptions` chaining/history and `abort_on_exceptions` failure bookkeeping/rollback.
- **History and replay**: avoid mutating caller history, reconstruct `TransactionPolicy` from JSON, make history loading distinguish paths from JSON, document replay as a trust boundary, validate CLI input, align CLI resume defaults with the API, and support parameter overrides from the CLI.
- **Sensitive data protection**: recursively mask sensitive keys (`secret`, `password`, `mask`, `token`, `api_key`) in history and logs, sanitize exception text, and apply the same masking rules to sync and async paths.
- **Assertions**: replace `assert` statements with explicit `AssertionError` raises so validation works under `python -O`; fix `HasKeyValue`/`HasSubset`; skip assertions during application/transaction dry runs; port assertion classes to async.
- **Async execution**: isolate metadata per queued transaction, fix dry-run result and `disable`/`dry_run` policy handling, fix error logging, clean up pending coroutines on failure, and add `given`/`execute`/`expects`; defer async contracts, undo, history/replay, and full retry/rollback policies with documented gaps.
- **Logging**: **BREAKING** remove import-time `logging.basicConfig(force=True)` and global `disable(INFO)`; provide an explicit opt-in logging configuration helper and let host applications own logging configuration.
- **Documentation and cleanup**: fix typos, type annotations, dead code, mutable defaults, docs/API drift, packaging metadata, and add regression tests for every fixed behavior.

## Capabilities

### New Capabilities

- `transaction-execution`: sync transaction lifecycle behavior, including `__main__` usability, rollback results, undo bookkeeping, context-manager exit reporting, and mutable-default isolation.
- `transaction-policies`: policy precedence and validation, retry/continue/abort/rollback behavior, and per-transaction dry-run/disable state.
- `transaction-contracts`: precondition/postcondition ordering, dedicated contract errors, parameter handling, and retry/rollback interaction.
- `execution-history-and-replay`: execution history recording/serialization, safe replay API semantics, trust-boundary documentation, and CLI replay behavior.
- `sensitive-data-protection`: recursive masking and exception/log sanitization across sync and async execution.
- `assertions`: validation behavior under optimized Python, assertion edge cases, dry-run suppression, and async assertion parity.
- `asynchronous-application`: async execution correctness, per-transaction state isolation, dry-run/disable policy handling, coroutine cleanup, fluent aliases, and documented parity boundaries.
- `framework-logging`: import-time logging side effects and explicit opt-in logging configuration.

### Modified Capabilities

None. The project has no existing OpenSpec capability specs.

## Impact

Affected code: `guara/transaction.py`, `guara/asynchronous/transaction.py`, `guara/policy.py`, `guara/abstract_transaction.py`, `guara/asynchronous/abstract_transaction.py`, `guara/it.py`, `guara/asynchronous/it.py`, `guara/assertion.py`, `guara/asynchronous/assertion.py`, `guara/__init__.py`, `guara/cli/main.py`, `guara/cli/commands/replay.py`, packaging metadata, tests, and documentation. No new runtime dependencies; Python >= 3.8 compatibility is preserved. Public module/class/method names remain stable except for the deliberate behavior changes marked **BREAKING** above.
