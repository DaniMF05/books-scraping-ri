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
* **Paginación:** El enlace siguiente se encuentra en `<li class="next"><a href="...">next</a></li>` (con rutas relativas como `catalogue/page-2.html` o `page-2.html`). En la última página del catálogo (página 50) el botón `next` desaparece.
* **Enlaces relativos:** Desde la raíz (`index.html`) las fichas cuelgan de `catalogue/...`, mientras que en páginas internas (`catalogue/page-2.html`) o fichas (`catalogue/libro/index.html`) los enlaces a recursos como `media/cache/...` usan rutas relativas (`../../media/cache/...`). Se resuelven con `urllib.parse.urljoin(base_url, href)`.
* **Diferencias catálogo vs. ficha individual:**
  * *En catálogo:* título (a veces truncado en texto visible, completo en `title`), precio (`price_color`), rating (`star-rating`), disponibilidad genérica (`In stock`).
  * *Solo en ficha:* UPC (`book_id`), categoría en breadcrumb, descripción completa (`#product_description`), stock numérico exacto (`In stock (N available)`), precios con/sin impuestos y número de reseñas.

## 3. Política de acceso y respeto al sitio

* **`robots.txt`:** Sitio de práctica sin restricciones de bloqueo estrictas para el proyecto; verificar en ejecución el estado HTTP de `https://books.toscrape.com/robots.txt` (en entornos de prueba suele devolver 404 o no incluir reglas de disallow).
* **Frecuencia:** Solicitudes secuenciales con pausa mínima de 1 segundo entre peticiones al mismo host.
* **Manejo de errores:** Timeout de 15 s, máximo 3 reintentos con backoff exponencial para errores transitorios (respetando `Retry-After` si aplica).
* **Imágenes:** No se descargan binarios de portada, solo se extrae y resuelve su `image_url`.

## 4. Evidencias de inspección

Se inspeccionaron 5 fichas de distintas categorías (respaldadas en `f12.pdf` con capturas de *Elements*, `table.table-striped`, `star-rating` y `#product_gallery`):
- **New Adult:** *Without Borders (Wanderlove #1)* — `https://books.toscrape.com/catalogue/without-borders-wanderlove-1_956/index.html` (UPC: `acddfeab2a407640`, rating: `2` / `star-rating Two`, `£45.07`, stock: `16`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/de/26/de269ee688d4dc51846567f3942600ce.jpg`)
- **Science:** *The Elegant Universe: Superstrings, Hidden Dimensions, and the Quest for the Ultimate Theory* — `https://books.toscrape.com/catalogue/the-elegant-universe-superstrings-hidden-dimensions-and-the-quest-for-the-ultimate-theory_245/index.html` *(verificar slug numérico exacto en navegador)* (UPC: `c6bf14cb901c63ac`, rating: `4` / `star-rating Four`, `£13.03`, stock: `3`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/5e/db/5edba3f8d50df6306bc5aa3f2516bd0c.jpg`)
- **Horror:** *Misery* — `https://books.toscrape.com/catalogue/misery_332/index.html` (UPC: `81d4191030b9704b`, rating: `2` / `star-rating Two`, `£34.79`, stock: `4`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/cc/fb/ccfb8bb0f63377a67fb0a39d513f6cab.jpg`)
- **Music:** *No One Here Gets Out Alive* — `https://books.toscrape.com/catalogue/no-one-here-gets-out-alive_336/index.html` (UPC: `3a95f5a2df4ff921`, rating: `5` / `star-rating Five`, `£20.02`, stock: `4`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/8e/9b/8e9be254974e64a8a3d365a1571e3ec2.jpg`)
- **Psychology:** *It Didn't Start with You: How Inherited Family Trauma Shapes Who We Are and How to End the Cycle* — `https://books.toscrape.com/catalogue/it-didnt-start-with-you-how-inherited-family-trauma-shapes-who-we-are-and-how-to-end-the-cycle_593/index.html` *(verificar slug numérico exacto en navegador)* (UPC: `ce8666d9b42fc9a0`, rating: `3` / `star-rating Three`, `£56.27`, stock: `11`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/d3/26/d326484793116ccc786957d31e4fe912.jpg`)

```html
<!-- Tarjeta del catálogo -->
<article class="product_pod">
  <div class="image_container">
    <a href="catalogue/without-borders-wanderlove-1_956/index.html"><img src="media/cache/..." class="thumbnail"></a>
  </div>
  <p class="star-rating Two"></p>
  <h3><a href="..." title="Without Borders (Wanderlove #1)">Without Borders (Wanderlove ...</a></h3>
  <div class="product_price">
    <p class="price_color">£45.07</p>
    <p class="instock availability"><i class="icon-ok"></i> In stock</p>
  </div>
</article>

<!-- Botón next -->
<li class="next"><a href="catalogue/page-2.html">next</a></li>

<!-- Tabla Product Information -->
<table class="table table-striped">
  <tbody>
    <tr><th>UPC</th><td>acddfeab2a407640</td></tr>
    <tr><th>Product Type</th><td>Books</td></tr>
    <tr><th>Price (incl. tax)</th><td>£45.07</td></tr>
    <tr><th>Availability</th><td>In stock (16 available)</td></tr>
    <tr><th>Number of reviews</th><td>0</td></tr>
  </tbody>
</table>  

```

## 5. Supuestos y riesgos de fallo

* **Supuesto:** la tabla `table.table-striped` mantiene etiquetas `<th>` descriptivas (`UPC`, `Price (incl. tax)`, `Availability`, `Number of reviews`) y el bloque `p.star-rating` conserva la palabra del puntaje (`One`–`Five`) en su clase CSS.
* **Fallo probable:** si se elimina `<div id="product_description">` en libros sin descripción, se cambia el nombre de una clase CSS (por ejemplo `product_main`) o se reordenan filas `<tr>` si el extractor usara índices fijos en lugar de buscar por el texto de `<th>`, el parseo falla o devuelve nulos; debe manejarse como ausente sin inventar valores.
