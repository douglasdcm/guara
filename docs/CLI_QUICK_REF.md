# Command Line (CLI) – Quick Reference

## Replay

Previously recorded executions can be replayed using the Guará CLI.

```bash
PYTHONPATH=$(pwd) guara replay --file execution.json
```

A specific execution can be selected by its recorded transaction ID:

```bash
PYTHONPATH=$(pwd) guara replay --file execution.json --id <transaction-id>
```

## Resume

Resume is the default replay behavior. Starting from a selected transaction
continues through subsequent transactions in the history.

```bash
PYTHONPATH=$(pwd) guara replay \
    --file execution.json \
    --id <transaction-id>
```

Use `--no-resume` to replay only the selected transaction:

```bash
PYTHONPATH=$(pwd) guara replay \
    --file execution.json \
    --id <transaction-id> \
    --no-resume
```

## Parameter Overrides

Masked parameters (such as secrets in history) must be supplied through a JSON
override file keyed by transaction identifier (`module.ClassName`):

```bash
PYTHONPATH=$(pwd) guara replay \
    --file execution.json \
    --parameter-overrides overrides.json
```

## Driver Injection

A driver can be supplied when replaying an execution.

```bash
PYTHONPATH=$(pwd) guara replay \
    --file execution.json \
    --driver drivers:create_driver
```

The driver is provided at runtime rather than stored in the execution history.
The format is `module.path:attribute`, for example `drivers:create_driver`.

## Trusted Input Warning

Replay imports modules and resolves transaction classes named in the history
file. Treat history files as trusted input; the CLI emits a warning before
replaying.

## CLI Options

```text
-f, --file FILE                 JSON transaction log to replay (required)
-i, --id ID                     Recorded transaction ID to target
-r, --resume                    Resume from the selected transaction (default)
--no-resume                     Replay only the selected transaction
-o, --parameter-overrides FILE  JSON parameter overrides by identifier
-d, --driver DRIVER             Python path to driver class or factory
```

Example:

```bash
PYTHONPATH=$(pwd) guara replay \
    --file execution.json \
    --id 8f4c2a \
    --parameter-overrides overrides.json \
    --driver drivers:create_driver
```

Missing or unreadable files and invalid JSON produce a CLI argument error
without a traceback.
