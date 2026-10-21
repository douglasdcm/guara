# 10. Code Style

Follow the style already established in the repository.

Prefer:

* explicit code;
* descriptive names;
* type annotations;
* small focused methods;
* single responsibility;
* clear control flow;
* standard Python idioms;
* existing project abstractions.

Avoid:

* unnecessary abstractions;
* deeply nested conditionals;
* clever one-liners;
* premature optimization;
* hidden side effects;
* duplicated logic;
* broad exception handling;
* unnecessary metaprogramming.

Do not change formatting conventions globally as part of a functional change.

# 11. Naming Conventions

Use standard Python naming conventions.

### Classes

Use PascalCase:

```python
class AbstractTransaction: ...
```

### Functions and methods

Use snake_case:

```python
def validate_transaction(): ...
```

### Variables

Use descriptive snake_case names:

```python
transaction_class
execution_history
retry_count
```

Avoid cryptic names unless they are conventional and local in scope.

### Private members

Use a leading underscore:

```python
self._driver
```

Do not expose an internal implementation detail as public API without a reason.

# 12. Type Annotations

Use type annotations consistently.

Prefer precise types when they improve understanding.

For example:

```python
def process(value: str) -> bool: ...
```

Avoid adding meaningless annotations merely to increase annotation coverage.

When the framework intentionally accepts arbitrary external dependencies, `Any` may be appropriate.

For example, the Transaction driver is intentionally generic.

Do not replace meaningful generic abstractions with artificial concrete types.

# 13. Docstrings

Public classes, methods, and functions should have useful docstrings when appropriate.

Docstrings should describe:

* purpose;
* important parameters;
* return value;
* exceptions when relevant;
* behavior that is not obvious from the implementation.

Do not write docstrings that merely repeat the function name.

Prefer:

```python
def act(...):
    """
    Executes the transaction while respecting dry-run configuration.
    """
```

over:

```python
def act(...):
    """Acts."""
```

Docstrings must be written in English.

# 14. Comments

Comments should explain **why**, not merely **what**.

Prefer:

```python
# Preserve the original parameters because execution history must
# contain masked values without modifying the actual transaction input.
```

over:

```python
# Mask parameters.
```

Do not add comments that become incorrect if the implementation changes.

Remove obsolete comments when modifying the affected code.

# 15. Formatting

Follow the formatting configuration already defined by the repository.

Before introducing a formatting tool or changing formatting rules, inspect:

```text
pyproject.toml
tox.ini
pytest.ini
```

Do not reformat unrelated files.

A functional change should not produce a large formatting-only diff.

If formatting is required, restrict it to the modified code whenever possible.

# 16. Imports

Keep imports clean and deterministic.

Prefer:

1. standard library;
2. third-party dependencies;
3. Guará/internal imports.

Avoid unused imports.

Avoid wildcard imports:

```python
from module import *
```

unless the existing architecture explicitly requires them.

Do not introduce circular imports to solve local problems.

When a circular dependency appears, reconsider the dependency direction instead of adding import hacks.

# 17. Logging

Use Python's logging infrastructure.

The framework already uses:

```python
from logging import Logger, getLogger
```

and module-level loggers.

Prefer logging over `print()` in framework code.

Do not log sensitive values.

Log messages should:

* be concise;
* provide useful diagnostic information;
* be written in English;
* use the appropriate logging level.

Do not use warnings or errors as normal control flow.

# 18. Exception Handling

Do not silently swallow exceptions.

Avoid:

```python
try:
    ...
except Exception:
    pass
```

unless there is a clearly documented reason.

When catching an exception:

* catch the narrowest meaningful type;
* preserve useful information;
* avoid hiding programming errors;
* maintain the framework's existing exception semantics.

Do not introduce new exception types unless there is a clear architectural need.

Before changing exception behavior, inspect existing tests for expected exceptions.

# 19. Validation

Validation should be deterministic and explicit.

When validating configuration:

1. determine the accepted values;
2. preserve existing defaults;
3. reject invalid values consistently;
4. follow existing logging/error conventions;
5. add tests for valid and invalid cases.

If an invalid value currently results in a reset to `None`, do not silently change that behavior unless the task explicitly requires it.

