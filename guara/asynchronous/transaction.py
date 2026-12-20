# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

"""
The module that has all of the transactions.
"""

from __future__ import annotations

import copy
from contextlib import suppress
from logging import Logger, getLogger
from typing import Any, Coroutine

from guara.asynchronous.abstract_transaction import AbstractTransaction
from guara.asynchronous.it import IAssertion
from guara.constants import GUARA_DRY_RUN, GUARA_VERBOSE
from guara.masking import sanitize_exception_message, sanitize_parameters_for_log
from guara.policy import ApplicationPolicy, resolve_policy_value
from guara.utils import get_transaction_info

LOGGER: Logger = getLogger(__name__)


class Application:
    def __init__(
        self,
        driver: Any = None,
        report_on_init=None,
        report_on_exit=None,
        disable=False,
        dry_run=False,
        name=None,
        execution_policy: ApplicationPolicy | None = None,
    ):
        """
        Initializing the application with a driver.

        Args:
            driver: (Any): It is a driver that is used to interact with the system being under test.

            report_on_init (str): The message to be reported when the application
             instance is initialized.

            report_on_exit (str): The message to be reported when the application
             instance is destroyed.

            execution_policy (ApplicationPolicy): Default policy applied to
             transactions.
        """

        self._driver: Any = driver
        """
        It is the driver that has a transaction.
        """

        self._result: Any = None
        """
        It is the result data of the last transaction.
        """

        self._coroutines: list[dict[str, Coroutine[None, None, Any | None]]] = []
        """
        The list of transactions that are performed.
        """

        self._TRANSACTION: str = "transaction"
        """
        Transaction header
        """

        self._ASSERTION: str = "assertion"
        """
        Assertion header
        """

        self._kwargs: dict[str, Any] = None
        """
        It contains all the necessary data and parameters for the
        transaction.
        """

        self._transaction_name: str | None = None
        """
        The name of the transaction.
        """

        self._it: IAssertion = None
        """
        The interface of the Assertion
        """

        self._expected: Any = None
        """
        The expected data
        """

        self._transaction: AbstractTransaction
        """
        The web transaction handler
        """

        self._policy = (
            copy.copy(execution_policy)
            if execution_policy is not None
            else ApplicationPolicy()
        )
        if disable and self._policy.disable is None:
            self._policy.disable = True
        if dry_run and self._policy.dry_run is None:
            self._policy.dry_run = True

        self._disable = self._policy.disable
        self._dry_run = self._policy.dry_run

        if name:
            LOGGER.info(f"Application {name} running.")

        if report_on_init:
            LOGGER.info(report_on_init)

        self._report_on_exit = report_on_exit

    def __del__(self):
        if self._report_on_exit:
            LOGGER.info(self._report_on_exit)

    @property
    def result(self) -> Any:
        """
        It is the result data of the last transaction.
        """
        return self._result

    def at(
        self, transaction: AbstractTransaction, **kwargs: dict[str, Any]
    ) -> Application:
        """
        Executing each transaction.

        Args:
            transaction: (AbstractTransaction): The web transaction handler.
            kwargs: (dict): It contains all the necessary data and parameters for the transaction.

        Returns:
            (Application)
        """
        self._transaction = transaction(self._driver)
        self._kwargs = dict(kwargs)
        self._transaction_name = get_transaction_info(self._transaction)

        transaction_policy = self._transaction.execution_policy
        dry_run = resolve_policy_value(
            transaction_policy,
            self._policy,
            "dry_run",
            GUARA_DRY_RUN,
        )
        disable = resolve_policy_value(
            transaction_policy,
            self._policy,
            "disable",
            False,
        )
        self._dry_run = dry_run
        self._disable = disable

        if disable:
            LOGGER.warning(
                f"Transaction '{self._transaction_name}' disabled. No execution taken."
            )
            return self

        if dry_run:
            LOGGER.warning("Dry run is enabled. No action will be taken on drivers.")
            return_on_dry_run = transaction_policy.return_on_dry_run
            if return_on_dry_run is None:
                return_on_dry_run = getattr(
                    self._transaction, "return_on_dry_run", None
                )
            if isinstance(return_on_dry_run, Exception):
                raise return_on_dry_run
            self._result = return_on_dry_run
            return self

        coroutine: Coroutine[None, None, Any] = self._transaction.do(**kwargs)
        self._coroutines.append(
            {
                self._TRANSACTION: coroutine,
                "transaction_name": self._transaction_name,
                "parameters": sanitize_parameters_for_log(kwargs),
                "context": dict(kwargs),
                "policy": copy.copy(transaction_policy),
            }
        )
        return self

    def given(
        self, transaction: AbstractTransaction, **kwargs: dict[str, Any]
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability.
        """
        return self.at(transaction, **kwargs)

    def execute(
        self, transaction: AbstractTransaction, **kwargs: dict[str, Any]
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability.
        """
        return self.at(transaction, **kwargs)

    def when(
        self, transaction: AbstractTransaction, **kwargs: dict[str, Any]
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability.

        Performs a transaction.

        Args:
            transaction: (AbstractTransaction): The web transaction handler.
            kwargs: (dict): It contains all the necessary data and parameters for the transaction.

        Returns:
            (Application)
        """
        return self.at(transaction, **kwargs)

    def and_(
        self, transaction: AbstractTransaction, **kwargs: dict[str, Any]
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability.

        Performs a transaction.

        Args:
            transaction: (AbstractTransaction): The web transaction handler.
            kwargs: (dict): It contains all the necessary data and parameters for the transaction.

        Returns:
            (Application)
        """
        return self.at(transaction, **kwargs)

    def so(
        self, transaction: AbstractTransaction, **kwargs: dict[str, Any]
    ) -> Application:
        """
        Same as the `at` method. Introduced for better readability of transactions that
        represent post conditions. Performs a transaction.

        Example:
            given(HasStock).when(SellProduct).so(StockDecreased).perform()

        Args:
            transaction: (AbstractTransaction): The web transaction handler.
            kwargs: (dict): It contains all the necessary data and parameters for the transaction.

        Returns:
            (Application)
        """
        return self.at(transaction, **kwargs)

    def asserts(self, it: IAssertion, expected: Any = None) -> Application:
        """
        Asserting the data that is performed by the transaction
        against its expected value.

        Args:
            it: (IAssertion): The interface of the Assertion.
            expected: (Any): The expected data.

        Returns:
            (Application)
        """
        if self._disable or self._dry_run:
            return self

        self._it = it()
        self._expected = expected
        coroutine: Coroutine[None, None, None] = self._it.validates(self, expected)
        self._coroutines.append(
            {
                self._ASSERTION: coroutine,
                "assertion_name": self._it.__class__.__name__,
            }
        )
        return self

    def expects(self, it: IAssertion, expected: Any = None) -> Application:
        """
        Same as the `asserts` method.
        """
        return self.asserts(it, expected)

    def then(self, it: IAssertion, expected: Any = None) -> Application:
        """
        Asserting the data that is performed by the transaction
        against its expected value.

        Args:
            it: (IAssertion): The interface of the Assertion.
            expected: (Any): The expected data.

        Returns:
            (Application)
        """
        return self.asserts(it, expected)

    async def perform(self) -> Application:
        """
        Executing all of the coroutines.

        Returns:
            (Application)
        """
        records = self._coroutines
        try:
            for index in range(0, len(records), 1):
                if records[index].get(self._TRANSACTION):
                    await self.get_transaction(index)
                if records[index].get(self._ASSERTION):
                    await self.get_assertion(index)
        finally:
            for record in records:
                for kind in (self._TRANSACTION, self._ASSERTION):
                    coroutine = record.get(kind)
                    if coroutine is not None:
                        with suppress(Exception):
                            coroutine.close()
            self._coroutines.clear()
        return self

    async def get_transaction(self, index: int) -> None:
        """
        Retrieving the transaction from the coroutine.

        Args:
            index: (int): The index of the current coroutine.

        Returns:
            (None)
        """
        record = self._coroutines[index]
        transaction: Coroutine[None, None, Any] = record.get(self._TRANSACTION)
        transaction_name = record.get("transaction_name", self._transaction_name)
        masked_kwargs = record.get("parameters")
        if masked_kwargs is None:
            masked_kwargs = sanitize_parameters_for_log(self._kwargs or {})
        result_details = {
            "transaction": transaction_name,
            "parameters": masked_kwargs,
        }
        try:
            self._result = await transaction
            LOGGER.info(f"Transaction '{transaction_name}' succeeded.")
            if GUARA_VERBOSE:
                LOGGER.info(result_details)
        except Exception as e:
            sanitized_error = sanitize_exception_message(
                e, record.get("context") or self._kwargs
            )
            details = {
                "transaction": transaction_name,
                "parameters": masked_kwargs,
                "return": f"({type(e)}) '{sanitized_error}'",
                "status": "failed",
            }
            LOGGER.error(details)
            raise

    async def get_assertion(self, index: int) -> None:
        """
        Retrieving the assertion from the coroutine.

        Args:
            index: (int): The index of the current coroutine.

        Returns:
            (None)
        """
        assertion: Coroutine[None, None, None] = self._coroutines[index].get(
            self._ASSERTION
        )
        if assertion:
            return await assertion
