# Copyright (C) 2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import logging

import pytest

from guara.asynchronous.transaction import (
    AbstractTransaction as AsyncAbstractTransaction,
)
from guara.asynchronous.transaction import Application as AsyncApplication
from guara.constants import SECRET_DEFAULT_VALUE
from guara.masking import (
    is_sensitive_key,
    mask_parameters,
    sanitize_exception_message,
    sanitize_repr,
    sanitize_text,
)
from guara.transaction import AbstractTransaction, Application


class CapturingTransaction(AbstractTransaction):
    received = None

    def do(self, payload):
        type(self).received = payload
        return payload


class SensitiveExceptionTransaction(AbstractTransaction):
    def do(self, password):
        raise ValueError(f"login failed for {password}")


class ReprSecret:
    def __init__(self):
        self.secret = "s3cr3t-value"
        self.token = "tok-abc"

    def __repr__(self):
        return f"ReprSecret(secret='{self.secret}', token='{self.token}')"


def test_mask_parameters_is_recursive_and_does_not_mutate_input():
    original = {
        "name": "Ada",
        "password": "pw",
        "nested": {
            "api_key": "key",
            "list": [{"TOKEN": "tok"}, {"mask_me": "hidden"}, ("x", "secret")],
        },
    }

    masked = mask_parameters(original)

    assert masked["name"] == "Ada"
    assert masked["password"] == SECRET_DEFAULT_VALUE
    assert masked["nested"]["api_key"] == SECRET_DEFAULT_VALUE
    assert masked["nested"]["list"][0]["TOKEN"] == SECRET_DEFAULT_VALUE
    assert masked["nested"]["list"][1]["mask_me"] == SECRET_DEFAULT_VALUE
    assert masked["nested"]["list"][2] == ("x", "secret")
    assert original["password"] == "pw"
    assert original["nested"]["api_key"] == "key"
    assert original["nested"]["list"][0]["TOKEN"] == "tok"


@pytest.mark.parametrize(
    "key", ["secret", "my_Password", "MASKED", "auth_token", "API_KEY"]
)
def test_sensitive_key_matching_is_case_insensitive(key):
    assert is_sensitive_key(key)


def test_non_sensitive_key_is_not_masked():
    assert not is_sensitive_key("username")


def test_sanitize_text_and_exception_message_redact_literals_and_assignments():
    text = "failed for s3cr3t with password='other' and token=abc"
    sanitized = sanitize_text(text, ["s3cr3t"])
    assert "s3cr3t" not in sanitized
    assert "other" not in sanitized
    assert "abc" not in sanitized
    assert SECRET_DEFAULT_VALUE in sanitized

    exception_message = sanitize_exception_message(
        ValueError("login failed for s3cr3t"), {"password": "s3cr3t"}
    )
    assert "s3cr3t" not in exception_message
    assert SECRET_DEFAULT_VALUE in exception_message


def test_sanitize_repr_redacts_sensitive_fields():
    sanitized = sanitize_repr(ReprSecret())
    assert "s3cr3t-value" not in sanitized
    assert "tok-abc" not in sanitized
    assert "secret" in sanitized
    assert "token" in sanitized
    assert SECRET_DEFAULT_VALUE in sanitized


def test_sync_history_and_logs_mask_nested_values_and_keep_original(caplog):
    caplog.set_level(logging.INFO)
    payload = {
        "user": {"password": "s3cr3t", "token": "tok"},
        "name": "Ada",
    }

    app = Application().at(CapturingTransaction, payload=payload)

    assert CapturingTransaction.received["user"]["password"] == "s3cr3t"
    assert CapturingTransaction.received is payload
    assert payload["user"]["password"] == "s3cr3t"

    transaction = app.history.transactions[-1]
    assert transaction.parameters["payload"]["user"]["password"] == SECRET_DEFAULT_VALUE
    assert transaction.parameters["payload"]["user"]["token"] == SECRET_DEFAULT_VALUE
    assert transaction.parameters["payload"]["name"] == "Ada"
    assert "s3cr3t" not in app.dump_history()
    assert "s3cr3t" not in caplog.text
    assert SECRET_DEFAULT_VALUE in caplog.text


def test_sync_exception_message_is_sanitized_in_history_and_logs(caplog):
    caplog.set_level(logging.ERROR)
    app = Application()
    with pytest.raises(ValueError):
        app.at(SensitiveExceptionTransaction, password="s3cr3t")

    entry = app.history.transactions[-1]
    assert entry.status == "failed"
    assert "s3cr3t" not in entry.exception_message
    assert SECRET_DEFAULT_VALUE in entry.exception_message
    assert "s3cr3t" not in caplog.text
    assert SECRET_DEFAULT_VALUE in caplog.text


def test_non_serializable_parameter_masks_repr_and_marks_non_replayable(caplog):
    caplog.set_level(logging.INFO)
    app = Application().at(CapturingTransaction, payload=ReprSecret())

    entry = app.history.transactions[-1]
    assert entry.replayable is False
    dumped = app.dump_history()
    assert "s3cr3t-value" not in dumped
    assert "tok-abc" not in dumped
    assert "s3cr3t-value" not in caplog.text
    assert "tok-abc" not in caplog.text
    assert SECRET_DEFAULT_VALUE in dumped


class AsyncCapturingTransaction(AsyncAbstractTransaction):
    async def do(self, payload):
        return payload


class AsyncSensitiveExceptionTransaction(AsyncAbstractTransaction):
    async def do(self, password):
        raise ValueError(f"async failed for {password}")


@pytest.mark.asyncio
async def test_async_logs_mask_nested_values_and_exceptions(caplog):
    caplog.set_level(logging.INFO)
    payload = {"password": "s3cr3t", "name": "Ada"}
    await AsyncApplication().at(AsyncCapturingTransaction, payload=payload).perform()
    assert "s3cr3t" not in caplog.text
    assert SECRET_DEFAULT_VALUE in caplog.text
    assert payload["password"] == "s3cr3t"

    caplog.clear()
    caplog.set_level(logging.ERROR)
    with pytest.raises(ValueError):
        await (
            AsyncApplication()
            .at(AsyncSensitiveExceptionTransaction, password="s3cr3t")
            .perform()
        )
    assert "s3cr3t" not in caplog.text
    assert SECRET_DEFAULT_VALUE in caplog.text
