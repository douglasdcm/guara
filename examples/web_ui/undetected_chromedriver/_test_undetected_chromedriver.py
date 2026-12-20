# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

import undetected_chromedriver as uc
from pytest import mark

from examples.web_ui.undetected_chromedriver import actions, setup
from guara import it
from guara.application import Application
from guara.constants import GUARA_DRY_RUN


@mark.skip(
    reason="https://github.com/ultrafunkamsterdam/undetected-chromedriver/issues/2163"
)
class TestUndetectedChromeDriver:
    def setup_method(self, method):
        driver = None
        if not GUARA_DRY_RUN:
            driver = uc.Chrome(headless=True)
        self._app = Application(driver)
        self._app._driver = self._app.at(setup.OpenBrowserTransaction)._driver

    def teardown_method(self, method):
        self._app.at(setup.CloseBrowserTransaction)

    @mark.parametrize("query", ["Guara framework", "undetected-chromedriver"])
    def test_google_search(self, query):

        self._app.at(actions.SearchGoogle, query=query).asserts(
            it.Contains, "https://www.google.com/search"
        )
