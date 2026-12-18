from guara.abstract_transaction import AbstractTransaction


class ReadHeadings(AbstractTransaction):
    def do(self):
        headings = self._driver.select("article h2")
        return [heading.get_text(strip=True) for heading in headings]
