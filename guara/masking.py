# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

"""Shared helpers for masking sensitive values in logs and execution history."""

from __future__ import annotations

import re
from typing import Any, Iterable

from guara.constants import SECRET_DEFAULT_VALUE

SENSITIVE_KEY_PARTS = ("secret", "password", "mask", "token", "api_key")

_SENSITIVE_ASSIGNMENT_PATTERN = re.compile(
    r"(?i)\b([A-Za-z0-9_]*(?:secret|password|mask|token|api_key)[A-Za-z0-9_]*)"
    r"(\s*[:=]\s*)(['\"]?)([^,'\"\s\)\}\]]+)\3"
)


def is_sensitive_key(key: Any) -> bool:
    """Returns whether a mapping key should be treated as sensitive."""
    if not isinstance(key, str):
        return False
    lowered = key.lower()
    return any(part in lowered for part in SENSITIVE_KEY_PARTS)


def mask_value(value: Any) -> Any:
    """Returns a recursively masked copy of a value without mutating it."""
    if isinstance(value, dict):
        masked = {}
        for key, item in value.items():
            if is_sensitive_key(key):
                masked[key] = SECRET_DEFAULT_VALUE
            else:
                masked[key] = mask_value(item)
        return masked
    if isinstance(value, list):
        return [mask_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(mask_value(item) for item in value)
    return value


def mask_parameters(parameters: dict[str, Any] | None) -> dict[str, Any]:
    """Returns a masked copy of transaction parameters."""
    if not parameters:
        return {}
    return mask_value(dict(parameters))


def _collect_scalar_strings(value: Any, collected: list[str]) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if is_sensitive_key(key):
                _collect_sensitive_from_value(item, collected)
            else:
                _collect_scalar_strings(item, collected)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _collect_scalar_strings(item, collected)


def _collect_sensitive_from_value(value: Any, collected: list[str]) -> None:
    if isinstance(value, dict):
        for item in value.values():
            _collect_sensitive_from_value(item, collected)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _collect_sensitive_from_value(item, collected)
    elif value is not None:
        text = str(value)
        if text:
            collected.append(text)


def collect_sensitive_values(context: Any) -> list[str]:
    """Collects string values stored under sensitive keys in context."""
    collected: list[str] = []
    if isinstance(context, dict):
        for key, value in context.items():
            if is_sensitive_key(key):
                _collect_sensitive_from_value(value, collected)
            else:
                _collect_scalar_strings(value, collected)
    elif isinstance(context, (list, tuple)):
        for item in context:
            _collect_scalar_strings(item, collected)
    elif context is not None:
        _collect_scalar_strings(context, collected)

    # Redact longer values first to avoid partial replacements.
    unique_values = {value for value in collected if value}
    return sorted(unique_values, key=len, reverse=True)


def sanitize_text(
    text: Any,
    sensitive_values: Iterable[str] | None = None,
) -> str:
    """Removes sensitive values and key assignments from text."""
    sanitized = str(text)

    if sensitive_values:
        for value in sorted(
            {str(item) for item in sensitive_values if str(item)},
            key=len,
            reverse=True,
        ):
            sanitized = sanitized.replace(value, SECRET_DEFAULT_VALUE)

    return _SENSITIVE_ASSIGNMENT_PATTERN.sub(
        lambda match: (
            f"{match.group(1)}{match.group(2)}"
            f"{match.group(3)}{SECRET_DEFAULT_VALUE}{match.group(3)}"
        ),
        sanitized,
    )


def sanitize_parameters_for_log(parameters: Any) -> Any:
    """Returns a log-safe, recursively masked copy of parameters."""
    masked = mask_parameters(parameters) if isinstance(parameters, dict) else parameters
    return _sanitize_log_value(masked, parameters)


def _sanitize_log_value(value: Any, context: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {key: _sanitize_log_value(item, context) for key, item in value.items()}
    if isinstance(value, list):
        return [_sanitize_log_value(item, context) for item in value]
    if isinstance(value, tuple):
        return tuple(_sanitize_log_value(item, context) for item in value)
    return sanitize_repr(value, context)


def sanitize_repr(value: Any, context: Any = None) -> str:
    """Returns a sanitized representation of an arbitrary value."""
    return sanitize_text(repr(value), collect_sensitive_values(context))


def sanitize_exception_message(
    exception: BaseException,
    context: Any = None,
) -> str:
    """Returns a sanitized exception message for logs and history."""
    return sanitize_text(str(exception), collect_sensitive_values(context))


def serialize_value(
    value: Any,
    context: Any = None,
) -> tuple[Any, bool]:
    """
    Converts a value into JSON-compatible data.

    Returns:
        A tuple of ``(serialized_value, serializable)``. The second item is
        false when any part of the value required a safe string
        representation, in which case the history entry cannot be replayed.
    """
    if value is None or isinstance(value, (str, int, float, bool)):
        return value, True
    if isinstance(value, dict):
        serialized = {}
        serializable = True
        for key, item in value.items():
            item_value, item_serializable = serialize_value(item, context)
            serialized[key] = item_value
            serializable = serializable and item_serializable
        return serialized, serializable
    if isinstance(value, list):
        serialized_list = []
        serializable = True
        for item in value:
            item_value, item_serializable = serialize_value(item, context)
            serialized_list.append(item_value)
            serializable = serializable and item_serializable
        return serialized_list, serializable
    if isinstance(value, tuple):
        serialized_tuple = []
        serializable = True
        for item in value:
            item_value, item_serializable = serialize_value(item, context)
            serialized_tuple.append(item_value)
            serializable = serializable and item_serializable
        return tuple(serialized_tuple), serializable
    return sanitize_repr(value, context), False


def contains_masked_value(value: Any) -> bool:
    """Returns whether a value contains the secret placeholder."""
    if value == SECRET_DEFAULT_VALUE:
        return True
    if isinstance(value, dict):
        return any(contains_masked_value(item) for item in value.values())
    if isinstance(value, (list, tuple)):
        return any(contains_masked_value(item) for item in value)
    return False
