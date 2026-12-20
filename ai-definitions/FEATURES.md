# 20. Global State and Environment Variables

Inspect:

```text
guara/constants.py
docs/ENVIRONMENT_VARIABLES.md
tests/unit_test/test_enviroment_variables.py
```

before changing environment-driven behavior.

Avoid introducing new mutable global state.

If global configuration is required, follow the existing configuration mechanism.

Environment variables must:

* have predictable defaults;
* handle invalid values consistently;
* be documented;
* have tests.

Do not duplicate environment-variable parsing throughout the codebase.

# 21. Transaction Base Class

The main Transaction abstraction is:

```text
guara/abstract_transaction.py
```

The current class contains configuration such as:

```python
pacing_time
retries_on_failure
return_on_dry_run
retry_on_exceptions
```

and execution methods such as:

```python
do()
act()
undo()
revert_action()
```

When modifying this class, consider that it is a foundational abstraction.

A small change can affect:

* all Transactions;
* Application execution;
* retries;
* dry-run;
* undo;
* execution history;
* tests;
* asynchronous equivalents.

Always inspect dependent code before changing it.

# 22. `do()` vs `act()`

This distinction is important.

`do()` represents the concrete Transaction implementation.

`act()` represents framework-controlled execution.

Current semantics include dry-run handling in `act()`.

Do not bypass framework-level execution behavior accidentally by replacing:

```python
transaction.act(...)
```

with:

```python
transaction.do(...)
```

unless the change explicitly requires that behavior.

When modifying either method, inspect dry-run tests and Transaction execution tests.

# 23. Dry Run

Dry-run behavior is controlled by:

```python
GUARA_DRY_RUN
```

Current behavior includes:

```text
act()
 |
 +-- dry run
 |     |
 |     +-- Exception -> raise it
 |     +-- other value -> return it
 |
 +-- normal execution -> do()
```

Do not duplicate dry-run logic throughout Transactions.

Framework-wide behavior belongs in the framework execution layer.

# 24. Retry and Pacing

Retry behavior is cross-cutting framework behavior.

When modifying:

```text
pacing_time
retries_on_failure
retry_on_exceptions
```

inspect:

```text
tests/unit_test/test_transaction_policy_pacing_time.py
tests/unit_test/test_transaction_policy_retries_on_faliure.py
tests/unit_test/test_transaction_policy_retry_on_exceptions.py
tests/unit_test/test_application_policy_retry_on_exceptions.py
```

Test:

* valid configuration;
* invalid configuration;
* boundary values;
* exception filtering;
* number of retries;
* final failure;
* pacing behavior;
* interaction with dry-run when applicable.

Do not test only the happy path.

# 25. Undo and Reversion

When modifying:

```python
undo()
revert_action()
```

inspect:

```text
tests/unit_test/test_undo.py
docs/UNDO.md
```

Preserve the distinction between:

```text
action
reversal request
dry-run behavior
```

Do not assume every Transaction is reversible.

Do not invent automatic rollback semantics.

# 26. Execution History and Serialization

Execution history is a compatibility-sensitive area.

When changing history-related code, inspect:

```text
tests/unit_test/test_application_history_dump.py
```

and all code involved in:

* history creation;
* serialization;
* masking;
* replay;
* persistence;
* Transaction identification.

Sensitive values must not be persisted or logged accidentally.

If a Transaction class needs to be identified for replay, use a stable fully qualified module path where required:

```text
package.module.ClassName
```

Do not assume a class name alone is sufficient.

# 27. Replay

Replay is implemented under:

```text
guara/cli/commands/replay.py
```

Although replay is exposed through the CLI, its behavior depends on framework execution information.

When changing:

* Transaction identification;
* execution history;
* parameter serialization;
* module paths;
* import behavior;

inspect replay behavior.

Do not fix replay by introducing special cases that violate the framework's general model.

# 28. CLI Boundaries

The CLI is an adapter.

Core framework logic should remain outside:

```text
guara/cli/
```

CLI code should primarily:

1. parse input;
2. call framework APIs;
3. format results;
4. return appropriate exit status.

Do not duplicate Application or Transaction behavior inside CLI commands.
