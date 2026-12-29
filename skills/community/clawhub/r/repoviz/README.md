<div align="center">

# Repoviz

**One prompt to put a source-verified, living architecture diagram straight into your GitHub README.**

An Agent Skill for Claude Code, Codex, Cursor, OpenCode, and Windsurf. Diagrams arrive as plain URLs that embed anywhere Markdown images work — with file-and-line evidence behind every module and relationship.

English | [简体中文](README.zh.md)

<p align="center">
<a href="https://github.com/qiakai/repoviz/actions/workflows/url-health.yml"><img src="https://github.com/qiakai/repoviz/actions/workflows/url-health.yml/badge.svg" alt="URL health"></a>
<img src="https://img.shields.io/badge/Claude%20Code-native-blue" alt="Claude Code">
<img src="https://img.shields.io/badge/Cursor-native-blue" alt="Cursor">
<img src="https://img.shields.io/badge/Windsurf-native-blue" alt="Windsurf">
<img src="https://img.shields.io/badge/Codex%20CLI-compatible-blue" alt="Codex CLI">
<img src="https://img.shields.io/badge/OpenCode-compatible-blue" alt="OpenCode">
<img src="https://img.shields.io/badge/ClawHub-0.3.7-blue" alt="ClawHub 0.3.7">
</p>

</div>

```bash
# Install into Claude Code, Codex, Cursor, OpenCode, Windsurf, ... (skills CLI pinned for supply-chain safety)
npx skills@1.8.1 add qiakai/repoviz

# Or via ClawHub (OpenClaw agents)
clawhub install repoviz
```

Then say one sentence in your repository:

```text
Visualize this repo's architecture and put it straight into README.md — keep it updatable.
```

No packages to run for rendering, no build step, no API keys, and no local HTML files to send around. The image is a URL; the analysis is verifiable.

<p align="center">
  <img src="docs/assets/demo.gif" alt="Repoviz 15-second workflow demo: prompt, evidence IR, README injection, and live GitHub README rendering" width="1080">
</p>

*15-second workflow demo on `vuejs/core` (agent scan narration is condensed for time; the draw URLs, L1 render check, and idempotent `inject_readme.sh` writes are executed for real).*

<details>
<summary>Manual install (git clone)</summary>

Copy this folder into your agent's skills directory:

```bash
# Claude Code
git clone https://github.com/qiakai/repoviz ~/.claude/skills/repoviz

# Cursor
git clone https://github.com/qiakai/repoviz ~/.cursor/skills/repoviz
```

Requires only POSIX `sh` + `curl` for optional local export and validation scripts. Default mode writes nothing locally.
</details>

## Real Before → After

![Before and after comparison on vuejs/core: 7-package Mermaid vs 12-module source-evidenced architecture URL](docs/assets/showcase-before-after.png)

- **Before is real, not a strawman:** at `vuejs/core` commit [`79fb253`](https://github.com/vuejs/core/tree/79fb253e7fc416c8d38f2473cec57aa9527a74df), [`README.md`](https://github.com/vuejs/core/blob/79fb253e7fc416c8d38f2473cec57aa9527a74df/README.md) contains no architecture diagram. The 7-package Mermaid on the left is copied verbatim from [`.github/contributing.md` → Package Dependencies](https://github.com/vuejs/core/blob/79fb253e7fc416c8d38f2473cec57aa9527a74df/.github/contributing.md#package-dependencies).
- **What changed:** the repoviz map is built from `package.json` dependencies and opened source entry points — 12 modules (adding `shared`, `compiler-ssr`, `server-renderer`, `runtime-test`, and `@vue/compat`), 11 core relationships, and **23/23 evidence entries verified** at file and line level.
- **What gets committed:** the right-hand diagram lives in Markdown as a single URL. Repoviz commits **zero PNG/SVG files** for showcase diagrams — Git renders the live SVG on demand.

## Three live showcases

These are not hand-drawn mockups: each diagram below renders live from its embedded URL. Click **Open in explorer** to edit its parameters visually.

### 1. `vuejs/core` — package topology & compiler/runtime boundaries

Prompt: *"Map this pnpm monorepo's architecture with source evidence and keep node labels readable."*

![vuejs/core package architecture by repoviz](https://x-cmd.com/draw/arch2?n=vue;fe;vue;Full%20build%20entry;p650,450&n=compat;fe;@vue/compat;Vue%202%20compatibility%20build;p940,450&n=rt_dom;fe;runtime-dom;Browser%20DOM%20renderer;p650,275&n=ssr;be;server-renderer;Render%20components%20to%20HTML;p940,275&n=c_sfc;svc;compiler-sfc;Single%20File%20Component%20compiler;p650,100&n=c_dom;svc;compiler-dom;DOM%20template%20compiler;p360,100&n=c_core;svc;compiler-core;Base%20parse%20%26%20codegen;p70,100&n=c_ssr;svc;compiler-ssr;SSR%20render%20compiler;p940,100&n=rt_core;be;runtime-core;VDOM%20%26%20components;p360,275&n=react;be;reactivity;Ref,%20reactive,%20effect;p70,275&n=shared;svc;shared;Shared%20utils%20%26%20flags;p360,450&n=rt_test;svc;runtime-test;In-memory%20test%20renderer;p70,450&e=vue;rt_dom;re-export;main&e=compat;rt_dom;register;main&e=ssr;rt_dom;SSR%20directives&e=ssr;c_ssr;SSR%20compile;main&e=c_sfc;c_dom;DOM%20target;main&e=c_sfc;c_ssr;SSR%20target;main&e=c_dom;c_core;baseCompile;main&e=rt_dom;rt_core;createRenderer;main&e=rt_core;react;reactivity;main&e=rt_test;rt_core;test%20renderer&e=rt_core;shared;flags&b=Compiler%20Pipeline;c_core%20c_dom%20c_sfc%20c_ssr&b=Runtime%20%26%20SSR;react%20rt_core%20rt_dom%20ssr&b=Builds%20%26%20Shared%20Core;rt_test%20shared%20vue%20compat&title=vuejs/core%20%E2%80%94%20Package%20Architecture&t=shadcn&w=1230&h=720)

[Live SVG](https://x-cmd.com/draw/arch2?n=vue;fe;vue;Full%20build%20entry;p650,450&n=compat;fe;@vue/compat;Vue%202%20compatibility%20build;p940,450&n=rt_dom;fe;runtime-dom;Browser%20DOM%20renderer;p650,275&n=ssr;be;server-renderer;Render%20components%20to%20HTML;p940,275&n=c_sfc;svc;compiler-sfc;Single%20File%20Component%20compiler;p650,100&n=c_dom;svc;compiler-dom;DOM%20template%20compiler;p360,100&n=c_core;svc;compiler-core;Base%20parse%20%26%20codegen;p70,100&n=c_ssr;svc;compiler-ssr;SSR%20render%20compiler;p940,100&n=rt_core;be;runtime-core;VDOM%20%26%20components;p360,275&n=react;be;reactivity;Ref,%20reactive,%20effect;p70,275&n=shared;svc;shared;Shared%20utils%20%26%20flags;p360,450&n=rt_test;svc;runtime-test;In-memory%20test%20renderer;p70,450&e=vue;rt_dom;re-export;main&e=compat;rt_dom;register;main&e=ssr;rt_dom;SSR%20directives&e=ssr;c_ssr;SSR%20compile;main&e=c_sfc;c_dom;DOM%20target;main&e=c_sfc;c_ssr;SSR%20target;main&e=c_dom;c_core;baseCompile;main&e=rt_dom;rt_core;createRenderer;main&e=rt_core;react;reactivity;main&e=rt_test;rt_core;test%20renderer&e=rt_core;shared;flags&b=Compiler%20Pipeline;c_core%20c_dom%20c_sfc%20c_ssr&b=Runtime%20%26%20SSR;react%20rt_core%20rt_dom%20ssr&b=Builds%20%26%20Shared%20Core;rt_test%20shared%20vue%20compat&title=vuejs/core%20%E2%80%94%20Package%20Architecture&t=shadcn&w=1230&h=720) · [Open in explorer](https://www.x-cmd.com/draw/explore/arch2?n=vue;fe;vue;Full%20build%20entry;p650,450&n=compat;fe;@vue/compat;Vue%202%20compatibility%20build;p940,450&n=rt_dom;fe;runtime-dom;Browser%20DOM%20renderer;p650,275&n=ssr;be;server-renderer;Render%20components%20to%20HTML;p940,275&n=c_sfc;svc;compiler-sfc;Single%20File%20Component%20compiler;p650,100&n=c_dom;svc;compiler-dom;DOM%20template%20compiler;p360,100&n=c_core;svc;compiler-core;Base%20parse%20%26%20codegen;p70,100&n=c_ssr;svc;compiler-ssr;SSR%20render%20compiler;p940,100&n=rt_core;be;runtime-core;VDOM%20%26%20components;p360,275&n=react;be;reactivity;Ref,%20reactive,%20effect;p70,275&n=shared;svc;shared;Shared%20utils%20%26%20flags;p360,450&n=rt_test;svc;runtime-test;In-memory%20test%20renderer;p70,450&e=vue;rt_dom;re-export;main&e=compat;rt_dom;register;main&e=ssr;rt_dom;SSR%20directives&e=ssr;c_ssr;SSR%20compile;main&e=c_sfc;c_dom;DOM%20target;main&e=c_sfc;c_ssr;SSR%20target;main&e=c_dom;c_core;baseCompile;main&e=rt_dom;rt_core;createRenderer;main&e=rt_core;react;reactivity;main&e=rt_test;rt_core;test%20renderer&e=rt_core;shared;flags&b=Compiler%20Pipeline;c_core%20c_dom%20c_sfc%20c_ssr&b=Runtime%20%26%20SSR;react%20rt_core%20rt_dom%20ssr&b=Builds%20%26%20Shared%20Core;rt_test%20shared%20vue%20compat&title=vuejs/core%20%E2%80%94%20Package%20Architecture&t=shadcn&w=1230&h=720) · [Repository @ 79fb253](https://github.com/vuejs/core/tree/79fb253e7fc416c8d38f2473cec57aa9527a74df)

```text
Repository Analysis — vuejs/core (architecture, 79fb253)
Files inspected: 39 | Modules identified: 12 | Relationships: 11
Evidence: verified 23 · inferred 0 · unknown 0 (evidence entries on shown nodes/edges)
Validation: L1 pass · L2 pass · L3 cited files checked (2026-12-29)
```

- `vue` and `@vue/compat` both wire `compiler-dom` templates into the runtime renderer; `compiler-sfc` routes DOM vs SSR compilation to different backends.
- The old 7-node Mermaid leaves out the shared dependency layer (`@vue/shared`) and SSR path; here both are explicit.

### 2. `fastapi/fastapi` — routing, dependency injection, security & OpenAPI

Prompt: *"Map FastAPI's module architecture — trace a request from the app through APIRouter, dependencies, and serialization."*

![fastapi/fastapi module architecture by repoviz](https://x-cmd.com/draw/arch2?n=pubapi;be;Public%20API;__init__.py%20exports;p80,100&n=params;be;Params;params.py%20declarations;p680,100&n=apirouter;be;APIRouter;Router%20decorators;p380,100&n=fastapi_app;be;FastAPI%20App;applications.py%20ASGI;p80,275&n=routing;be;Route%20Handling;APIRoute%20request_response;p380,275&n=deps;svc;Dependencies;solve_dependencies;p680,275&n=security;sec;Security;OAuth2,%20HTTP,%20API%20key;p680,450&n=openapi;svc;OpenAPI%20Schema;get_openapi%20builder;p380,450&n=docs;fe;Docs%20UI;Swagger%20UI%20%26%20ReDoc;p80,450&n=encoders;svc;Encoders;jsonable_encoder%20%26%20compat;p380,625&n=pydantic;ext;Pydantic;Models%20%26%20validation;p680,625&n=starlette;ext;Starlette%20/%20ASGI;HTTP%20%26%20ASGI%20base;p80,625&e=pubapi;fastapi_app;exports;main&e=pubapi;apirouter;exports;dash&e=fastapi_app;apirouter;owns%20router;main&e=fastapi_app;openapi;get_openapi;main&e=fastapi_app;docs;serves%20UI&e=apirouter;routing;APIRoute;main&e=routing;deps;solve;main&e=deps;params;params;dash&e=deps;security;scopes&e=openapi;security;schemes&e=openapi;routing;routes;dash&e=openapi;encoders;schema&e=docs;starlette;HTMLResponse&e=encoders;pydantic;model_dump;main&b=Public%20API%20%26%20Declarations;pubapi%20params%20apirouter&b=Application%20%26%20Routing;fastapi_app%20routing%20deps&b=Security%20%26%20OpenAPI;security%20openapi%20docs&b=Serialization%20%26%20External%20Base;encoders%20pydantic%20starlette&title=fastapi/fastapi%20%E2%80%94%20Module%20Architecture&t=shadcn&w=1000&h=880)

[Live SVG](https://x-cmd.com/draw/arch2?n=pubapi;be;Public%20API;__init__.py%20exports;p80,100&n=params;be;Params;params.py%20declarations;p680,100&n=apirouter;be;APIRouter;Router%20decorators;p380,100&n=fastapi_app;be;FastAPI%20App;applications.py%20ASGI;p80,275&n=routing;be;Route%20Handling;APIRoute%20request_response;p380,275&n=deps;svc;Dependencies;solve_dependencies;p680,275&n=security;sec;Security;OAuth2,%20HTTP,%20API%20key;p680,450&n=openapi;svc;OpenAPI%20Schema;get_openapi%20builder;p380,450&n=docs;fe;Docs%20UI;Swagger%20UI%20%26%20ReDoc;p80,450&n=encoders;svc;Encoders;jsonable_encoder%20%26%20compat;p380,625&n=pydantic;ext;Pydantic;Models%20%26%20validation;p680,625&n=starlette;ext;Starlette%20/%20ASGI;HTTP%20%26%20ASGI%20base;p80,625&e=pubapi;fastapi_app;exports;main&e=pubapi;apirouter;exports;dash&e=fastapi_app;apirouter;owns%20router;main&e=fastapi_app;openapi;get_openapi;main&e=fastapi_app;docs;serves%20UI&e=apirouter;routing;APIRoute;main&e=routing;deps;solve;main&e=deps;params;params;dash&e=deps;security;scopes&e=openapi;security;schemes&e=openapi;routing;routes;dash&e=openapi;encoders;schema&e=docs;starlette;HTMLResponse&e=encoders;pydantic;model_dump;main&b=Public%20API%20%26%20Declarations;pubapi%20params%20apirouter&b=Application%20%26%20Routing;fastapi_app%20routing%20deps&b=Security%20%26%20OpenAPI;security%20openapi%20docs&b=Serialization%20%26%20External%20Base;encoders%20pydantic%20starlette&title=fastapi/fastapi%20%E2%80%94%20Module%20Architecture&t=shadcn&w=1000&h=880) · [Open in explorer](https://www.x-cmd.com/draw/explore/arch2?n=pubapi;be;Public%20API;__init__.py%20exports;p80,100&n=params;be;Params;params.py%20declarations;p680,100&n=apirouter;be;APIRouter;Router%20decorators;p380,100&n=fastapi_app;be;FastAPI%20App;applications.py%20ASGI;p80,275&n=routing;be;Route%20Handling;APIRoute%20request_response;p380,275&n=deps;svc;Dependencies;solve_dependencies;p680,275&n=security;sec;Security;OAuth2,%20HTTP,%20API%20key;p680,450&n=openapi;svc;OpenAPI%20Schema;get_openapi%20builder;p380,450&n=docs;fe;Docs%20UI;Swagger%20UI%20%26%20ReDoc;p80,450&n=encoders;svc;Encoders;jsonable_encoder%20%26%20compat;p380,625&n=pydantic;ext;Pydantic;Models%20%26%20validation;p680,625&n=starlette;ext;Starlette%20/%20ASGI;HTTP%20%26%20ASGI%20base;p80,625&e=pubapi;fastapi_app;exports;main&e=pubapi;apirouter;exports;dash&e=fastapi_app;apirouter;owns%20router;main&e=fastapi_app;openapi;get_openapi;main&e=fastapi_app;docs;serves%20UI&e=apirouter;routing;APIRoute;main&e=routing;deps;solve;main&e=deps;params;params;dash&e=deps;security;scopes&e=openapi;security;schemes&e=openapi;routing;routes;dash&e=openapi;encoders;schema&e=docs;starlette;HTMLResponse&e=encoders;pydantic;model_dump;main&b=Public%20API%20%26%20Declarations;pubapi%20params%20apirouter&b=Application%20%26%20Routing;fastapi_app%20routing%20deps&b=Security%20%26%20OpenAPI;security%20openapi%20docs&b=Serialization%20%26%20External%20Base;encoders%20pydantic%20starlette&title=fastapi/fastapi%20%E2%80%94%20Module%20Architecture&t=shadcn&w=1000&h=880) · [Repository @ 3c09ba2](https://github.com/fastapi/fastapi/tree/3c09ba28f63082a0ff1ab44ad699596d7f4d3673)

```text
Repository Analysis — fastapi/fastapi (architecture, 3c09ba2)
Files inspected: 22 | Modules identified: 12 | Relationships: 14
Evidence: verified 26 · inferred 0 · unknown 0 (evidence entries on shown nodes/edges)
Validation: L1 pass · L2 pass · L3 cited files checked (2026-12-29)
```

- `README.md` leads with the logo, feature bullets, sponsor banners, and Swagger/ReDoc screenshots — not internal module structure.
- The map separates the application shell (`FastAPI(Starlette)`) from `APIRouter`/`APIRoute`, `solve_dependencies`, OpenAPI schema generation, and `jsonable_encoder` / Pydantic validation.

### 3. `gin-gonic/gin` — HTTP server, radix routing & middleware chain

Prompt: *"Trace Gin's request path from net/http through Engine, RouterGroup, Context/middleware, binding and renderers."*

![gin-gonic/gin request architecture by repoviz](https://x-cmd.com/draw/arch2?n=app;be;User%20App;gin.Default%20%26%20routes;p80,100&n=nethttp;ext;net/http%20Server;http.Server;p380,100&n=client;ext;HTTP%20Client;External%20requests;p680,100&n=group;be;RouterGroup;Prefixes%20%26%20groups;p80,275&n=engine;be;Engine;ServeHTTP%20entry;p380,275&n=tree;db;Route%20Trees;Radix%20tree%20lookup;p680,275&n=mw;sec;Middleware;Logger,%20Recovery,%20Auth;p80,450&n=ctx;be;Context;Chain%20%26%20Writer;p380,450&n=handlers;be;Handlers;User%20HandlerFunc;p680,450&n=binding;svc;Binding;binding.Default%20%2B%20validator;p80,625&n=json;svc;JSON%20Codec;std%20/%20sonic%20/%20jsoniter;p380,625&n=render;svc;Renderers;JSON,%20HTML,%20XML;p680,625&e=app;group;routes;main&e=app;engine;Run&e=client;nethttp;HTTP;main&e=nethttp;engine;ServeHTTP;main&e=group;engine;addRoute;main&e=engine;tree;getValue;main&e=engine;mw;defaults;dash&e=engine;ctx;dispatch;main&e=tree;handlers;chain;dash&e=ctx;mw;chain;main&e=mw;ctx;c.Next&e=ctx;handlers;HandlerFunc;main&e=ctx;binding;bind;main&e=ctx;render;render;main&e=binding;json;decode&e=render;json;marshal&b=User%20App%20%26%20HTTP;app%20nethttp%20client&b=Engine%20%26%20Router;group%20engine%20tree&b=Context%20%26%20Middleware;mw%20ctx%20handlers&b=Binding,%20Rendering%20%26%20JSON;binding%20json%20render&title=gin-gonic/gin%20%E2%80%94%20Request%20Architecture&t=shadcn&w=1000&h=880)

[Live SVG](https://x-cmd.com/draw/arch2?n=app;be;User%20App;gin.Default%20%26%20routes;p80,100&n=nethttp;ext;net/http%20Server;http.Server;p380,100&n=client;ext;HTTP%20Client;External%20requests;p680,100&n=group;be;RouterGroup;Prefixes%20%26%20groups;p80,275&n=engine;be;Engine;ServeHTTP%20entry;p380,275&n=tree;db;Route%20Trees;Radix%20tree%20lookup;p680,275&n=mw;sec;Middleware;Logger,%20Recovery,%20Auth;p80,450&n=ctx;be;Context;Chain%20%26%20Writer;p380,450&n=handlers;be;Handlers;User%20HandlerFunc;p680,450&n=binding;svc;Binding;binding.Default%20%2B%20validator;p80,625&n=json;svc;JSON%20Codec;std%20/%20sonic%20/%20jsoniter;p380,625&n=render;svc;Renderers;JSON,%20HTML,%20XML;p680,625&e=app;group;routes;main&e=app;engine;Run&e=client;nethttp;HTTP;main&e=nethttp;engine;ServeHTTP;main&e=group;engine;addRoute;main&e=engine;tree;getValue;main&e=engine;mw;defaults;dash&e=engine;ctx;dispatch;main&e=tree;handlers;chain;dash&e=ctx;mw;chain;main&e=mw;ctx;c.Next&e=ctx;handlers;HandlerFunc;main&e=ctx;binding;bind;main&e=ctx;render;render;main&e=binding;json;decode&e=render;json;marshal&b=User%20App%20%26%20HTTP;app%20nethttp%20client&b=Engine%20%26%20Router;group%20engine%20tree&b=Context%20%26%20Middleware;mw%20ctx%20handlers&b=Binding,%20Rendering%20%26%20JSON;binding%20json%20render&title=gin-gonic/gin%20%E2%80%94%20Request%20Architecture&t=shadcn&w=1000&h=880) · [Open in explorer](https://www.x-cmd.com/draw/explore/arch2?n=app;be;User%20App;gin.Default%20%26%20routes;p80,100&n=nethttp;ext;net/http%20Server;http.Server;p380,100&n=client;ext;HTTP%20Client;External%20requests;p680,100&n=group;be;RouterGroup;Prefixes%20%26%20groups;p80,275&n=engine;be;Engine;ServeHTTP%20entry;p380,275&n=tree;db;Route%20Trees;Radix%20tree%20lookup;p680,275&n=mw;sec;Middleware;Logger,%20Recovery,%20Auth;p80,450&n=ctx;be;Context;Chain%20%26%20Writer;p380,450&n=handlers;be;Handlers;User%20HandlerFunc;p680,450&n=binding;svc;Binding;binding.Default%20%2B%20validator;p80,625&n=json;svc;JSON%20Codec;std%20/%20sonic%20/%20jsoniter;p380,625&n=render;svc;Renderers;JSON,%20HTML,%20XML;p680,625&e=app;group;routes;main&e=app;engine;Run&e=client;nethttp;HTTP;main&e=nethttp;engine;ServeHTTP;main&e=group;engine;addRoute;main&e=engine;tree;getValue;main&e=engine;mw;defaults;dash&e=engine;ctx;dispatch;main&e=tree;handlers;chain;dash&e=ctx;mw;chain;main&e=mw;ctx;c.Next&e=ctx;handlers;HandlerFunc;main&e=ctx;binding;bind;main&e=ctx;render;render;main&e=binding;json;decode&e=render;json;marshal&b=User%20App%20%26%20HTTP;app%20nethttp%20client&b=Engine%20%26%20Router;group%20engine%20tree&b=Context%20%26%20Middleware;mw%20ctx%20handlers&b=Binding,%20Rendering%20%26%20JSON;binding%20json%20render&title=gin-gonic/gin%20%E2%80%94%20Request%20Architecture&t=shadcn&w=1000&h=880) · [Repository @ 83c3daf](https://github.com/gin-gonic/gin/tree/83c3daf63456e7c05774e27678c345cad2f11a8d)

```text
Repository Analysis — gin-gonic/gin (architecture, 83c3daf)
Files inspected: 21 | Modules identified: 12 | Relationships: 16
Evidence: verified 26 · inferred 2 · unknown 0 (evidence entries on shown nodes/edges)
Validation: L1 pass · L2 pass · L3 cited files checked (2026-12-29)
```

- Request flow runs down the center: `net/http` → `Engine.ServeHTTP` → radix route tree lookup → pooled `Context` → middleware chain and user handlers → `binding` / `Render` → `codec/json`.
- **Flagged honestly:** the external `HTTP Client` node and its network hop to `ListenAndServe` carry `inferred` evidence (from the server setup and README browser visit), not an in-repo caller line. Every other shown node/edge is `verified`.


## Why repoviz fits README-native docs

* **URL-as-Data (AI-native diffs)** — the full node/edge definition lives inside the URL query string. Future agents can read the URL text, diff node IDs and edges, and update the diagram **without spending vision tokens**.
* **Evidence or it didn't happen** — nodes and edges carry `verified`, `inferred`, or `unknown` levels with `file:lines` references. A render check proves the image renders; L2 IR checks prove references resolve; L3 re-checks the cited code.
* **Living docs & PR impact** — `inject_readme.sh` rewrites only the marked `<!-- repoviz:start -->` … `<!-- repoviz:end -->` block in place (idempotent). Impact mode turns a `git diff` against a base branch into a change-blast-radius diagram plus a `+/-` summary.
* **Zero binary bloat, export when needed** — default output is text URLs. When slides, print, or offline sharing need files, one command exports SVG, PNG (`scale=2|3`), or a standalone dark/light HTML report with a filterable source-evidence table.

## Honest comparison (checked 2026-12-29)

Mermaid and Archify are both capable tools; they solve a different default delivery problem. Archify features below are checked against its current README (`v3.5.0` era), not outdated comparisons.

| Dimension | Mermaid | Interactive HTML tools (e.g. [Archify](https://github.com/tt-a1i/archify)) | **repoviz** |
|---|---|---|---|
| Default artifact | Text DSL inside a fenced block | Standalone interactive HTML file (also exports SVG/PNG/PDF and can attach PR SVGs) | **One self-contained draw image URL** |
| Where it renders out of the box | GitHub and Mermaid-enabled viewers; other Markdown/HTML needs Mermaid JS or CLI | Browser opening the HTML file | **Anywhere Markdown or `<img>` images load** (README, Issues, PRs, docs, chat) |
| Exploration & editing | Edit DSL text; host viewer features vary | Rich node focus, reach/path views, offline direct edit, diagnosis | Draw explorer link for parameter editing + zoom/fullscreen; evidence table in HTML reports. Canvas node-path tracing is not built in |
| Source evidence | Not built into diagram syntax | Source-linked maps, checked snapshots & diagnosis | **`verified` / `inferred` / `unknown` per node/edge** + L1 render, L2 IR, L3 source review |
| Updating after refactors | Edit text DSL (diffable text) | Re-run agent workflow / snapshot diff & drift guard | Edit flat URL params or IR, or re-prompt; **URL text is readable by agents without vision** |
| GitHub Actions / CI | CI lint via Mermaid CLI (optional) | `archify-action` CI drift guard & sticky PR comments | URL health CI on this repo + copyable workflow below; `impact` prompt for PR review |
| Offline / network boundary | Text is offline; rendering depends on viewer support | HTML artifact works offline once generated | **URL rendering calls x-cmd.com** (labels travel in the URL); local draw CLI or exported files avoid viewer-side fetches |

**Rule of thumb:** pick Archify when you want a local, clickable explorer HTML artifact. Pick repoviz when you want the diagram itself to live as an image URL in your README and be cheap for agents to diff.

## Living docs & GitHub Actions — what CI can and cannot do

1. **Display needs zero CI.** An embedded draw URL is rendered by x-cmd.com and proxied by GitHub like any other image. Nothing has to run in GitHub Actions to display it.
2. **CI can verify every embedded URL keeps rendering.** Repoviz's own [URL health workflow](https://github.com/qiakai/repoviz/actions/workflows/url-health.yml) checks README/reference URLs on push and every Monday, and opens an issue on failure. Latest scheduled runs pass — here is real run [#20 (`Success`, 23s)](https://github.com/qiakai/repoviz/actions/runs/52289065103):

   [![Real passing URL health run](docs/assets/ci-url-health.png)](https://github.com/qiakai/repoviz/actions/runs/52289065103)

   Copy [`examples/github-actions/diagram-health.yml`](examples/github-actions/diagram-health.yml) into any repository that embeds repoviz URLs. It needs **no secrets and no LLM key**, validates embedded `x-cmd.com/draw` URLs on Markdown PRs and a weekly schedule, allows redirects only to `x-cmd.com`/`www.x-cmd.com`, and fails the check on broken links. It does **not** invent or rewrite architecture relationships.
3. **Refreshing the graph structure requires analysis, not just CI.** A draw URL deterministically renders the nodes/edges encoded in it — it is a living *asset*, not a magic live feed of your repository. To refresh architecture after a refactor:
   - run your agent with repoviz installed (locally, or in a scheduled Action with your model credentials), and ask:

     ```text
     Re-scan this repo against the architecture URLs currently in README.md.
     Keep node IDs stable, verify changed relationships in source, and update
     only the repoviz-marked README block.
     ```

   - `scripts/inject_readme.sh` replaces that block in place; committing the diff updates the README URL and therefore the rendered diagram.

## Chart gallery

Copy a prompt, drop it in your agent (with repoviz installed), and it scans + routes + answers with a live diagram:

**1. Delivery pipeline** — *"Map this repo's CI/CD pipeline."*

![Architecture gallery](https://x-cmd.com/draw/arch2?t=shadcn&title=CI%2FCD%20pipeline%20on%20AWS&n=src;ext;GitHub;source%20repo;r0c0&n=pipe;be;CodePipeline;orchestration;r1c0;aws:codepipeline&n=build;be;CodeBuild;build%20%2B%20test;r1c1;aws:codebuild&n=ecr;db;ECR;image%20registry;r2c1;aws:ecr&n=ecs;be;ECS%20Fargate;run%20containers;r2c2;aws:ecs&n=cd;be;CodeDeploy;canary%20release;r3c2;aws:codedeploy&n=obs;be;CloudWatch;logs%20%26%20alerts;r3c3;aws:cloudwatch&e=src;pipe;push%20triggers&e=pipe;build&e=build;ecr;push%20image&e=build;obs;logs&e=ecr;ecs;pull%20image&e=ecs;cd;deploy&e=cd;obs;metrics&e=obs;pipe;rollback%3Bdash&b=Pipeline;pipe%20build%20ecr%20ecs%20cd)

**2. Data pipeline (Sankey)** — *"Trace how data flows through this pipeline."*

![Sankey gallery](https://x-cmd.com/draw?type=sankey&t=pipeline&labels=Events,Collector,Stream,Hot%20Store,Cold%20Store,Dashboard,ML%20Pipeline&links=Events>Collector:100;Collector>Stream:96;Stream>Hot%20Store:40;Stream>Cold%20Store:56;Hot%20Store>Dashboard:32;Hot%20Store>ML%20Pipeline:8;Cold%20Store>ML%20Pipeline:30;Cold%20Store>Dashboard:12&title=Data%20pipeline%20flow&unit=GB%2Fday&w=880&h=540)

**3. Execution flow (agent loop)** — *"Walk me through how repoviz handles one request, end to end."*

![Agent loop gallery](https://x-cmd.com/draw/arch2?t=shadcn&title=One%20repoviz%20request%2C%20end%20to%20end&n=input;fe;User%20request;repo%20%26%20intent;r0c0&n=scan;be;Repo%20scan;manifests%20%26%20entries;r0c1&n=route;be;Chart%20routing;references%2F%2A.md;r0c2&n=build;svc;Build%20URL;encode%20nodes%20%26%20edges;r0c3&n=guard;sec;Guardrails;URL%20length%20%26%20escaping;r1c3&n=render;svc;Render;SVG%20via%20URL;r1c2&n=export;svc;Export;SVG%20%C2%B7%20PNG%20%C2%B7%20HTML;r1c1&n=final;fe;Answer;diagram%20%2B%20link%20%2B%20notes;r1c0&n=refs;db;Syntax%20refs;references%2F%2A.md;r2c1&n=notes;svc;Insights;bullets%20per%20diagram;r2c2&e=input;scan&e=scan;route&e=route;build&e=build;guard&e=guard;render&e=render;export&e=export;final&e=route;refs;lazy-load&e=refs;build;grammar&e=render;notes&e=notes;final&e=final;input;feedback%3Bdash&b=Agent%20loop;input%20scan%20route%20build%20guard%20render%20export%20final&b=Knowledge;refs%20notes)

**4. Sequence diagram** — *"Show the API handshake sequence for creating an order."*

![Sequence gallery](https://x-cmd.com/draw/seq?t=shadcn&title=API%20handshake&n=c;fe;Client;&n=g;be;API%20Gateway;&n=a;sec;Auth;&n=s;be;Service;&e=c;g;POST%20%2Forders&e=g;a;verify%20token&e=a;g;claims;dash&e=g;s;forward&e=s;g;201%20Created;dash)

**5. ERD (database schema)** — *"Document this project's database schema as an ERD."*

![ERD gallery](https://x-cmd.com/draw/erd?title=Multi-tenant%20SaaS%20schema&n=tenants;table;tenants;id%3Auuid%20%28pk%29%0Aslug%3Atext%20%28uk%29%0Aplan%3Atext%0Acreated_at%3Atimestamp;r0c0&n=users;table;users;id%3Auuid%20%28pk%29%0Aemail%3Atext%20%28uk%29%0Acreated_at%3Atimestamp;r0c2&n=memberships;table;memberships;tenant_id%3Auuid%20%28fk%29%0Auser_id%3Auuid%20%28fk%29%0Arole%3Atext%0Ajoined_at%3Atimestamp;r1c1&n=projects;table;projects;id%3Auuid%20%28pk%29%0Atenant_id%3Auuid%20%28fk%29%0Aname%3Atext%0Aarchived_at%3Atimestamp;r2c0&n=tasks;table;tasks;id%3Auuid%20%28pk%29%0Aproject_id%3Auuid%20%28fk%29%0Aassignee_id%3Auuid%20%28fk%29%0Atitle%3Atext%0Astatus%3Atext%0Adue_at%3Atimestamp;r2c2&n=comments;table;comments;id%3Auuid%20%28pk%29%0Atask_id%3Auuid%20%28fk%29%0Aauthor_id%3Auuid%20%28fk%29%0Abody%3Atext%0Acreated_at%3Atimestamp;r3c1&e=tenants;memberships;1%3AN&e=users;memberships;1%3AN&e=tenants;projects;1%3AN&e=projects;tasks;1%3AN&e=users;tasks;1%3AN&e=tasks;comments;1%3AN&e=users;comments;1%3AN)

**6. Gantt (release plan)** — *"Plan the v2.0 release on a Gantt chart."*

![Gantt gallery](https://x-cmd.com/draw/gantt2?title=Release%20plan&m=gantt%0A%20%20dateFormat%20YYYY-MM-DD%0A%20%20section%20Core%0A%20%20Scan%20engine%20%3Adone%2C%20s1%2C%202026-11-02%2C%204d%0A%20%20Chart%20router%20%3Aactive%2C%20s2%2C%20after%20s1%2C%203d%0A%20%20section%20Export%0A%20%20HTML%20report%20%3As3%2C%20after%20s2%2C%205d)

**7. Mind map (feature tree)** — *"Lay out repoviz's feature tree as a mind map."*

![Mindmap gallery](https://x-cmd.com/draw/mindmap?style=tree&title=repoviz%20feature%20map&n=repoviz%2FCharts%2FArchitecture&n=repoviz%2FCharts%2FSequence&n=repoviz%2FCharts%2FSankey&n=repoviz%2FCharts%2FFlowchart&n=repoviz%2FCharts%2FMindmap&n=repoviz%2FCharts%2FGantt&n=repoviz%2FExport%2FSVG&n=repoviz%2FExport%2FPNG&n=repoviz%2FExport%2FHTML%20report&n=repoviz%2FOutput%2FMarkdown%20links)

> More chart types (class, dataflow, lifecycle, use-case, radar, butterfly, quadrant, calendar, QR, and the full metric-chart set) live in [`references/`](references/) and in the [gallery issue](https://github.com/qiakai/repoviz/issues/1) — every URL is live-tested.


## Usage prompts (copy & paste)

**Default — Markdown URL mode (writes nothing locally):**

```
Visualize this repo's architecture as a diagram I can embed in the README.
```

**Multi-chart deep-dive:**

```
Give me a full visual breakdown of this codebase: a system architecture diagram,
a Sankey of the data flow, and a sequence diagram of the main request lifecycle.
```

**Local SVG / PNG export:**

```
Map the architecture and save it locally as an SVG (also a PNG at 2x for the slides).
```

**Standalone HTML report:**

```
Scan this repo and generate a standalone HTML report with the architecture,
data-flow Sankey, and your notes — dark mode aware, for sharing with the team.
```

**PR / change impact (delta diagram):**

```
What does this PR change architecturally? Base is main. Show the blast radius
as a delta diagram plus a +/- summary for the review.
```

**Embed diagrams into the README (in place):**

```
Visualize the architecture and put the diagrams straight into my README.md —
keep that block updatable on future runs.
```

**Short links & batch export:**

```
Save the Sankey as a 2x PNG and the architecture as an SVG in ./assets, and
give me a permanent short link for the Sankey — the URL is getting huge.
```

Under the hood the agent picks the right chart type (routing table in
`SKILL.md`), scans manifests and entry points with a token budget, and emits
flat percent-encoded render URLs — plus, only on request, runs
`scripts/export.sh` (single or `--batch`), `scripts/shorten.sh`,
`scripts/build_html.sh` (with filterable source-evidence tables and PDF-friendly
printing), `scripts/inject_readme.sh`, or `scripts/validate.sh`.


## Privacy & security

- **Rendering transmits labels, not files.** A diagram URL carries node/edge labels
  to the x-cmd.com renderer so it can draw the image; treat those labels like any
  outbound URL (they may appear in server access logs). Percent-encoding is not
  encryption — don't put secrets, credentials, or sensitive internal names in labels.
- **No uploads, no installs.** Default mode writes zero local files. The export
  scripts only download the rendered file with `curl`, with optional fallbacks to
  CLIs already installed on your machine — nothing is ever fetched from a package
  registry or executed beyond that. Note the export download itself contacts the
  renderer (the URL carries the labels) — local files are not the same as offline
  rendering; the latter needs a locally installed draw CLI.
- For confidential codebases, prefer local SVG/PNG export, and think twice before
  embedding diagram URLs in public READMEs (image proxies fetch them automatically).
- Short links are permanent and public: `shorten.sh` uploads the full chart
  definition to x-cmd.com, and anyone holding the `/draw/c/<hash>` link can render
  it. Never shorten diagrams that name confidential systems.
- Renderer allowlist: the export/validate/report scripts fetch only
  `https://x-cmd.com/draw...` and `https://www.x-cmd.com/draw...` URLs; any other
  origin is rejected before a network call is made.
- **Install transparency**: the quick-start command pins the `skills` CLI to
  `1.8.1` (`npx skills@1.8.1 add qiakai/repoviz`) so a compromised future CLI
  release cannot rug-pull the install. Bump the pin deliberately after re-verifying.


## Repository layout

```text
repoviz/
├── SKILL.md                          # routing logic, scanning rules, evidence & output protocol
├── references/                       # lazy-loaded per-task guides (examples live-tested)
│   ├── architecture.md               # archmap / arch2 grammar: n=, e=, b=, grid & pixel layout
│   ├── repository-ir.md              # IR schema, evidence levels, L1–L3 validation protocol
│   ├── architecture-diff.md          # impact mode: git diff -> delta diagram + +/- summary
│   ├── codebase-report.md            # standard 9-part repository report structure
│   ├── flowchart.md / sankey.md       # flowchart/seq/lifecycle and Sankey grammars
│   ├── technical-diagrams.md         # ERD, class, dataflow, use-case grammars
│   └── general-charts.md / incremental-scan.md
├── scripts/
│   ├── export.sh                     # URL -> local .svg / .png (single or --batch)
│   ├── shorten.sh                    # ?type= chart JSON -> permanent short link (explicit opt-in)
│   ├── build_html.sh                 # URLs + notes + evidence -> standalone HTML report
│   ├── inject_readme.sh              # idempotent README block insert/update
│   └── validate.sh                   # L1 render check + L2 IR structure check
├── docs/
│   └── assets/                       # hero GIF, Before/After & CI screenshots (preview assets only)
└── examples/github-actions/
    └── diagram-health.yml            # copyable zero-secret URL health workflow
```

## License

MIT — embed the diagrams anywhere.
