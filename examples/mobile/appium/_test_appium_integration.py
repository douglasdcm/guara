# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

from pathlib import Path

from home import SubmitTextAppium
from pytest import mark
from setup import CloseAppiumApp, OpenAppiumApp

from guara import it
from guara.application import Application
from guara.constants import GUARA_DRY_RUN


@mark.skipif(not GUARA_DRY_RUN, reason="Dry run is disabled")
class TestAppiumIntegration:
    def setup_method(self, method):
        # Lazy import to avoid installation of the library

        file_path = Path(__file__).resolve()
        desired_caps = {
            "platformName": "Android",
            "deviceName": "emulator-5554",
            "browserName": "Chrome",
            "app": "/absolute/path/to/sample.apk",
            "automationName": "UiAutomator2",
            "noReset": True,
            "appWaitActivity": "*",
            "goog:chromeOptions": {"args": ["--headless"]},
        }
        self.driver = None
        if not GUARA_DRY_RUN:
            from appium import webdriver

            self.driver = webdriver.Remote(
                "http://localhost:4723/wd/hub", desired_capabilities=desired_caps
            )
        self._app = Application(self.driver)
        self._app.at(OpenAppiumApp, url=f"file:///{file_path}/sample.html")

    def teardown_method(self, method):
        self._app.at(CloseAppiumApp)

    def test_local_page(self):
        text = "guara"
        self._app.at(SubmitTextAppium, text=text).asserts(
            it.IsEqualTo, f"It works! {text}!"
        )
        self._app.at(SubmitTextAppium, text=text).asserts(it.IsNotEqualTo, "Any")
