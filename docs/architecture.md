# Arquitectura del Sistema — Books Scraping & RI

## 1. Flujo y reparto de módulos

Dependencias principales: `M1 → M2 → M3/M4 → M5/M6 → M7 → M8`.

| Iteración | Módulo                      | Desarrollador     | Revisor           | Salida principal                                              |
| :-------- | :-------------------------- | :---------------- | :---------------- | :------------------------------------------------------------ |
| 1         | M1. Crawler                 | Daniel Menendez   | Wellington Barros | `data/processed/urls.csv`                                     |
| 1         | M2. Downloader              | Wellington Barros | Daniel Menendez   | `data/raw/books/*.html`, `crawl_log.csv`                      |
| 2         | M3. Extractor clásico       | Daniel Menendez   | Wellington Barros | `data/processed/books_classical.csv`                          |
| 2         | M4. Extractor LLM           | Wellington Barros | Daniel Menendez   | `books_llm.csv`, `llm_evidence.jsonl`, `books_enriched.jsonl` |
| 3         | M5. Validación              | Daniel Menendez   | Wellington Barros | Métricas de extracción y robustez                             |
| 3         | M6. Construcción del corpus | Wellington Barros | Daniel Menendez   | Corpus A, B y C (y A50, B50, C50)                             |
| 4         | M7. Motor de búsqueda       | Daniel Menendez   | Wellington Barros | Rankings reproducibles                                        |
| 4         | M8. Evaluación RI           | Wellington Barros | Daniel Menendez   | Métricas por consulta y sistema                               |

**Decisión de diseño:** la adquisición (M2) está separada de la extracción (M3 y M4). Todos los experimentos posteriores se ejecutan exclusivamente sobre las copias HTML locales.

## 2. Análisis de `books.toscrape.com`

- **Renderizado:** Se verificó en DevTools que books.toscrape.com responde con HTTP 200 y Content-Type: text/html. El html incluye el nombre del libro, la categoria, el precio, la disponibilidad y el rating. A continuacion se muestra un ejemplo de la tarjeta de un libro en el catálogo:

```html
<li class="col-xs-6 col-sm-4 col-md-3 col-lg-3">
  <article class="product_pod">
    <div class="image_container">
      <a href="catalogue/sharp-objects_997/index.html">
        <img
          src="media/cache/32/51/3251cf3a3412f53f339e42cac2134093.jpg"
          alt="Sharp Objects"
          class="thumbnail"
        />
      </a>
    </div>
    <p class="star-rating Four">
      <i class="icon-star"></i>
      <i class="icon-star"></i>
      <i class="icon-star"></i>
      <i class="icon-star"></i>
      <i class="icon-star"></i>
    </p>
    <h3>
      <a href="catalogue/sharp-objects_997/index.html" title="Sharp Objects"
        >Sharp Objects</a
      >
    </h3>
    <div class="product_price">
      <p class="price_color">£47.82</p>
      <p class="instock availability">
        <i class="icon-ok"></i>
        In stock
      </p>
    </div>
  </article>
</li>
```

Adicionalmente, se comparó el HTML recibido por HTTP con el DOM inspeccionado y se confirmó que no se requiere ejecutar JavaScript.

- **Paginación:** El enlace a la siguiente página se encuentra dentro de una etiqueta `<li>`, que contiene un elemento `<a>` cuyo atributo href es una ruta relativa (en el caso de `index.html`, catalogue/page-2.html desde index.html, y page-3.html desde catalogue/page-2.html). Tal como se ve en el extracto de codigo a continuación:

```html
<li class="next">
  <a href="catalogue/page-2.html">next</a>
</li>
```

En la ultima pagina del catalogo (La numero 50), no existe el elemento `<li class="next">`, la ausencia del mismo podria ser utilizada como criterio de parada del crawler.

- **Enlaces relativos:** Los atributos href (fichas de libros) y src (portadas) son rutas relativas sin protocolo ni dominio. En index.html, los enlaces a libros incluyen el prefijo catalogue/ y las imagenes usan media/cache/... tal como se puede ver en este ejemplo:

```html
<li class="col-xs-6 col-sm-4 col-md-3 col-lg-3">
  <article class="product_pod">
    <div class="image_container">
      <a href="catalogue/sapiens-a-brief-history-of-humankind_996/index.html">
        <img
          src="media/cache/be/a5/bea5697f2534a2f86a3ef27b5a8c12a6.jpg"
          alt="Sapiens: A Brief History of Humankind"
          class="thumbnail"
        />
      </a>
    </div>
  </article>
</li>
```

En el caso de paginas dentro de catalogue/, como catalogue/page-2.html, el prefijo catalogue/ se omite en los enlaces a libros (ej. how-music-works_979/index.html) y las imágenes usan ../media/cache/... para subir un nivel, tal como se ve en el siguiente ejemplo:

```html
<li class="col-xs-6 col-sm-4 col-md-3 col-lg-3">
  <article class="product_pod">
    <div class="image_container">
      <a href="how-music-works_979/index.html">
        <img
          src="../media/cache/5c/c8/5cc8e107246cb478960d4f0aba1e1c8e.jpg"
          alt="How Music Works"
          class="thumbnail"
        />
      </a>
    </div>
  </article>
</li>
```

Para obtener URLs absolutas válidas en M1 y M3, se debe usar urllib.parse.urljoin(base_url, relative_url).

- **Diferencias catálogo vs. ficha individual:**
  - _En catálogo:_ Nombre (truncado si es largo), precio, rating, disponibilidad (sin decir cuantos hay).
  - _Solo en ficha:_ Descripción, UPC, tipo de producto, precio sin impuestos, precio con impuestos, impuestos, disponibilidad (con cantidad) y numero de reseñas.

## 3. Política de acceso y respeto al sitio

- **`robots.txt`:** Se consultó `https://books.toscrape.com/robots.txt` y el servidor devolvió `HTTP 404 Not Found` (equivalente a no tener restricciones de rastreo).
  ![Error 404 en robots txt](images/image.png)

- **Frecuencia:** Solicitudes secuenciales (sin paralelismo) con una pausa mínima de 1 segundo entre peticiones al mismo host.
- **Manejo de errores:** Timeout de 10 s y máximo 3 reintentos con espera creciente (backoff exponencial) para errores transitorios. Si aparecieran respuestas de limitación (`429` o `503` con `Retry-After`), se respetará el tiempo indicado o se detendrá la adquisición; no se intentarán eludir bloqueos.
- **Reutilización de datos:** Se realizará una única descarga controlada de las fichas HTML hacia `data/raw/books/` para evitar solicitudes repetidas durante el desarrollo y las pruebas.

- **Imágenes:** No se descargarán los archivos binarios de portada, solo se extraerá y resolverá su `image_url`.

## 4. Evidencias de inspección

Se inspeccionaron 5 fichas de distintas categorías (respaldadas en `f12.pdf` con capturas de _Elements_, `table.table-striped`, `star-rating` y `#product_gallery`):

- **New Adult:** _Without Borders (Wanderlove #1)_ — `https://books.toscrape.com/catalogue/without-borders-wanderlove-1_956/index.html` (UPC: `acddfeab2a407640`, rating: `2` / `star-rating Two`, `£45.07`, stock: `16`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/de/26/de269ee688d4dc51846567f3942600ce.jpg`)
- **Science:** _The Elegant Universe: Superstrings, Hidden Dimensions, and the Quest for the Ultimate Theory_ — `https://books.toscrape.com/catalogue/the-elegant-universe-superstrings-hidden-dimensions-and-the-quest-for-the-ultimate-theory_245/index.html` (UPC: `c6bf14cb901c63ac`, rating: `4` / `star-rating Four`, `£13.03`, stock: `3`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/5e/db/5edba3f8d50df6306bc5aa3f2516bd0c.jpg`)
- **Horror:** _Misery_ — `https://books.toscrape.com/catalogue/misery_332/index.html` (UPC: `81d4191030b9704b`, rating: `2` / `star-rating Two`, `£34.79`, stock: `4`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/cc/fb/ccfb8bb0f63377a67fb0a39d513f6cab.jpg`)
- **Music:** _No One Here Gets Out Alive_ — `https://books.toscrape.com/catalogue/no-one-here-gets-out-alive_336/index.html` (UPC: `3a95f5a2df4ff921`, rating: `5` / `star-rating Five`, `£20.02`, stock: `4`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/8e/9b/8e9be254974e64a8a3d365a1571e3ec2.jpg`)
- **Psychology:** _It Didn't Start with You: How Inherited Family Trauma Shapes Who We Are and How to End the Cycle_ — `https://books.toscrape.com/catalogue/it-didnt-start-with-you-how-inherited-family-trauma-shapes-who-we-are-and-how-to-end-the-cycle_593/index.html` (UPC: `ce8666d9b42fc9a0`, rating: `3` / `star-rating Three`, `£56.27`, stock: `11`, reseñas: `0`, portada: `https://books.toscrape.com/media/cache/d3/26/d326484793116ccc786957d31e4fe912.jpg`)

```html
<!-- Tarjeta del catálogo -->
<article class="product_pod">
  <div class="image_container">
    <a href="catalogue/without-borders-wanderlove-1_956/index.html"
      ><img src="media/cache/..." class="thumbnail"
    /></a>
  </div>
  <p class="star-rating Two"></p>
  <h3>
    <a href="..." title="Without Borders (Wanderlove #1)"
      >Without Borders (Wanderlove ...</a
    >
  </h3>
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
    <tr>
      <th>UPC</th>
      <td>acddfeab2a407640</td>
    </tr>
    <tr>
      <th>Product Type</th>
      <td>Books</td>
    </tr>
    <tr>
      <th>Price (incl. tax)</th>
      <td>£45.07</td>
    </tr>
    <tr>
      <th>Availability</th>
      <td>In stock (16 available)</td>
    </tr>
    <tr>
      <th>Number of reviews</th>
      <td>0</td>
    </tr>
  </tbody>
</table>
```

## 5. Supuestos y riesgos de fallo

- **Supuesto:** la tabla `table.table-striped` mantiene etiquetas `<th>` descriptivas (`UPC`, `Price (incl. tax)`, `Availability`, `Number of reviews`) y el bloque `p.star-rating` conserva la palabra del puntaje (`One`–`Five`) en su clase CSS.
- **Fallo probable:** si se elimina `<div id="product_description">` en libros sin descripción, se cambia el nombre de una clase CSS (por ejemplo `product_main`) o se reordenan filas `<tr>` si el extractor usara índices fijos en lugar de buscar por el texto de `<th>`, el parseo falla o devuelve nulos; debe manejarse como ausente sin inventar valores.
