# Spec Delta

## Purpose

Defines assertion validation behavior for built-in synchronous and asynchronous assertions, including optimized Python execution, edge-case matching, dry-run suppression, and parity between assertion catalogs.

## ADDED Requirements

### Requirement: Assertions validate under optimized Python

Built-in assertion classes SHALL raise `AssertionError` on validation failure even when Python runs with optimization (`python -O`). They SHALL NOT depend on `assert` statements for validation.

#### Scenario: Failing assertion still raises under python -O

- **WHEN** a failing assertion such as `IsEqualTo` validates unequal values in a process started with `python -O`
- **THEN** `AssertionError` is raised with the relevant failure message

### Requirement: HasKeyValue matches complete key-value pairs

`HasKeyValue` SHALL succeed only when every key in the expected dictionary exists in the actual dictionary with an equal value. Key matching MUST be exact and MUST support non-string values without raising `TypeError`.

#### Scenario: Matching non-string value succeeds

- **WHEN** `HasKeyValue` validates actual `{"a": 1}` against expected `{"a": 1}`
- **THEN** validation succeeds

#### Scenario: Missing or differing expected pair fails

- **WHEN** `HasKeyValue` validates actual `{"a": 1}` against expected `{"a": 1, "b": 2}` or `{"a": 2}`
- **THEN** `AssertionError` is raised

### Requirement: HasSubset supports unhashable values

`HasSubset` SHALL verify that every expected item is present in the actual collection using equality, without requiring elements to be hashable. Order and duplicate counts SHALL not affect subset validation.

#### Scenario: Unhashable expected items succeed

- **WHEN** `HasSubset` validates actual `[{"id": 1}, {"id": 2}]` against expected `[{"id": 1}]`
- **THEN** validation succeeds

#### Scenario: Missing expected item fails

- **WHEN** `HasSubset` validates actual `[{"id": 1}]` against expected `[{"id": 2}]`
- **THEN** `AssertionError` is raised

### Requirement: Dry-run suppresses chained assertions

Assertions chained after a transaction executed under an effective application or transaction dry run SHALL be skipped without evaluating the assertion logic, matching the existing behavior of the global `GUARA_DRY_RUN` setting.

#### Scenario: Assertion after dry-run transaction is skipped

- **WHEN** an Application dry-runs a transaction returning `"x"` and then chains `.expects(IsEqualTo, "y")`
- **THEN** no assertion error is raised

#### Scenario: Assertion after normal transaction still validates

- **WHEN** an Application executes a normal transaction returning `"x"` and chains `.expects(IsEqualTo, "y")`
- **THEN** `AssertionError` is raised

### Requirement: Async assertion catalog matches sync assertions

Every built-in synchronous assertion SHALL have an asynchronous counterpart with equivalent observable pass and fail behavior, including exception behavior under optimized Python.

#### Scenario: Async assertion set covers sync assertion classes

- **WHEN** a test enumerates built-in assertions from synchronous and asynchronous assertion modules
- **THEN** every synchronous assertion class has a corresponding async class with equivalent validation semantics
