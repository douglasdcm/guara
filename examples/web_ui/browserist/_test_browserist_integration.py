# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

from pathlib import Path

from pytest import mark

from examples.web_ui.browserist import home, setup
from guara import it
from guara.application import Application
from guara.constants import GUARA_DRY_RUN


@mark.skipif(not GUARA_DRY_RUN, reason="Dry run is disabled")
class TestBrowseristIntegration:
    def setup_method(self, method):

        file_path = Path(__file__).parent.parent.resolve()
        driver = None
        if not GUARA_DRY_RUN:
            # Lazy import as Browserist is not compatible with Python 3.7
            from browserist import Browser, BrowserSettings

            driver = Browser(BrowserSettings(headless=True))
        self._app = Application(driver)
        self._app.at(
            setup.OpenApp,
            url=f"file:///{file_path}/sample.html",
            window_width=1094,
            window_height=765,
            implicitly_wait=0.5,
        ).asserts(it.IsEqualTo, "Sample page")

    def teardown_method(self, method):
        self._app.at(setup.CloseApp)

    def test_local_page(self):
        text = "guara"
        self._app.at(home.SubmitText, text=text).asserts(
            it.IsEqualTo, f"It works! {text}!"
        )
        self._app.at(home.SubmitText, text=text).asserts(it.IsNotEqualTo, "Any")
