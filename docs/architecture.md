# Arquitectura del Sistema — Books Scraping & RI

## 1. Flujo y reparto de módulos

Dependencias principales: `M1 → M2 → M3/M4 → M5/M6 → M7 → M8`.

| Iteración | Módulo | Desarrollador | Revisor | Salida principal |
| :--- | :--- | :--- | :--- | :--- |
| 1 | M1. Crawler | Daniel Menendez | Wellington Barros | `data/processed/urls.csv` |
| 1 | M2. Downloader | Wellington Barros | Daniel Menendez | `data/raw/books/*.html`, `crawl_log.csv` |
| 2 | M3. Extractor clásico | Daniel Menendez | Wellington Barros | `data/processed/books_classical.csv` |
| 2 | M4. Extractor LLM | Wellington Barros | Daniel Menendez | `books_llm.csv`, `llm_evidence.jsonl`, `books_enriched.jsonl` |
| 3 | M5. Validación | Daniel Menendez | Wellington Barros | Métricas de extracción y robustez |
| 3 | M6. Construcción del corpus | Wellington Barros | Daniel Menendez | Corpus A, B y C (y A50, B50, C50) |
| 4 | M7. Motor de búsqueda | Daniel Menendez | Wellington Barros | Rankings reproducibles |
| 4 | M8. Evaluación RI | Wellington Barros | Daniel Menendez | Métricas por consulta y sistema |

**Decisión de diseño:** la adquisición (M2) está separada de la extracción (M3 y M4). Todos los experimentos posteriores se ejecutan exclusivamente sobre las copias HTML locales.

## 2. Análisis de `books.toscrape.com`

* **Renderizado:** Se verificó en DevTools (pestaña *Network → Doc → Response*) que el HTML crudo devuelto por HTTP contiene todos los datos de catálogo y ficha. No requiere ejecución de JavaScript.
* **Paginación:** [Describir etiqueta/clase del botón `next` y cómo se comporta en la página 50].
* **Enlaces relativos:** [Documentar diferencia entre enlaces en `index.html` vs `catalogue/page-2.html` y cómo se resuelven a URL absoluta con `urljoin`].
* **Diferencias catálogo vs. ficha individual:**
  * *En catálogo:* [ej. título (a veces truncado), precio, rating, disponibilidad genérica].
  * *Solo en ficha:* [ej. UPC, categoría en breadcrumb, descripción completa, stock numérico exacto, número de reseñas].

## 3. Política de acceso y respeto al sitio

* **`robots.txt`:** [Indicar estado HTTP de `https://books.toscrape.com/robots.txt` y reglas observadas].
* **Frecuencia:** Solicitudes secuenciales con pausa mínima de 1 segundo entre peticiones al mismo host.
* **Manejo de errores:** Timeout de [X] s, máximo [N] reintentos con backoff exponencial para errores transitorios (respetando `Retry-After` si aplica).
* **Imágenes:** No se descargan binarios de portada, solo se extrae y resuelve su `image_url`.

## 4. Evidencias de inspección

Se inspeccionaron 5 fichas de distintas categorías: [Listar las 5 URLs o títulos y categorías].

```html
<!-- Pegar aquí 1 fragmento breve de la tarjeta del catálogo, el botón next y la tabla Product Information -->

```

## 5. Supuestos y riesgos de fallo

* **Supuesto:** [ej. la tabla `table.table-striped` mantiene etiquetas `<th>` descriptivas como `Price (incl. tax)`].
* **Fallo probable:** [ej. si cambia el nombre de una clase CSS, se elimina `<div id="product_description">` en libros sin descripción, o se reordenan filas si se usara índice numérico en lugar del texto de `<th>`].
