# 1. Purpose Tools

# 4. Supported Python Version

Before using new Python syntax or standard-library functionality, inspect:

```text
pyproject.toml
```

The declared Python compatibility is authoritative.

Do not introduce syntax, typing features, or APIs that are unavailable in the project's supported Python versions.

Prefer standard-library functionality when it is sufficient.

Do not add a third-party dependency for a small utility that can reasonably be implemented using the existing Python standard library.

# 5. Repository Structure

The main implementation is located under:

```text
guara/
```

Current structure:

```text
guara/
├── __init__.py
├── abstract_transaction.py
├── application.py
├── assertion.py
├── constants.py
├── guara.py
├── it.py
├── masking.py
├── policy.py
├── transaction.py
├── utils.py
│
├── asynchronous/
│   ├── __init__.py
│   ├── abstract_transaction.py
│   ├── application.py
│   ├── assertion.py
│   ├── guara.py
│   ├── it.py
│   └── transaction.py
│
└── cli/
    ├── __init__.py
    ├── main.py
    └── commands/
        ├── __init__.py
        └── replay.py
```

Tests are divided into:

```text
tests/
├── unit_test/
├── integration/
└── performance/
```

Documentation is under:

```text
docs/
```

Do not create new top-level directories or architectural layers without first determining that the existing structure cannot support the requested behavior.

# 6. Main Implementation Areas

Before changing a component, identify its architectural responsibility.

### `abstract_transaction.py`

Defines the fundamental synchronous Transaction abstraction.

### `transaction.py`

Contains Transaction-related concrete framework behavior.

### `application.py`

Contains Application-level orchestration and execution management.

### `assertion.py`

Contains assertion-related framework behavior.

### `constants.py`

Contains framework constants and environment-derived configuration.

### `masking.py`

Contains shared masking and sanitization helpers for sensitive parameters,
execution history, logs, and exception messages.

### `utils.py`

Contains reusable framework utilities.

Do not move unrelated functionality into `utils.py` merely because it is convenient.

### `policy.py`

Contains policy configuration, validation, and precedence resolution for
transactions and applications.

### `guara.py`

Contains framework-level functionality exposed by the Guará package.

### `it.py`

Contains framework constructs related to the test/execution interface.

### `asynchronous/`

Contains asynchronous counterparts of framework components.

### `cli/`

Contains command-line adapters.

CLI code must not become the location for core framework behavior.

# 41. Dependency Management

Before adding a dependency:

1. check whether the standard library already provides the functionality;
2. check whether an existing dependency already provides it;
3. inspect `pyproject.toml`;
4. consider package size and compatibility;
5. consider whether the dependency is appropriate for a framework.

Do not add dependencies casually.

Do not introduce a dependency solely to simplify a few lines of internal code.
