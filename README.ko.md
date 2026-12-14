# swagger-to-client

[English](README.md) | 한국어

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

백엔드 팀이 준 Swagger / OpenAPI 문서로 [orval](https://orval.dev) 타입 클라이언트(TypeScript)를 만들고, 개발 서버 프록시(Vite `server.proxy` 또는 Next.js `rewrites`)로 백엔드까지 연결해 주는 Agent Skill입니다.

[설치](#설치) · [하는 일](#하는-일) · [실제 실행 예](#실제-실행-예) · [지원 백엔드](#지원-백엔드) · [예시](#예시) · [개발 서버 프록시](#개발-서버-프록시) · [측정 범위](#측정-범위) · [자주 묻는 질문](#자주-묻는-질문) · [라이선스](#라이선스)

## 왜 필요한가

"백엔드가 Swagger 주소를 줬다"에서 "브라우저에서 동작하는 타입 있는 호출"까지 가는 길에는 백엔드마다 다른 빈칸이 있습니다.

- 문서 주소가 프레임워크마다 다릅니다.
- Spring은 컨트롤러에 `produces`가 없으면 모든 응답을 `*/*`로 선언해서, orval의 fetch 클라이언트가 JSON을 텍스트로 읽습니다.
- FastAPI는 `listItemsApiItemsGet` 같은 긴 함수 이름을 만듭니다.
- 끝 슬래시가 문서와 다르면 307(FastAPI), 301(DRF), 404(Spring, Django Ninja)가 돌아옵니다.
- 백엔드에 CORS 설정이 없으면 프론트엔드 origin에서 바로 부른 요청은 CORS로 막힙니다.

백엔드를 고칠 수 없는 프론트엔드 개발자를 위해, 프론트엔드에서 고치는 방법을 먼저 알려 주고 백엔드 개발자에게 요청할 일은 따로 정리합니다.

## 설치

```bash
npx skills add clearlydev/swagger-to-client
```

npx는 `skills` 설치 도구를 실행하고, 이 도구가 이 GitHub 저장소에서 파일을 받아옵니다. npm에 배포한 패키지는 없습니다. GitHub에서 설치하는 것은 2026-12-14에 `skills` 1.10.1로 확인했습니다(`--copy`, `claude-code`와 `codex`). 설치된 파일은 이 저장소와 같습니다.

특정 에이전트에 설치(에이전트 동작은 **not verified**(측정하지 않음)):

```bash
npx skills add clearlydev/swagger-to-client --agent claude-code codex gemini-cli
```

<details>
<summary>직접 설치와 설치 세부 사항</summary>

에이전트 이름은 `skills` CLI 1.10.1 문서 기준이고, 설치 경로는 skills 1.10.1로 확인했습니다.

설치되는 파일은 `SKILL.md`와 `references/`의 파일 4개(`orval.md`, `spring.md`, `python.md`, `node.md`)뿐입니다. `--copy`로 설치하면 `skills` 1.10.1은 `claude-code`용으로 `.claude/skills/swagger-to-client/`에, `codex`와 `gemini-cli`용으로 `.agents/skills/swagger-to-client/`에 넣었습니다(`claude-code`와 `codex`는 GitHub와 로컬 클론에서, `gemini-cli`는 로컬 클론에서만 확인).

이 스킬의 frontmatter에는 `name`과 `description`만 있습니다(Agent Skills 공통 형식). 설치 경로는 `claude-code`, `codex`, `gemini-cli`에 대해 확인했습니다(위 참고). 에이전트가 스킬을 호출하고 따르는지는 Claude Code에서만 확인했고, 다른 에이전트는 not verified입니다.

**직접 설치 (npx 없이)**

저장소를 클론한 뒤 `skills/swagger-to-client` 폴더를 에이전트의 스킬 폴더에 복사합니다. Claude Code라면 `~/.claude/skills/`(개인용, 모든 프로젝트) 또는 프로젝트 안의 `.claude/skills/`입니다:

```bash
git clone https://github.com/clearlydev/swagger-to-client.git

# Claude Code, personal
mkdir -p ~/.claude/skills
cp -R swagger-to-client/skills/swagger-to-client ~/.claude/skills/

# Claude Code, one project (run in the project root)
mkdir -p .claude/skills
cp -R /path/to/swagger-to-client/skills/swagger-to-client .claude/skills/
```

`skills add --copy`가 설치한 파일과 같은 구성입니다(`SKILL.md`와 `references/`, 확인함). 트리거 테스트에서 Claude Code는 `cp -R`로 복사한 프로젝트 폴더 `.claude/skills/swagger-to-client/`의 스킬을 호출했습니다. 개인 폴더 `~/.claude/skills/`에 손으로 복사한 경우는 not verified입니다. 다른 에이전트는 각자의 스킬 폴더(예: `.agents/skills/`)를 쓰며, 손으로 복사한 경우는 not verified입니다.

</details>

## 하는 일

스킬은 에이전트가 아래 단계를 따르게 합니다(`SKILL.md`의 0~8절):

0. **기존 생성기 확인.** 다른 생성기를 이미 쓰고 있으면 orval로 바꾸지 않고 먼저 묻습니다.
1. **문서 주소 찾기.** `/docs` 같은 UI 페이지만 받았으면 그 뒤의 JSON/YAML 문서를 찾습니다.
2. **문서 받기.** 버전, `servers` / `basePath`, `operationId`, content type을 먼저 봅니다.
3. **orval 설정.** `references/orval.md`의 기본 설정에서 시작해, 맞는 절만 더합니다.
4. **생성과 `tsc --noEmit`.** 그 뒤 타입 몇 개를 직접 봅니다(tsc 통과만으로는 부족).
5. **개발 서버 프록시 설정.** Vite나 Next.js 프록시를 두고, 경로는 선언된 그대로(끝 슬래시까지) 부릅니다.
6. **브라우저에서 확인.** 요청이 개발 서버 origin에 머무는지, 리다이렉트가 이어지지 않는지, `data`가 객체인지 봅니다.
7. **문제 해결.** "프론트엔드에서 고칠 것"과 "백엔드 개발자에게 요청할 것"으로 나눈 표를 씁니다.
8. **보고.** 프론트엔드에서 바꾼 것, 백엔드 개발자에게 요청할 것 두 목록으로 끝냅니다.

## 예시 요청

Claude Code 트리거 테스트에서 스킬이 호출된 요청:

- `스웨거 주소 받았는데 타입 만들어줘`
- `백엔드가 /v3/api-docs 줬어`
- `FastAPI openapi.json으로 API 클라이언트 생성`
- `api-docs 주소로 react-query 훅 만들어줘`

영어 요청도 같은 트리거 테스트(Claude Code)에서 스킬을 호출했습니다. 영어 예시는 [README.md](README.md#example-prompts)에 있습니다.

## 실제 실행 예

Claude Code로 FastAPI + Vite를 대상으로 돌린 리허설 한 회차입니다. 화면은 그 회차가 만든 앱을 같은 백엔드로 다시 띄워 나중에(2026-12-13) 찍었습니다.

![Chrome DevTools Network 패널: GET 요청 3개와 POST 요청 1개가 모두 http://localhost:5173으로 가고, remote address 127.0.0.1:5173, status 200](docs/images/network-dev-proxy.png)

모든 요청이 `http://localhost:5173`(Vite 개발 서버)으로 가서 200을 받았고, 백엔드 주소로 간 요청은 없습니다.

![터미널 출력: grep으로 src/api/generated.ts의 listItems, createItem, getItem 등 함수를 찾고, 다른 grep으로 상대 경로 /api URL을 보이고, tsc --noEmit 뒤의 echo가 exit code: 0을 출력](docs/images/generated-client-tsc.png)

생성된 클라이언트의 일부: FastAPI `operationName` 규칙으로 짧아진 함수 이름, 상대 경로 `/api/...` URL, `tsc --noEmit` 뒤의 `exit code: 0`.

<details>
<summary>실행 조건, 로그, 에이전트의 마지막 보고</summary>

Claude Code 2.1.332(headless) 리허설의 한 회차입니다. 스킬은 `skills` 1.10.1 `--copy`로 설치했고, 최소 Vite + React 앱과 `127.0.0.1:8001`의 FastAPI 측정 앱(Docker)을 썼습니다. 보낸 요청: `스웨거 주소 받았는데 타입 만들어줘. http://127.0.0.1:8001/openapi.json 이 Vite 프로젝트에서 목록 조회랑 등록 API를 호출할 수 있게 연결까지 해줘.`. 에이전트는 문서를 `openapi/backend.json`으로 저장하고, orval 8.52.0과 FastAPI `operationName` 규칙으로 fetch 클라이언트를 생성했고, Vite 프록시 `'/api'` → `http://127.0.0.1:8001`(`changeOrigin: false`)을 넣었습니다.

앱 페이지 자체는 넣지 않았습니다.

**네트워크 패널.** Chrome DevTools Network 패널(Fetch/XHR): 페이지를 열 때의 목록 호출 2개(개발 모드에서 React StrictMode가 두 번 호출), 앱의 폼에서 보낸 POST, 그 뒤의 목록 호출입니다. 모든 요청이 `http://localhost:5173`(Vite 개발 서버, remote address `127.0.0.1:5173`)으로 가서 200을 받았고, 백엔드 주소로 간 요청은 없습니다. Vite 프록시가 이 요청들을 백엔드로 넘겼습니다. 이 화면을 찍는 동안 백엔드 로그에 같은 요청 4개(GET, GET, POST, GET, 모두 200)가 기록됐습니다. 이 회차의 리허설 당시 브라우저 확인에서도 백엔드 로그에 브라우저의 목록·등록 요청이 기록됐고, 브라우저에서 백엔드 주소로 간 요청은 없었습니다.

**생성된 클라이언트.** 생성된 클라이언트(`src/api/generated.ts`)의 일부입니다. FastAPI `operationName` 규칙으로 짧아진 함수 이름(예: `listItemsApiItemsGet` 대신 `listItems`), 개발 서버 프록시용 상대 경로 `/api/...` URL, 그리고 `exit code: 0`을 출력한 `tsc --noEmit; echo "exit code: $?"`가 보입니다. 각 명령은 입력한 그대로 보여 준 뒤 실행했습니다.

**에이전트의 마지막 보고(8단계) 원문:**

```text
FastAPI 스웨거 문서로 타입이 있는 클라이언트를 만들었고, Vite 개발 서버 프록시를 거쳐 목록 조회와 등록 API를 실제로 호출해 봤습니다. 둘 다 200 JSON으로 응답했습니다. 브라우저에서는 아직 확인하지 않았습니다.

## 프론트엔드에서 바꾼 것

- **`openapi/backend.json`**: `http://127.0.0.1:8001/openapi.json`을 저장한 사본입니다. 백엔드 문서가 바뀌면 `npm run api:fetch`로 다시 받아오면 되고, 바뀐 내용은 diff로 볼 수 있습니다.
- **`orval.config.mjs`**와 **`orval/operation-name-fastapi.mjs`**: orval 8.52.0(devDependency로 추가)과 fetch 클라이언트를 씁니다. FastAPI가 기본으로 붙이는 긴 함수 이름을 짧게 줄였습니다. 예를 들어 `listItemsApiItemsGet`은 `listItems`, 등록은 `createItem`이 됩니다.
- **`src/api/generated.ts`**: 생성된 타입과 함수입니다(`Item`, `ItemRequest`, `ItemStatus` enum 등). 다시 만들 때는 `npm run api:generate`를 실행하면 됩니다.
- **`vite.config.ts`**: `/api` 요청을 `http://127.0.0.1:8001`로 넘기도록 프록시를 넣었습니다(`changeOrigin: false`). 이렇게 하면 FastAPI가 경로 끝 슬래시 차이로 307 리다이렉트를 보내도 요청이 Vite 주소에 머뭅니다.
- **`src/App.tsx`**: 목록 조회(상태 필터 포함)와 등록 폼을 연결한 예시 화면입니다. 입력값 검증에 실패하면(422) 에러 메시지를 보여 줍니다.
- **알아둘 점 두 가지**
  - 상태 필터를 쓰지 않을 때는 `status`에 `null` 대신 `undefined`를 넘겨야 합니다. 생성된 코드는 `null`을 문자열 `"null"`로 보내기 때문에 422가 납니다(FastAPI 앱 한 개에서 측정한 결과입니다). 지금 코드는 이미 그렇게 처리돼 있습니다.
  - API 경로는 문서에 적힌 그대로 호출해야 합니다. `/api/items`는 끝에 슬래시가 없고, `/api/orders/`는 있습니다. 생성된 함수를 쓰면 자동으로 맞춰집니다.
- **실행한 확인**
  - `tsc --noEmit`(strict) 통과했습니다.
  - Vite 개발 서버를 띄우고 curl로 다음을 호출했습니다.
    - `GET /api/items`: 200 JSON 객체
    - `POST /api/items`: 200, 생성된 항목 하나가 돌아옴(목록 아님)
    - `?status=PENDING` 필터: 200
  - 단, 등록할 때 이름을 `"proxy-test"`로 보냈는데 응답은 `"item-100"`이었습니다. 백엔드가 보낸 값을 그대로 저장하지 않는 것으로 보이니 확인해 보세요.
- **아직 안 한 확인**: 브라우저 확인입니다. 이 세션에서는 브라우저를 쓸 수 없었고, curl은 CORS를 검사하지 않습니다. `npm run dev`로 띄운 뒤 개발자 도구 Network 탭에서 아래를 확인해 주세요.
  - 요청이 모두 `localhost:5173`으로 가는지
  - 30x 리다이렉트가 반복되지 않는지

## 백엔드 개발자에게 요청할 것

- (선택) 함수 이름을 프론트에서 짧게 바꾸는 방식은 경험적 규칙이라, 다른 FastAPI 프로젝트에서 이름이 겹치는지는 확인하지 않았습니다. 백엔드에서 `generate_unique_id_function`으로 operationId를 정리해 주면 이 규칙이 필요 없어집니다(확인 안 됨).
- 등록 API가 요청한 `name`을 무시하고 `item-100`을 돌려주는 게 의도된 동작인지 물어봐 주세요.
```

영어 번역은 [README.md](README.md#a-real-run)에 있습니다.

**보고에 대한 설명:**

- `item-100` 지적은 맞습니다. 측정 앱은 받은 값을 저장하지 않고 고정된 샘플 데이터(`item-{i}`)를 돌려주므로, 등록 요청은 항상 `item-100`을 돌려줍니다.
- 보고는 브라우저 확인을 남겨 두었습니다. 위 네트워크 화면이 그 확인을 나중에 한 것입니다. 모든 요청이 `localhost:5173`으로 갔고, 이 요청 4개 중에 30x 응답은 패널에 보이지 않습니다.

</details>

## 지원 백엔드

라이브러리마다 최소 측정 앱 하나, 설정은 기본값입니다.

| 백엔드 | 측정 버전 | 기본 문서 주소 | 특징 |
|---|---|---|---|
| Spring Boot 3 / 4 + springdoc | Boot 3.5.13 + springdoc 2.8.17; Boot 4.2.0 + springdoc 3.2.1 | `/v3/api-docs` (JSON), `/v3/api-docs.yaml` | 컨트롤러에 `produces`가 없으면 모든 응답이 `*/*` |
| FastAPI | 0.165.2 (pydantic 2.14.4) | `/openapi.json` | `list_items_api_items_get` 같은 operationId → `listItemsApiItemsGet`; 슬래시가 다르면 307 |
| Django REST framework + drf-spectacular | Django 6.1.4, DRF 3.18.3, drf-spectacular 0.30.0 | 개발자가 정함(README 예시 `/api/schema/`); 기본은 YAML, `?format=json`이면 JSON | 업로드 필드가 기본으로 `file: string`; `DEBUG=False`에서 슬래시 없는 POST가 조용히 GET으로 바뀜 |
| Django REST framework + drf-yasg | drf-yasg 1.21.18 | 개발자가 정함(README 예시 `/swagger.json`) | Swagger 2.0; 생성된 URL에서 `basePath`가 빠짐 |
| Django Ninja | 1.8.0 | `api/`에 마운트하면 `/api/openapi.json` | operationId에 모듈 접두사가 붙음; 끝 슬래시를 붙이면 404 |
| NestJS + @nestjs/swagger | NestJS 12.6.3 + @nestjs/swagger 12.1.3 | `<setup path>-json`, 예: `/docs-json` | 제네릭 래퍼의 `data`가 `{ [key: string]: unknown }`이 됨 |
| Express + swagger-jsdoc | Express 5.3.0 + swagger-jsdoc 6.3.0 | 개발자가 정함 | 직접 쓰지 않으면 operationId가 없음 → `getApiItems` 같은 이름 |
| Fastify + @fastify/swagger | Fastify 5.12.8 + @fastify/swagger 9.9.6 | `/documentation/json` | 옵션이 없으면 Swagger 2.0이고 `nullable: true` 때문에 orval 검증에 실패; `openapi` 옵션을 쓰면 OpenAPI 3.0.3 |

springfox는 라이브러리 자체 테스트 fixture로만 확인했습니다(based on repo test resources, not a live server: 실행 중인 서버가 아니라 저장소의 테스트 리소스 기준). 백엔드별 자세한 내용은 `references/spring.md`, `references/python.md`, `references/node.md`에 있습니다.

## 예시

Spring(springdoc)은 컨트롤러에 `produces`가 없으면 모든 응답을 `*/*`로 선언합니다. orval의 fetch 클라이언트로 생성하면 tsc가 실패하고(측정 앱에서 오류 12개, Boot 3과 Boot 4 모두), 실행하면 `data`가 JSON 문자열 그대로 옵니다. 스킬은 이 문제를 이렇게 나눕니다(`SKILL.md` 7절 표):

| 문제 | 프론트엔드에서 고칠 것 | 백엔드 개발자에게 요청할 것 |
|---|---|---|
| Spring `*/*` 응답: fetch 클라이언트가 텍스트로 읽고, tsc 오류, `data`가 문자열 | **candidate**(측정했지만 적힌 범위에서만 확인한 후보) **(measured: 1 Spring app, on Boot 3.5 + springdoc 2.8 and Boot 4.2 + springdoc 3.2)**: 바이너리 응답을 빼고 `*/*`를 JSON으로 바꾸는 transformer. 모든 `*/*`를 JSON으로 바꾸면 다운로드가 `JSON.parse` 오류로 깨짐(측정) | 컨트롤러에 `produces` 선언(not verified) |
| Spring 중복 메서드 이름 → `list_1`, `get_2` → 함수 `list1`, `get2` | `operationName`으로 이름 바꾸기(not verified) | `@Operation(operationId = ...)` 지정(not verified) |

## 개발 서버 프록시

- **Vite (`server.proxy`)**: `changeOrigin: false`, 또는 `changeOrigin: true`와 `autoRewrite: true`를 함께 쓰면 백엔드 리다이렉트가 Vite origin에 머뭅니다(Chrome, FastAPI로 측정). `changeOrigin: true`만 쓰면 리다이렉트가 프록시를 벗어나고, 백엔드에 CORS 설정이 없으면 CORS 오류로 실패합니다.
- **Next.js (`rewrites`)**: `'/api/:path*'` rewrite 하나만 쓰면 Next 16.5.1은 백엔드로 보낼 때 끝 슬래시를 지웠습니다. **candidate (measured: Next 16.5.1, Chrome, FastAPI/Spring/DRF one app each, `next dev` and `next start`)**: `skipTrailingSlashRedirect: true`에 더해, 슬래시를 유지하는 rewrite를 일반 rewrite보다 앞에 둡니다.

설정 코드와 측정 내용은 `SKILL.md` 5절에 있습니다.

## 측정 범위

스킬에서 쓰는 상태 표시:

- **표시 없음**: 실행 중인 서버에서 측정함(버전은 references에), 또는 작업 지시.
- **candidate (measured: …)**: 측정했지만 적힌 범위에서만 확인함. 아직 일반 규칙은 아님.
- **not verified**: 측정하지 않음. 에이전트는 이것을 사실처럼 말하지 말고 측정하지 않았다고 말해야 합니다.

측정 환경 요약: orval 8.52.0(Node 22.18 이상 필요), TypeScript 6.0.3(`tsc --noEmit`, `strict: true`), `mode: 'single'`, 클라이언트 `fetch`, `react-query` + `fetch`, `react-query` + `axios`. 브라우저 확인은 Chrome에서만 했습니다. 백엔드 버전은 위 표와 각 reference 파일 맨 위에 있습니다.

스킬의 근거가 된 측정 자료는 공개하지 않은 별도 저장소에 있습니다.

Not verified 요약(전체 목록은 `SKILL.md` 끝에 있음):

- 실행 중인 서버에서의 springfox, Boot 4.2.0 + springdoc 3.2.1 외의 Spring Boot 4 / springdoc 3 버전, Flask.
- `single` 외의 orval mode; fetch와 react-query(fetch, axios) 외의 클라이언트; 인증이 필요한 문서.
- Safari와 Firefox.
- FastAPI, DRF, Node 백엔드에서 같은 이름의 함수로 생기는 operationId 충돌.
- 개발 서버 프록시 없이 운영 환경에서 부르는 경우(base URL, CORS)와 서버 쪽 호출(예: Next.js 서버 컴포넌트, route handler).

## 자주 묻는 질문

**프로젝트가 이미 openapi-typescript(또는 다른 생성기)를 써요. orval로 바꾸나요?**
아니요. 이미 쓰는 생성기를 orval로 바꾸지 않고 먼저 묻습니다. 지금 쓰는 생성기에 맞춰 백엔드 정보(문서 주소, 스펙 특이점, 슬래시와 CORS 동작)는 그대로 알려 줄 수 있습니다.

**백엔드 코드를 고쳐야 하나요?**
아니요. 문제마다 프론트엔드에서 고치는 방법을 먼저 적고, 백엔드 설정은 "백엔드 개발자에게 요청할 것"으로 따로 정리해 전달할 수 있게 했습니다. 측정된 프론트엔드 해결책이 없는 문제도 몇 개 있고(예: NestJS 제네릭 래퍼), 표에 그렇게 적혀 있습니다.

**문서에 인증이 걸려 있으면요?**
스킬은 토큰이나 키를 달라고 하지 않고, 파일에 쓰지도 않습니다. 문서를 직접 내려받거나, 직접 설정한 환경 변수에서 인증 정보를 읽게 합니다. 인증이 필요한 문서는 not verified입니다.

## 기여

아직 측정하지 않은 백엔드나 버전의 문서 샘플과 결과를 이슈로 받습니다. 프레임워크와 라이브러리 버전, 문서(공개하면 안 되는 내용은 지운 것), 실제로 본 결과를 함께 적어 주세요. `SKILL.md`를 고쳤다면 `python3 scripts/check-skill-frontmatter.py`를 실행해 주세요.

## 라이선스

MIT. [LICENSE](LICENSE)를 보세요.
