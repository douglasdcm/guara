# Design

## Context

See `proposal.md` for motivation and the eight capability specs for required behavior. Current constraints from the repository and interview:

- Python `>= 3.8` must remain supported; existing modules already use `from __future__ import annotations`.
- Public module/class/method names stay stable. Behavior changes are limited to verified defects, except the approved dedicated contract exceptions and removal of import-time logging configuration.
- Unit suite currently has 157 passing tests; fixes are expected to change or strengthen tests where existing tests weakly assert behavior.
- Sync and async implementations should share behavior through small helpers where the behavior is identical (masking, policy resolution, assertion predicates) without forcing full async parity for deferred features.

## Goals / Non-Goals

**Goals:**

- Fix every audited P0–P3 defect in dependency order with regression tests and documentation updates.
- Centralize sensitive-data masking and exception sanitization for sync and async execution.
- Make execution history and replay deterministic, non-mutating for caller input, and correctly serialized.
- Keep Python 3.8 compatibility and zero new runtime dependencies.

**Non-Goals:**

- Full async parity for contracts, undo, execution history/replay, and retry/continue/abort/rollback/pacing policies (documented as unsupported).
- Adding automatic undo on context manager exit.
- Reworking the overall Application/Transaction architecture or introducing new execution engines beyond the fixes listed.

## Decisions

### Module resolution and `__main__`

- `_get_module_path` becomes a safe resolver returning the module name and whether it is importable, rather than raising for unimportable modules.
- If the module is `__main__` or `find_spec` fails/returns `None`, record the class's `__module__` value, set `replayable=False`, and log a warning. The transaction executes normally.
- Alternatives considered: aborting as today (breaks scripts/REPL) or storing filesystem paths (fragile, previously rejected). Marking non-replayable preserves execution and protects replay.

### Contract execution and errors

- Raise existing `PreconditionError` / `PosconditionError` (subclasses of `ContractError`) with the original exception as `__cause__` when contract `do()` fails.
- Validate contract kwargs with `inspect.signature(contract.do).bind(**kwargs)` before executing the contract so signature mismatches remain `TypeError`.
- Replace nested contract `Application` creation with an internal contract execution helper or at minimum pass `log_init=False`; contract execution must not emit extra application-init logs. Contract failures record failure on the parent transaction history and do not execute the main `do()` for `requires`.
- Restructure `at()` so retries cover only `transaction.do()`. After `do()` succeeds, run all `ensures` once outside the retry loop. Only after all pass: append to `_undo_stack`, mark history succeeded, log success. On `ensures` failure: mark history failed, trigger `transaction.undo()` directly when `rollback_on_failure` is enabled, do not append to undo stack, and raise `PosconditionError`.
- Avoid duplicating arguments/logic between sync and async where helpers exist; async contracts remain deferred.

### Policy resolution and validation

- Shared helper resolves each field as: transaction value if not `None` → application value if not `None` → module/global default. This fixes empty tuples and explicit `False` overrides.
- Effective `dry_run`/`disable` are recomputed on every `at()` call and stored on the current Application instance for that execution only, so chained assertions/undo see the current transaction's state.
- `continue_on_exceptions`: return `self`, log warning, mark transaction history failed with original exception details and `finished_at`, do not retry, do not auto-rollback.
- `abort_on_exceptions`: log error, mark transaction/application history failed, apply `rollback_on_failure` if enabled, then re-raise original exception.
- Policy validators log warnings in all failure paths (including `TypeError` while instantiating exception classes) and reject `bool` for integer fields using `isinstance(value, int) and not isinstance(value, bool)`.
- Disabled and dry-run branches create/start the history entry first and call `skip()` before returning (dry-run still sets/raises `return_on_dry_run`).

### Sensitive data and masking

- Add a small shared module (for example `guara/masking.py`) with:
  - `SENSITIVE_KEY_PARTS = ("secret", "password", "mask", "token", "api_key")`
  - recursive masking for dicts/lists/tuples with case-insensitive substring key matching;
  - safe representation of non-JSON values that sanitizes `key=value` / `key: value` assignments matching sensitive key names;
  - collection of sensitive literal values and redaction of those values (and key-assignment patterns) from exception messages.
- Apply masking copies before logging/storing; never mutate kwargs passed to `do()`.
- `TransactionExecution.fail()` stores sanitized exception message. Verbose/error logs use the same helper. Async execution uses the same helper and per-transaction metadata.

### History and replay

- `TransactionExecution.from_dict()` converts a dict `policy` into `TransactionPolicy` by filtering to known dataclass fields; missing/invalid policy falls back to `TransactionPolicy()`.
- `ExecutionHistory.load()` checks type/prefix first: `Path` or string starting with `{`/`[` is treated as JSON (string) or file (Path); other strings are treated as file paths, raising `FileNotFoundError` when missing. Existing files read and parse; malformed JSON raises `JSONDecodeError`; malformed structure raises `ReplayError`.
- `replay()` operates on a local copy of the transaction list always; never reassigns `execution_history.transactions`. Filtering by `transaction_id` uses the local list.
- Replay stays a trusted-input operation, documented explicitly. CLI validates file/overrides inputs and prints a stderr warning before replay.
- CLI `replay` requires `--file`; add `--no-resume` alongside `--resume` with default `resume=True` matching API; add `-o/--parameter-overrides PATH` reading a JSON mapping matching `parameter_overrides`. CLI validation errors use parser errors (no tracebacks) and are testable via `create_parser()`/`main()`.

### Assertions

- Replace every `assert` in `guara/it.py` with explicit `if not condition: raise AssertionError(message)`. Add an `__name__` property only if needed? Keep public behavior.
- `HasKeyValue`: iterate every pair in `expected`; require exact key membership and `actual[key] == value`; fail with existing message.
- `HasSubset`: iterate expected items and check equality-based membership in actual without constructing sets, supporting unhashable values; order/duplicates ignored.
- Application `asserts`/`expects`/`then` skip validation when current effective `disable` or `dry_run` is true. Global `GUARA_DRY_RUN` still handled in `IAssertion.validates` for standalone use.
- Async assertion classes delegate to the same sync predicate implementations (or shared helper functions) and extract `actual.result`, ensuring catalog parity and no duplicate logic.

### Async Application

- `_coroutines` entries become structured records containing kind, coroutine, transaction instance/name, raw kwargs, masked kwargs, and assertion metadata. `at()` appends metadata per call; `perform()` iterates and logs/masks per record rather than relying on single `self._kwargs`/`self._transaction_name`/`self._transaction` fields.
- Add optional `execution_policy: ApplicationPolicy | None = None` to async `Application.__init__` while preserving `disable`/`dry_run` constructor args. Map legacy truthy args into an application policy; resolve transaction policy → application policy → desired defaults/global using the shared precedence helper. Support `return_on_dry_run` and `disable`/`dry_run`.
- Read async `AbstractTransaction.return_on_dry_run` as a fallback when policy `return_on_dry_run` is `None` (preserves existing attribute).
- Add `given`, `execute`, `expects` aliases; make `asserts`/`expects`/`then` `expected: Any = None`.
- `perform()` wraps iteration in `try/finally`, closes any unawaited remaining coroutines (`coroutine.close()`), and clears the queue. Failure logging uses a single `LOGGER.error(result_details)` at ERROR with sanitized details; success logs at INFO.
- Document deferred async features in async docs.

### Logging configuration

- Remove `basicConfig(force=True)` and global `disable(INFO)` from `guara/__init__.py`. Importing Guará only obtains loggers; no root configuration or disable calls.
- Expose `guara.configure_logging(level: int = INFO, force: bool = False)` that applies Guará's default format (`%(asctime)s.%(msecs)03d %(levelname)s %(message)s`, datefmt `%Y-%m-%d %H:%M:%S`) only when explicitly called. If `GUARA_DISABLE_LOGS` is true, disable only the `guara` logger.
- Update docs to instruct hosts to configure logging themselves or call `guara.configure_logging()`.

### Transaction definition defaults and cleanup

- In sync and async `AbstractTransaction.__init__`, create per-instance copies: copy `requires`/`ensures` lists (default immutable empty tuple/list as appropriate) and copy `execution_policy` (`copy.copy` or dataclass replace) while preserving subclass class-level assignments.
- Fix `Application.__init__` `self._report_on_exit = report_on_exit`; correct context-manager exit message/docstring; `__exit__` returns `None` with accurate annotation.
- Remove unused `transaction_info` parameter/internal return values, fix typo messages and disabled log to use transaction name, correct `-> property` annotations to `-> str`, async `get_transaction` return annotation, `TransactionExecution.succeed` optional result signature, remove stale setuptools packaging config.

## Risks / Trade-offs

- **[Dedicated contract errors break callers catching original contract exceptions]** → Wrap with `__cause__`, document the hierarchy and migration (catch `ContractError` or original via `__cause__`), and update existing contract tests/docs.
- **[Removing import-time logging may silence Guará logs for existing apps]** → Document `guara.configure_logging()` prominently and keep default format available through it; update examples/docs/tests.
- **[Async restructuring touches private queue metadata and policy arguments]** → Preserve existing constructor args/public methods, add tests for legacy `disable`/`dry_run`, multi-transaction logging/masking, failure cleanup, and dry-run results.
- **[Masking key substring matching can over-mask benign keys]** → Document the five sensitive substrings and keep `SECRET_DEFAULT_VALUE` behavior consistent; tests cover both masked and untouched keys.
- **[CLI `--resume` default changes]** → Add `--no-resume` escape hatch, document the CLI/API alignment, and test both paths.
- **[Python 3.8 compatibility with new helpers]** → Use `from __future__ import annotations`, avoid `BooleanOptionalAction` and newer typing/runtime APIs, verify with Python 3.8 unit suite (and any configured tox envs where available).
- **[Large single change increases review/regression risk]** → Keep tasks grouped by capability/dependency order, add focused regression tests in each group, and avoid unrelated rewrites.

## Migration Plan

1. Land the change with tests and docs updated; no data migration is required. Existing history JSON remains readable, and policy dictionaries now deserialize to `TransactionPolicy`.
2. Release notes must call out: contract violations now raise `ContractError` subclasses, importing `guara` no longer configures logging (use `guara.configure_logging()` if needed), CLI replay defaults to resume semantics consistent with the API with `--no-resume` available, and `--file` is required.
3. Rollback is a normal revert of the change; no persistent schema version bump is needed.
