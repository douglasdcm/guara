# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

"""
This module has all the transactions.
"""

from __future__ import annotations

import copy
import importlib
import importlib.util
import inspect
import json
import time
import uuid
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime, timezone
from logging import Logger, getLogger
from pathlib import Path
from typing import Any, TypeVar

from guara.abstract_transaction import AbstractTransaction
from guara.constants import (
    GUARA_DRY_RUN,
    GUARA_PACING_TIME,
    GUARA_RETRIES_ON_FAILURE,
    GUARA_VERBOSE,
    SECRET_DEFAULT_VALUE,
)
from guara.it import IAssertion
from guara.masking import (
    mask_parameters,
    sanitize_exception_message,
    sanitize_parameters_for_log,
    sanitize_repr,
    serialize_value,
)
from guara.policy import ApplicationPolicy, TransactionPolicy, resolve_policy_value
from guara.utils import get_transaction_info

LOGGER: Logger = getLogger(__name__)

# Create a TypeVar bound to the Transaction class
# as it is not possible to import Self in Python 3.8
TypeTransaction = TypeVar("TypeTransaction", bound="AbstractTransaction")


@dataclass
class RollbackResult:
    """Stores the outcome of a rollback operation."""

    succeeded: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    errors: dict[str, str] = field(default_factory=dict)

    @property
    def successful(self) -> bool:
        """Returns whether all rollback operations succeeded."""
        return not self.failed

    def to_dict(self) -> dict[str, Any]:
        """Returns the rollback result as a dictionary."""
        return {
            "succeeded": self.succeeded.copy(),
            "failed": self.failed.copy(),
            "errors": self.errors.copy(),
        }


class ReplayError(Exception):
    """Raised when an execution history cannot be replayed."""


class ContractError(Exception):
    """Raised when contracts in transaction `requires` or `ensures` are violated."""


class PreconditionError(ContractError):
    """Raised when a pre-condition cannot be executed or is violated."""


class PosconditionError(ContractError):
    """Raised when a post-condition cannot be executed or is violated."""


def _get_module_path(transaction: AbstractTransaction) -> str:
    """
    Returns the class's ``__module__`` value for a transaction.

    Filesystem paths are intentionally not used because they are unreliable
    for installed packages, virtual environments, and modules outside
    ``sys.path`` roots. An empty string is returned when the metadata is
    invalid; execution still proceeds and the history entry is marked as
    non-replayable.
    """
    transaction_class = type(transaction)
    module_name = getattr(transaction_class, "__module__", None)

    if not isinstance(module_name, str) or not module_name.strip():
        return ""

    return module_name.strip()


def _is_module_importable(module_name: str) -> bool:
    """Returns whether a module can be resolved by the import machinery."""
    if not module_name or module_name == "__main__":
        return False
    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, ValueError, AttributeError, ModuleNotFoundError):
        return False


def _deserialize_exception_tuple(value: Any) -> Any:
    """Rebuilds a tuple of exception classes from serialized history data."""
    if value is None or isinstance(value, tuple):
        return value
    if not isinstance(value, list):
        return value

    restored = []
    for item in value:
        if isinstance(item, type) and issubclass(item, Exception):
            restored.append(item)
            continue
        if not isinstance(item, str):
            return value

        module_name, separator, attribute_name = item.rpartition(".")
        if not separator:
            module_name = "builtins"
            attribute_name = item
        try:
            module = importlib.import_module(module_name)
            exception_class = getattr(module, attribute_name)
        except (ImportError, AttributeError, ValueError):
            return value
        if not (
            isinstance(exception_class, type) and issubclass(exception_class, Exception)
        ):
            return value
        restored.append(exception_class)
    return tuple(restored)


def _policy_from_dict(data: Any) -> TransactionPolicy:
    """Builds a TransactionPolicy from serialized data."""
    if isinstance(data, TransactionPolicy):
        return data
    if not isinstance(data, dict):
        return TransactionPolicy()

    exception_fields = {
        "retry_on_exceptions",
        "abort_on_exceptions",
        "continue_on_exceptions",
    }
    kwargs: dict[str, Any] = {}
    for policy_field in fields(TransactionPolicy):
        if policy_field.name not in data:
            continue
        value = data[policy_field.name]
        if policy_field.name in exception_fields:
            value = _deserialize_exception_tuple(value)
        kwargs[policy_field.name] = value

    try:
        return TransactionPolicy(**kwargs)
    except (TypeError, ValueError):
        return TransactionPolicy()


@dataclass
class TransactionExecution:
    """
    Stores the execution history of a single transaction.

    The object intentionally stores serialized execution data instead of the
    Transaction instance itself so the history can be persisted independently
    from the current Application instance.
    """

    id: str
    policy: TransactionPolicy
    name: str
    module: str
    parameters: dict[str, Any] = field(default_factory=dict)
    status: str = "pending"
    started_at: str | None = None
    finished_at: str | None = None
    attempts: int = 0
    exception_type: str | None = None
    exception_message: str | None = None
    replayable: bool = True

    @property
    def identifier(self) -> str:
        """Returns a stable identifier for the transaction."""
        return f"{self.module}.{self.name}"

    def start(self) -> None:
        """Marks the transaction execution as started."""
        self.status = "running"
        self.started_at = _utc_now()

    def succeed(self, result: Any = None) -> None:
        """Marks the transaction execution as successful."""
        self.status = "succeeded"
        self.finished_at = _utc_now()

    def fail(self, exception: Exception, context: Any = None) -> None:
        """Marks the transaction execution as failed."""
        self.status = "failed"
        self.exception_type = type(exception).__name__
        self.exception_message = sanitize_exception_message(exception, context)
        self.finished_at = _utc_now()

    def skip(self) -> None:
        """Marks the transaction execution as skipped."""
        self.status = "skipped"
        self.finished_at = _utc_now()

    def to_dict(self) -> dict[str, Any]:
        """Returns the transaction execution as a dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> TransactionExecution:
        """Creates a transaction execution from serialized data."""
        return cls(
            id=data["id"],
            name=data["name"],
            module=data["module"],
            parameters=data.get("parameters", {}),
            status=data.get("status", "pending"),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
            attempts=data.get("attempts", 0),
            exception_type=data.get("exception_type"),
            exception_message=data.get("exception_message"),
            replayable=data.get("replayable", True),
            policy=_policy_from_dict(data.get("policy")),
        )


@dataclass
class ExecutionHistory:
    """
    Represents the complete execution history of an Application.

    The history is independent from the Application execution pool and can be
    serialized to JSON for inspection, persistence, or replay.
    """

    application: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    status: str = "pending"
    transactions: list[TransactionExecution] = field(default_factory=list)

    def start(self) -> None:
        """Marks the application execution as started."""
        self.status = "running"
        self.started_at = _utc_now()

    def succeed(self) -> None:
        """Marks the application execution as successful."""
        self.status = "succeeded"
        self.finished_at = _utc_now()

    def fail(self) -> None:
        """Marks the application execution as failed."""
        self.status = "failed"
        self.finished_at = _utc_now()

    def add(self, execution: TransactionExecution) -> None:
        """Adds a transaction execution to the history."""
        self.transactions.append(execution)

    def to_dict(self) -> dict[str, Any]:
        """Returns the complete history as a dictionary."""
        return {
            "application": self.application,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "status": self.status,
            "transactions": [
                transaction.to_dict() for transaction in self.transactions
            ],
        }

    def dump(self, path: str | Path | None = None) -> str:
        """
        Serializes the execution history to JSON.

        Args:
            path: Optional file path. When provided, the JSON representation
                is also persisted to the specified file.

        Returns:
            The JSON representation of the execution history.
        """
        data = json.dumps(
            self.to_dict(),
            indent=2,
            default=_serialize_value,
        )

        if path is not None:
            Path(path).write_text(data, encoding="utf-8")

        return data

    @classmethod
    def load(
        cls,
        source: str | Path,
    ) -> ExecutionHistory:
        """
        Loads an execution history from a JSON string or file.

        Args:
            source: JSON string or path to a JSON file.

        Returns:
            The loaded execution history.
        """
        if isinstance(source, Path):
            text = source.read_text(encoding="utf-8")
        elif isinstance(source, str):
            stripped = source.lstrip()
            if stripped.startswith(("{", "[")):
                text = source
            else:
                source_path = Path(source)
                if not source_path.exists() or not source_path.is_file():
                    raise FileNotFoundError(
                        f"Execution history file not found: '{source}'"
                    )
                text = source_path.read_text(encoding="utf-8")
        else:
            raise TypeError("ExecutionHistory.load() expects a JSON string or a path.")

        data = json.loads(text)
        if not isinstance(data, dict):
            raise ReplayError(
                "Execution history must be a JSON object with a 'transactions' list."
            )

        transactions_data = data.get("transactions", [])
        if not isinstance(transactions_data, list):
            raise ReplayError("Execution history 'transactions' must be a list.")

        transactions = []
        for index, transaction_data in enumerate(transactions_data):
            if not isinstance(transaction_data, dict):
                raise ReplayError(
                    f"Execution history transaction at index {index} must be an object."
                )
            try:
                transactions.append(TransactionExecution.from_dict(transaction_data))
            except (KeyError, TypeError, ValueError) as exception:
                raise ReplayError(
                    f"Execution history transaction at index {index} is malformed."
                ) from exception

        return cls(
            application=data.get("application"),
            started_at=data.get("started_at"),
            finished_at=data.get("finished_at"),
            status=data.get("status", "pending"),
            transactions=transactions,
        )


def _utc_now() -> str:
    """Returns the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def _serialize_value(value: Any) -> Any:
    """Converts values into JSON-compatible, sanitized representations."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, type) and issubclass(value, BaseException):
        return f"{value.__module__}.{value.__qualname__}"

    if isinstance(value, BaseException):
        return f"{type(value).__name__}: {sanitize_exception_message(value)}"

    if isinstance(value, dict):
        return {key: _serialize_value(item) for key, item in value.items()}

    if isinstance(value, (list, tuple)):
        return [_serialize_value(item) for item in value]

    return sanitize_repr(value)


def _masked_parameter_names(parameters: Any, prefix: str = "") -> list[str]:
    """Collects names of parameters that still contain masked placeholders."""
    names: list[str] = []
    if isinstance(parameters, dict):
        for key, value in parameters.items():
            path = f"{prefix}.{key}" if prefix else str(key)
            if value == SECRET_DEFAULT_VALUE:
                names.append(path)
            elif isinstance(value, (dict, list, tuple)):
                names.extend(_masked_parameter_names(value, path))
    elif isinstance(parameters, (list, tuple)):
        for index, value in enumerate(parameters):
            path = f"{prefix}[{index}]" if prefix else f"[{index}]"
            if value == SECRET_DEFAULT_VALUE:
                names.append(path)
            elif isinstance(value, (dict, list, tuple)):
                names.extend(_masked_parameter_names(value, path))
    return names


class Application:
    def __init__(
        self,
        driver: Any = None,
        report_on_init: str | None = None,
        report_on_exit: str | None = None,
        name: str | None = None,
        execution_policy: ApplicationPolicy | None = None,
        **kwargs,
    ):
        """
        Initializing the application with a driver.

        Args:
            driver (Any): This is the driver of the system being under test.

            report_on_init (str): The message to be reported when the application
             instance is initialized.

            report_on_exit (str): The message to be reported when leaving the
             application context manager.

            name (str): the name to identify the application in logs.

            execution_policy (ApplicationPolicy): the default execution policy
             applied to transactions.

        Documentation: https://guara.readthedocs.io/en/latest/
        """
        self._application_id = name or uuid.uuid4().hex
        message = f"Initiating Application '{self._application_id}'"
        if report_on_init:
            message += f" '{report_on_init}'"

        if not kwargs.get("log_init"):
            LOGGER.info(message)

        self._transaction_pool: list[AbstractTransaction] = []
        """
        Stores all transactions.
        """

        self._undo_stack: list[AbstractTransaction] = []
        self._execution_history = ExecutionHistory(application=self._application_id)
        self._execution_history.start()

        self._driver: Any = driver
        """
        It is the driver that has a transaction.
        """

        self._result: Any = None
        """
        It is the result data of the last transaction.
        """

        self._assertion: IAssertion
        """
        The assertion logic to be used for validation.
        """

        self._report_on_exit: str | None = report_on_exit
        """
        The message to be reported when the application instance is destroyed.
        """

        self._dry_run: Any = None
        self._disable: Any = None

        self._policy = execution_policy or ApplicationPolicy()

    def __enter__(self) -> TypeTransaction:
        """Enables deterministic application lifecycle management."""
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object,
    ) -> None:
        """Logs the application exit message when leaving the context."""
        message = f"Finished Application '{self._application_id}'"
        if self._report_on_exit:
            message += f" '{self._report_on_exit}'"
        LOGGER.info(message)

    def _run_contract(self, contract, contract_kwargs, error_type):
        contract_instance = contract(self._driver)
        signature = inspect.signature(contract_instance.do)
        # Signature mismatches remain TypeError and are not wrapped.
        signature.bind(**contract_kwargs)
        try:
            contract_instance.do(**contract_kwargs)
        except Exception as exception:
            message = sanitize_exception_message(exception, contract_kwargs)
            raise error_type(
                f"Application '{self._application_id}' Contract "
                f"'{contract_instance.__name__}' failed: {message}"
            ) from exception

    def _execute_contract_requires(self, kwargs, contract):
        self._run_contract(contract, kwargs, PreconditionError)

    def _execute_contract_ensures(self, contract, kwargs=None):
        contract_kwargs = dict(kwargs or {})
        contract_kwargs["result"] = self._result
        self._run_contract(contract, contract_kwargs, PosconditionError)

    def _create_transaction_execution(
        self,
        transaction: AbstractTransaction,
        parameters: dict[str, Any],
    ) -> TransactionExecution:
        """
        Creates and registers an execution-history entry.

        Sensitive parameters are masked before they are stored in history.
        The original transaction parameters remain untouched until execution.
        """
        transaction_class = type(transaction)
        module_name = _get_module_path(transaction)
        replayable = _is_module_importable(module_name)
        if not replayable:
            LOGGER.warning(
                "Application '%s' Transaction '%s' cannot be replayed because "
                "module '%s' is not importable.",
                self._application_id,
                transaction_class.__name__,
                module_name or "<unknown>",
            )

        masked_parameters = mask_parameters(parameters)
        serialized_parameters: dict[str, Any] = {}
        for key, value in masked_parameters.items():
            serialized, serializable = serialize_value(value, parameters)
            serialized_parameters[key] = serialized
            if not serializable:
                replayable = False

        execution = TransactionExecution(
            id=uuid.uuid4().hex,
            name=transaction_class.__name__,
            module=module_name,
            parameters=serialized_parameters,
            replayable=replayable,
            policy=copy.copy(transaction.execution_policy),
        )

        self._execution_history.add(execution)

        return execution

    @property
    def result(self) -> Any:
        """
        It is the result data of the last transaction.
        """
        return self._result

    @property
    def history(self) -> ExecutionHistory:
        """
        Returns the execution history of the application.
        """
        return self._execution_history

    def dump_history(self, path: str | Path | None = None) -> str:
        """
        Dumps the execution history of the application.

        Args:
            path: Optional file path where the history should be persisted.

        Returns:
            The JSON representation of the execution history.
        """
        return self._execution_history.dump(path)

    def replay(
        self,
        history: str | Path | ExecutionHistory,
        parameter_overrides: dict[str, dict[str, Any]] | None = None,
        transaction_id: str | None = None,
        resume: bool = True,
    ) -> Application:
        """
        Replays a previously dumped execution history.

        Transactions are resolved from their recorded module and class name.
        The transactions are executed in the same order in which they were
        originally executed.

        Executing a history file imports the modules and resolves the classes
        named in the file. History files MUST be treated as trusted input.

        Args:
            history: An ExecutionHistory instance, a JSON string, or a path
                to a dumped execution history.
            parameter_overrides: Optional parameters used to replace masked
                or otherwise unavailable parameters.

                The key is the transaction identifier:

                    {
                        "my_module.CreateOrder": {
                            "customer_id": 10
                        }
                    }

        Returns:
            The current Application instance.

        Raises:
            ReplayError: If a transaction cannot be resolved or its recorded
                parameters cannot safely be replayed.
        """
        if isinstance(history, ExecutionHistory):
            execution_history = history
        elif isinstance(history, (str, Path)):
            execution_history = ExecutionHistory.load(history)
        else:
            raise ReplayError(
                f"Application '{self._application_id}' Replay source must be "
                "an ExecutionHistory, a JSON string, or a file path."
            )

        selected_transactions = list(execution_history.transactions)
        if not selected_transactions:
            return self

        if transaction_id:
            for index, execution in enumerate(selected_transactions):
                if execution.id == transaction_id:
                    if resume:
                        selected_transactions = selected_transactions[index:]
                    else:
                        selected_transactions = [execution]
                    break
            else:
                raise ReplayError(
                    f"Application '{self._application_id}' Transaction "
                    f"{transaction_id} not found."
                )

        parameter_overrides = parameter_overrides or {}

        prepared: list[tuple[TransactionExecution, type, dict[str, Any]]] = []
        for transaction_execution in selected_transactions:
            if not isinstance(transaction_execution, TransactionExecution):
                raise ReplayError(
                    f"Application '{self._application_id}' Replay history "
                    "contains an invalid transaction entry."
                )
            if not transaction_execution.replayable:
                raise ReplayError(
                    f"Application '{self._application_id}' Transaction "
                    f"'{transaction_execution.identifier}' cannot be replayed "
                    "because its module is not importable or one or more "
                    "parameters could not be serialized."
                )

            transaction_class = self._resolve_transaction(transaction_execution)

            parameters = dict(transaction_execution.parameters)

            overrides = parameter_overrides.get(
                transaction_execution.identifier,
                {},
            )
            if not isinstance(overrides, dict):
                raise ReplayError(
                    f"Application '{self._application_id}' Transaction "
                    f"'{transaction_execution.identifier}' has invalid "
                    "parameter overrides; expected a mapping of parameters."
                )
            parameters.update(overrides)

            masked_parameters = _masked_parameter_names(parameters)
            if masked_parameters:
                raise ReplayError(
                    f"Application '{self._application_id}' Transaction "
                    f"'{transaction_execution.identifier}' contains masked "
                    f"parameters that require explicit overrides: "
                    f"{masked_parameters}"
                )

            prepared.append((transaction_execution, transaction_class, parameters))

        for transaction_execution, transaction_class, parameters in prepared:
            LOGGER.info(f"Replaying transaction '{transaction_execution.identifier}'.")
            self.at(transaction_class, **parameters)

        return self

    def _resolve_transaction(
        self,
        transaction_execution: TransactionExecution,
    ) -> type[AbstractTransaction]:
        """
        Resolves a Transaction class from its recorded module and name.
        """
        module_name = transaction_execution.module
        identifier = transaction_execution.identifier

        if not isinstance(module_name, str) or not module_name.strip():
            raise ReplayError(
                f"Application '{self._application_id}' Unable to replay "
                f"'{identifier}': the recorded module identifier is invalid "
                f"({module_name!r})."
            )

        if (
            not isinstance(transaction_execution.name, str)
            or not transaction_execution.name.strip()
        ):
            raise ReplayError(
                f"Application '{self._application_id}' Unable to replay "
                f"'{identifier}': the recorded transaction name is invalid."
            )

        try:
            module = importlib.import_module(module_name)
        except (ImportError, ValueError, TypeError) as exception:
            raise ReplayError(
                f"Application '{self._application_id}' Unable to import module "
                f"'{module_name}' while replaying '{identifier}'. Verify that "
                "the module is installed, importable, and has not been renamed "
                "or moved."
            ) from exception

        try:
            transaction_class = getattr(
                module,
                transaction_execution.name,
            )
        except (AttributeError, TypeError) as exception:
            raise ReplayError(
                f"Application '{self._application_id}' Unable to find "
                f"transaction class '{transaction_execution.name}' in module "
                f"'{module_name}' while replaying '{identifier}'. Verify that "
                "the class has not been renamed or moved."
            ) from exception

        if not isinstance(transaction_class, type):
            raise ReplayError(
                f"Application '{self._application_id}' Resolved object "
                f"'{identifier}' is not a class (got "
                f"{type(transaction_class).__name__})."
            )

        if not issubclass(transaction_class, AbstractTransaction):
            raise ReplayError(
                f"Application '{self._application_id}' Resolved class "
                f"'{identifier}' does not inherit from AbstractTransaction."
            )

        return transaction_class

    def at(
        self,
        transaction: AbstractTransaction,
        **kwargs: dict[str, Any],
    ) -> Application:
        """
        Performs a transaction and records its execution history.

        Args:
            transaction: (AbstractTransaction): The web transaction handler.
            kwargs: (dict): It contains all the necessary data and parameters
            for the transaction.

        Returns:
            (Application)
        """
        transaction = transaction(self._driver)

        # Validate transaction parameters before execute it
        try:
            # Retrieve the expected function signature
            sig = inspect.signature(transaction.do)
            # .bind() throws a TypeError immediately if parameters don't match
            bound_args = sig.bind(**kwargs)
            # (Optional) Apply default values to the bound arguments dictionary
            bound_args.apply_defaults()
        except TypeError as e:
            raise TypeError(
                f"Application '{self._application_id}' Transaction "
                f"'{transaction.__name__}' failed ({e!s})"
            ) from e

        transaction_policy = transaction.execution_policy
        application_policy = self._policy

        dry_run = resolve_policy_value(
            transaction_policy,
            application_policy,
            "dry_run",
            GUARA_DRY_RUN,
        )
        disable = resolve_policy_value(
            transaction_policy,
            application_policy,
            "disable",
            False,
        )
        rollback_on_failure = resolve_policy_value(
            transaction_policy,
            application_policy,
            "rollback_on_failure",
            False,
        )
        retries_on_failure = resolve_policy_value(
            transaction_policy,
            application_policy,
            "retries_on_failure",
            GUARA_RETRIES_ON_FAILURE,
        )
        pacing_time = resolve_policy_value(
            transaction_policy,
            application_policy,
            "pacing_time",
            GUARA_PACING_TIME,
        )
        retry_on_exceptions = resolve_policy_value(
            transaction_policy,
            application_policy,
            "retry_on_exceptions",
            (Exception,),
        )
        continue_on_exceptions = resolve_policy_value(
            transaction_policy,
            application_policy,
            "continue_on_exceptions",
            (),
        )
        abort_on_exceptions = resolve_policy_value(
            transaction_policy,
            application_policy,
            "abort_on_exceptions",
            (),
        )

        self._dry_run = dry_run
        self._disable = disable

        transaction_info: str = get_transaction_info(transaction)
        history = self._create_transaction_execution(transaction, kwargs)
        history.start()

        if dry_run:
            LOGGER.warning("Dry run is enabled. No action will be taken on drivers.")
            history.skip()
            self._execution_history.succeed()
            return_on_dry_run = transaction_policy.return_on_dry_run
            if isinstance(return_on_dry_run, Exception):
                raise return_on_dry_run
            self._result = return_on_dry_run
            return self

        if disable:
            LOGGER.warning(
                f"Application '{self._application_id}' Transaction "
                f"'{transaction.__name__}' disabled. No execution taken."
            )
            history.skip()
            self._execution_history.succeed()
            return self

        # Preconditions must pass before the main operation runs.
        try:
            for required in transaction.requires:
                self._execute_contract_requires(kwargs, required)
        except Exception as exception:
            history.fail(exception, kwargs)
            self._execution_history.fail()
            LOGGER.error(
                "Application '%s' Transaction '%s' precondition failed.",
                self._application_id,
                transaction_info,
            )
            if GUARA_VERBOSE:
                self._log_failure_details(kwargs, exception, transaction_info)
            raise

        if any(v is not None for v in transaction_policy.to_dict().values()):
            LOGGER.warning(
                f"Application '{self._application_id}' Policy for transaction "
                f"'{transaction.__name__}': {transaction_policy.to_dict()}"
            )

        self._transaction_pool.append(transaction)

        masked_parameters = sanitize_parameters_for_log(kwargs)
        result_details = {
            "application": self._application_id,
            "transaction": transaction_info,
            "parameters": [masked_parameters],
        }

        exception: Exception | None = None
        retries: int = 0

        while retries <= retries_on_failure:
            try:
                retries += 1
                history.attempts = retries
                self._result = transaction.do(**kwargs)
                exception = None
                break
            except Exception as e:
                exception = e

                if isinstance(e, continue_on_exceptions):
                    LOGGER.warning(
                        f"Application '{self._application_id}' Transaction "
                        f"'{transaction.__name__}' continued on Exception "
                        f"({type(e)}): {sanitize_exception_message(e, kwargs)}"
                    )
                    history.fail(e, kwargs)
                    self._execution_history.fail()
                    return self

                if isinstance(e, abort_on_exceptions):
                    LOGGER.error(
                        f"Application '{self._application_id}' Transaction "
                        f"'{transaction.__name__}' aborted on Exception "
                        f"({type(e)}): {sanitize_exception_message(e, kwargs)}"
                    )
                    history.fail(e, kwargs)
                    self._execution_history.fail()
                    if GUARA_VERBOSE:
                        self._log_failure_details(kwargs, e, transaction_info)
                    if rollback_on_failure:
                        LOGGER.warning(
                            f"Application '{self._application_id}' Rolling back "
                            f"transaction '{transaction.__name__}'."
                        )
                        transaction.undo()
                    raise

                if not isinstance(e, retry_on_exceptions):
                    LOGGER.warning(
                        f"Retry Ignored. Exception ({type(e)})"
                        f" not in retry list ({retry_on_exceptions})."
                    )
                    break

                LOGGER.error(
                    f"Application '{self._application_id}' Transaction "
                    f"'{transaction_info}' failed on attempt "
                    f"{retries} / {retries_on_failure + 1}. "
                    f"Error: {type(e).__name__}: "
                    f"{sanitize_exception_message(e, kwargs)}"
                )

                if retries <= retries_on_failure:
                    LOGGER.info(
                        f"Application '{self._application_id}' Waiting "
                        f"{pacing_time}s for next retry."
                    )
                    time.sleep(pacing_time)

        if exception is not None:
            history.fail(exception, kwargs)
            LOGGER.error(
                f"Application '{self._application_id}' Transaction "
                f"'{transaction_info}' failed."
            )
            if GUARA_VERBOSE:
                self._log_failure_details(kwargs, exception, transaction_info)
            self._execution_history.fail()
            if rollback_on_failure:
                LOGGER.warning(
                    f"Application '{self._application_id}' Rolling back "
                    f"transaction '{transaction.__name__}'."
                )
                transaction.undo()
            raise exception

        # Postconditions run once, after the main operation succeeds and
        # outside the retry loop.
        try:
            for ensured in transaction.ensures:
                self._execute_contract_ensures(ensured, kwargs)
        except Exception as exception:
            history.fail(exception, kwargs)
            LOGGER.error(
                f"Application '{self._application_id}' Transaction "
                f"'{transaction_info}' failed."
            )
            if GUARA_VERBOSE:
                self._log_failure_details(kwargs, exception, transaction_info)
            self._execution_history.fail()
            if rollback_on_failure:
                LOGGER.warning(
                    f"Application '{self._application_id}' Rolling back "
                    f"transaction '{transaction.__name__}'."
                )
                transaction.undo()
            raise

        self._undo_stack.append(transaction)
        history.succeed(self._result)
        LOGGER.info(
            f"Application '{self._application_id}' Transaction "
            f"'{transaction_info}' succeeded."
        )
        if GUARA_VERBOSE:
            LOGGER.info(result_details)
        self._execution_history.succeed()
        return self

    def _log_failure_details(self, kwargs, exception, transaction_info):
        masked_parameters = sanitize_parameters_for_log(kwargs)
        result_details = {
            "application": self._application_id,
            "transaction": transaction_info,
            "parameters": [masked_parameters],
            "return": (
                f"({type(exception)}) '{sanitize_exception_message(exception, kwargs)}'"
            ),
        }
        LOGGER.error(result_details)
        LOGGER.info(self.dump_history())

    def given(
        self,
        transaction: AbstractTransaction,
        **kwargs: dict[str, Any],
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability.

        Performs a transaction.
        """
        return self.at(transaction, **kwargs)

    def when(
        self,
        transaction: AbstractTransaction,
        **kwargs: dict[str, Any],
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability.

        Performs a transaction.
        """
        return self.at(transaction, **kwargs)

    def and_(
        self,
        transaction: AbstractTransaction,
        **kwargs: dict[str, Any],
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability.

        Performs a transaction.
        """
        return self.at(transaction, **kwargs)

    def so(
        self,
        transaction: AbstractTransaction,
        **kwargs: dict[str, Any],
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability of
        transactions that represent post conditions.

        Example:
            given(HasStock).when(SellProduct).so(StockDecreased)
        """
        return self.at(transaction, **kwargs)

    def execute(
        self,
        transaction: AbstractTransaction,
        **kwargs: dict[str, Any],
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability.
        """
        return self.at(transaction, **kwargs)

    def asserts(
        self,
        assertion: IAssertion,
        expected: Any = None,
    ) -> Application:
        """
        Asserting and validating the data by implementing the
        Strategy Pattern from the Gang of Four.
        """
        if self._disable or self._dry_run:
            return self

        self._assertion = assertion()
        self._assertion.validates(self._result, expected)
        return self

    def expects(
        self,
        assertion: IAssertion,
        expected: Any = None,
    ) -> Application:
        """
        Asserting and validating the data.
        """
        return self.asserts(assertion, expected)

    def then(
        self,
        assertion: IAssertion,
        expected: Any = None,
    ) -> Application:
        """
        Asserting and validating the data.
        """
        return self.asserts(assertion, expected)

    def clear_undo_stack(self) -> None:
        """Clears the undo stack without reverting its transactions."""
        self._undo_stack.clear()

    def undo(self) -> dict[str, Any]:
        """
        Reverts actions in reverse order of execution.

        Each transaction is attempted independently. A failed rollback does
        not prevent subsequent transactions from being reverted.

        Returns:
            A dictionary containing the names of succeeded and failed
            rollback operations and their error descriptions.
        """

        result = RollbackResult()

        if self._disable or self._dry_run:
            return result.to_dict()

        while self._undo_stack:
            transaction = self._undo_stack.pop()
            transaction_name = type(transaction).__name__

            try:
                LOGGER.info(
                    f"Application '{self._application_id}' Reverting transaction "
                    f"'{transaction_name}'."
                )
                transaction.revert_action()
                result.succeeded.append(transaction_name)

            except Exception as exception:  # noqa: BLE001
                error_message = sanitize_exception_message(exception)
                result.failed.append(transaction_name)
                result.errors[transaction_name] = (
                    f"{type(exception).__name__}: {error_message}"
                )

                LOGGER.critical(
                    "Application '%s' Rollback failed for transaction '%s': %s: %s",
                    self._application_id,
                    transaction_name,
                    type(exception).__name__,
                    error_message,
                )

        return result.to_dict()
