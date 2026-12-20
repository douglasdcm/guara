# Tasks

## 1. Transaction Execution Core

- [x] 1.1 Change module resolution in `guara/transaction.py` so `__main__` and unimportable transaction modules execute, record `replayable=False`, and log a warning instead of raising before `do()`; verify with a subprocess or `__main__`-style regression test that the transaction result is returned and history marks it non-replayable.
- [x] 1.2 Include `errors` in `RollbackResult.to_dict()` and verify `Application.undo()` returns failed transaction names and sanitized error descriptions.
- [x] 1.3 Fix `Application.__init__` to use `report_on_exit`, log that message in `__exit__`, return a falsey value from `__exit__`, and update/strengthen `tests/unit_test/test_application_enter_and_exit.py` to assert the custom exit message and exception propagation.
- [x] 1.4 Give each sync and async `AbstractTransaction` instance isolated `requires`, `ensures`, and `execution_policy` state while preserving class-level assignment behavior; add tests that mutate one instance and verify another is unaffected.
- [x] 1.5 Reorder transaction setup so history entries are created/started before dry-run/disable branches, call `skip()` for disabled/dry-run transactions, and finalize terminal status/`finished_at` for every execution path; verify skipped history entries and no stuck `running` status with unit tests.
- [x] 1.6 Update `docs/RECORD_AND_PLAY.md` to document non-replayable history for `__main__`/unimportable transactions and verify the documented behavior matches tests.

## 2. Assertions

- [x] 2.1 Replace every bare `assert` in `guara/it.py` with explicit `if not ...: raise AssertionError(...)` logic while preserving failure messages; add a `python -O` subprocess regression test proving a failing assertion raises `AssertionError`.
- [x] 2.2 Fix `HasKeyValue` to require all expected key-value pairs with exact key matching and equality for non-string values, and fix `HasSubset` to support unhashable values using equality-based membership; verify with unit tests for matching, missing, differing, and unhashable cases.
- [x] 2.3 Skip chained assertions when current effective `dry_run` or `disable` is true in sync and async Applications, while retaining global `GUARA_DRY_RUN` handling in `IAssertion.validates`; verify dry-run chain tests pass and normal transactions still fail assertions.
- [x] 2.4 Port the full synchronous assertion catalog to `guara/asynchronous/it.py` by delegating to shared or sync predicate logic using `actual.result` and explicit raises; add param or catalog tests proving every sync assertion has an equivalent async counterpart.
- [x] 2.5 Update assertion documentation to describe optimized-Python behavior, dry-run assertion suppression, and `HasKeyValue`/`HasSubset` semantics; verify docs match the tests added in this group.

## 3. Sensitive Data Protection

- [x] 3.1 Add shared masking helpers (for example `guara/masking.py`) for recursive `secret`/`password`/`mask`/`token`/`api_key` key masking, safe sanitization of non-serializable representations, and exception-message redaction; add unit tests for nested containers, non-string values, object repr, and original kwargs immutability.
- [x] 3.2 Wire sync history parameter serialization, verbose result logs, exception history messages, and failure logs in `guara/transaction.py` to the shared masking/sanitization helpers; verify with tests that sensitive values never appear in history or caplog while `do()` receives the originals.
- [x] 3.3 Update security/logging documentation to list the masked key substrings, recursive behavior, exception sanitization, and non-replayable handling of non-serializable values; verify documented examples match tests.

## 4. Transaction Contracts

- [x] 4.1 Make `requires` and `ensures` failures raise `PreconditionError` and `PosconditionError` subclasses of `ContractError` with original exceptions as `__cause__`, while signature-binding errors remain `TypeError`; update `tests/unit_test/test_transaction_contract.py` and verify precondition/postcondition error causes.
- [x] 4.2 Ensure contract evaluation emits no extra application-init log and shares the parent context/arguments; verify `caplog` tests show no duplicate init message and contract kwargs tests still pass.
- [x] 4.3 Restructure `Application.at()` so `requires` failures record history failure without calling `do()`, and `ensures` runs once after a successful `do()` outside the retry loop; verify postcondition failure does not retry `do()`, does not add an undo entry, marks history failed, and triggers rollback when configured.
- [x] 4.4 Mark transaction history succeeded only after all `ensures` pass and append to the undo stack only after postconditions succeed; verify success/undo behavior with tests.
- [x] 4.5 Update `docs/CONTRACT.md`, `docs/CONTRACT_QUICK_REF.md`, `docs/WHAT_IS_NEW.md`, and architecture docs to document contract error hierarchy, execution order, no-retry postcondition semantics, and rollback behavior; verify documented examples match tests.

## 5. Execution Policies

- [x] 5.1 Implement shared explicit-`None` policy precedence (transaction → application → global/default) in sync `Application.at()` for dry_run, disable, retries, pacing, rollback, retry/continue/abort exception tuples; add tests for empty retry tuple, `ApplicationPolicy(dry_run=False)` overriding `GUARA_DRY_RUN`, and transaction policy overriding application policy.
- [x] 5.2 Fix `continue_on_exceptions` to return `Application` for chaining and finalize transaction history with a terminal status, and fix `abort_on_exceptions` to finalize history failure and invoke rollback when configured before re-raising; verify with tests for chaining, history status, rollback call, and propagated exception.
- [x] 5.3 Eliminate stale `_dry_run`/`_disable` state across transactions by recomputing effective state per `at()` call; verify tests executing dry-run/disabled transactions followed by normal transactions exercise `do`, assertions, and undo correctly.
- [x] 5.4 Ensure disabled and dry-run transactions follow policy rules (skip history, configured `return_on_dry_run` result/exception); verify with tests for disabled skip and dry-run return/raise paths.
- [x] 5.5 Fix policy validation in `guara/policy.py` so invalid exception tuples log warnings for all failure paths and booleans are rejected for `retries_on_failure` and `pacing_time`; add caplog tests for warnings and reset-to-`None` behavior.
- [x] 5.6 Update `docs/POLICIES.md` and `docs/POLICIES_QUICK_REF.md` to use valid API names (`execution_policy`, `TransactionPolicy`, `retries_on_failure`, `disable`) and remove unsupported per-call dry-run examples; verify every example matches implemented signatures.

## 6. Execution History and Replay

- [x] 6.1 Reconstruct `TransactionPolicy` from serialized history dictionaries in `TransactionExecution.from_dict()`, filtering known fields and defaulting when missing; verify dump/load round-trip yields a `TransactionPolicy` instance with matching values.
- [x] 6.2 Make `Application.replay()` operate on a local copy of transactions so caller-supplied `ExecutionHistory` is never mutated for any `transaction_id`/`resume` combination; add regression test asserting caller transaction count remains unchanged.
- [x] 6.3 Fix `ExecutionHistory.load()` to distinguish JSON strings (including long payloads) from file paths, raise `FileNotFoundError` for missing paths, preserve `JSONDecodeError` for malformed JSON, reject malformed structure with `ReplayError`; add tests for long JSON, missing path, existing file, malformed JSON, and malformed structure.
- [x] 6.4 Validate replay source and resolved transaction classes (including non-class or non-`AbstractTransaction` entries) with `ReplayError`, and document replay files as trusted input; verify invalid source tests fail before execution.
- [x] 6.5 Update CLI replay arguments in `guara/cli/main.py` and `guara/cli/commands/replay.py`: make `--file` required with clean validation errors for missing/unreadable files, add `--no-resume` while defaulting resume to API-consistent `True`, add JSON `--parameter-overrides` support, and emit a trusted-input warning; add CLI tests with temp history/override files and update `docs/CLI.md`, `docs/RECORD_AND_PLAY.md`, and `docs/RECORD_QUICK_REF.md`.

## 7. Asynchronous Application

- [x] 7.1 Refactor async `Application` queue records to store per-transaction name, kwargs, masked kwargs, policy, and coroutine metadata; fix logging and masking for multi-transaction chains without mutating stored kwargs; verify with tests asserting each transaction logs its own masked parameters.
- [x] 7.2 Add optional `execution_policy: ApplicationPolicy | None` support to async `Application` while preserving legacy `disable`/`dry_run` args, resolve `dry_run`/`disable`/`return_on_dry_run` with explicit precedence, and read async `AbstractTransaction.return_on_dry_run` as fallback; add tests for dry-run result, dry-run exception, disabled skip, and transaction override of application dry-run.
- [x] 7.3 Fix async transaction/assertion error logging to emit one sanitized ERROR record with transaction metadata and no nested `LOGGER.error(...)` artifact; verify with caplog tests at ERROR level and sanitized exception text.
- [x] 7.4 Make async `perform()` clear and close remaining queued coroutines in a `finally` block on failure; add tests proving the queue is empty after failure, remaining coroutine is closed, and a later `perform()` does not rerun stale work.
- [x] 7.5 Add async `given`, `execute`, and `expects` aliases and optional `expected: Any = None` defaults for assertion methods; add tests for alias chaining and omitted expected arguments.
- [x] 7.6 Update async documentation to list supported features (aliases, dry-run/disable, assertions) and explicitly documented unsupported features (contracts, undo, history/replay, full retry/continue/abort/rollback/pacing policies); verify documentation matches async tests and code surface.

## 8. Framework Logging

- [x] 8.1 Remove import-time `logging.basicConfig(force=True)` and global `logging.disable()` from `guara/__init__.py`, add explicit `guara.configure_logging(level=INFO, force=False)` that configures Guará's default format/level only when called and scopes `GUARA_DISABLE_LOGS` to the `guara` logger; add subprocess tests proving host root handlers/levels survive import and configure behavior works.
- [x] 8.2 Update logging and environment documentation (`docs/LOGS.md`, `docs/ENVIRONMENT_VARIABLES.md`, relevant README/quick-start docs) to describe opt-in `configure_logging()` and scoped `GUARA_DISABLE_LOGS`; verify docs no longer claim import-time logging configuration.

## 9. Cleanup, Documentation Drift, and Packaging

- [x] 9.1 Fix source typos and misleading messages (`"Applicatioin"` → `"Application"`, `"succeded"` → `"succeeded"`, `"parameteres"` → `"parameters"`, `"implmentation"` → `"implementation"`, `"pre-conditon"`/`"pos-conditon"`, disabled log printing transaction object instead of name); verify with `rg` the old strings are absent from `guara/` and unit tests still pass.
- [x] 9.2 Correct annotations and dead code (`__name__` property annotations returning `str`, `Application.__exit__` return annotation, optional exception annotation, async `get_transaction` return annotation, `TransactionExecution.succeed` optional result argument, unused `transaction_info` parameter, unused contract helper return); verify with `venv/bin/python -m compileall guara` and targeted tests.
- [x] 9.3 Remove stale `[tool.setuptools.packages.find]` from `pyproject.toml`, align release/feature docs (`docs/WHAT_IS_NEW.md`, `docs/APP_QUICK_REF.md`, `docs/ENVIRONMENT_VARIABLES.md`) with implemented contract errors, async gaps, and environment variables; verify packaging metadata and docs contain no unsupported fields or promises.
- [x] 9.4 Ensure every audited P0–P3 defect has a regression test or explicit verification command (include `__main__`, `python -O`, masking/exception leaks, policy precedence, contract ordering/errors, replay non-mutation/load, CLI validation/options, async multi-transaction logging/cleanup, assertion edge cases, logging import side effects); verify the full unit suite passes.
- [x] 9.5 Run final integration checks: `venv/bin/python -m pytest tests/unit_test -q` and `ruff check guara` (when available), and confirm no generated/temporary files are added to the repository.

## Workflow follow-up

- Archive this change after implementation and review are complete, then verify the archived specs reflect the implemented behavior.
