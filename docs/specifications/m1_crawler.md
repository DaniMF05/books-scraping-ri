# Especificación — M1: Descubrimiento de URLs (crawler)

## 1. Responsables y trazabilidad

- **Módulo:** M1 (`src/[archivo].py`)
- **Desarrollador (responsable):** Daniel Menendez
- **Revisor (supervisor):** Wellington Barros
- **Issue asociado:** #2
- **Rama:** `feature/m1-crawler`
- **Diccionario de datos de referencia:** `docs/data_dictionary.md`

## 2. Propósito

Se encarga de recorrer la paginación del catálogo de libros, descubrir todas las fichas individuales de libros y generar un manifiesto de URLs únicas (`urls.csv`) para su posterior descarga y procesamiento.

## 3. Entradas y salidas

### Entradas

| Entrada                          | Ruta / Origen                                                | Formato / Tipo                                        | Obligatoria                                           |
| -------------------------------- | ------------------------------------------------------------ | ----------------------------------------------------- | ----------------------------------------------------- |
| URL inicial del catálogo         | `[https://books.toscrape.com/](https://books.toscrape.com/)` | `string` (URL base)                                   | Sí                                                    |
| Política de rastreo (parámetros) | Parámetros CLI / configuración                               | `delay >= 1.0 s`, `timeout = 10 s`, `max_retries = 3` | Sí (con valores por defecto)                          |
| Respuestas HTML del catálogo     | Peticiones HTTP (`requests.get`)                             | `text/html` (sin JS)                                  | Sí (en ejecución real; _fixtures_ locales en pruebas) |

### Salidas

| Salida               | Ruta / Destino            | Formato / Tipo          | Esquema                                                                                       |
| -------------------- | ------------------------- | ----------------------- | --------------------------------------------------------------------------------------------- |
| Manifiesto de URLs   | `data/processed/urls.csv` | CSV (UTF-8)             | Según `docs/data_dictionary.md` §1 (`doc_id`, `source_url`, `catalogue_url`, `discovered_at`) |
| Resumen de ejecución | Consola / log             | Texto / dict de retorno | Páginas recorridas, URLs únicas encontradas, duplicados descartados y errores                 |

## 4. Interfaz principal (funciones/CLI)

```python
from pathlib import Path
from typing import Any


def generate_doc_id(source_url: str) -> str:
    """Genera un identificador estable (ej. primeros 12 caracteres del SHA-256) a partir de la URL normalizada."""


def crawl_catalog(
    start_url: str = "[https://books.toscrape.com/](https://books.toscrape.com/)",
    output_csv: Path = Path("data/processed/urls.csv"),
    delay_seconds: float = 1.0,
    timeout_seconds: int = 10,
    max_retries: int = 3,
    session: Any | None = None,
) -> dict[str, int]:
    """Recorre la paginación del catálogo, resuelve URLs relativas, descarta duplicados/ciclos,
    escribe `urls.csv` en UTF-8 y devuelve un resumen con:
    `pages_visited`, `urls_found`, `duplicates_skipped` y `errors`.
    El parámetro opcional `session` permite inyectar un cliente HTTP simulado (mock) en las pruebas.
    """
```
