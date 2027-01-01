# Diccionario de Datos

## 1. Manifiesto de URLs (`urls.csv` — Salida de M1)

| Campo | Tipo | Nullable | Descripción / Regla |
| :--- | :--- | :--- | :--- |
| `doc_id` | string | No | Identificador estable derivado de la URL normalizada |
| `source_url` | string | No | URL absoluta de la ficha individual del libro |
| `catalogue_url` | string | No | URL de la página de catálogo donde se descubrió |
| `discovered_at` | string (ISO 8601 UTC) | No | Fecha/hora de descubrimiento |

## 2. Log de descarga (`crawl_log.csv` — Salida de M2)

| Campo | Tipo | Nullable | Descripción / Regla |
| :--- | :--- | :--- | :--- |
| `doc_id` | string | No | Identificador del manifiesto |
| `source_url` | string | No | URL solicitada |
| `final_url` | string | Sí | URL final tras redirecciones |
| `status` | string | No | Estado de descarga (ej. `ok`, `error`, `skipped`) |
| `http_status` | int | Sí | Código HTTP recibido |
| `fetched_at` | string (ISO 8601 UTC) | No | Momento de la descarga |
| `elapsed_ms` | int | Sí | Duración de la petición en ms |
| `bytes` | int | Sí | Tamaño del HTML guardado en bytes |
| `html_path` | string | Sí | Ruta local en `data/raw/books/` |
| `sha256` | string | Sí | Hash SHA-256 del archivo guardado |
| `error` | string | Sí | Mensaje de error si falló |

## 3. Esquema de extracción (`books_classical.csv`, `books_llm.csv`, `gold_extraction.csv`)

UTF-8, una fila por documento. Los campos ausentes se guardan vacíos (nulo), sin confundir `0` con desconocido.

| Campo | Tipo | Nullable | Selector CSS/XPath validado (M3) | Regla de normalización |
| :--- | :--- | :--- | :--- | :--- |
| `doc_id` | string | No | Asignado por código desde `urls.csv` | Sin cambios |
| `book_id` | string | Sí | `//table[contains(@class,'table-striped')]//th[normalize-space()='UPC']/following-sibling::td` | Conservar como cadena (sin recortar ceros) |
| `title` | string | Sí | [Tu selector] | Strip de espacios |
| `category` | string | Sí | [Tu selector] | Strip de espacios |
| `description` | string | Sí | [Tu selector] | Sin HTML residual; vacío si no existe |
| `price` | decimal | Sí | `//table[contains(@class,'table-striped')]//th[normalize-space()='Price (incl. tax)']/following-sibling::td` | Quitar `£` y espacios; decimal `>= 0` |
| `currency` | string (ISO) | Sí | Derivado del símbolo de `price` (`£` → `GBP`) | Código ISO en mayúsculas; nulo si no hay símbolo |
| `rating` | int (1–5) | Sí | [Tu selector] | Mapear clase en texto a entero |
| `available_stock` | int | Sí | `//table[contains(@class,'table-striped')]//th[normalize-space()='Availability']/following-sibling::td` | Extraer entero `N` de `In stock (N available)`; nulo si no consta |
| `number_of_reviews` | int | Sí | `//table[contains(@class,'table-striped')]//th[normalize-space()='Number of reviews']/following-sibling::td` | Entero `>= 0`; distinguir `0` de ausente |
| `image_url` | string | Sí | [Tu selector] | Resolver a URL absoluta |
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
```[cite: 27]
