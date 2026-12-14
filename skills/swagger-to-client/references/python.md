# Python backends: spec-side facts

No orval configuration here (see `orval.md`). One minimal measurement app per library, settings at defaults. Versions: FastAPI 0.165.2 (pydantic 2.14.4), Django 6.1.4 + DRF 3.18.3 with drf-spectacular 0.30.0, drf-yasg 1.21.18, django-ninja 1.8.0.

## FastAPI

| Item | Fact |
|---|---|
| Doc URL | `/openapi.json` (JSON). UI `/docs`, `/redoc`. `/openapi.yaml` is 404 |
| Version | OpenAPI 3.1.0 |
| operationId | `<function>_<path>_<method>`, e.g. `list_items_api_items_get` → orval `listItemsApiItemsGet` |
| nullable | `anyOf: [{ type }, { type: 'null' }]` → `T \| null` |
| enum | Component (`ItemStatus`) |
| Dates, Decimal | Dates `string` + format; `Decimal` → `string` |
| Upload | `format: binary` → `Blob \| File`; multiple → array |
| Pagination | No built-in type; a hand-made generic `Page[T]` becomes `Page_Item_` |
| Generic wrapper | Names like `ApiResponse_Page_Item__` → orval `ApiResponsePageItem`; `ApiResponse[None]` → `data?: null` |
| Trailing slash | **307** when the slash differs from the declaration, in both directions (`/api/items/` → `/api/items`, `/api/orders` → `/api/orders/`). Query strings are kept. The Location is **absolute, built from the request's `Host` header** (through a proxy that forwards the backend host, it points at the backend) |
| CORS (no CORS middleware) | No `Access-Control-Allow-Origin`; preflight OPTIONS is 405. In Chrome a direct cross-origin GET is handled by the server but blocked for the page; a JSON POST stops at the preflight |

Duplicate operationIds from same-named functions: not verified.

## Django REST framework + drf-spectacular

| Item | Fact |
|---|---|
| Doc URL | Chosen by the developer (README example `/api/schema/`) |
| Format | **YAML by default** (`application/vnd.oai.openapi`); JSON with `?format=json` |
| Version | OpenAPI 3.0.3 |
| operationId | `items_list`, `items_retrieve`, `files_create`. The document's own endpoint is included as `schema_retrieve` unless `SERVE_INCLUDE_SCHEMA: False` |
| nullable | `nullable: true`; a nullable enum becomes `PreviousStatusEnum \| NullEnum \| null` |
| enum | Component (`StatusEnum`) |
| Dates, Decimal | Dates `string` + format; `Decimal` → `string` + format `decimal` + pattern |
| Upload | **`format: uri` by default → `file: string`** (tsc passes). With `COMPONENT_SPLIT_REQUEST: True` → `Blob \| File` |
| Pagination | `PaginatedItemList { count, next, previous, results }`; with `PageNumberPagination` the list declares only the `page` query parameter |
| Trailing slash | Router paths are declared **with** a slash. GET without slash → **301** with a relative Location (`/api/items/`, query kept). POST without slash → **500** with `DEBUG=True`; with `DEBUG=False` → 301, and browsers / fetch follow it as a **GET**: the list comes back with 200 and nothing is created (measured with Node fetch and Chrome) |
| CORS | not verified (the measurement app was only called through a proxy) |

## Django REST framework + drf-yasg

| Item | Fact |
|---|---|
| Doc URL | Chosen by the developer (README examples `/swagger.json`, `/swagger.yaml`) |
| Version | **Swagger 2.0**, with `basePath: /api`; paths are relative to it (`/items/`) |
| operationId | `items_list`, `items_read`, `files_create` |
| nullable | `x-nullable: true` |
| enum | Inline in the property |
| Dates, Decimal | Dates `string` + format; Decimal `type: string`, no format |
| Upload | `type: file` (manual parameters) → `Blob \| File` |
| Pagination | Not a component; whether it is inline is not verified |
| Trailing slash | GET without slash → 301. POST not verified |

## Django Ninja

| Item | Fact |
|---|---|
| Doc URL | `/api/openapi.json` when `api.urls` is mounted at `api/` |
| Version | OpenAPI 3.1.0 |
| operationId | `<module>_<function>` (`ninja_app_list_items`); the module part differs per project |
| nullable | `anyOf` with null |
| enum | Component |
| Dates, Decimal | Dates `string` + format; Decimal `type: string`, no format |
| Upload | `format: binary` → `Blob \| File` |
| Pagination | `PagedItemOut` |
| Trailing slash | Declared without slash; with a slash → **404**, no redirect |

## Not verified

- Flask and other Python frameworks.
- Same-function-name operationId collisions (FastAPI, DRF, Ninja).
- CORS for Django apps; apps with CORS middleware configured.
- Docs behind authentication.
