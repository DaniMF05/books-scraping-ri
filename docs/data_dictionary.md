# Diccionario de Datos

## 1. Manifiesto de URLs (`data/processed/urls.csv` — Salida de M1)

Archivo CSV en codificación UTF-8 generado por el crawler (`src/crawler.py`). Contiene una fila por cada ficha individual de libro descubierta de forma única.

| Campo | Tipo | Nullable | Descripción / Regla | Ejemplo |
| :--- | :--- | :--- | :--- | :--- |
| `doc_id` | string | No | Identificador estable e independiente del extractor, derivado de la URL normalizada (ej. hash corto SHA-256 o slug único de la ruta). | `a3f9c2d1b4e5` |
| `source_url` | string | No | URL absoluta y normalizada de la ficha individual del libro (resuelta con `urljoin`). Sin duplicados. | `https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html` |
| `catalogue_url` | string | No | URL absoluta de la página de catálogo donde se descubrió el enlace del libro. | `https://books.toscrape.com/index.html` |
| `discovered_at` | string (ISO 8601 UTC) | No | Fecha y hora en UTC en que el crawler descubrió la URL. | `2027-01-01T15:30:00Z` |

## 2. Log de descarga (`data/raw/crawl_log.csv` — Salida de M2)

Archivo CSV en codificación UTF-8 generado por el downloader (`src/downloader.py`). Registra tanto las descargas exitosas como los fallos y reanudaciones (una fila por `doc_id` procesado).

| Campo | Tipo | Nullable | Descripción / Regla | Ejemplo |
| :--- | :--- | :--- | :--- | :--- |
| `doc_id` | string | No | Identificador del manifiesto (`urls.csv`). | `a3f9c2d1b4e5` |
| `source_url` | string | No | URL solicitada originalmente (tomada de `urls.csv`). | `https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html` |
| `final_url` | string | Sí | URL final tras posibles redirecciones HTTP. Nulo si no hubo respuesta. | `https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html` |
| `status` | string | No | Estado del procesamiento: `ok` (descargado válido), `skipped` (ya existía localmente y válido), o `error` (fallo tras reintentos o contenido inválido). | `ok` |
| `http_status` | int | Sí | Código de estado HTTP devuelto por el servidor. Nulo si falló por red/timeout. | `200` |
| `fetched_at` | string (ISO 8601 UTC) | No | Fecha y hora en UTC del intento de descarga. | `2027-01-01T16:00:05Z` |
| `elapsed_ms` | int | Sí | Tiempo de respuesta de la petición HTTP en milisegundos. | `245` |
| `bytes` | int | Sí | Tamaño exacto en bytes del archivo HTML guardado. Nulo si no se escribió. | `48210` |
| `html_path` | string | Sí | Ruta relativa local donde se almacenó el HTML original dentro de `data/raw/books/`. | `data/raw/books/a3f9c2d1b4e5.html` |
| `sha256` | string | Sí | Hash SHA-256 de los bytes originales guardados, para garantizar integridad y trazabilidad. | `9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08` |
| `error` | string | Sí | Descripción del error ocurrido (ej. `Timeout`, `HTTP 404`, `Non-HTML content`, `WriteError`). Vacío si `status` es `ok` o `skipped`. | *(vacío)* |

## 3. Esquema de extracción (`books_classical.csv`, `books_llm.csv`, `gold_extraction.csv`)

UTF-8, una fila por documento. Los campos ausentes se guardan vacíos (nulo), sin confundir `0` con desconocido.

| Campo | Tipo | Nullable | Selector CSS/XPath validado (M3) | Regla de normalización |
| :--- | :--- | :--- | :--- | :--- |
| `doc_id` | string | No | Asignado por código desde `urls.csv` | Sin cambios |
| `book_id` | string | Sí | `//table[contains(@class,'table-striped')]//th[normalize-space()='UPC']/following-sibling::td` | Conservar como cadena (sin recortar ceros) |
| `title` | string | Sí | CSS: `div.product_main h1` | Strip de espacios |
| `category` | string | Sí | CSS: `ul.breadcrumb li:nth-child(3) a` | Strip de espacios |
| `description` | string | Sí | CSS: `#product_description + p` | Sin HTML residual; vacío si no existe |
| `price` | decimal | Sí | `//table[contains(@class,'table-striped')]//th[normalize-space()='Price (incl. tax)']/following-sibling::td` | Quitar `£` y espacios; decimal `>= 0` |
| `currency` | string (ISO) | Sí | Derivado del símbolo de `price` (`£` → `GBP`) | Código ISO en mayúsculas; nulo si no hay símbolo |
| `rating` | int (1–5) | Sí | CSS: `div.product_main p.star-rating` (atributo class) | Mapear clase en texto a entero |
| `available_stock` | int | Sí | `//table[contains(@class,'table-striped')]//th[normalize-space()='Availability']/following-sibling::td` | Extraer entero `N` de `In stock (N available)`; nulo si no consta |
| `number_of_reviews` | int | Sí | `//table[contains(@class,'table-striped')]//th[normalize-space()='Number of reviews']/following-sibling::td` | Entero `>= 0`; distinguir `0` de ausente |
| `image_url` | string | Sí | CSS: `div#product_gallery img` (atributo src) | Resolver a URL absoluta |
| `source_url` | string | No | Asignado por código desde `urls.csv` | Sin cambios |
| `scraped_at` | string (ISO 8601 UTC) | No | Asignado por código al procesar | UTC |

## 4. Enriquecimiento LLM (M4)

* **`llm_evidence.jsonl`:** `doc_id`, evidencia literal por campo, estado de validación de esquema y errores.
* **`books_enriched.jsonl`:** `doc_id`, `main_topic`, `secondary_topics`, `keywords`, `target_audience`, evidencias y estado de validación.

## 5. Corpus y Recuperación (M6, M7, M8)

* **Corpus A, B, C (y A50, B50, C50):** `doc_id`, `text` (sin IDs, precios, URLs ni timestamps mezclados). Metadatos en archivo separado.
* **`queries.csv`:** `query_id`, `query_text`, `information_need`.
* **`qrels_50.csv`:** `query_id`, `doc_id`, `relevance` (`0` = no relevante, `1` = parcial, `2` = muy relevante).
* **Rankings (M7):** `query_id`, `doc_id`, `rank`, `score`, `corpus`, `model`.
