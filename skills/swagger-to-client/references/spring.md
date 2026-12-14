# Spring: spec-side facts

No orval configuration here (see `orval.md`).

## Spring Boot 3 / 4 + springdoc-openapi (live server)

Measured on 1 app: Boot 3.5.13 + springdoc-openapi-starter-webmvc-ui 2.8.17, Boot 4.2.0 + springdoc-openapi-starter-webmvc-ui 3.2.1 (the same Java sources), springdoc settings at defaults. Every row below was the same on both, except the CORS preflight, which has one row per version. The two `/v3/api-docs` documents were identical after JSON normalization.

| Item | Fact |
|---|---|
| Doc URL | `/v3/api-docs` (JSON, `application/json`), `/v3/api-docs.yaml` (`application/vnd.oai.openapi`). UI `/swagger-ui.html` → 302 `/swagger-ui/index.html`. `/v3/api-docs/swagger-config` also exists |
| Version | OpenAPI **3.1.0** by default |
| servers | `[{ url: "http://localhost:8080", description: "Generated server url" }]`: filled from the host of the request that fetched the document. Do not treat it as the production URL |
| operationId | The Java method name as is (`list`, `get`, `create`, `update`, `delete`, `upload`) |
| Duplicate operationIds | Suffixes `_1`, `_2`: across controllers (`OrderController.list` → `list_1`) and for overloads in one controller (`get(String)` → `get_2`). Which one gets the suffix is not verified (one startup). orval then names them `list1`, `get2`; `delete` becomes `_delete` |
| Response content type | **Every response is `*/*`** when controllers declare no `produces`. Actual responses are `application/json` (JSON) and `application/octet-stream` (byte download) |
| nullable | 3.1 style `type: ["string", "null"]` only where `@Schema(nullable = true)` is written. Fields that are `null` at runtime but unmarked have no nullable mark → optional, non-null types |
| required | Only fields with `@NotNull` / `@NotBlank` |
| enum | Not a component; **inline at every use** (entity field, request field, query parameter) → one generated type per use (`ItemStatus`, `ItemPreviousStatus`, …) |
| Dates, BigDecimal | `LocalDateTime` / `OffsetDateTime` → `string` + `date-time`; `LocalDate` → `date`; `BigDecimal` → `type: number` with no format |
| Upload | `MultipartFile` → `format: binary` (`Blob \| File`), `List<MultipartFile>` → array. A `@RequestPart` JSON part is sent by orval with `JSON.stringify`; whether the server accepts it is not verified |
| Binary response | `ResponseEntity<byte[]>` → `*/*` + `type: string, format: byte` |
| Pagination | `Page<T>` → `PageItem { content, totalElements, totalPages, size, number, sort, pageable, first, last, numberOfElements, empty }` + `PageableObject`, `SortObject`. `@ParameterObject Pageable` → query `page`, `size`, `sort[]` |
| Generic wrapper | `ApiResponse<T>` is expanded into one schema per type argument (`ApiResponseItem`, `ApiResponsePageItem`, …). `ApiResponse<Void>` → `data: {}` → `unknown` |
| Trailing slash | Paths are declared without a slash. A request with a trailing slash is **404**, no redirect (collection and detail paths) |
| CORS (no CORS config in the app) | GET with `Origin` gets no `Access-Control-Allow-Origin`. In Chrome, a direct cross-origin GET fails with a CORS error and the POST is stopped at the preflight |
| CORS preflight, Boot 3.5.13 + springdoc 2.8.17 | OPTIONS **403**, no `Access-Control-Allow-Origin` |
| CORS preflight, Boot 4.2.0 + springdoc 3.2.1 | OPTIONS **200** with an `Allow` header but no `Access-Control-Allow-Origin`; Chrome still blocks the POST |

Effects on the generated client (measured): with orval's fetch client the `*/*` responses are read as text (tsc errors and string `data`); with the axios client JSON responses are objects. See `orval.md` "Spring `*/*`".

## springfox (based on repo test resources, not a live server)

Checked only against the library's own test fixtures; not measured on a live server.

- Swagger 2.0 documents with operationIds like `addPetUsingPOST`; an OpenAPI 3.0.3 fixture with ids like `indexUsingGET`.
- Some fixtures fail orval validation because of test placeholders (`host: "localhost:__PORT__"`, paths with `{?age}`); those are properties of the fixtures, not of springfox output.

## springdoc test resources (based on repo test resources, not a live server)

- The library's own test expectations with `*/*` responses and a `Person` schema gave 4 tsc errors with the fetch client: the same pattern as on the live server above.

## Not verified

- Spring Boot 4 / springdoc 3 versions other than Boot 4.2.0 + springdoc 3.2.1.
- springfox on a live server.
- Spring apps with CORS configured, Spring Security, docs behind authentication.
