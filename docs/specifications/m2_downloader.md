# Especificación — M2: Downloader

## 1. Responsables y trazabilidad
* **Módulo:** M2 (`src/downloader.py`)
* **Desarrollador (responsable):** Wellington Barros (`WellingtonBB3`)
* **Revisor (supervisor):** Daniel Menendez (`DaniMF05`)
* **Issue asociado:** #3
* **Rama:** `feature/m2-downloader`
* **Diccionario de datos de referencia:** `docs/data_dictionary.md` (Sección 2: `crawl_log.csv`)

## 2. Propósito
Descargar de forma secuencial y respetuosa el HTML crudo de las fichas de libros a partir del manifiesto de URLs, guardando cada copia local y registrando trazabilidad, métricas y errores en `crawl_log.csv` (sin descargar binarios de portada).

## 3. Entradas y salidas

### Entradas
| Entrada | Ruta / Origen | Formato / Tipo | Obligatoria |
| :--- | :--- | :--- | :--- |
| Manifiesto de URLs | `data/processed/urls.csv` (o fixture de prueba) | CSV (`doc_id`, `source_url`, `catalogue_url`, `discovered_at`) | Sí |

### Salidas
| Salida | Ruta / Destino | Formato / Tipo | Esquema |
| :--- | :--- | :--- | :--- |
| HTML crudos | `data/raw/books/<doc_id>.html` | HTML (UTF-8) | Copia local de la ficha |
| Log de descarga | `data/processed/crawl_log.csv` | CSV | Según `docs/data_dictionary.md` §2 |

## 4. Interfaz principal (funciones/CLI)
```python
def download_books(
    urls_csv: str,
    raw_dir: str = "data/raw/books",
    log_csv: str = "data/processed/crawl_log.csv",
    delay_seconds: float = 1.0,
    timeout_seconds: float = 15.0,
    max_retries: int = 3,
) -> None:
    """Descarga los HTML de urls_csv y escribe el log en crawl_log.csv."""
```

## 5. Precondiciones y manejo de errores

* **Pausa mínima:** respetar una pausa de al menos 1 segundo entre peticiones al mismo host.
* **Timeout:** aplicar un timeout de 15 segundos por petición.
* **Reintentos:** permitir un máximo de 3 reintentos con backoff exponencial ante errores transitorios (`429`, `5xx`, timeouts o errores de conexión), respetando la cabecera `Retry-After` cuando esté presente.
* **Contenido descargado:** no descargar imágenes de portada (`media/cache/...`); adquirir únicamente el HTML de la ficha.
* **Integridad y trazabilidad:** calcular el SHA-256 del HTML guardado y registrar `doc_id`, `source_url`, `final_url`, `status`, `http_status`, `fetched_at`, `elapsed_ms`, `bytes`, `html_path`, `sha256` y `error`.

## 6. Criterios de aceptación y pruebas previstas

* Todos los campos de `crawl_log.csv` deben cumplir los tipos y la nulabilidad definidos en `docs/data_dictionary.md` §2.
* Las pruebas unitarias de `tests/test_downloader.py` deben usar `pytest` con fixtures/mocks y cubrir:
  * descarga OK;
  * hash SHA-256 correcto;
  * reintentos y backoff exponencial;
  * cumplimiento de `Retry-After`;
  * registro de errores HTTP.