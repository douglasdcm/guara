# 48. AI Investigation Procedure

For every issue, follow this procedure.

### Phase 1 — Locate

Find:

* relevant implementation;
* related classes;
* related methods;
* tests;
* documentation;
* configuration;
* usages.

### Phase 2 — Understand

Determine:

```text
What does the code currently do?
What behavior is expected?
What is the smallest difference between them?
Which public contracts are affected?
```

### Phase 3 — Reproduce

If possible, reproduce the issue with the smallest example.

For a bug:

```text
current behavior -> failing test
```

### Phase 4 — Implement

Make the smallest correct change.

### Phase 5 — Test

Run:

1. new/modified tests;
2. related unit tests;
3. broader test suite when appropriate.

### Phase 6 — Review

Check:

* API compatibility;
* sync/async parity;
* error behavior;
* logging;
* security;
* documentation;
* formatting;
* unrelated changes.

# 49. Before Creating a New Class

Do not create a class simply because the code can be organized into one.

Before adding a class, ask:

1. Does an existing abstraction already represent this responsibility?
2. Is the new abstraction part of the public API?
3. Does it introduce a new architectural concept?
4. Will it be reusable?
5. Does it simplify the design?
6. Can the behavior be implemented within an existing abstraction?

Prefer existing framework abstractions when appropriate.

# 50. Before Changing a Method Signature

Before changing:

```python
def method(...):
```

search for:

* direct calls;
* subclasses;
* overrides;
* tests;
* mocks;
* documentation;
* CLI usage;
* asynchronous counterparts.

Method signatures are API contracts.

Do not add parameters simply because they make one implementation easier.

# 51. Before Removing Code

Before deleting code:

1. search for references;
2. inspect tests;
3. inspect documentation;
4. determine whether it is public;
5. determine whether it is part of serialization/replay;
6. determine whether the asynchronous equivalent depends on it.

Dead-code assumptions must be verified, not guessed.

# 52. Pull Request / Change Quality

A high-quality framework change should have:

* a focused scope;
* a clear behavioral reason;
* tests;
* minimal unrelated changes;
* consistent naming;
* consistent formatting;
* English documentation/messages;
* preserved API behavior unless intentionally changed.

Avoid giant diffs.

A reviewer should be able to understand why each modified line is necessary.

# 53. What AI Agents Must Not Do

AI agents MUST NOT:

* invent framework APIs;
* silently change public behavior;
* remove tests to make the suite pass;
* weaken assertions;
* swallow exceptions;
* add unnecessary dependencies;
* introduce Portuguese into new framework content;
* rewrite unrelated modules;
* perform broad formatting changes unnecessarily;
* introduce architecture without evidence;
* bypass existing abstractions without understanding them;
* duplicate existing framework functionality;
* ignore the asynchronous implementation when relevant;
* ignore execution-history/replay implications when relevant;
* expose sensitive values;
* use `print()` as framework logging;
* modify generated artifacts unnecessarily;
* assume documentation is correct without checking implementation and tests;
* assume implementation is correct without checking tests.

# 54. Preferred Decision Hierarchy

When choosing between implementations, prioritize:

```text
1. Existing public contract
2. Existing tests
3. Existing architecture
4. Simplicity
5. Maintainability
6. Performance
7. New abstractions
```

Do not sacrifice compatibility or correctness for theoretical elegance.

# 55. Definition of Done

A framework change is considered complete only when applicable items below have been considered:

```text
[ ] Relevant implementation inspected
[ ] Relevant tests inspected
[ ] Existing usages searched
[ ] Public API impact evaluated
[ ] Synchronous implementation considered
[ ] Asynchronous implementation considered when applicable
[ ] Retry behavior considered when applicable
[ ] Dry-run behavior considered when applicable
[ ] Undo behavior considered when applicable
[ ] Execution history considered when applicable
[ ] Replay considered when applicable
[ ] Sensitive data handling considered
[ ] Regression test added for bug fixes
[ ] Boundary/edge cases tested
[ ] Existing tests preserved
[ ] Mutation resistance considered
[ ] Documentation updated when public behavior changed
[ ] English used for new project content
[ ] No unnecessary dependency introduced
[ ] No unrelated refactoring introduced
[ ] Formatting consistent with repository
[ ] Existing test suite passes
```
