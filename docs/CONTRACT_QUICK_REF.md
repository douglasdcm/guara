# Contract – Quick Reference

Contracts are declared on a transaction through `requires` (preconditions) and
`ensures` (postconditions).

## Preconditions – `requires`

`requires` defines contracts that must succeed before `do()` executes.

```python
class CreateOrder(AbstractTransaction):
    requires = [CustomerExists]

    def do(self, **kwargs): ...
```

- Every precondition runs before the main transaction.
- Contract parameters are validated against the contract `do()` signature;
  missing or unexpected parameters raise `TypeError`.
- A failed precondition raises `PreconditionError` (a `ContractError`
  subclass) with the original exception available as `__cause__`.
- When a precondition fails, the main transaction's `do()` is not called and
  the transaction history is marked failed.

## Postconditions – `ensures`

`ensures` defines contracts that must succeed after `do()` completes.

```python
class CreateOrder(AbstractTransaction):
    ensures = [OrderExists]

    def do(self, **kwargs): ...
```

- Every postcondition runs exactly once after a successful `do()`, outside
  the retry loop.
- Postconditions receive the transaction parameters plus `result`.
- A failed postcondition raises `PosconditionError` (a `ContractError`
  subclass) with the original exception available as `__cause__`.
- Postcondition failure does not retry `do()`, marks history failed, triggers
  rollback when `rollback_on_failure` is enabled, and does not add the
  transaction to the undo stack.
- History is marked succeeded and the transaction is added to the undo stack
  only after all postconditions pass.

## Error handling

```python
from guara.transaction import ContractError

try:
    app.at(CreateOrder, **kwargs)
except ContractError as error:
    print(type(error).__name__)   # PreconditionError or PosconditionError
    print(error.__cause__)        # original contract failure
```
