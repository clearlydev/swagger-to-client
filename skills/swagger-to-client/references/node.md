# Node backends: spec-side facts

No orval configuration here (see `orval.md`). One minimal measurement app per library, settings at defaults. Versions: NestJS 12.6.3 + @nestjs/swagger 12.1.3 (Express adapter, Express 5.3.0), Express 5.3.0 + swagger-jsdoc 6.3.0 + swagger-ui-express 5.0.1, Fastify 5.12.8 + @fastify/swagger 9.9.6 + @fastify/swagger-ui 6.1.5.

## NestJS + @nestjs/swagger

| Item | Fact |
|---|---|
| Doc URL | Path given to `SwaggerModule.setup(path, ...)`. With `'docs'`: UI `/docs`, JSON **`/docs-json`**, YAML `/docs-yaml`. `setGlobalPrefix('api')` does not move them (`/api/docs` is 404) |
| Version | OpenAPI 3.0.0 |
| operationId | `<ControllerClass>_<method>` (`ItemsController_list`) → orval `itemsControllerList`; the class name prevents collisions across controllers |
| nullable | `@ApiProperty({ nullable: true })` → `nullable: true` |
| enum | With only `enum`: an inline enum per DTO (`ItemDtoStatus`, `ItemRequestDtoStatus`). With `enumName`: one component (`ItemStatus`) |
| Dates | `Date` → `string` + `date-time`; `date` needs an explicit format |
| Upload | `format: binary` written in `@ApiBody` → `Blob \| File`. Without writing it: not verified |
| Pagination | Only as a hand-made DTO |
| Generic wrapper | **A generic wrapper's `data` becomes `{ [key: string]: unknown }`** (generics are gone at runtime). Concrete classes are typed |
| Trailing slash | `/api/items/` and `/api/items` both 200 |
| CORS (no CORS setting in the app) | GET with `Origin` gets no `Access-Control-Allow-Origin`; preflight (OPTIONS) is **404**. In Chrome a direct cross-origin GET fails with a CORS error and the JSON POST is stopped at the preflight |

## Express + swagger-jsdoc

| Item | Fact |
|---|---|
| Doc URL | Chosen by the developer; swagger-jsdoc only builds the object (measured at `/swagger.json`, UI at `/api-docs`, which 301s to `/api-docs/`) |
| Version | Whatever the definition says (3.0.0 in the measurement) |
| operationId | **None** unless the author writes one → orval names from path + method (`getApiItems`, `postApiItems`, `getApiItemsId`) |
| nullable, enum, dates, upload, wrapper | As the author wrote the schemas |
| Trailing slash | `/api/items/` and `/api/items` both 200 (Express 5 default) |
| CORS (no CORS setting in the app) | GET with `Origin` gets no `Access-Control-Allow-Origin`; preflight (OPTIONS) is **200** (`Allow: GET, HEAD, POST`) but has no `Access-Control-Allow-Origin`. In Chrome a direct cross-origin GET fails with a CORS error and the JSON POST is stopped at the preflight |

## Fastify + @fastify/swagger

| Item | Fact |
|---|---|
| Doc URL | UI `/documentation`, JSON **`/documentation/json`**, YAML `/documentation/yaml` |
| Version | **Swagger 2.0 without options**; OpenAPI 3.0.3 with the `openapi` option |
| operationId | None unless the author writes one → `getApiItems` style names |
| nullable | Schemas with `nullable: true` stay as is in 2.0 mode, and **orval validation fails** on that document. 3.x mode passes |
| enum, components | Schema names come out as `def-0`, `def-1`, … → types like `Def0Status`, `Def2` |
| Upload | 3.x mode: `format: binary` → `Blob \| File`. 2.0 mode: `formData` parameters |
| Trailing slash | `/api/items/` was **400** in the measurement app (matched `/api/items/:id` with an empty id); the value depends on the app's routes |
| CORS (no CORS setting in the app) | GET with `Origin` gets no `Access-Control-Allow-Origin`; preflight (OPTIONS) is **404**. In Chrome a direct cross-origin GET fails with a CORS error and the JSON POST is stopped at the preflight (measured in `openapi` option mode; 2.0 mode not run in a browser) |

## Not verified

- Apps with CORS configured; Safari and Firefox; Fastify's 2.0 mode in a browser.
- Nest uploads without an explicit `format: binary`; Nest wrapper fixes on the backend side.
- `x-nullable` handling for the Fastify 2.0 document.
- Docs behind authentication.
