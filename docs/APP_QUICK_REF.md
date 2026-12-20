# Application class – Quick Reference

## Attributes and History

| Name          | Description                                              |
| ------------- | -------------------------------------------------------- |
| result        | Stores the result of the last executed transaction       |
| history       | Execution history for transactions run by the application |

---

## Execution Methods

| Method  | Description                                     |
| ------- | ----------------------------------------------- |
| at      | Executes a transaction and stores its result    |
| given   | Alias of `at`, used for preconditions           |
| when    | Alias of `at`, used for main actions            |
| and_    | Alias of `at`, used to chain additional actions |
| execute | Alias of `at`, generic execution method         |
| so      | Alias of `at`, assertion using transaction      |

---

## Assertion Methods

| Method  | Description                                       |
| ------- | ------------------------------------------------- |
| asserts | Validates the result using an assertion           |
| expects | Alias of `asserts`                                |
| then    | Alias of `asserts`, used for readability in flows |

Chained assertions are skipped when the current transaction is disabled or in
dry-run mode.

---

## Control and Observability Methods

| Method            | Description                                                |
| ----------------- | ---------------------------------------------------------- |
| undo              | Reverts executed transactions in reverse order             |
| clear_undo_stack  | Clears pending undo entries without reverting transactions |
| dump_history      | Serializes execution history to JSON (and optionally file) |
| replay            | Replays a dumped history from JSON, file, or history object |

`Application` can also be used as a context manager:
`with Application(report_on_exit="message") as app:`.

---

## Contracts and Errors

`requires` and `ensures` contracts raise `ContractError` subclasses:
`PreconditionError` for preconditions and `PosconditionError` for
postconditions. The original failure is available through `__cause__`.
Contract signature mismatches remain `TypeError`.

---

## Asynchronous Notes

`guara.asynchronous.transaction.Application` supports the core fluent methods
(`at`, `given`, `execute`, `when`, `and_`, `so`) plus `asserts`, `expects`,
`then`, dry-run/disable policies, and `perform()`. Contracts, `undo`,
execution history/replay, and full retry/continue/abort/rollback/pacing
policies are not implemented for the asynchronous API.
