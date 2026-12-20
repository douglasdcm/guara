# Copyright (C) 2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import subprocess
import sys


def _run_script(script, env=None):
    return subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


def test_importing_guara_preserves_host_root_logging_configuration():
    script = """
import logging

root = logging.getLogger()
handler = logging.StreamHandler()
root.addHandler(handler)
root.setLevel(logging.WARNING)
before_handlers = list(root.handlers)
before_level = root.level

import guara

assert list(root.handlers) == before_handlers
assert root.level == before_level
assert logging.root.manager.disable == 0
assert guara.LOGGER is logging.getLogger("guara")
print("OK")
"""
    result = _run_script(script)
    assert result.returncode == 0, result.stderr
    assert "OK" in result.stdout


def test_configure_logging_is_opt_in_and_emits_guara_format():
    script = """
import logging
import guara

logger = logging.getLogger("guara.test")
guara.configure_logging(level=logging.INFO)
logger.info("hello from guara")
"""
    result = _run_script(script)
    assert result.returncode == 0, result.stderr
    assert "INFO hello from guara" in result.stderr
    first_line = result.stderr.strip().splitlines()[-1]
    assert first_line[:4].isdigit()
    assert "-" in first_line.split("INFO")[0]


def test_configure_logging_respects_guara_disable_logs_without_disabling_other_loggers():
    script = """
import logging
import os
import sys

os.environ["GUARA_DISABLE_LOGS"] = "true"

other = logging.getLogger("host.other")
other.propagate = False
other.setLevel(logging.INFO)
handler = logging.StreamHandler(sys.stdout)
other.addHandler(handler)

root = logging.getLogger()
root.setLevel(logging.INFO)
root.addHandler(logging.StreamHandler(sys.stdout))

import guara

guara.configure_logging(level=logging.INFO)

assert guara.LOGGER.disabled is True
assert guara.LOGGER.propagate is False
assert logging.root.manager.disable == 0
logging.getLogger("guara.transaction").info("guara log should be suppressed")
other.info("host logger still emits")
print("OK")
"""
    result = _run_script(script)
    assert result.returncode == 0, result.stderr
    assert "guara log should be suppressed" not in result.stdout
    assert "guara log should be suppressed" not in result.stderr
    assert "host logger still emits" in result.stdout
    assert "OK" in result.stdout
