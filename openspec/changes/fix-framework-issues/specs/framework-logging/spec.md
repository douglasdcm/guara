# Spec Delta

## Purpose

Defines import-time logging behavior and explicit opt-in logging configuration so Guará does not interfere with host application logging.

## ADDED Requirements

### Requirement: Importing Guará has no global logging side effects

Importing the `guara` package SHALL NOT call `logging.basicConfig(force=True)`, replace or remove host logging handlers, or call `logging.disable()` for global levels. Guará loggers SHALL emit through the host application's logging configuration when the host has configured logging.

#### Scenario: Host logging configuration survives import

- **WHEN** a host application configures the root logger with a custom handler and level and then imports `guara`
- **THEN** the root logger's handlers and level remain unchanged

### Requirement: Logging configuration is explicit and scoped

Guará SHALL expose an explicit opt-in `configure_logging()` function that configures Guará's default log format and level when called. When `GUARA_DISABLE_LOGS` is enabled and this function is called, only the `guara` logger SHALL be disabled, not global logging levels.

#### Scenario: Calling configure_logging configures Guará logs

- **WHEN** an application calls `guara.configure_logging(level=logging.INFO)`
- **THEN** Guará log records are emitted with Guará's default format and the configured level

#### Scenario: Disable-logs option is scoped to Guará

- **WHEN** `GUARA_DISABLE_LOGS` is true and `guara.configure_logging()` is called
- **THEN** the `guara` logger is disabled while unrelated loggers continue to emit at their configured levels
