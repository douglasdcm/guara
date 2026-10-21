# Guará — Steering Instructions for AI Coding Agents

## 1. Purpose

Guará is a Python framework. This document defines the rules and conventions that AI coding agents MUST follow when modifying, fixing, extending, refactoring, testing, or documenting the Guará source code.

This document is about **maintaining and evolving the Guará framework itself**.

It is NOT a guide for using Guará in external projects.

AI agents must prioritize:

1. correctness;
2. backward compatibility;
3. consistency with the existing implementation;
4. testability;
5. maintainability;
6. API stability;
7. architectural consistency;
8. minimal and focused changes.

Never introduce a new design simply because it is technically interesting or more modern. First understand the existing design and determine whether the requested change actually requires architectural modification.

# 2. Repository Is the Source of Truth

Before modifying code, inspect the repository.

The agent MUST NOT assume that a requested behavior already exists or that a proposed implementation is compatible with the framework.

Use the following order of investigation:

1. implementation;
2. unit tests;
3. integration tests;
4. existing usages inside the repository;
5. documentation;
6. configuration files;
7. historical or inferred behavior.

When implementation, tests, and documentation disagree, investigate the discrepancy before changing behavior.

Tests are especially important because they frequently define the precise behavioral contract of the framework.

# 3. Project Language

The official language of the Guará codebase is **English**.

All newly created or modified:

* source-code comments;
* docstrings;
* test names;
* test descriptions;
* exception messages;
* warning messages;
* logging messages;
* documentation;
* configuration descriptions;
* CLI messages;

MUST be written in English unless there is a specific technical reason otherwise.

Do not introduce Portuguese text into the framework source code.

Existing Portuguese text should not be translated merely as part of an unrelated change.

When modifying an existing Portuguese comment or documentation section, translate it only when the requested change already requires modifying that content.

# 7. Synchronous and Asynchronous Parity

Guará contains synchronous and asynchronous implementations.

Whenever modifying a synchronous framework abstraction, determine whether an equivalent asynchronous implementation exists.

For example:

```text
guara/abstract_transaction.py
guara/asynchronous/abstract_transaction.py
```

Do not blindly duplicate code between the two implementations.

Instead, determine:

* whether the behavior is applicable to both;
* whether asynchronous semantics require different handling;
* whether exceptions behave consistently;
* whether lifecycle behavior is equivalent;
* whether tests exist for both;
* whether documentation promises parity.

If a feature is intentionally synchronous-only, preserve that distinction.

If behavior should exist in both APIs, maintain semantic parity.

# 8. Public API Stability

Guará is a framework. Public APIs must be treated as contracts.

Before changing:

* class names;
* method names;
* method signatures;
* parameters;
* return values;
* exception behavior;
* import paths;
* environment variables;
* serialized structures;
* CLI commands;
* execution-history structures;

search the entire repository for usages.

Prefer backward-compatible changes.

Do not rename or remove an existing API merely to improve naming.

If a breaking change is explicitly required, identify all affected areas and update tests and documentation accordingly.

# 9. Minimal Change Principle

Implement the smallest change that correctly solves the problem.

Avoid unrelated:

* refactoring;
* renaming;
* formatting;
* dependency changes;
* file movements;
* architecture changes;
* test rewrites.

For example, if a bug exists in retry validation, do not refactor the entire Transaction hierarchy unless that refactoring is necessary to fix the bug.

Focused changes make framework behavior easier to review and reduce regression risk.

# 42. Security and Sensitive Data

Framework code may handle execution parameters and history.

Never expose sensitive values through:

* logs;
* exceptions;
* test output;
* execution history;
* debugging output;
* CLI output.

Inspect existing masking behavior before modifying parameter handling.

Relevant tests include:

```text
tests/unit_test/test_hide_secret.py
```

Security behavior must be preserved during refactoring.

# 43. Generated and Temporary Files

Do not commit generated artifacts, caches, or local development files.

Be especially careful with:

```text
__pycache__/
*.pyc
temporary files
coverage artifacts
mutation-testing artifacts
local IDE files
```

Respect the repository's `.gitignore`.

Do not modify generated files unless the task explicitly requires it.

# 44. Existing Experimental Code

The repository may contain experimental or temporary files.

Examples may include:

```text
tmp.py
dump.txt
gemini.txt
```

Do not automatically treat every file in the repository as part of the public architecture.

Before modifying an unfamiliar file, determine whether it is:

* production implementation;
* test;
* documentation;
* experiment;
* generated artifact;
* temporary development file.

Do not expand experimental code into the main architecture without explicit justification.

# 45. Refactoring

Refactoring is allowed when it improves the implementation without unintentionally changing behavior.

Before refactoring:

1. identify the current behavior;
2. identify tests covering it;
3. identify public APIs;
4. identify dependencies;
5. refactor incrementally;
6. run tests after the change.

Avoid large rewrites when a local refactoring is sufficient.

Do not combine architectural refactoring with an unrelated bug fix unless necessary.

# 46. Code Duplication

Avoid unnecessary duplication, especially between:

* synchronous and asynchronous implementations;
* validation methods;
* retry logic;
* serialization;
* CLI commands.

However, do not abstract code solely because two pieces look similar.

An abstraction is justified when the shared behavior is stable and the abstraction improves correctness or maintainability.

Prefer clear duplication over an incorrect or overly complex abstraction.

# 47. Internal vs Public APIs

A leading underscore generally indicates an internal implementation detail:

```python
_validate_class_variables()
_driver
```

Do not make private methods public without considering compatibility and architecture.

Likewise, do not rely on private methods from unrelated modules unless the existing design explicitly does so.

When modifying private behavior, still search for repository-wide usage because private APIs may have become de facto dependencies.


# 56. Final Instruction

The Guará framework should evolve through **small, evidence-based, test-driven changes**.

Before writing code, understand the existing code.

Before changing behavior, understand the tests.

Before changing an API, search its consumers.

Before creating an abstraction, understand the existing abstractions.

Before fixing a bug, create or identify a regression scenario.

Before refactoring, preserve the behavioral contract.

The goal of an AI coding agent is not merely to produce code that works for the immediate request.

The goal is to produce code that **belongs in the Guará framework**.

More details in folder [ai-definitions](./ai-definitions/)