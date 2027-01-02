from __future__ import annotations

import argparse
import csv
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse, urlunparse

import requests
from bs4 import BeautifulSoup

DEFAULT_START_URL = "https://books.toscrape.com/"
DEFAULT_OUTPUT_CSV = Path("data/processed/urls.csv")
DEFAULT_DELAY_SECONDS = 1.0
DEFAULT_TIMEOUT_SECONDS = 10
DEFAULT_MAX_RETRIES = 3

CSV_FIELDNAMES = ["doc_id", "source_url", "catalogue_url", "discovered_at"]


def normalize_url(url: str) -> str:
    """Elimina fragmentos y normaliza el esquema/host de una URL."""
    parsed = urlparse(url)
    return urlunparse(
        (parsed.scheme.lower(), parsed.netloc.lower(), parsed.path, "", parsed.query, "")
    )


def generate_doc_id(source_url: str) -> str:
    """Genera un identificador estable (primeros 12 caracteres del SHA-256) a partir de la URL normalizada."""
    normalized = normalize_url(source_url)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:12]


def is_within_scope(url: str, allowed_netloc: str) -> bool:
    """Verifica que la URL pertenezca al mismo dominio y use HTTP/HTTPS."""
    parsed = urlparse(url)
    return parsed.scheme in {"http", "https"} and parsed.netloc.lower() == allowed_netloc


def _fetch_html(
    url: str,
    session: Any,
    timeout_seconds: int,
    max_retries: int,
) -> str | None:
    """Descarga el HTML de una página de catálogo con reintentos y backoff exponencial."""
    for attempt in range(1, max_retries + 1):
        try:
            response = session.get(url, timeout=timeout_seconds)
            if response.status_code == 200:
                content_type = response.headers.get("Content-Type", "")
                if "text/html" not in content_type.lower():
                    return None
                return response.text

            if response.status_code in {429, 500, 502, 503, 504}:
                retry_after = response.headers.get("Retry-After")
                wait_time = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** (attempt - 1)
                if attempt < max_retries:
                    time.sleep(wait_time)
                    continue
            return None
        except requests.RequestException:
            if attempt < max_retries:
                time.sleep(2 ** (attempt - 1))
                continue
            return None
    return None


def _extract_book_urls(html: str, page_url: str, allowed_netloc: str) -> list[str]:
    """Extrae y resuelve URLs relativas de las fichas de libros dentro de la página."""
    soup = BeautifulSoup(html, "html.parser")
    book_urls: list[str] = []
    for link in soup.select("article.product_pod h3 a[href]"):
        href = link.get("href", "").strip()
        if not href:
            continue
        absolute_url = normalize_url(urljoin(page_url, href))
        if is_within_scope(absolute_url, allowed_netloc):
            book_urls.append(absolute_url)
    return book_urls


def _extract_next_page_url(html: str, page_url: str, allowed_netloc: str) -> str | None:
    """Extrae y resuelve el enlace de la siguiente página (`li.next a`)."""
    soup = BeautifulSoup(html, "html.parser")
    next_link = soup.select_one("li.next a[href]")
    if not next_link:
        return None
    href = next_link.get("href", "").strip()
    if not href:
        return None
    next_url = normalize_url(urljoin(page_url, href))
    if not is_within_scope(next_url, allowed_netloc):
        return None
    return next_url


def crawl_catalog(
    start_url: str = DEFAULT_START_URL,
    output_csv: Path = DEFAULT_OUTPUT_CSV,
    delay_seconds: float = DEFAULT_DELAY_SECONDS,
    timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    max_retries: int = DEFAULT_MAX_RETRIES,
    session: Any | None = None,
) -> dict[str, int]:
    """Recorre la paginación del catálogo, resuelve URLs relativas, descarta duplicados/ciclos,
    escribe `urls.csv` en UTF-8 y devuelve un resumen con:
    `pages_visited`, `urls_found`, `duplicates_skipped` y `errors`.
    El parámetro opcional `session` permite inyectar un cliente HTTP simulado (mock) en las pruebas.
    """
    client = session if session is not None else requests.Session()
    allowed_netloc = urlparse(start_url).netloc.lower()

    queue: list[str] = [normalize_url(start_url)]
    visited_pages: set[str] = set()
    seen_book_urls: set[str] = set()
    rows: list[dict[str, str]] = []

    pages_visited = 0
    duplicates_skipped = 0
    errors = 0

    try:
        while queue:
            current_url = queue.pop(0)
            if current_url in visited_pages:
                continue

            if pages_visited > 0 and delay_seconds > 0:
                time.sleep(delay_seconds)

            visited_pages.add(current_url)
            html = _fetch_html(current_url, client, timeout_seconds, max_retries)
            if html is None:
                errors += 1
                continue

            pages_visited += 1
            discovered_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

            for book_url in _extract_book_urls(html, current_url, allowed_netloc):
                if book_url in seen_book_urls:
                    duplicates_skipped += 1
                    continue
                seen_book_urls.add(book_url)
                rows.append(
                    {
                        "doc_id": generate_doc_id(book_url),
                        "source_url": book_url,
                        "catalogue_url": current_url,
                        "discovered_at": discovered_at,
                    }
                )

            next_url = _extract_next_page_url(html, current_url, allowed_netloc)
            if next_url and next_url not in visited_pages:
                queue.append(next_url)
    finally:
        if session is None and hasattr(client, "close"):
            client.close()

    output_csv = Path(output_csv)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    return {
        "pages_visited": pages_visited,
        "urls_found": len(rows),
        "duplicates_skipped": duplicates_skipped,
        "errors": errors,
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="M1 Crawler para books.toscrape.com")
    parser.add_argument("--start-url", default=DEFAULT_START_URL, help="URL inicial del catálogo")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_CSV, help="Ruta de salida para urls.csv")
    parser.add_argument("--delay", type=float, default=DEFAULT_DELAY_SECONDS, help="Pausa en segundos entre páginas")
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS, help="Timeout HTTP en segundos")
    parser.add_argument("--max-retries", type=int, default=DEFAULT_MAX_RETRIES, help="Máximo de reintentos por error")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    summary = crawl_catalog(
        start_url=args.start_url,
        output_csv=args.output,
        delay_seconds=args.delay,
        timeout_seconds=args.timeout,
        max_retries=args.max_retries,
    )
    print(
        f"Páginas recorridas: {summary['pages_visited']} | "
        f"URLs únicas: {summary['urls_found']} | "
        f"Duplicados descartados: {summary['duplicates_skipped']} | "
        f"Errores: {summary['errors']}"
    )


if __name__ == "__main__":
    main()