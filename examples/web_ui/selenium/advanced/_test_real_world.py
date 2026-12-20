# Copyright (C) 2025-2026 Guara - All Rights Reserved
# You may use, distribute and modify this code under the
# terms of the MIT license.
# Visit: https://guara.readthedocs.io/en/latest/

from pathlib import Path

from pytest import fixture
from selenium import webdriver

from examples.web_ui.selenium.advanced import contact, home, info, setup
from guara import it
from guara.application import Application
from guara.constants import GUARA_DRY_RUN

FILE_PATH = Path(__file__).parent.resolve()


class TestJobMatchTransactions:
    def setup_method(self, method):
        driver = None
        if not GUARA_DRY_RUN:
            options = webdriver.ChromeOptions()
            options.add_argument("--headless=new")
            driver = webdriver.Chrome(options=options)
        self._app = Application(driver)
        self._app.at(
            setup.OpenApp,
            url=f"file:///{FILE_PATH}/html/index.html",
        )

    def teardown_method(self, method):
        self._app.at(setup.CloseApp)

    def test_job_match_transaction_chain(self):
        text = "software testing"
        restricted_similariy = "Best match: 87%"
        expanded_similarity = "Best match: 64%"
        content_in_english = "Curriculum text"
        content_in_portuguese = "Texto do currículo"

        self._app.at(home.ChangeToPortuguese).asserts(
            it.IsEqualTo, content_in_portuguese
        )
        self._app.at(home.ChangeToEnglish).asserts(it.IsEqualTo, content_in_english)
        self._app.at(info.NavigateTo).asserts(
            it.Contains,
            (
                "This demo application shows how Guará transactions can drive a"
                " small job-matching site."
            ),
        )
        self._app.at(home.NavigateTo).asserts(it.IsEqualTo, content_in_english)
        self._app.at(contact.NavigateTo).asserts(
            it.IsEqualTo,
            "Questions? This demo is part of the Guará examples and does not"
            " collect any data.",
        )
        self._app.at(home.NavigateTo).asserts(it.IsEqualTo, content_in_english)
        self._app.at(
            home.DoRestrictedSearch, text=text, wait_for=restricted_similariy
        ).asserts(it.IsEqualTo, restricted_similariy)
        self._app.at(home.NavigateTo).asserts(it.IsEqualTo, content_in_english)
        self._app.at(
            home.DoExpandedSearch, text=text, wait_for=expanded_similarity
        ).asserts(it.IsEqualTo, expanded_similarity)
        self._app.at(home.NavigateTo).asserts(it.IsEqualTo, content_in_english)


@fixture
def setup_application():
    configuration = {
        "url": f"file:///{FILE_PATH}/html/index.html",
        "window_width": 1094,
        "window_height": 765,
        "implicitly_wait": 0.5,
    }
    driver = None
    if not GUARA_DRY_RUN:
        options = webdriver.ChromeOptions()
        options.add_argument("--headless=new")
        driver = webdriver.Chrome(options=options)
    app = Application(driver)
    app.at(setup.OpenApp, **configuration)
    yield app
    app.at(setup.CloseApp, screenshot_filename="./captures/guara-my-picture")


def test_job_match_transaction_builder(setup_application):
    app: Application = setup_application
    text = "software testing"
    restricted_similariy = "Best match: 87%"
    expanded_similarity = "Best match: 64%"
    content_in_english = "Curriculum text"
    content_in_portuguese = "Texto do currículo"

    app.at(home.ChangeToPortuguese).asserts(it.IsEqualTo, content_in_portuguese).at(
        home.ChangeToEnglish
    ).asserts(it.IsEqualTo, content_in_english).at(info.NavigateTo).asserts(
        it.Contains,
        (
            "This demo application shows how Guará transactions can drive a"
            " small job-matching site."
        ),
    ).at(home.NavigateTo).asserts(it.IsEqualTo, content_in_english).at(
        contact.NavigateTo
    ).asserts(
        it.IsEqualTo,
        "Questions? This demo is part of the Guará examples and does not"
        " collect any data.",
    ).at(home.NavigateTo).asserts(it.IsEqualTo, content_in_english).at(
        home.DoRestrictedSearch, text=text, wait_for=restricted_similariy
    ).asserts(it.IsEqualTo, restricted_similariy).at(home.NavigateTo).asserts(
        it.IsEqualTo, content_in_english
    ).at(home.DoExpandedSearch, text=text, wait_for=expanded_similarity).asserts(
        it.IsEqualTo, expanded_similarity
    ).at(home.NavigateTo).asserts(it.IsEqualTo, content_in_english)
