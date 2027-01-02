import csv
from pathlib import Path

from src.crawler import crawl_catalog, generate_doc_id


class FakeResponse:
    def __init__(self, status_code: int, text: str = "", content_type: str = "text/html; charset=utf-8"):
        self.status_code = status_code
        self.text = text
        self.headers = {"Content-Type": content_type}


class FakeSession:
    def __init__(self, pages: dict[str, FakeResponse]):
        self.pages = pages

    def get(self, url: str, timeout: int = 10) -> FakeResponse:
        return self.pages.get(url, FakeResponse(404, "Not Found"))


PAGE_1 = """
<html><body>
  <article class="product_pod">
    <h3><a href="catalogue/book-a_1/index.html">Book A</a></h3>
  </article>
  <article class="product_pod">
    <h3><a href="https://external-site.com/book-ext/index.html">External</a></h3>
  </article>
  <li class="next"><a href="catalogue/page-2.html">next</a></li>
</body></html>
"""

PAGE_2 = """
<html><body>
  <article class="product_pod">
    <h3><a href="book-a_1/index.html">Book A Duplicate</a></h3>
  </article>
  <article class="product_pod">
    <h3><a href="book-b_2/index.html">Book B</a></h3>
  </article>
  <li class="next"><a href="page-2.html">next</a></li>
</body></html>
"""


def test_crawl_relative_pagination_duplicates_cycles_and_external(tmp_path: Path):
    output_csv = tmp_path / "urls.csv"
    session = FakeSession(
        {
            "https://books.toscrape.com/": FakeResponse(200, PAGE_1),
            "https://books.toscrape.com/catalogue/page-2.html": FakeResponse(200, PAGE_2),
        }
    )

    summary = crawl_catalog(
        start_url="https://books.toscrape.com/",
        output_csv=output_csv,
        delay_seconds=0,
        session=session,
    )

    assert summary == {
        "pages_visited": 2,
        "urls_found": 2,
        "duplicates_skipped": 1,
        "errors": 0,
    }

    with output_csv.open("r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    assert [r["source_url"] for r in rows] == [
        "https://books.toscrape.com/catalogue/book-a_1/index.html",
        "https://books.toscrape.com/catalogue/book-b_2/index.html",
    ]
    assert rows[0]["doc_id"] == generate_doc_id(rows[0]["source_url"])


def test_crawl_handles_http_error(tmp_path: Path):
    output_csv = tmp_path / "urls.csv"
    session = FakeSession(
        {
            "https://books.toscrape.com/": FakeResponse(500, "Server Error"),
        }
    )

    summary = crawl_catalog(
        start_url="https://books.toscrape.com/",
        output_csv=output_csv,
        delay_seconds=0,
        max_retries=1,
        session=session,
    )

    assert summary["pages_visited"] == 0
    assert summary["urls_found"] == 0
    assert summary["errors"] == 1