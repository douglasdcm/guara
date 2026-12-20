# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/


from typing import ClassVar

from pytest import raises

from guara import it
from guara.policy import ApplicationPolicy, TransactionPolicy
from guara.transaction import (
    AbstractTransaction,
    Application,
    ContractError,
    PosconditionError,
    PreconditionError,
)


class Error(Exception):
    pass


class Repository:
    loggedin = True
    manager = True
    product = False


class IsUserLoggedIn(AbstractTransaction):
    def do(self, r: Repository, **kwargs):
        if not r.loggedin:
            raise Error("not logged in")
        return True


class IsManager(AbstractTransaction):
    def do(self, r: Repository, **kwargs):
        if not r.manager:
            Error("not manager")
        return True


class AreValidValuesToRegistreProduct(AbstractTransaction):
    def do(self, minimum_stock, **kwargs):
        assert minimum_stock is not None
        return True


class HasNotRegistredProduct(AbstractTransaction):
    def do(self, r: Repository, **kwargs):
        if r.product:
            raise Error("product already exist")
        return True


class ProductExists(AbstractTransaction):
    def do(self, name, r: Repository, **kwargs):
        assert name is not None
        if not r.product:
            raise Error("product not exist")
        return object()


class ProductNotNone(AbstractTransaction):
    def do(self, product=None, **kwargs):
        for v in kwargs.values():
            assert v is not None


class CreateProduct(AbstractTransaction):
    def do(self, name, price, minimum_stock, sold_by_weight, r: Repository):
        r.product = True
        return r.product


def test_transaction_run_requires_as_contract_in_main_operation():
    t = CreateProduct
    t.requires = [
        IsUserLoggedIn,
        IsManager,
        AreValidValuesToRegistreProduct,
        HasNotRegistredProduct,
    ]
    t.ensures = []
    Application().at(
        t, name="foo", price=100, minimum_stock=10, sold_by_weight=False, r=Repository()
    ).expects(it.IsTrue)


class IsUserLoggedInRaisesError(AbstractTransaction):
    def do(self, **kwargs):
        raise Error


def test_transaction_raises_error_when_run_requires():
    t = CreateProduct
    t.requires = [
        IsUserLoggedInRaisesError,
    ]
    t.ensures = []
    with raises(PreconditionError) as exception_info:
        Application().at(
            t,
            name="foo",
            price=100,
            minimum_stock=10,
            sold_by_weight=False,
            r=Repository(),
        ).expects(it.IsTrue)
    assert isinstance(exception_info.value, ContractError)
    assert isinstance(exception_info.value.__cause__, Error)


def test_transaction_run_ensures_as_contract_in_main_operation():
    t = CreateProduct
    t.requires = []
    t.ensures = [
        ProductNotNone,
    ]

    Application().at(
        t, name="foo", price=100, minimum_stock=10, sold_by_weight=False, r=Repository()
    ).expects(it.IsTrue)


class ProductExistsRaisesError(AbstractTransaction):
    def do(self, **kwargs):
        raise Error


def test_transaction_raises_error_when_run_ensures():
    t = CreateProduct
    t.requires = []
    t.ensures = [
        ProductExistsRaisesError,
    ]

    with raises(PosconditionError) as exception_info:
        Application().at(
            t,
            name="foo",
            price=100,
            minimum_stock=10,
            sold_by_weight=False,
            r=Repository(),
        ).expects(it.IsTrue)
    assert isinstance(exception_info.value, ContractError)
    assert isinstance(exception_info.value.__cause__, Error)


class CreateProductWithInnerContract(AbstractTransaction):
    requires: ClassVar = [IsManager]
    ensures: ClassVar = [ProductNotNone]

    def do(self, name, price, minimum_stock, sold_by_weight, r: Repository):
        r.product = True
        return True


def test_transaction_works_with_inner_requires_and_ensures():
    Application().at(
        CreateProductWithInnerContract,
        name="foo",
        price=100,
        minimum_stock=10,
        sold_by_weight=False,
        r=Repository(),
    ).expects(it.IsTrue)


class MyTransaction(AbstractTransaction):
    requires: ClassVar = [IsUserLoggedInRaisesError]
    ensures: ClassVar = [ProductExistsRaisesError]
    execution_policy: ClassVar = TransactionPolicy(return_on_dry_run="anything")

    def do(self):
        raise PermissionError()


def test_application_do_not_run_ensures_and_requires_when_disabled():
    app = Application(execution_policy=ApplicationPolicy(disable=True))
    (
        app.given(MyTransaction)
        .at(MyTransaction)
        .when(MyTransaction)
        .and_(MyTransaction)
        .so(MyTransaction)
        .execute(MyTransaction)
        .asserts(it.IsEqualTo, "anything")
        .expects(it.IsEqualTo, "anything")
        .then(it.IsEqualTo, "anything")
        .undo()
    )


def test_application_do_not_run_ensures_and_requires_when_dry_run():
    app = Application(execution_policy=ApplicationPolicy(dry_run=True))
    (
        app.given(MyTransaction)
        .at(MyTransaction)
        .when(MyTransaction)
        .and_(MyTransaction)
        .so(MyTransaction)
        .execute(MyTransaction)
        .asserts(it.IsEqualTo, "anything")
        .expects(it.IsEqualTo, "anything")
        .then(it.IsEqualTo, "anything")
        .undo()
    )


class ContractWithNoParameter(AbstractTransaction):
    def do(self, param1, **kwargs):
        if not param1 == "foo":
            raise Error


class MainTransaction(AbstractTransaction):
    requires: ClassVar = [ContractWithNoParameter]

    def do(self, param1, param2, **kwrags):
        return True


def test_contract_ignores_exceeding_parameters():
    app = Application()
    (app.execute(MainTransaction, param1="foo", param2="bla", extra_param="nay"))


def test_contract_ignores_exceeding_parameters_and_raise_exception():
    with raises(PreconditionError) as exception_info:
        app = Application()
        (app.execute(MainTransaction, param1="jojo", param2="bla", extra_param="nay"))
    assert isinstance(exception_info.value.__cause__, Error)


class ContractWithParameter(AbstractTransaction):
    def do(self, param10, param11, param12):
        return True


class MyMainTransactionWithoutParams(AbstractTransaction):
    requires: ClassVar = [ContractWithParameter]

    def do(self):
        return True


def test_contract_complains_about_missing_parameter():
    with raises(TypeError):
        app = Application()
        (app.execute(MyMainTransactionWithoutParams))


class MainTransactionWithKwargs(AbstractTransaction):
    requires: ClassVar = [ContractWithParameter]

    def do(self, **kwargs):
        return True


def test_contract_complains_about_kwargs_in_main_transaction():
    with raises(TypeError):
        app = Application()
        (app.execute(MainTransactionWithKwargs, foo="foo", bla="bla", jo="jo"))


def test_contract_works_when_kwargs_sent_in_main_transaction():
    app = Application()
    (app.execute(MainTransactionWithKwargs, param10="foo", param11="bla", param12="jo"))


def test_transaction_with_kwargs_compains_when_missing_paramter_shared_by_contracts():
    with raises(TypeError):
        app = Application()
        (app.execute(MainTransactionWithKwargs, param10="foo", param11="bla"))


class MainTransactionWithNamedParams(AbstractTransaction):
    requires: ClassVar = [ContractWithParameter]

    def do(self, parama, paramb, paramc):
        return True


def test_transaction_with_named_params_compains_when_missing_paramter_shared_by_contracts():
    with raises(TypeError):
        app = Application()
        (app.execute(MainTransactionWithNamedParams, parama="foo", paramb="bla"))
