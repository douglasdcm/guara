from bs4 import BeautifulSoup

from guara.abstract_transaction import AbstractTransaction


class ReadHeadings(AbstractTransaction):
    def do(self, html):
        soup = BeautifulSoup(html, "html.parser")
        return [heading.get_text(strip=True) for heading in soup.select("article h2")]
