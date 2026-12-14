---
name: swagger-to-client
description: Turn a backend's Swagger / OpenAPI document into a typed TypeScript client with orval, and connect it to the backend through the dev proxy (Vite server.proxy or Next.js rewrites). Use when a frontend developer has a docs URL or spec from the backend team and wants typed API calls, e.g. "스웨거 주소 받았어", "스웨거 문서로 API 타입 만들어줘", "api-docs 주소로 클라이언트 생성", "백엔드 API 연동", /v3/api-docs, /openapi.json, /swagger.json, /docs-json. Covers Spring (springdoc), FastAPI, Django (drf-spectacular, drf-yasg, Django Ninja), NestJS, Express and Fastify; Swagger 2.0 and OpenAPI 3.x, JSON or YAML; finding the doc URL, backend-specific spec problems (Spring */* responses, long operationIds, upload types, Swagger 2.0 nullable), trailing-slash redirects and CORS through the dev proxy, and what to ask the backend developer. Frontend fixes come first. Do not use it to switch generators. If the project already uses openapi-typescript, hey-api, swagger-typescript-api or openapi-generator, ask before suggesting orval.
---

# swagger-to-client

From "the backend gave me a Swagger URL" to typed calls that work in the browser through the dev proxy.
The reader is a frontend developer who cannot change the backend. For every problem, the frontend fix comes first; backend settings are listed separately under "Ask the backend developer".
Reply in the user's language.

Status words used below:
- no mark: measured on a live server (versions in the references), or a workflow instruction (not a factual claim).
- **candidate (measured: …)**: measured, but only in the scope stated; not yet a general rule.
- **not verified**: not measured. Say so to the user instead of presenting it as fact.

This skill covers only the gap between the backend's document and a working frontend client. General orval usage (clients, modes, mutators, CLI) is not repeated here; if the official orval skill is installed, use it alongside this one.

## 0. Check for an existing generator first

Look at `package.json` (dependencies and scripts) and config files for an existing client generator: `orval`, `openapi-typescript`, `@hey-api/openapi-ts`, `swagger-typescript-api`, `@openapitools/openapi-generator-cli`, or a hand-written client under `src/api`.

- If another generator is already in use: **do not switch it to orval.** Ask the user first. You can still give the backend facts from `references/` (doc URL, spec quirks, slash and CORS behavior) for their current generator.
- If orval is already in use: extend the existing config instead of adding a second one.
- If nothing is there: continue with orval.

## 1. Identify the backend and the doc URL

Ask the user what they were given (a URL, a file, or only the backend name). If only a UI page was given (`/swagger-ui.html`, `/docs`, `/api-docs`), find the JSON/YAML document behind it.

| Backend | Where the document usually is (measured defaults) | Details |
|---|---|---|
| Spring Boot 3 / 4 + springdoc | `/v3/api-docs` (JSON), `/v3/api-docs.yaml` | `references/spring.md` |
| FastAPI | `/openapi.json` | `references/python.md` |
| Django + drf-spectacular | path chosen by the developer (README example `/api/schema/`); **YAML by default**, JSON with `?format=json` | `references/python.md` |
| Django + drf-yasg | path chosen by the developer (README example `/swagger.json`); Swagger 2.0 | `references/python.md` |
| Django Ninja | `/api/openapi.json` when mounted at `api/` | `references/python.md` |
| NestJS + @nestjs/swagger | `<setup path>-json`, e.g. `/docs-json` | `references/node.md` |
| Express + swagger-jsdoc | path chosen by the developer | `references/node.md` |
| Fastify + @fastify/swagger | `/documentation/json` | `references/node.md` |

If a URL returns HTML or 404, try the other defaults above for that backend before asking the backend developer for the document URL.

## 2. Get the document

- Fetch it once and look at it before configuring anything: `openapi` / `swagger` version, `servers` / `basePath`, whether operations have `operationId`, response content types.
- JSON and YAML both work as orval input; Swagger 2.0 input works too (measured: drf-yasg, Fastify 2.0 after the fix in `references/orval.md`).
- Saving a copy in the repo (for example `openapi/backend.json`) makes generation reproducible and lets the user review spec changes in diffs. Which of saved copy or live URL to use is the user's call.
- **Tokens and keys:** never ask the user for a token or key and never write one into a file. If the document is behind authentication, let the user download it themselves, or read the credential from an environment variable the user sets. Docs behind authentication are **not verified** in this skill.

## 3. Configure orval

All orval configuration for this skill is in `references/orval.md`: the base config, and one section per backend problem (filters, transformers, `operationName`, `baseUrl`). Do not copy orval snippets from anywhere else in this skill.

Start from the base config, then add only the sections that match what step 2 showed.

## 4. Generate and type-check

1. Run orval.
2. Run `tsc --noEmit` on the generated code (measured with `strict: true`).
3. **Passing tsc does not mean the types are right.** Measured examples:
   - drf-spectacular's default upload field is generated as `file: string`, and tsc passes.
   - Spring (springdoc) default `*/*` responses: with the fetch client, tsc fails (12 errors in the measured app, on Boot 3 and Boot 4) and at runtime `data` is a raw JSON string. With the axios client tsc passes.
   So check a few generated types by hand: one upload, one list/page response, one enum, one nullable field.

## 5. Dev proxy and trailing slashes

Use the dev server's own proxy option. Do not hand-write proxy code.

**Proxy prefix:** first check whether the document's paths share a common prefix (for example `/api`), and use that prefix as the proxy key. The examples below assume `/api`. Documents whose paths have no common prefix: not verified.

**Rule: call the path exactly as the document declares it.** Do not add or remove a trailing slash in code or in a wrapper. Backends answer a slash mismatch differently (measured): FastAPI 307, DRF 301 (POST: 500 with `DEBUG=True`, and with `DEBUG=False` the POST silently becomes a GET and nothing is created), Spring 404, Django Ninja 404, Fastify 400 (app-dependent), Nest and Express answer both forms.

### Vite (`server.proxy`)

```js
// vite.config.js
export default {
  server: {
    proxy: {
      '/api': { target: 'http://127.0.0.1:8080', changeOrigin: false }, // use the backend's actual host and port
      // or: { target: '...', changeOrigin: true, autoRewrite: true }
    },
  },
};
```

- `changeOrigin: false`, or `changeOrigin: true` with `autoRewrite: true`: a backend redirect stays on the Vite origin. Measured in Chrome with FastAPI: 307s were followed on `localhost:5173`, POST kept its method.
- `changeOrigin: true` alone: the redirect Location points at the backend address, the browser leaves the proxy, and the call fails with a CORS error when the backend has no CORS config (measured in Chrome).
- Whether `changeOrigin: false` breaks backends that route by Host (virtual hosts) is **not verified**.
- The measurements used `127.0.0.1` targets. A `localhost` target that resolves to IPv6 (`::1`) while the backend listens only on IPv4: **not verified**.

### Next.js (`rewrites`)

With a single `'/api/:path*'` rewrite, Next 16.5.1 removed the trailing slash on the way to the backend in every setting, and its default 308 also changes the slash in the browser. Measured results: DRF redirect loops, FastAPI slash-declared routes escape to the backend origin (CORS), Spring slash mismatches are hidden.

**candidate (measured: Next 16.5.1, Chrome, FastAPI/Spring/DRF one app each, `next dev` and `next start`):**

```js
// next.config.mjs
const backend = 'http://127.0.0.1:8080'; // use the backend's actual host and port
export default {
  skipTrailingSlashRedirect: true,
  async rewrites() {
    return [
      { source: '/api/:path*/', destination: `${backend}/api/:path*/` }, // keeps the trailing slash; must come first
      { source: '/api/:path*', destination: `${backend}/api/:path*` },
    ];
  },
};
```

- With this, declared paths (collection, detail, with query strings, POST/PUT) reached the backend unchanged and returned 200/201 with no loop.
- A path whose slash differs from the document still gets the backend's own answer (FastAPI 307 → blocked by CORS, because Next forwards `Host` as the backend address; Spring 404; DRF 301). So the "call the declared path" rule still applies.
- The rule order matters: with `'/api/:path*'` first, the slash is dropped again (measured on FastAPI).
- If the browser still loops after this config, clear the dev origin's cache: Chrome replays 308 redirects cached from an earlier config on the same origin (measured).
- The Next docs show a slash-keeping rewrite only for `trailingSlash: true`; this exact combination is not described there.
- Not verified: other Next versions, rewrites to paths with a dot in the last segment.

### CORS

The dev proxy is the frontend fix for CORS in development. Measured: FastAPI, Spring, NestJS, Express and Fastify apps without CORS config were blocked in Chrome when called directly from another origin (preflight answers: Spring 403 on Boot 3.5 and 200 without an allow-origin header on Boot 4.2, FastAPI 405, Nest and Fastify 404, Express 200 without an allow-origin header).

## 6. Verify in the browser

Call one list endpoint and one write endpoint through the dev server and check the network panel:
- every request goes to the dev server origin (none to the backend host),
- no 30x chain or `ERR_TOO_MANY_REDIRECTS`,
- the response `data` is an object (not a JSON string) and downloads are a `Blob`,
- a POST that should create something returns 201 / the created item, not the list.

When checking redirects repeatedly, disable the browser cache: Chrome caches 308 redirects and can replay them after the config changed.

If no browser is available (for example in a headless session): start the dev server, send one list call and one write call with curl to the dev server's address (for example `http://localhost:5173/api/...`), check the status codes and that the responses are JSON, and tell the user that the browser check is still open. curl does not apply CORS, so it does not replace the browser check.

## 7. Problems: fix on the frontend, ask the backend developer

| Problem (measured) | Fix on the frontend | Ask the backend developer |
|---|---|---|
| Spring `*/*` responses: fetch client reads text, tsc errors, `data` is a string | **candidate (measured: 1 Spring app, on Boot 3.5 + springdoc 2.8 and Boot 4.2 + springdoc 3.2)**: transformer that maps `*/*` to JSON, except binary responses → `orval.md` "Spring `*/*`". Do not map every `*/*` to JSON: downloads then fail with a `JSON.parse` error (measured). With the axios client and no transformer, JSON responses are objects, but a download is a string | Declare `produces` on the controllers (not verified) |
| Spring duplicate method names → `list_1`, `get_2` → functions `list1`, `get2` | Rename with `operationName` (not verified) | Set `@Operation(operationId = ...)` (not verified) |
| FastAPI long function names (`listItemsApiItemsGet`) | `operationName` rule → `orval.md` "FastAPI names" (measured on 1 app; heuristic) | `generate_unique_id_function` (not verified) |
| drf-spectacular includes its own schema endpoint (`schema_retrieve`) | Exclude it → `orval.md` "Exclude operations" | `SERVE_INCLUDE_SCHEMA: False` |
| drf-spectacular upload is `file: string` | Transformer `uri` → `binary` → `orval.md` "drf-spectacular upload" (measured on 1 app) | `COMPONENT_SPLIT_REQUEST: True` |
| drf-yasg (Swagger 2.0) `basePath` is dropped from generated URLs | Set the base URL → `orval.md` "Swagger 2.0 basePath" | - |
| Fastify default document (Swagger 2.0) fails orval validation (`nullable: true`) | Remove `nullable` from a saved copy (measured); as a transformer not verified | Use the `openapi` option of `@fastify/swagger` (3.x output; passes) |
| Nest generic wrapper `data` is `{ [key: string]: unknown }` | No measured frontend fix (asserting the type in a mutator is not verified) | Declare a concrete wrapper schema per type (method not verified) |
| Ninja / Nest operationIds carry module or class prefixes | `operationName` (rule depends on the project; not verified) | - |
| Express / Fastify have no operationId → `getApiItems` | Keep orval's default names | Add `operationId` to the schemas (not verified) |
| Slash mismatch: 307 / 301 / 404 / redirect loop | Call the declared path; proxy settings in step 5 | - |

Backend-specific facts (versions, nullable, enum, date, upload, pagination and wrapper shapes, slash and CORS defaults) are in `references/spring.md`, `references/python.md` and `references/node.md`.

## 8. Report to the user

End with two separate lists:

- **Changed on the frontend**: files and settings changed, what was generated, and which checks ran (tsc, calls through the dev proxy, browser) and which did not.
- **Ask the backend developer**: the rows of the step 7 table that apply to this document, with their status marks as written there (for example "not verified").

Write "none" under a list that has no items.
When you repeat a fact from this skill, keep its status mark (candidate / not verified) and its scope.

## Not verified (say so if the user's case depends on it)

- springfox on a live server (only its test resources were checked), Spring Boot 4 / springdoc 3 versions other than Boot 4.2.0 + springdoc 3.2.1, Flask.
- orval modes other than `single`, clients other than fetch / react-query (fetch, axios), docs behind authentication.
- Safari and Firefox (browser checks were Chrome only).
- Same-function-name operationId collisions on FastAPI, DRF and Node backends.
- Production: the base URL and CORS when the built app calls the backend without the dev proxy.
- Server-side calls: using the generated client with relative URLs from Next.js server components, route handlers or other server code.
