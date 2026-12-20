# 29. Testing Philosophy

Tests are part of the framework's specification.

A test should verify **behavior**, not merely implementation details.

Prefer:

```python
assert result == expected
```

or observable state/behavior assertions over assertions that a private implementation detail happened to be called.

Mock only where isolation requires it.

Do not mock everything.

Over-mocking can make tests pass while the actual framework behavior is broken.

# 30. Unit Tests

Unit tests are located under:

```text
tests/unit_test/
```

Use unit tests for:

* validation;
* state transitions;
* retry logic;
* dry-run;
* undo;
* parameter handling;
* utility functions;
* Application behavior;
* Transaction behavior;
* exception behavior.

Tests should be focused and deterministic.

Avoid dependencies on:

* network;
* real browsers;
* real external services;
* system-specific state;

unless the test is explicitly an integration or performance test.

# 31. Integration Tests

Integration tests are located under:

```text
tests/integration/
```

Use them when multiple Guará components need to work together.

Do not move every unit test into integration tests merely because it is easier.

Keep fast deterministic behavior in unit tests whenever possible.

# 32. Performance Tests

Performance tests are located under:

```text
tests/performance/
```

Do not use performance tests to validate ordinary functional behavior.

Do not modify performance tests simply to make functional tests pass.

Performance changes should be intentional and measurable.

# 33. Test Naming

Use descriptive test names that communicate the behavior being verified.

Prefer:

```python
def test_invalid_retry_count_is_reset_to_none(): ...
```

over:

```python
def test_retry(): ...
```

A test name should help a maintainer understand what behavior failed without opening the test immediately.

Test code is part of the project's documentation.

# 34. Edge Cases

When fixing or implementing behavior, consider at least:

* `None`;
* empty values;
* zero;
* negative values;
* incorrect types;
* boundary values;
* repeated execution;
* exceptions;
* partial failures;
* dry-run;
* retry configuration;
* asynchronous execution when applicable.

Do not add speculative behavior merely because an edge case exists.

Test behavior that is part of the intended contract.

# 35. Mutation Testing

The repository contains mutation-testing support:

```text
scripts/mutation.sh
```

Mutation testing is used to identify weaknesses in the test suite.

When implementing a bug fix, write a test that would fail against the broken implementation.

Do not create tests that only execute a line.

A good test should detect a meaningful mutation of the behavior.

For example, if a bug involves:

```python
value >= 0
```

the test should distinguish that behavior from:

```python
value > 0
```

when the boundary is part of the contract.

# 36. Regression Tests

Every bug fix should normally have a regression test.

The preferred pattern is:

```text
bug
 |
 v
minimal reproducer
 |
 v
regression test
 |
 v
implementation fix
 |
 v
existing test suite
```

Do not fix a bug without verifying the original failure when practical.

The regression test should describe the expected behavior, not reproduce an implementation detail.

# 37. Tests Must Not Be Weakened

Never:

* remove a failing test just because the implementation changed;
* make assertions less strict to make tests pass;
* skip a test without a documented reason;
* replace behavioral assertions with `assert True`;
* mock the component under test so aggressively that the bug disappears.

If an existing test conflicts with an intentionally changed public contract, update it deliberately and explain the contract change.

# 38. Test Isolation

Tests should be independent.

Avoid relying on execution order.

Avoid shared mutable state between tests.

When environment variables are modified:

* isolate the change;
* restore the original state;
* use the existing testing mechanisms.

When global framework configuration is modified, ensure subsequent tests are not affected.

# 39. Async Tests

Asynchronous behavior must be tested using the project's existing async testing approach.

Inspect:

```text
tests/unit_test/test_async_transaction.py
tests/unit_test/test_asynchronous_it.py
tests/integration/
```

when changing asynchronous functionality.

Do not convert asynchronous tests into synchronous tests merely to simplify implementation.
