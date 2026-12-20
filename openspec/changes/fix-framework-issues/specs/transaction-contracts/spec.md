# Spec Delta

## Purpose

Defines precondition and postcondition contract behavior, including dedicated contract errors, execution ordering, parameter forwarding, history status, and interaction with retries and rollback.

## ADDED Requirements

### Requirement: Contract failures raise dedicated contract errors

A failure while executing a `requires` contract SHALL raise `PreconditionError`, and a failure while executing an `ensures` contract SHALL raise `PosconditionError`. Both exceptions SHALL inherit from `ContractError` and preserve the original failure as `__cause__`.

#### Scenario: Precondition failure raises PreconditionError

- **WHEN** a `requires` contract raises `ValueError("missing state")`
- **THEN** `PreconditionError` is raised with `ValueError` as its cause

#### Scenario: Postcondition failure raises PosconditionError

- **WHEN** an `ensures` contract raises `AssertionError("invalid result")`
- **THEN** `PosconditionError` is raised with `AssertionError` as its cause

### Requirement: Contract signature errors remain TypeError

Contract keyword arguments SHALL be validated against the contract's `do()` signature. Missing or unexpected contract parameters SHALL raise `TypeError` before the main transaction executes, not a contract error.

#### Scenario: Missing required contract parameter fails binding

- **WHEN** a transaction has a `requires` contract requiring parameters not supplied by the caller
- **THEN** `TypeError` is raised and neither the contract nor the main transaction executes

### Requirement: Preconditions run before the main transaction

All `requires` contracts SHALL execute before the main transaction's `do()`. If any precondition fails, `do()` SHALL NOT execute, the transaction history SHALL record failure, and the contract error SHALL propagate.

#### Scenario: Failed precondition prevents transaction side effect

- **WHEN** a precondition raises an exception
- **THEN** the main transaction's `do()` is not called and the history entry is marked failed

### Requirement: Postconditions run once after successful execution

Each `ensures` contract SHALL run exactly once after `do()` succeeds, outside the retry loop. A postcondition failure SHALL NOT retry `do()`, SHALL mark the transaction failed, SHALL trigger rollback when `rollback_on_failure` is enabled, SHALL NOT add the transaction to the undo stack, and SHALL leave history marked succeeded only after all postconditions pass.

#### Scenario: Failed postcondition does not retry main transaction

- **WHEN** a transaction with retries enabled executes `do()` successfully but its `ensures` contract fails
- **THEN** `do()` runs once, the transaction history is marked failed, the postcondition error is raised, and rollback runs if configured

#### Scenario: Successful postcondition marks history succeeded

- **WHEN** all `ensures` contracts complete successfully after `do()`
- **THEN** the transaction history is marked succeeded and the transaction remains available for undo

### Requirement: Contracts share transaction context and arguments

Contracts SHALL receive the same keyword arguments passed to the main transaction and SHALL be evaluated without emitting a separate application-initialization log message or creating a separate application identity.

#### Scenario: Contract evaluation does not emit extra application init log

- **WHEN** an Application evaluates a `requires` or `ensures` contract
- **THEN** no additional `"Initiating Application"` log entry is emitted for the contract evaluation

#### Scenario: Contract receives main transaction kwargs

- **WHEN** a contract declares parameters that are a subset of the main transaction kwargs and accepts extra kwargs through `**kwargs`
- **THEN** the contract can read the supplied parameters and the transaction executes
