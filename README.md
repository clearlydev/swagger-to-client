# swagger-to-client

English | [한국어](README.ko.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

An Agent Skill that turns the Swagger / OpenAPI document your backend team gave you into a typed TypeScript client with [orval](https://orval.dev), and connects it to the backend through the dev server's proxy (Vite `server.proxy` or Next.js `rewrites`).

[Install](#install) · [What it does](#what-it-does) · [A real run](#a-real-run) · [Supported backends](#supported-backends) · [Example](#example) · [Dev proxy](#dev-proxy) · [Measured scope](#measured-scope) · [FAQ](#faq) · [License](#license)

## Why

Getting from "the backend sent a Swagger URL" to typed calls that work in the browser has gaps that depend on the backend:

- The document is served at a different address on each framework.
- Spring declares every response as `*/*` when the controllers declare no `produces`, so orval's fetch client reads JSON as text.
- FastAPI produces long function names such as `listItemsApiItemsGet`.
- A trailing slash that differs from the document gets a 307 (FastAPI), a 301 (DRF) or a 404 (Spring, Django Ninja).
- Direct calls from the frontend origin are blocked by CORS when the backend has no CORS config.

Written for a frontend developer who cannot change the backend: the frontend fix comes first, and backend asks are listed separately.

## Install

```bash
npx skills add clearlydev/swagger-to-client
```

npx runs the `skills` installer, which fetches this GitHub repository; nothing is published to npm. Installing from GitHub was checked on 2026-12-14 with `skills` 1.10.1 (`--copy`, `claude-code` and `codex`): the installed files match this repository.

For specific agents (agent behavior not verified):

```bash
npx skills add clearlydev/swagger-to-client --agent claude-code codex gemini-cli
```

<details>
<summary>Manual install and install details</summary>

Agent names are as listed by the `skills` CLI 1.10.1 docs; install paths were checked with skills 1.10.1.

What gets installed: only `SKILL.md` and the four files in `references/` (`orval.md`, `spring.md`, `python.md`, `node.md`). With `--copy`, `skills` 1.10.1 put them in `.claude/skills/swagger-to-client/` for `claude-code` and in `.agents/skills/swagger-to-client/` for `codex` and `gemini-cli` (`claude-code` and `codex` checked from GitHub and from a local clone, `gemini-cli` from a local clone only).

The skill uses only `name` and `description` in its frontmatter (the shared Agent Skills format). Install paths were checked for `claude-code`, `codex` and `gemini-cli` (see above); whether an agent invokes and follows the skill was checked with Claude Code only, and other agents are not verified.

**Manual install (without npx)**

Clone the repository and copy the `skills/swagger-to-client` folder into your agent's skills folder. For Claude Code, that is `~/.claude/skills/` (personal, all projects) or `.claude/skills/` in a project:

```bash
git clone https://github.com/clearlydev/swagger-to-client.git

# Claude Code, personal
mkdir -p ~/.claude/skills
cp -R swagger-to-client/skills/swagger-to-client ~/.claude/skills/

# Claude Code, one project (run in the project root)
mkdir -p .claude/skills
cp -R /path/to/swagger-to-client/skills/swagger-to-client .claude/skills/
```

This is the same set of files that `skills add --copy` installed (`SKILL.md` and `references/`, checked). In the trigger test, Claude Code invoked the skill from a project folder `.claude/skills/swagger-to-client/` that was copied with `cp -R`; a hand copy into the personal folder `~/.claude/skills/` is not verified. Other agents use their own skills folder (for example `.agents/skills/`); copying by hand for them is not verified.

</details>

## What it does

The skill walks the agent through these steps (sections 0 to 8 of `SKILL.md`):

0. **Check for an existing generator**; if another one is in use, do not switch to orval, ask first.
1. **Find the doc URL**, including the JSON/YAML document behind a UI page such as `/docs`.
2. **Get the document** and read its version, `servers` / `basePath`, `operationId`s and content types first.
3. **Configure orval** from the base config in `references/orval.md`, adding only the matching sections.
4. **Generate and run `tsc --noEmit`**, then check a few types by hand (passing tsc is not enough).
5. **Set up the dev proxy** (Vite or Next.js) and call each path exactly as declared, trailing slash included.
6. **Check in the browser**: requests stay on the dev server origin, no redirect chains, `data` is an object.
7. **Fix problems** with the table that splits "Fix on the frontend" from "Ask the backend developer".
8. **Report** in two lists: changed on the frontend, and to ask the backend developer.

## Example prompts

Prompts that invoked the skill in a trigger test with Claude Code:

- `Generate a typed client from our Spring backend's Swagger URL`
- `The backend team sent http://localhost:8000/openapi.json, set up orval`
- `Our Vite dev proxy gets 307 redirects from the FastAPI backend`

Requests written in Korean also invoked the skill in the same trigger test (Claude Code); Korean examples are in [README.ko.md](README.ko.md#예시-요청).

## A real run

One rehearsal run with Claude Code, FastAPI + Vite; the screenshots were taken later (2026-12-13) from the app it produced, with the same backend.

![Chrome DevTools Network panel: three GET requests and one POST request, all to http://localhost:5173, remote address 127.0.0.1:5173, status 200](docs/images/network-dev-proxy.png)

Every request goes to `http://localhost:5173` (the Vite dev server) and returns 200; none goes to the backend's address.

![Terminal output: grep lists the exported functions listItems, createItem, getItem and others in src/api/generated.ts, a second grep shows relative /api URLs, and tsc --noEmit followed by echo prints exit code: 0](docs/images/generated-client-tsc.png)

Part of the generated client: short names from the FastAPI `operationName` rule, relative `/api/...` URLs, and `exit code: 0` after `tsc --noEmit`.

<details>
<summary>Run details, logs and the agent's final report</summary>

One run from a rehearsal with Claude Code 2.1.332 (headless): the skill installed with `skills` 1.10.1 `--copy`, a minimal Vite + React app, and the FastAPI measurement app at `127.0.0.1:8001` (Docker). The prompt was sent in Korean (translated): `I got a Swagger URL, make types. http://127.0.0.1:8001/openapi.json Connect it so this Vite project can call the list and create APIs.` The original is in [README.ko.md](README.ko.md#실제-실행-예). The agent saved the document as `openapi/backend.json`, generated a fetch client with orval 8.52.0 and the FastAPI `operationName` rule, and added a Vite proxy `'/api'` → `http://127.0.0.1:8001` with `changeOrigin: false`.

The app's page is not shown.

**Network panel.** Chrome DevTools, Network panel (Fetch/XHR): two list calls when the page loads (React StrictMode calls twice in development), a POST from the app's form, and the list call after it. Every request goes to `http://localhost:5173` (the Vite dev server, remote address `127.0.0.1:5173`) and returns 200; none goes to the backend's address. The Vite proxy passed them on to the backend: while these screenshots were taken, the backend's log recorded the same four requests (GET, GET, POST, GET, all 200). In the rehearsal's own browser check of this run, the backend's log also recorded the browser's list and create requests, and no request went from the browser to the backend's address.

**Generated client.** Part of the generated client (`src/api/generated.ts`): short function names from the FastAPI `operationName` rule (for example `listItems` instead of `listItemsApiItemsGet`), relative `/api/...` URLs for the dev proxy, and `tsc --noEmit; echo "exit code: $?"` printing `exit code: 0`. Each command is shown as typed, then run.

**The agent's final report (step 8), translated from the Korean original:**

```text
I made a typed client from the FastAPI Swagger document and actually called the list and create APIs through the Vite dev server proxy. Both answered with 200 JSON. I have not checked in a browser yet.

## Changed on the frontend

- **`openapi/backend.json`**: a saved copy of `http://127.0.0.1:8001/openapi.json`. When the backend document changes, fetch it again with `npm run api:fetch`, and you can see the changes in a diff.
- **`orval.config.mjs`** and **`orval/operation-name-fastapi.mjs`**: uses orval 8.52.0 (added as a devDependency) and the fetch client. I shortened the long function names FastAPI adds by default. For example, `listItemsApiItemsGet` becomes `listItems`, and create becomes `createItem`.
- **`src/api/generated.ts`**: the generated types and functions (`Item`, `ItemRequest`, the `ItemStatus` enum, etc.). To regenerate, run `npm run api:generate`.
- **`vite.config.ts`**: added a proxy that passes `/api` requests to `http://127.0.0.1:8001` (`changeOrigin: false`). With this, even when FastAPI sends a 307 redirect because of a trailing-slash difference, the request stays on the Vite address.
- **`src/App.tsx`**: an example screen wired to the list call (with a status filter) and a create form. When input validation fails (422), it shows the error message.
- **Two things to know**
  - When you do not use the status filter, pass `undefined` for `status`, not `null`. The generated code sends `null` as the string `"null"`, which gives a 422 (measured on one FastAPI app). The current code already does this.
  - Call API paths exactly as written in the document. `/api/items` has no trailing slash, and `/api/orders/` has one. The generated functions get this right automatically.
- **Checks that ran**
  - `tsc --noEmit` (strict) passed.
  - Started the Vite dev server and called the following with curl.
    - `GET /api/items`: 200, a JSON object
    - `POST /api/items`: 200, one created item came back (not the list)
    - `?status=PENDING` filter: 200
  - However, I sent the name `"proxy-test"` when creating, and the response was `"item-100"`. The backend seems not to store the value as sent, so please check.
- **Checks not done yet**: the browser check. A browser was not available in this session, and curl does not check CORS. Start it with `npm run dev` and check the following in the Network tab of the developer tools.
  - whether every request goes to `localhost:5173`
  - whether 30x redirects repeat

## Ask the backend developer

- (Optional) Shortening function names on the frontend is a heuristic rule, so I have not checked whether names collide in other FastAPI projects. If the backend cleans up the operationIds with `generate_unique_id_function`, this rule is no longer needed (not checked).
- Please ask whether it is intended that the create API ignores the requested `name` and returns `item-100`.
```

The Korean original is in [README.ko.md](README.ko.md#실제-실행-예).

**Notes on the report:**

- The `item-100` remark is correct: the measurement app does not store what it receives and returns fixed sample data (`item-{i}`), so a create call always returns `item-100`.
- The report left the browser check open. The network screenshot above is that check, done later: every request went to `localhost:5173`, and the panel shows no 30x response among these four requests.

</details>

## Supported backends

One minimal measurement app per library, settings at defaults.

| Backend | Measured version | Default doc URL | Notable |
|---|---|---|---|
| Spring Boot 3 / 4 + springdoc | Boot 3.5.13 + springdoc 2.8.17; Boot 4.2.0 + springdoc 3.2.1 | `/v3/api-docs` (JSON), `/v3/api-docs.yaml` | Every response is `*/*` when controllers declare no `produces` |
| FastAPI | 0.165.2 (pydantic 2.14.4) | `/openapi.json` | operationIds like `list_items_api_items_get` → `listItemsApiItemsGet`; 307 on a slash mismatch |
| Django REST framework + drf-spectacular | Django 6.1.4, DRF 3.18.3, drf-spectacular 0.30.0 | Chosen by the developer (README example `/api/schema/`); YAML by default, JSON with `?format=json` | Upload field is `file: string` by default; with `DEBUG=False` a POST without the slash silently becomes a GET |
| Django REST framework + drf-yasg | drf-yasg 1.21.18 | Chosen by the developer (README example `/swagger.json`) | Swagger 2.0; `basePath` is dropped from generated URLs |
| Django Ninja | 1.8.0 | `/api/openapi.json` when mounted at `api/` | operationIds carry a module prefix; a trailing slash gets 404 |
| NestJS + @nestjs/swagger | NestJS 12.6.3 + @nestjs/swagger 12.1.3 | `<setup path>-json`, e.g. `/docs-json` | A generic wrapper's `data` becomes `{ [key: string]: unknown }` |
| Express + swagger-jsdoc | Express 5.3.0 + swagger-jsdoc 6.3.0 | Chosen by the developer | No operationId unless written → names like `getApiItems` |
| Fastify + @fastify/swagger | Fastify 5.12.8 + @fastify/swagger 9.9.6 | `/documentation/json` | Swagger 2.0 without options, and orval validation fails on its `nullable: true`; the `openapi` option gives OpenAPI 3.0.3 |

springfox is covered only by its own test fixtures (based on repo test resources, not a live server). Details per backend are in `references/spring.md`, `references/python.md` and `references/node.md`.

## Example

Spring (springdoc) without `produces` on the controllers declares every response as `*/*`. With orval's fetch client, tsc fails (12 errors in the measured app, on Boot 3 and Boot 4) and at runtime `data` is a raw JSON string. The skill splits the fix like this (from the table in `SKILL.md` section 7):

| Problem | Fix on the frontend | Ask the backend developer |
|---|---|---|
| Spring `*/*` responses: fetch client reads text, tsc errors, `data` is a string | **candidate (measured: 1 Spring app, on Boot 3.5 + springdoc 2.8 and Boot 4.2 + springdoc 3.2)**: a transformer that maps `*/*` to JSON, except binary responses. Mapping every `*/*` to JSON breaks downloads with a `JSON.parse` error (measured) | Declare `produces` on the controllers (not verified) |
| Spring duplicate method names → `list_1`, `get_2` → functions `list1`, `get2` | Rename with `operationName` (not verified) | Set `@Operation(operationId = ...)` (not verified) |

## Dev proxy

- **Vite (`server.proxy`)**: use `changeOrigin: false`, or `changeOrigin: true` with `autoRewrite: true`, so a backend redirect stays on the Vite origin (measured in Chrome with FastAPI). With `changeOrigin: true` alone, the redirect leaves the proxy and the call fails with a CORS error when the backend has no CORS config.
- **Next.js (`rewrites`)**: with a single `'/api/:path*'` rewrite, Next 16.5.1 removed the trailing slash on the way to the backend. **candidate (measured: Next 16.5.1, Chrome, FastAPI/Spring/DRF one app each, `next dev` and `next start`)**: `skipTrailingSlashRedirect: true` plus a slash-keeping rewrite placed before the plain one.

The config snippets and the measured details are in `SKILL.md` section 5.

## Measured scope

Status marks used in the skill:

- **no mark**: measured on a live server (versions in the references), or a workflow instruction.
- **candidate (measured: …)**: measured, but only in the scope stated; not yet a general rule.
- **not verified**: not measured. The agent is told to say so instead of presenting it as fact.

Environment, in short: orval 8.52.0 (requires Node 22.18 or later), TypeScript 6.0.3 with `tsc --noEmit` and `strict: true`, `mode: 'single'`, clients `fetch`, `react-query` + `fetch` and `react-query` + `axios`. Browser checks ran in Chrome only. Backend versions are in the table above and at the top of each reference file.

The measurements behind the skill are kept in a separate, unpublished repository.

Not verified (summary; the full list is at the end of `SKILL.md`):

- springfox on a live server, Spring Boot 4 / springdoc 3 versions other than Boot 4.2.0 + springdoc 3.2.1, Flask.
- orval modes other than `single`; clients other than fetch and react-query (fetch, axios); docs behind authentication.
- Safari and Firefox.
- operationId collisions from same-named functions on FastAPI, DRF and Node backends.
- Production calls without the dev proxy (base URL, CORS) and server-side calls (for example Next.js server components or route handlers).

## FAQ

**The project already uses openapi-typescript (or another generator). Will it switch to orval?**
No. The skill does not switch an existing generator to orval; it asks first. It can still give the backend facts (doc URL, spec quirks, slash and CORS behavior) for the current generator.

**Do I need to change the backend code?**
No. Each problem lists a frontend fix first, and backend settings are listed separately under "Ask the backend developer" for you to pass on. A few problems have no measured frontend fix (for example the NestJS generic wrapper), and the table says so.

**The document is behind authentication. What happens?**
The skill never asks for a token or key and never writes one into a file. You download the document yourself, or the credential is read from an environment variable you set. Docs behind authentication are not verified.

## Contributing

Issues with document samples and results from backends or versions that have not been measured are welcome. Please include the framework and library versions, the document (with anything private removed), and what you observed. If you change `SKILL.md`, run `python3 scripts/check-skill-frontmatter.py`.

## License

MIT. See [LICENSE](LICENSE).
