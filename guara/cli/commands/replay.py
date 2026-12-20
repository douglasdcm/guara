from __future__ import annotations

import importlib
import json
from logging import Logger, getLogger
from pathlib import Path

from guara.transaction import Application

LOGGER: Logger = getLogger(__name__)


def load_driver(path: str):
    try:
        module_name, factory_name = path.split(":", 1)
    except ValueError as exc:
        raise ValueError(
            "Driver must use the format 'module:function'. "
            "Example: drivers:create_driver"
        ) from exc

    try:
        module = importlib.import_module(module_name)
    except ImportError as exc:
        raise ValueError(
            f"Unable to import driver module '{module_name}': {exc}"
        ) from exc

    try:
        factory = getattr(module, factory_name)
    except AttributeError as exc:
        raise ValueError(
            f"Driver factory '{factory_name}' was not found in module '{module_name}'."
        ) from exc

    return factory()


def load_parameter_overrides(path: str | None) -> dict | None:
    if not path:
        return None

    overrides_path = Path(path)
    if not overrides_path.is_file():
        raise ValueError(f"Parameter overrides file not found: '{path}'")

    try:
        with overrides_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Parameter overrides file '{path}' is not valid JSON: {exc}"
        ) from exc
    except OSError as exc:
        raise ValueError(
            f"Unable to read parameter overrides file '{path}': {exc}"
        ) from exc

    if not isinstance(data, dict):
        raise TypeError(
            f"Parameter overrides file '{path}' must contain a JSON object."
        )
    return data


def replay(args):
    history_path = getattr(args, "file", None)
    if not history_path:
        raise ValueError("A history file is required; use --file PATH.")
    if not Path(history_path).is_file():
        raise ValueError(f"History file not found: '{history_path}'")

    driver = load_driver(args.driver) if args.driver else None
    overrides = load_parameter_overrides(getattr(args, "parameter_overrides", None))

    LOGGER.warning(
        "Replay imports modules and resolves transaction classes named in the "
        "history file. Treat history files as trusted input."
    )

    Application(driver).replay(
        history_path,
        parameter_overrides=overrides,
        transaction_id=getattr(args, "id", None),
        resume=getattr(args, "resume", True),
    )
