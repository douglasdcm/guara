# Logs

Guará uses Python's standard `logging` module. Importing `guara` does **not**
configure the root logger, replace host handlers, or disable global logging
levels. Host applications can configure logging however they prefer, or opt in
to Guará's default format explicitly:

```python
import logging
import guara

guara.configure_logging(level=logging.INFO, force=False)
```

`configure_logging()` configures only the `guara` logger and its standard
format:

```text
%(asctime)s.%(msecs)03d %(levelname)s %(message)s
```

with date format `%Y-%m-%d %H:%M:%S`. Passing `force=True` replaces only
Guará-owned default handlers; host-attached handlers are left untouched.
When `GUARA_DISABLE_LOGS=true` is set before import, calling
`configure_logging()` disables only the `guara` logger; unrelated loggers and
global logging levels remain unaffected.

The framework logs:

* the transaction being executed, its parameter names and values;
* the assertion names, actual (received), and expected values;
* reverted transactions, if any;
* errors in transactions and assertions.

## Sensitive data masking

Parameter values are masked in logs and execution history when a key contains,
case-insensitively, any of these substrings:

```text
secret
password
mask
token
api_key
```

Masking is recursive through nested dictionaries, lists, and tuples. The
original values passed to the transaction's `do()` method remain untouched.
Masked values are replaced with `SECRET_DEFAULT_VALUE` (`"********"`).

Exception messages written to history and error logs are also sanitized so
sensitive parameter values and key-like assignments are redacted. When a
non-JSON-serializable parameter must be stored as text, its stored
representation is sanitized for sensitive key-like assignments and the history
entry is marked `replayable=False`.

```bash
2026-04-15 01:19:41.635 INFO Running transaction 'Login'
2026-04-15 01:19:41.636 INFO  with parameter 'my_secret' set to '********'
2026-04-15 01:19:41.637 INFO  with parameter 'password_user' set to '********'
2026-04-15 01:19:41.638 INFO  with parameter 'need_masking_it' set to '********'
```

## Log of successful operations

```bash
2025-01-09 06:39:41 INFO Running transaction 'OpenApp'
2025-01-09 06:39:41 INFO  with parameter 'url' set to 'file:////...sample.html'
2025-01-09 06:39:41 INFO  with parameter window_width set to '1094'
2025-01-09 06:39:41 INFO  with parameter window_height set to '765'
2025-01-09 06:39:41 INFO  with parameter implicitly_wait set to '0.5'
2025-01-09 06:39:41 INFO Asserting 'IsEqualTo'
2025-01-09 06:39:41 INFO  Actual  : 'Sample page'
2025-01-09 06:39:41 INFO  Expected: 'Sample page'
2025-01-09 06:39:41 INFO Running transaction 'SubmitText'
2025-01-09 06:39:41 INFO  with parameter 'text' set to 'cheese'
2025-01-09 06:39:41 INFO Asserting 'IsEqualTo'
2025-01-09 06:39:41 INFO  Actual  : 'It works! cheese!'
2025-01-09 06:39:41 INFO  Expected: 'It works! cheese!'
2025-01-09 06:39:41 INFO Running transaction 'SubmitText'
2025-01-09 06:39:41 INFO  with parameter 'text' set to 'cheese'
2025-01-09 06:39:41 INFO Asserting 'IsNotEqualTo'
2025-01-09 06:39:41 INFO  Actual  : 'It works! cheesecheese!'
2025-01-09 06:39:41 INFO  Expected: 'Any'
2025-01-09 06:39:41 INFO Running transaction 'CloseApp'
```

## Log of failed operations

```bash
2026-04-15 01:24:13.379 ERROR Transaction 'HasNotStudent' failed on attempt 0
2026-04-15 01:24:13.379 ERROR Student exists
Traceback (most recent call last):
  File "~/guara/transaction.py", line 87, in at
    self._result = self._transaction.act(**kwargs)
  File "~/guara/abstract_transaction.py", line 60, in act
    return self.do(**kwargs)
  File "~/examples/domain_driven_design/transactions.py", line 200, in do
    raise Exception("Student exists")
Exception: Student exists
```

## Logs in test execution

It is recommended to use `pytest`:

```bash
# Executes reporting the complete log
python -m pytest
```

Options of logging can be customized through your `pytest.ini` file. Refer to
[Pytest documentation](https://docs.pytest.org/en/stable/how-to/logging.html).

```ini
# pytest.ini
[pytest]
log_format = %(asctime)s.%(msecs)03d %(levelname)s %(message)s
log_date_format = %Y-%m-%d %H:%M:%S
log_cli = true
log_cli_level = INFO
asyncio_default_fixture_loop_scope="function"
```

The logs can be viewed using [Allure reporter](https://pypi.org/project/allure-pytest/).
