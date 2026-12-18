# Beautiful Soup example

The example parses a fixed HTML snippet and passes the Beautiful Soup document
to Guará as the application driver. A transaction reads the article headings,
and a Guará assertion checks the extracted values and order.
No browser, web server, or external site is needed.

From the repository root, in an activated virtual environment:

```sh
python -m pip install . beautifulsoup4
python -m examples.crawler.beautiful_soup
```

The assertion passes when the result is `["Getting started", "Testing locally"]`.
The heading outside the article is not included.
