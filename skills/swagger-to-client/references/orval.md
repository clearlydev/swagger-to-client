# orval configuration for swagger-to-client

This is the only place in the skill with orval configuration. It covers what the backend's document needs, not general orval usage.

Measured with orval 8.52.0, TypeScript 6.0.3 (`tsc --noEmit`, `strict: true`), `mode: 'single'`, clients `fetch`, `react-query` + `fetch`, `react-query` + `axios`. Other modes and clients: not verified.

## Base config

```js
// orval.config.mjs
export default {
  api: {
    input: { target: './openapi/backend.json' },   // saved copy of the document (JSON or YAML), or the doc URL
    output: {
      target: './src/api/generated.ts',
      client: 'fetch',            // or the client the project already uses
      mode: 'single',
    },
  },
};
```

- orval 8.52.0 requires Node 22.18 or later (its `engines` field).
- Relative paths inside the config (input target, transformer files) are resolved against the config file's folder.
- Generated URLs are the document's paths as relative URLs (`/api/items`); the document's `servers` host was not put into the code. That is what the dev proxy needs. Add `baseUrl` only for the Swagger 2.0 `basePath` case below.
- The react-query client code depends on the `@tanstack/react-query` version declared in the project's `package.json` (measured with 5.108.6 declared). Measured: in a folder without a `package.json`, orval generated an older form (no `DataTag`, no `QueryClient` parameter). Run orval from the project root after installing dependencies.
- Each transformer below was measured alone. Using two of them on the same document (for example by calling both from one transformer file) is not verified.

## Exclude operations (drf-spectacular `schema_retrieve`)

```js
input: {
  target: './openapi/backend.yaml',
  filters: { mode: 'exclude', operationIds: ['schema_retrieve'] },
},
```

Measured: the `schema_retrieve` function disappears from the generated client.

## drf-spectacular upload (`file: string` → `Blob | File`)

measured on 1 drf-spectacular app. Changes `format: uri` to `format: binary` only inside schemas used by `multipart/form-data` request bodies.

```js
input: { target: './openapi/backend.yaml', override: { transformer: './orval/uri-to-binary.mjs' } },
```

```js
// orval/uri-to-binary.mjs
export default (doc) => {
  const resolve = (ref) => ref?.startsWith('#/components/schemas/') ? doc.components?.schemas?.[ref.split('/').pop()] : undefined;
  for (const item of Object.values(doc.paths ?? {})) for (const op of Object.values(item)) {
    const mp = op?.requestBody?.content?.['multipart/form-data']?.schema;
    const schema = mp?.$ref ? resolve(mp.$ref) : mp;
    for (const p of Object.values(schema?.properties ?? {})) if (p.type === 'string' && p.format === 'uri') p.format = 'binary';
  }
  return doc;
};
```

## Swagger 2.0 `basePath` (drf-yasg)

```js
output: { target: './src/api/generated.ts', client: 'fetch', baseUrl: '/api' },
```

Measured: `/items/` becomes `/api/items/`. Do not use `baseUrl: { getBaseUrlFromSpecification: true }` here: it bakes the host used when the document was fetched into the code (measured).

## FastAPI names (`listItemsApiItemsGet` → `listItems`)

measured on 1 FastAPI 0.165.2 app. A heuristic for FastAPI's default operationId (`<function>_<path>_<method>`); do not use it for other backends.

```js
import { operationName } from './orval/operation-name-fastapi.mjs';
// ...
output: { target: './src/api/generated.ts', client: 'fetch', override: { operationName } },
```

```js
// orval/operation-name-fastapi.mjs
// orval uses the return value as is (no camelCase conversion), and `route` arrives as '/api/items/${itemId}'.
const snake = (s) => s.replace(/([A-Z])/g, '_$1').toLowerCase();
const camel = (s) => s.replace(/_([a-z0-9])/g, (_, c) => c.toUpperCase());

export const operationName = (op, route, verb) => {
  const id = op.operationId ?? '';
  const path = route.replace(/\$\{([^}]+)\}/g, (_, p) => '{' + snake(p) + '}');
  const tail = path.replace(/\W/g, '_') + '_' + verb.toLowerCase();
  return camel(id.endsWith(tail) ? id.slice(0, -tail.length) : id);
};
```

Measured result: `listItems createItem getItem updateItem deleteItem listItemsInOrders getItemInOrders upload uploadMany download`. Whether names collide in other FastAPI projects is not verified.

## `null` in query parameters (fetch client)

candidate (measured: 1 FastAPI app, orval 8.52.0 fetch client): a query parameter declared nullable (FastAPI `Optional[...] = None` → `T | null`) is sent as the string `null` when the value is `null`, because the generated URL builder writes `'null'`; FastAPI then answers 422. To skip a filter, leave the key out (`undefined`) instead of passing `null`. Other clients and backends: not verified.

## Spring `*/*` responses

candidate (measured: 1 app, springdoc defaults, on Spring Boot 3.5.13 + springdoc 2.8.17 and Spring Boot 4.2.0 + springdoc 3.2.1; the table below was the same on both). springdoc's default document declares every response as `*/*`. With the fetch client, orval reads `*/*` with `res.text()`: tsc errors, and `data` is a JSON string at runtime.

```js
input: { target: './openapi/backend.json', override: { transformer: './orval/spring-any-content.mjs' } },
```

```js
// orval/spring-any-content.mjs
// Response '*/*' -> 'application/octet-stream' when the top-level schema is { type: 'string', format: 'binary' | 'byte' },
// every other '*/*' (all request bodies, objects, $ref, arrays) -> 'application/json'.
// If the target key already exists, only '*/*' is removed.
const isTopLevelBinary = (schema) =>
  !!schema && schema.type === 'string' && (schema.format === 'binary' || schema.format === 'byte');

const fix = (content, { isResponse }) => {
  if (!content || !content['*/*']) return content;
  const { ['*/*']: media, ...rest } = content;
  const key = isResponse && isTopLevelBinary(media?.schema) ? 'application/octet-stream' : 'application/json';
  return rest[key] ? rest : { ...rest, [key]: media };
};

export default (doc) => {
  for (const item of Object.values(doc.paths ?? {})) {
    for (const op of Object.values(item)) {
      if (!op || typeof op !== 'object') continue;
      if (op.requestBody?.content) op.requestBody.content = fix(op.requestBody.content, { isResponse: false });
      for (const r of Object.values(op.responses ?? {})) {
        if (r?.content) r.content = fix(r.content, { isResponse: true });
      }
    }
  }
  return doc;
};
```

Measured on that app:

| Client | no transformer | this transformer | every `*/*` → JSON (do not use) |
|---|---|---|---|
| fetch | tsc 12 errors; `data` string; download string | tsc passes; `data` object; download `Blob` (Node and Chrome) | tsc passes; download throws `SyntaxError` (`JSON.parse`) |
| react-query + fetch | tsc 12 errors | tsc passes | tsc passes |
| react-query + axios | tsc passes; `data` object; download string | tsc passes; download is a string in Node, a `Blob` in Chrome (`responseType: 'blob'`) | tsc passes; download string |

- `format: byte` in OpenAPI means a base64 string inside JSON. A backend whose top-level `string` + `byte` response is really JSON would be handled wrongly by this rule: not verified on other backends.
- Only the top-level response schema is inspected; `byte` fields inside objects and `$ref`'d string schemas become JSON.

## Fastify default document (Swagger 2.0 with `nullable: true`)

orval validation fails on it. Measured: removing the `nullable` keys from a saved copy makes it pass. Doing the same in a transformer, or converting to `x-nullable`, is not verified. Prefer asking for the `openapi` option (see `node.md`).
