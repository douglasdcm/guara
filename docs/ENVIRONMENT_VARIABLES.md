# Environment Variables

Guará uses environment variables for global execution defaults. Individual
application and transaction policies take precedence when explicitly set.

---

## Available Variables

| Variable | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `GUARA_DISABLE_LOGS` | Boolean | `false` | When `guara.configure_logging()` is called and enabled, disables only the `guara` logger. |
| `GUARA_DRY_RUN` | Boolean | `false` | Default dry-run value used when neither transaction nor application policy sets `dry_run`. |
| `GUARA_PACING_TIME` | Integer | `0` | Default wait time (in seconds) between retry attempts. |
| `GUARA_RETRIES_ON_FAILURE` | Integer | `0` | Default number of retries before failing. |
| `GUARA_VERBOSE` | Boolean | `true` | Enables detailed success/parameter logging when true. |

The generated values are read when Guará is imported. Set them in the process
environment before importing `guara`.

---

## Detailed Configuration

### 1. `GUARA_DRY_RUN`

Sets the global fallback for dry-run mode when application and transaction
policies do not set an explicit value.

* **Usage**: Set to `true` to enable.
* **Effect**: Transactions skip `do()`, record skipped history entries, and log
  a dry-run warning.
* **Precedence**: `TransactionPolicy(dry_run=...)` →
  `ApplicationPolicy(dry_run=...)` → `GUARA_DRY_RUN` → `False`. Explicit
  `False` policies override an enabled environment value.

### 2. `GUARA_RETRIES_ON_FAILURE`

Enables automatic retry when a transaction fails with an exception allowed by
the resolved `retry_on_exceptions` policy.

* **Usage**: Set to a non-negative integer (for example `3`).
* **Effect**: Failed attempts are retried up to the configured count; if all
  attempts fail, the last exception is raised.

### 3. `GUARA_PACING_TIME`

Sets the default delay in seconds between retry attempts when the resolved
policy does not specify `pacing_time`.

* **Usage**: Set to a non-negative integer (for example `1`).

### 4. `GUARA_DISABLE_LOGS`

Scopes log disabling to Guará when `guara.configure_logging()` is called.

* **Usage**: Set to `true` before import, then call
  `guara.configure_logging()`.
* **Effect**: The `guara` logger is disabled and does not propagate Guará log
  records; unrelated loggers and global logging levels are not disabled.
* Importing `guara` itself never calls `logging.basicConfig(force=True)` or
  `logging.disable()`.

### 5. `GUARA_VERBOSE`

Controls whether successful transaction parameter details and assertion logs
are emitted.

* **Usage**: Set to `false` to reduce verbose success logging.

---

## How to Set Environment Variables

Environment variables should be set in the process environment or shell.
Guará does **not** use a `.env` file.

### Linux and macOS

```bash
export GUARA_DRY_RUN=false
export GUARA_RETRIES_ON_FAILURE=3
export GUARA_PACING_TIME=1
export GUARA_VERBOSE=true
```
