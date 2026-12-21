# What's New
## 0.0.26

Add link to IDD book.

## 0.0.26rc5

### Framework Reliability Fixes

This release focuses on correctness and backward-compatible fixes across
transaction execution, assertions, sensitive data handling, contracts,
policies, history/replay, asynchronous execution, and logging.

### Contracts

* Contract failures now raise `PreconditionError` (for `requires`) and
  `PosconditionError` (for `ensures`), both subclasses of `ContractError`.
  The original exception is available as `__cause__`.
* Contract arguments are validated against the contract `do()` signature;
  missing or unexpected parameters remain `TypeError`.
* `requires` runs before `do()`; a precondition failure skips `do()` and
  records failed history.
* `ensures` runs once after `do()` succeeds, outside the retry loop. A
  postcondition failure does not retry `do()`, marks history failed, invokes
  rollback when `rollback_on_failure` is enabled, and does not add an undo
  entry.
* History succeeds and undo registration happens only after all postconditions
  pass.

### Logging and environment variables

* Importing `guara` no longer calls `logging.basicConfig(force=True)` or
  disables global logging levels. Host logging configuration is preserved.
* Call `guara.configure_logging(level=logging.INFO, force=False)` to opt in to
  Guará's default format and configure the `guara` logger.
* `GUARA_DISABLE_LOGS` is scoped to the `guara` logger when
  `configure_logging()` is called; unrelated loggers and global logging levels
  remain unaffected.
* `GUARA_DRY_RUN`, `GUARA_RETRIES_ON_FAILURE`, and `GUARA_PACING_TIME` are
  default fallbacks resolved with explicit `None` precedence:
  transaction policy → application policy → environment default → framework
  default. Explicit `False` and empty tuples are honored.

### Sensitive data

* Sensitive parameters are recursively masked in history and logs whenever a
  key contains (case-insensitively) `secret`, `password`, `mask`, `token`, or
  `api_key`. Original values passed to `do()` are unchanged.
* Exception messages and non-serializable representations are sanitized;
  non-serializable entries are marked `replayable=False`.

### History, replay, and CLI

* `ExecutionHistory.load()` distinguishes JSON strings from file paths,
  reports missing paths with `FileNotFoundError`, preserves `JSONDecodeError`
  for malformed JSON, and raises `ReplayError` for malformed structure.
* Loaded history reconstructs `TransactionPolicy` instances; replay does not
  mutate caller-supplied `ExecutionHistory` objects and validates resolved
  classes are `AbstractTransaction` subclasses.
* Replay is a trusted-input operation: history files can import modules and
  resolve classes named in the file.
* Transactions defined in `__main__` or unimportable modules execute normally
  and are recorded as non-replayable with a warning.
* The replay CLI requires `--file`, defaults to resume behavior with
  `--no-resume` available, supports `--parameter-overrides`, reports input
  errors as CLI argument errors, and warns about trusted input.

### Policies and execution

* Policy validation logs warnings for all invalid exception tuple paths and
  rejects booleans for `retries_on_failure` and `pacing_time`.
* `continue_on_exceptions` returns the `Application` and finalizes failed
  history; `abort_on_exceptions` finalizes history, runs rollback when
  configured, and re-raises.
* Disabled and dry-run transactions record skipped entries with `finished_at`;
  stale dry-run/disable state no longer leaks across transactions.
* `from_dict()` reconstructs serialized policies, `RollbackResult.to_dict()`
  includes `errors`, and `report_on_exit` uses the configured exit message.

### Assertions

* All built-in assertions use explicit failure raises instead of Python
  `assert`, so they still fail under `python -O`.
* Chained assertions are skipped for dry-run and disabled transactions.
* `HasKeyValue` requires exact keys and supports non-string values;
  `HasSubset` uses equality-based membership and supports unhashable values.
* `guara.asynchronous.it` provides the full synchronous assertion catalog,
  delegating to shared predicate behavior via `actual.result`.

### Asynchronous execution

* Supported: core fluent aliases (`given`, `execute`, `expects`), optional
  `expected` defaults, full assertion catalog, dry-run/disable/return-on-dry-run
  policy handling, per-transaction logging/masking, and coroutine cleanup on
  failure.
* Not supported (deferred): contracts, undo, execution history/replay, and full
  retry/continue/abort/rollback/pacing policy behavior.

- Integrate Bakery example with LLM
- Add examples of Beautiful Soup 
## 0.0.26rc4
* Fix issues in undo logic
* convert Application to context manager
* Improve _execute_contract method
* Refactor _get_module_path to fix issue:
* _get_module_path fragility: This function relies on sys.path and inspect.getfile. If the project is packaged or run in certain
   virtual environments, this can return incorrect paths or fail to resolve the module, breaking the replay functionality.
* Remove self._transaction state from Application
* Reduce log verbosity
* Fix issues
* _serialize_value exception handling: The try-except block around json.dumps is a performance bottleneck if called frequently. It is
   better to check for common types (int, str, dict, list) before falling back to repr().
* Remove unnecessary 'act' method from sync/AbstractTransaction
* Add tests to hide sensitive data

## 0.0.26rc3
In this release the `requires` contracts raise exception when receives undefined parameters.
Tip: Add `**kwargs` to `do` method to allow an arbitrary number of parameters. Example:
```python
class ProductNotNone(AbstractTransaction):
    def do(self, product=None, **kwargs):
        for k, v in kwargs.items():
            assert v is not None
```
The `ensures` contracts now validate the output of the main transaction. In the following example the contract `ProductIsNotNone` ensures the result of `CreateProduct` is not `None`:
```python
class ProductIsNotNone(AbstractTransaction):
    def do(self, **kwargs):
        for v in kwargs.values():
            assert v is not None


class CreateProduct(AbstractTransaction):
    ensures: ClassVar = [ProductIsNotNone]

    def do(self, name):
        return DB.create.product(name)
```

## 0.0.26rc2
This release improves the validation of transaction contracts (`requires` and `ensures`) to allow users to return truthy values in positive paths and falsy values in negative paths.

```python
class MyContract(AbstractTransaction):
    def do(self, param):
        return object() if param > 10 else None


class MainTransaction(AbstractTransaction):
    requires = [MyContract]

    def do(self, param): ...
```

If the contract is violated then a `ContractError` exception is raised.


## 0.0.25

This release introduces a major evolution of Guará's execution model, with new capabilities for **transaction control, execution policies, contracts, dry runs, execution history, replay, and application-level orchestration**.

The main goal is to make Guará Transactions more expressive and reliable for production application workflows while keeping execution behavior declarative and centralized.

### Transaction Execution Policies

Transaction execution behavior can now be configured through an `TransactionPolicy`.

Instead of scattering execution parameters across transaction definitions, policies provide a centralized way to configure concerns such as:

* Retry behavior
* Retryable exceptions
* Pacing between executions
* Dry-run behavior
* Other execution-related policies

This makes execution behavior explicit while keeping the Transaction implementation focused on its actual intent.

```python
class CreateProduct(AbstractTransaction):
    execution_policy = TransactionPolicy(
        pacing_time=1,
        retries_on_failure=3,
    )

    def do(self, name, price): ...
```

Application-level policies are also supported, allowing execution behavior to be configured at the orchestration level.

### Dry Run

Transactions and Applications now support **dry-run execution**.

A dry run allows a workflow to be executed without performing its actual side effects. This is useful for validating execution flows, inspecting what would happen, and safely evaluating application operations.

Dry-run behavior can be controlled through execution policy, including whether a transaction should return its normal result during a dry run.

### Transaction Contracts

Transactions now support declarative contracts through `requires` and `ensures`.

#### Requires

`requires` defines conditions that must be satisfied before a Transaction executes.

```python
class CreateProduct(AbstractTransaction):
    requires = [
        ProductDataIsValid,
        UserIsAuthorized,
    ]
```

#### Ensures

`ensures` defines conditions that must be satisfied after the Transaction completes.

```python
class CreateProduct(AbstractTransaction):
    ensures = [
        ProductWasCreated,
        StockWasInitialized,
    ]
```

This separates the **contract of a Transaction** from its implementation.

The previous precondition and postcondition mechanisms were removed in favor of this more explicit contract model.

### Contract Scope

Contracts are declared on transaction classes through `requires` and
`ensures`; there is no separate application-level contract API. This keeps
constraints attached to the transaction operations they guard while the
`Application` remains responsible for orchestration.

### Transaction Enable / Disable

Transactions can now be disabled.

This allows an application to retain a Transaction in its workflow definition while preventing its execution when required.

This capability can be useful for:

* Feature switches
* Optional workflow steps
* Operational controls
* Temporarily disabling integrations
* Environment-specific behavior

### Improved Retry and Execution Control

Transaction execution now provides more control over failures and retries.

The execution model supports:

* Configurable retry behavior
* Restricted exception handling
* Pacing between attempts
* Application-level execution policies
* Transaction-level execution policies

This allows retry behavior to be treated as an execution concern rather than being embedded directly into business logic.

### Execution History and Dump

Guará now provides improved execution-history capabilities.

Execution history can be dumped and inspected, including support for filtering executions by transaction ID.

This provides a persistent representation of what was executed and makes execution information useful beyond the lifetime of the current Application instance.

### Replay Execution

Dumped execution history can now be replayed.

Replay reconstructs the execution flow from the stored history, making it possible to reproduce previous executions.

The replay functionality was also extended to support:

* Transaction selection by ID
* Resuming execution
* Driver injection through the replay command

This is particularly useful for operational troubleshooting and reproducing application workflows.

### Resume Replay

Replay can now resume an execution from a specific point in the recorded workflow.

Instead of replaying an entire execution history, applications can continue from the selected transaction.

This provides a foundation for recovering and continuing interrupted workflows.

### Driver Injection During Replay

The replay command can now receive a driver and provide it to the `Application`.

This makes replay useful for workflows that depend on external infrastructure or technical drivers rather than only pure Python Transactions.

### Application Improvements

The `Application` abstraction received several improvements:

* Application names
* Application-level execution policies
* Application enable/disable behavior
* Application-level dry runs
* Restricted exception handling
* Improved lifecycle logging
* Improved execution logging

These changes strengthen the role of `Application` as the orchestration boundary for Guará workflows.

### Async Dry Run

Dry-run support was also extended to asynchronous execution.

This keeps the execution model consistent between synchronous and asynchronous workflows.

### Improved Logging

Logging was significantly improved throughout the framework.

Changes include:

* Structured JSON logging
* Improved Application lifecycle logs
* Improved transaction execution logs
* Better error information
* More consistent logging behavior

These improvements make Guará execution easier to observe in production environments.

### Code Quality and Documentation

The release also includes several internal improvements:

* Improved documentation and docstrings
* Improved readability of `transaction.py`
* Ruff formatting and linting
* Removal of deprecated `setup.py` files
* Environment variables centralized in constants
* Improved test coverage
* Additional tests for execution policies, retries, pacing, dump/replay, and new transaction features
* Cleanup of example and test structures

### Architectural Direction

These changes continue Guará's evolution from a framework primarily focused on test automation toward a more general **application orchestration framework**.

The central model is becoming:

```text
Application
    │
    ├── Execution Policy
    │
    ├── Contract
    │
    └── Transaction
            │
            ├── Policy
            ├── Requires
            ├── Implementation
            └── Ensures
```

This allows application workflows to express **intent**, while execution policies, contracts, history, replay, and infrastructure remain separate concerns.

### Summary

The most important additions in this release are:

* **TransactionPolicy** for centralized execution behavior
* **Dry-run execution** for Applications and Transactions
* **`requires` / `ensures` contracts**
* **Transaction enable/disable**
* **Retry and pacing controls**
* **Execution history dumping**
* **Transaction ID filtering**
* **Execution replay**
* **Replay resume**
* **Driver injection during replay**
* **Application-level policies and contracts**
* **Async dry-run support**
* **Improved structured logging**
* **Expanded automated test coverage**

Together, these features provide a stronger foundation for building **observable, controllable, replayable, and contract-driven application workflows with Guará**.
