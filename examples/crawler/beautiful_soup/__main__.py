from bs4 import BeautifulSoup

from guara import it
from guara.application import Application

from .transactions import ReadHeadings

SAMPLE = """
<nav><h2>Navigation</h2></nav>
<article>
  <h2> Getting started </h2>
  <h2> Testing locally </h2>
</article>
"""


if __name__ == "__main__":
    driver = BeautifulSoup(SAMPLE, "html.parser")
    Application(driver).at(ReadHeadings).asserts(
        it.IsEqualTo, ["Getting started", "Testing locally"]
    )
