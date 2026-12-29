<div align="center">

# Repoviz

**一句话，把有源码证据、能持续更新的架构图直接放进 GitHub README。**

面向 Claude Code、Codex、Cursor、OpenCode、Windsurf 的 Agent Skill。图表以纯 URL 交付，凡是能显示 Markdown 图片的地方就能直接嵌入；每个模块和连线背后都有文件与行号证据。

[English](README.md) | 简体中文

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
# 安装到 Claude Code、Codex、Cursor、OpenCode、Windsurf 等（skills CLI 锁定版本以保障供应链安全）
npx skills@1.8.1 add qiakai/repoviz

# 或通过 ClawHub 安装（OpenClaw agents）
clawhub install repoviz
```

然后在任意仓库里对它说一句话：

```text
把这个仓库的架构画出来，直接放进 README.md，并且保留一个以后可以随时更新的区块。
```

渲染不需要本地装包、不需要构建步骤、不需要 API Key，也不用把本地 HTML 文件发来发去。你提交的是一张 URL 图片，它的分析结果有据可查。

<p align="center">
  <img src="docs/assets/demo.gif" alt="Repoviz 15 秒工作流演示：提示词、证据 IR、README 注入与 GitHub README 实时渲染" width="1080">
</p>

*15 秒工作流演示（基于 `vuejs/core` 真实分析结果制作；为控制时长，扫描过程旁白做了压缩，图中的 draw URL、L1 渲染校验和幂等 `inject_readme.sh` 写入均真实执行）。*

<details>
<summary>手动安装（git clone）</summary>

把整个目录放进对应 Agent 的 skills 目录即可：

```bash
# Claude Code
git clone https://github.com/qiakai/repoviz ~/.claude/skills/repoviz

# Cursor
git clone https://github.com/qiakai/repoviz ~/.cursor/skills/repoviz
```

只有可选的本地导出和校验脚本需要 POSIX `sh` + `curl`。默认模式不在本地写任何文件。
</details>

## 真实的 Before → After

![vuejs/core 前后对比：手维护的 7 包 Mermaid 对比带源码证据的 12 模块架构 URL](docs/assets/showcase-before-after-zh.png)

- **Before 不是故意画丑的稻草人：** 在 `vuejs/core` 提交 [`79fb253`](https://github.com/vuejs/core/tree/79fb253e7fc416c8d38f2473cec57aa9527a74df) 中，[`README.md`](https://github.com/vuejs/core/blob/79fb253e7fc416c8d38f2473cec57aa9527a74df/README.md) 本身没有架构图。左侧 7 包 Mermaid 原封不动取自仓库真实文件 [`.github/contributing.md` → Package Dependencies](https://github.com/vuejs/core/blob/79fb253e7fc416c8d38f2473cec57aa9527a74df/.github/contributing.md#package-dependencies)。
- **发生了什么变化：** repoviz 基于 `package.json` 依赖和逐个打开核对的源码入口生成——12 个模块（补上了原图缺失的 `shared`、`compiler-ssr`、`server-renderer`、`runtime-test` 和 `@vue/compat`）、11 条核心关系，图面节点的证据项 **23/23 为 `verified`**。
- **提交进仓库的是什么：** 右侧这张图在 Markdown 里只是一条 URL，README 不为它提交任何 PNG/SVG 二进制文件；Git 上每次打开都由 URL 实时渲染。

## 三个真实仓库实时 Showcase

下面不是手绘效果图：每张图此刻都在从它自己的 URL 真实渲染。点击 **Open in explorer** 可以直接在可视化编辑器里改参数。

### 1. `vuejs/core` — monorepo 包拓扑与编译器/运行时边界

提示词：*"Map this pnpm monorepo's architecture with source evidence and keep node labels readable."*

![vuejs/core 包架构图 — repoviz](https://x-cmd.com/draw/arch2?n=vue;fe;vue;Full%20build%20entry;p650,450&n=compat;fe;@vue/compat;Vue%202%20compatibility%20build;p940,450&n=rt_dom;fe;runtime-dom;Browser%20DOM%20renderer;p650,275&n=ssr;be;server-renderer;Render%20components%20to%20HTML;p940,275&n=c_sfc;svc;compiler-sfc;Single%20File%20Component%20compiler;p650,100&n=c_dom;svc;compiler-dom;DOM%20template%20compiler;p360,100&n=c_core;svc;compiler-core;Base%20parse%20%26%20codegen;p70,100&n=c_ssr;svc;compiler-ssr;SSR%20render%20compiler;p940,100&n=rt_core;be;runtime-core;VDOM%20%26%20components;p360,275&n=react;be;reactivity;Ref,%20reactive,%20effect;p70,275&n=shared;svc;shared;Shared%20utils%20%26%20flags;p360,450&n=rt_test;svc;runtime-test;In-memory%20test%20renderer;p70,450&e=vue;rt_dom;re-export;main&e=compat;rt_dom;register;main&e=ssr;rt_dom;SSR%20directives&e=ssr;c_ssr;SSR%20compile;main&e=c_sfc;c_dom;DOM%20target;main&e=c_sfc;c_ssr;SSR%20target;main&e=c_dom;c_core;baseCompile;main&e=rt_dom;rt_core;createRenderer;main&e=rt_core;react;reactivity;main&e=rt_test;rt_core;test%20renderer&e=rt_core;shared;flags&b=Compiler%20Pipeline;c_core%20c_dom%20c_sfc%20c_ssr&b=Runtime%20%26%20SSR;react%20rt_core%20rt_dom%20ssr&b=Builds%20%26%20Shared%20Core;rt_test%20shared%20vue%20compat&title=vuejs/core%20%E2%80%94%20Package%20Architecture&t=shadcn&w=1230&h=720)

[实时 SVG](https://x-cmd.com/draw/arch2?n=vue;fe;vue;Full%20build%20entry;p650,450&n=compat;fe;@vue/compat;Vue%202%20compatibility%20build;p940,450&n=rt_dom;fe;runtime-dom;Browser%20DOM%20renderer;p650,275&n=ssr;be;server-renderer;Render%20components%20to%20HTML;p940,275&n=c_sfc;svc;compiler-sfc;Single%20File%20Component%20compiler;p650,100&n=c_dom;svc;compiler-dom;DOM%20template%20compiler;p360,100&n=c_core;svc;compiler-core;Base%20parse%20%26%20codegen;p70,100&n=c_ssr;svc;compiler-ssr;SSR%20render%20compiler;p940,100&n=rt_core;be;runtime-core;VDOM%20%26%20components;p360,275&n=react;be;reactivity;Ref,%20reactive,%20effect;p70,275&n=shared;svc;shared;Shared%20utils%20%26%20flags;p360,450&n=rt_test;svc;runtime-test;In-memory%20test%20renderer;p70,450&e=vue;rt_dom;re-export;main&e=compat;rt_dom;register;main&e=ssr;rt_dom;SSR%20directives&e=ssr;c_ssr;SSR%20compile;main&e=c_sfc;c_dom;DOM%20target;main&e=c_sfc;c_ssr;SSR%20target;main&e=c_dom;c_core;baseCompile;main&e=rt_dom;rt_core;createRenderer;main&e=rt_core;react;reactivity;main&e=rt_test;rt_core;test%20renderer&e=rt_core;shared;flags&b=Compiler%20Pipeline;c_core%20c_dom%20c_sfc%20c_ssr&b=Runtime%20%26%20SSR;react%20rt_core%20rt_dom%20ssr&b=Builds%20%26%20Shared%20Core;rt_test%20shared%20vue%20compat&title=vuejs/core%20%E2%80%94%20Package%20Architecture&t=shadcn&w=1230&h=720) · [Open in explorer](https://www.x-cmd.com/draw/explore/arch2?n=vue;fe;vue;Full%20build%20entry;p650,450&n=compat;fe;@vue/compat;Vue%202%20compatibility%20build;p940,450&n=rt_dom;fe;runtime-dom;Browser%20DOM%20renderer;p650,275&n=ssr;be;server-renderer;Render%20components%20to%20HTML;p940,275&n=c_sfc;svc;compiler-sfc;Single%20File%20Component%20compiler;p650,100&n=c_dom;svc;compiler-dom;DOM%20template%20compiler;p360,100&n=c_core;svc;compiler-core;Base%20parse%20%26%20codegen;p70,100&n=c_ssr;svc;compiler-ssr;SSR%20render%20compiler;p940,100&n=rt_core;be;runtime-core;VDOM%20%26%20components;p360,275&n=react;be;reactivity;Ref,%20reactive,%20effect;p70,275&n=shared;svc;shared;Shared%20utils%20%26%20flags;p360,450&n=rt_test;svc;runtime-test;In-memory%20test%20renderer;p70,450&e=vue;rt_dom;re-export;main&e=compat;rt_dom;register;main&e=ssr;rt_dom;SSR%20directives&e=ssr;c_ssr;SSR%20compile;main&e=c_sfc;c_dom;DOM%20target;main&e=c_sfc;c_ssr;SSR%20target;main&e=c_dom;c_core;baseCompile;main&e=rt_dom;rt_core;createRenderer;main&e=rt_core;react;reactivity;main&e=rt_test;rt_core;test%20renderer&e=rt_core;shared;flags&b=Compiler%20Pipeline;c_core%20c_dom%20c_sfc%20c_ssr&b=Runtime%20%26%20SSR;react%20rt_core%20rt_dom%20ssr&b=Builds%20%26%20Shared%20Core;rt_test%20shared%20vue%20compat&title=vuejs/core%20%E2%80%94%20Package%20Architecture&t=shadcn&w=1230&h=720) · [仓库 @ 79fb253](https://github.com/vuejs/core/tree/79fb253e7fc416c8d38f2473cec57aa9527a74df)

```text
Repository Analysis — vuejs/core (architecture, 79fb253)
Files inspected: 39 | Modules identified: 12 | Relationships: 11
Evidence: verified 23 · inferred 0 · unknown 0 (图面节点/连线上的证据条目计数)
Validation: L1 pass · L2 pass · L3 cited files checked (2026-12-29)
```

- `vue` 和 `@vue/compat` 都把 `compiler-dom` 的模板编译能力接入运行时渲染器；`compiler-sfc` 按目标区分派给 DOM 或 SSR 编译器。
- 贡献指南里那张 7 节点 Mermaid 没有画出 `@vue/shared` 共享层和 SSR 路径，这张图把它们明确补了出来。

### 2. `fastapi/fastapi` — 路由、依赖注入、安全与 OpenAPI

提示词：*"Map FastAPI's module architecture — trace a request from the app through APIRouter, dependencies, and serialization."*

![fastapi/fastapi 模块架构图 — repoviz](https://x-cmd.com/draw/arch2?n=pubapi;be;Public%20API;__init__.py%20exports;p80,100&n=params;be;Params;params.py%20declarations;p680,100&n=apirouter;be;APIRouter;Router%20decorators;p380,100&n=fastapi_app;be;FastAPI%20App;applications.py%20ASGI;p80,275&n=routing;be;Route%20Handling;APIRoute%20request_response;p380,275&n=deps;svc;Dependencies;solve_dependencies;p680,275&n=security;sec;Security;OAuth2,%20HTTP,%20API%20key;p680,450&n=openapi;svc;OpenAPI%20Schema;get_openapi%20builder;p380,450&n=docs;fe;Docs%20UI;Swagger%20UI%20%26%20ReDoc;p80,450&n=encoders;svc;Encoders;jsonable_encoder%20%26%20compat;p380,625&n=pydantic;ext;Pydantic;Models%20%26%20validation;p680,625&n=starlette;ext;Starlette%20/%20ASGI;HTTP%20%26%20ASGI%20base;p80,625&e=pubapi;fastapi_app;exports;main&e=pubapi;apirouter;exports;dash&e=fastapi_app;apirouter;owns%20router;main&e=fastapi_app;openapi;get_openapi;main&e=fastapi_app;docs;serves%20UI&e=apirouter;routing;APIRoute;main&e=routing;deps;solve;main&e=deps;params;params;dash&e=deps;security;scopes&e=openapi;security;schemes&e=openapi;routing;routes;dash&e=openapi;encoders;schema&e=docs;starlette;HTMLResponse&e=encoders;pydantic;model_dump;main&b=Public%20API%20%26%20Declarations;pubapi%20params%20apirouter&b=Application%20%26%20Routing;fastapi_app%20routing%20deps&b=Security%20%26%20OpenAPI;security%20openapi%20docs&b=Serialization%20%26%20External%20Base;encoders%20pydantic%20starlette&title=fastapi/fastapi%20%E2%80%94%20Module%20Architecture&t=shadcn&w=1000&h=880)

[实时 SVG](https://x-cmd.com/draw/arch2?n=pubapi;be;Public%20API;__init__.py%20exports;p80,100&n=params;be;Params;params.py%20declarations;p680,100&n=apirouter;be;APIRouter;Router%20decorators;p380,100&n=fastapi_app;be;FastAPI%20App;applications.py%20ASGI;p80,275&n=routing;be;Route%20Handling;APIRoute%20request_response;p380,275&n=deps;svc;Dependencies;solve_dependencies;p680,275&n=security;sec;Security;OAuth2,%20HTTP,%20API%20key;p680,450&n=openapi;svc;OpenAPI%20Schema;get_openapi%20builder;p380,450&n=docs;fe;Docs%20UI;Swagger%20UI%20%26%20ReDoc;p80,450&n=encoders;svc;Encoders;jsonable_encoder%20%26%20compat;p380,625&n=pydantic;ext;Pydantic;Models%20%26%20validation;p680,625&n=starlette;ext;Starlette%20/%20ASGI;HTTP%20%26%20ASGI%20base;p80,625&e=pubapi;fastapi_app;exports;main&e=pubapi;apirouter;exports;dash&e=fastapi_app;apirouter;owns%20router;main&e=fastapi_app;openapi;get_openapi;main&e=fastapi_app;docs;serves%20UI&e=apirouter;routing;APIRoute;main&e=routing;deps;solve;main&e=deps;params;params;dash&e=deps;security;scopes&e=openapi;security;schemes&e=openapi;routing;routes;dash&e=openapi;encoders;schema&e=docs;starlette;HTMLResponse&e=encoders;pydantic;model_dump;main&b=Public%20API%20%26%20Declarations;pubapi%20params%20apirouter&b=Application%20%26%20Routing;fastapi_app%20routing%20deps&b=Security%20%26%20OpenAPI;security%20openapi%20docs&b=Serialization%20%26%20External%20Base;encoders%20pydantic%20starlette&title=fastapi/fastapi%20%E2%80%94%20Module%20Architecture&t=shadcn&w=1000&h=880) · [Open in explorer](https://www.x-cmd.com/draw/explore/arch2?n=pubapi;be;Public%20API;__init__.py%20exports;p80,100&n=params;be;Params;params.py%20declarations;p680,100&n=apirouter;be;APIRouter;Router%20decorators;p380,100&n=fastapi_app;be;FastAPI%20App;applications.py%20ASGI;p80,275&n=routing;be;Route%20Handling;APIRoute%20request_response;p380,275&n=deps;svc;Dependencies;solve_dependencies;p680,275&n=security;sec;Security;OAuth2,%20HTTP,%20API%20key;p680,450&n=openapi;svc;OpenAPI%20Schema;get_openapi%20builder;p380,450&n=docs;fe;Docs%20UI;Swagger%20UI%20%26%20ReDoc;p80,450&n=encoders;svc;Encoders;jsonable_encoder%20%26%20compat;p380,625&n=pydantic;ext;Pydantic;Models%20%26%20validation;p680,625&n=starlette;ext;Starlette%20/%20ASGI;HTTP%20%26%20ASGI%20base;p80,625&e=pubapi;fastapi_app;exports;main&e=pubapi;apirouter;exports;dash&e=fastapi_app;apirouter;owns%20router;main&e=fastapi_app;openapi;get_openapi;main&e=fastapi_app;docs;serves%20UI&e=apirouter;routing;APIRoute;main&e=routing;deps;solve;main&e=deps;params;params;dash&e=deps;security;scopes&e=openapi;security;schemes&e=openapi;routing;routes;dash&e=openapi;encoders;schema&e=docs;starlette;HTMLResponse&e=encoders;pydantic;model_dump;main&b=Public%20API%20%26%20Declarations;pubapi%20params%20apirouter&b=Application%20%26%20Routing;fastapi_app%20routing%20deps&b=Security%20%26%20OpenAPI;security%20openapi%20docs&b=Serialization%20%26%20External%20Base;encoders%20pydantic%20starlette&title=fastapi/fastapi%20%E2%80%94%20Module%20Architecture&t=shadcn&w=1000&h=880) · [仓库 @ 3c09ba2](https://github.com/fastapi/fastapi/tree/3c09ba28f63082a0ff1ab44ad699596d7f4d3673)

```text
Repository Analysis — fastapi/fastapi (architecture, 3c09ba2)
Files inspected: 22 | Modules identified: 12 | Relationships: 14
Evidence: verified 26 · inferred 0 · unknown 0 (图面节点/连线上的证据条目计数)
Validation: L1 pass · L2 pass · L3 cited files checked (2026-12-29)
```

- 官方 `README.md` 首屏是 Logo、特性列表、赞助商横幅和 Swagger/ReDoc 产品截图，没有代码内部模块图。
- 这张图把应用外壳（`FastAPI(Starlette)`）与 `APIRouter`/`APIRoute`、`solve_dependencies` 依赖求解、OpenAPI 生成以及 `jsonable_encoder`/Pydantic 序列化拆成清晰分层。

### 3. `gin-gonic/gin` — HTTP 服务、基数路由树与中间件链

提示词：*"Trace Gin's request path from net/http through Engine, RouterGroup, Context/middleware, binding and renderers."*

![gin-gonic/gin 请求架构图 — repoviz](https://x-cmd.com/draw/arch2?n=app;be;User%20App;gin.Default%20%26%20routes;p80,100&n=nethttp;ext;net/http%20Server;http.Server;p380,100&n=client;ext;HTTP%20Client;External%20requests;p680,100&n=group;be;RouterGroup;Prefixes%20%26%20groups;p80,275&n=engine;be;Engine;ServeHTTP%20entry;p380,275&n=tree;db;Route%20Trees;Radix%20tree%20lookup;p680,275&n=mw;sec;Middleware;Logger,%20Recovery,%20Auth;p80,450&n=ctx;be;Context;Chain%20%26%20Writer;p380,450&n=handlers;be;Handlers;User%20HandlerFunc;p680,450&n=binding;svc;Binding;binding.Default%20%2B%20validator;p80,625&n=json;svc;JSON%20Codec;std%20/%20sonic%20/%20jsoniter;p380,625&n=render;svc;Renderers;JSON,%20HTML,%20XML;p680,625&e=app;group;routes;main&e=app;engine;Run&e=client;nethttp;HTTP;main&e=nethttp;engine;ServeHTTP;main&e=group;engine;addRoute;main&e=engine;tree;getValue;main&e=engine;mw;defaults;dash&e=engine;ctx;dispatch;main&e=tree;handlers;chain;dash&e=ctx;mw;chain;main&e=mw;ctx;c.Next&e=ctx;handlers;HandlerFunc;main&e=ctx;binding;bind;main&e=ctx;render;render;main&e=binding;json;decode&e=render;json;marshal&b=User%20App%20%26%20HTTP;app%20nethttp%20client&b=Engine%20%26%20Router;group%20engine%20tree&b=Context%20%26%20Middleware;mw%20ctx%20handlers&b=Binding,%20Rendering%20%26%20JSON;binding%20json%20render&title=gin-gonic/gin%20%E2%80%94%20Request%20Architecture&t=shadcn&w=1000&h=880)

[实时 SVG](https://x-cmd.com/draw/arch2?n=app;be;User%20App;gin.Default%20%26%20routes;p80,100&n=nethttp;ext;net/http%20Server;http.Server;p380,100&n=client;ext;HTTP%20Client;External%20requests;p680,100&n=group;be;RouterGroup;Prefixes%20%26%20groups;p80,275&n=engine;be;Engine;ServeHTTP%20entry;p380,275&n=tree;db;Route%20Trees;Radix%20tree%20lookup;p680,275&n=mw;sec;Middleware;Logger,%20Recovery,%20Auth;p80,450&n=ctx;be;Context;Chain%20%26%20Writer;p380,450&n=handlers;be;Handlers;User%20HandlerFunc;p680,450&n=binding;svc;Binding;binding.Default%20%2B%20validator;p80,625&n=json;svc;JSON%20Codec;std%20/%20sonic%20/%20jsoniter;p380,625&n=render;svc;Renderers;JSON,%20HTML,%20XML;p680,625&e=app;group;routes;main&e=app;engine;Run&e=client;nethttp;HTTP;main&e=nethttp;engine;ServeHTTP;main&e=group;engine;addRoute;main&e=engine;tree;getValue;main&e=engine;mw;defaults;dash&e=engine;ctx;dispatch;main&e=tree;handlers;chain;dash&e=ctx;mw;chain;main&e=mw;ctx;c.Next&e=ctx;handlers;HandlerFunc;main&e=ctx;binding;bind;main&e=ctx;render;render;main&e=binding;json;decode&e=render;json;marshal&b=User%20App%20%26%20HTTP;app%20nethttp%20client&b=Engine%20%26%20Router;group%20engine%20tree&b=Context%20%26%20Middleware;mw%20ctx%20handlers&b=Binding,%20Rendering%20%26%20JSON;binding%20json%20render&title=gin-gonic/gin%20%E2%80%94%20Request%20Architecture&t=shadcn&w=1000&h=880) · [Open in explorer](https://www.x-cmd.com/draw/explore/arch2?n=app;be;User%20App;gin.Default%20%26%20routes;p80,100&n=nethttp;ext;net/http%20Server;http.Server;p380,100&n=client;ext;HTTP%20Client;External%20requests;p680,100&n=group;be;RouterGroup;Prefixes%20%26%20groups;p80,275&n=engine;be;Engine;ServeHTTP%20entry;p380,275&n=tree;db;Route%20Trees;Radix%20tree%20lookup;p680,275&n=mw;sec;Middleware;Logger,%20Recovery,%20Auth;p80,450&n=ctx;be;Context;Chain%20%26%20Writer;p380,450&n=handlers;be;Handlers;User%20HandlerFunc;p680,450&n=binding;svc;Binding;binding.Default%20%2B%20validator;p80,625&n=json;svc;JSON%20Codec;std%20/%20sonic%20/%20jsoniter;p380,625&n=render;svc;Renderers;JSON,%20HTML,%20XML;p680,625&e=app;group;routes;main&e=app;engine;Run&e=client;nethttp;HTTP;main&e=nethttp;engine;ServeHTTP;main&e=group;engine;addRoute;main&e=engine;tree;getValue;main&e=engine;mw;defaults;dash&e=engine;ctx;dispatch;main&e=tree;handlers;chain;dash&e=ctx;mw;chain;main&e=mw;ctx;c.Next&e=ctx;handlers;HandlerFunc;main&e=ctx;binding;bind;main&e=ctx;render;render;main&e=binding;json;decode&e=render;json;marshal&b=User%20App%20%26%20HTTP;app%20nethttp%20client&b=Engine%20%26%20Router;group%20engine%20tree&b=Context%20%26%20Middleware;mw%20ctx%20handlers&b=Binding,%20Rendering%20%26%20JSON;binding%20json%20render&title=gin-gonic/gin%20%E2%80%94%20Request%20Architecture&t=shadcn&w=1000&h=880) · [仓库 @ 83c3daf](https://github.com/gin-gonic/gin/tree/83c3daf63456e7c05774e27678c345cad2f11a8d)

```text
Repository Analysis — gin-gonic/gin (architecture, 83c3daf)
Files inspected: 21 | Modules identified: 12 | Relationships: 16
Evidence: verified 26 · inferred 2 · unknown 0 (图面节点/连线上的证据条目计数)
Validation: L1 pass · L2 pass · L3 cited files checked (2026-12-29)
```

- 请求主链路沿中轴向下：`net/http` → `Engine.ServeHTTP` → 基数路由树查询 → 池化 `Context` → 中间件链与用户 Handler → `binding`/`Render` → `codec/json`。
- **如实标注推断项：** 外部 `HTTP Client` 节点和到 `ListenAndServe` 的网络跳转标为 `inferred`（依据服务端监听代码和 README 浏览器访问示例推断），不是编造的内部调用行号；其余图面节点/连线证据均为 `verified`。


## 为什么 repoviz 适合“活在 README 里”的架构图

* **URL 即数据（AI-Native 增量修改）**——完整的节点/连线定义就在 URL 参数里。后续 Agent 直接读取 URL 文本就能对比节点 ID 和连线并局部修改，**不消耗任何视觉多模态 Token**。
* **有证据才算数**——节点和连线都标注 `verified`、`inferred` 或 `unknown`，并附 `file:lines` 证据。L1 验证图能不能渲染，L2 验证 IR 引用和结构是否合法，L3 回到源码核对引用位置。
* **活文档与 PR 影响面**——`inject_readme.sh` 只原位替换 `<!-- repoviz:start -->` 与 `<!-- repoviz:end -->` 之间的区块（幂等可重跑）。`impact` 模式把相对基线分支的 `git diff` 转成变更影响图和 `+/-` 摘要。
* **零二进制负担，按需导出**——默认交付文本 URL，不污染 Git 历史；做幻灯片、打印或离线分享时，一条命令即可导出 SVG、高清 PNG（`scale=2|3`）或自带暗/亮主题与可筛选源码证据表的独立 HTML 报告。

## 诚实对比（2026-12-29 核对）

Mermaid 和 Archify 都是优秀工具，只是默认交付形态不同。表中 Archify 信息按它当前 README 核对，不沿用过时结论。

| 维度 | Mermaid | 交互式 HTML 工具（如 [Archify](https://github.com/tt-a1i/archify)） | **repoviz** |
|---|---|---|---|
| 默认交付物 | 围栏代码块里的文本 DSL | 独立交互 HTML 文件（也可导出 SVG/PNG/PDF、给 PR 附 SVG） | **一条自包含结构的 draw 图片 URL** |
| 开箱显示范围 | GitHub 和支持 Mermaid 的查看器；其他 Markdown/HTML 需 Mermaid JS/CLI | 在浏览器里打开 HTML 文件 | **任何支持 Markdown 或 `<img>` 图片的地方**（README、Issue、PR、文档、聊天） |
| 探索与编辑 | 编辑 DSL 文本；查看器能力取决于宿主 | 节点高亮、上下游路径追踪、离线直接编辑、诊断视图 | 附 draw explorer 链接可改参数、缩放/全屏；HTML 报告有证据表。画布节点级路径高亮暂不支持 |
| 源码证据机制 | 图语法本身不内置证据分级 | 源码链接地图、快照校验与架构诊断 | **每个节点/连线带 `verified` / `inferred` / `unknown` 分级** + L1 渲染 / L2 IR / L3 源码核对 |
| 重构后更新方式 | 改文本 DSL（同样可 diff） | 重跑 Agent 流程 / 快照 diff 与 drift 检查 | 改扁平 URL 参数或 IR，或重新一句话生成；**Agent 不看图也能读懂 URL 结构** |
| GitHub Actions / CI | 可用 Mermaid CLI 做可选 CI 校验 | 自带 `archify-action` CI drift guard 与 PR 评论 | 本仓库 URL health 巡检 + 下方可直接抄的工作流；`impact` 提示词做 PR 评审 |
| 离线/网络边界 | 文本离线可读；渲染取决于查看端支持 | HTML 生成后完全离线可用 | **URL 渲染需访问 x-cmd.com**（标签随 URL 发送）；本机 draw CLI 或导出文件可避免查看端联网请求 |

**一句话选择建议：** 想要本地可点击探索的交互 HTML 报告，选 Archify；想让架构图本身就是 README 里的一张图片 URL、并且 Agent 改起来便宜又透明，选 repoviz。

## 活文档与 GitHub Actions：CI 能做什么、不能做什么

1. **把图显示出来，完全不需要 CI。** 嵌入的 draw URL 由 x-cmd.com 渲染，并由 GitHub 按普通图片代理加载，不需要 GitHub Actions 参与显示。
2. **CI 可以自动巡检所有嵌入 URL 是否仍然正常渲染。** 本仓库的 [URL health 工作流](https://github.com/qiakai/repoviz/actions/workflows/url-health.yml) 会在 push 和每周一检查 README/参考文档里的 URL，失败时自动开 Issue。近期定时巡检全部通过——下面是真实运行 [#20（`Success`，23 秒）](https://github.com/qiakai/repoviz/actions/runs/52289065103) 的截图：

   [![URL health 真实通过截图](docs/assets/ci-url-health.png)](https://github.com/qiakai/repoviz/actions/runs/52289065103)

   任何嵌入了 repoviz 图表的仓库都可以直接复制 [`examples/github-actions/diagram-health.yml`](examples/github-actions/diagram-health.yml)。它**不需要 Secrets、不需要大模型 Key**，在 Markdown PR 和每周定时任务里校验嵌入的 `x-cmd.com/draw` URL，重定向只允许白名单域名 `x-cmd.com`/`www.x-cmd.com`，链接失效就让 CI 失败。它**不会**凭空改写架构关系。
3. **刷新图里的“架构关系”需要重新分析代码，而不是静态 URL 自动变。** 一条 draw URL 确定性地渲染它编码进去的节点和连线——它是“可维护的活资产”，不是自动感知代码变化的魔法数据源。重构后想自动更新架构图：
   - 用装好 repoviz 的 Agent 运行（本地一句话，或在配置了模型凭证的定时 Action 里运行），提示词如下：

     ```text
     对照 README.md 里现有的架构图 URL 重新扫描这个仓库。
     保持节点 ID 稳定，在源码里核实变更的关系，
     只更新 repoviz 锚点之间的 README 区块。
     ```

   - `scripts/inject_readme.sh` 会原位替换该区块；提交这个 diff 后，README 里的 URL 变了，渲染出来的图也就更新了。

## 图库

复制提示词发给装好 repoviz 的 agent，它会自动扫描、路由并返回答案：

**1. 系统架构图** —— *"把这个仓库的架构画出来。"*

![架构图图库示例](https://x-cmd.com/draw/arch2?t=shadcn&title=AWS%20%E6%8C%81%E7%BB%AD%E4%BA%A4%E4%BB%98%E6%B5%81%E6%B0%B4%E7%BA%BF&n=src;ext;GitHub;%E6%BA%90%E7%A0%81%E4%BB%93%E5%BA%93;r0c0&n=pipe;be;CodePipeline;%E7%BC%96%E6%8E%92%E8%B0%83%E5%BA%A6;r1c0;aws:codepipeline&n=build;be;CodeBuild;%E6%9E%84%E5%BB%BA%E4%B8%8E%E6%B5%8B%E8%AF%95;r1c1;aws:codebuild&n=ecr;db;ECR;%E9%95%9C%E5%83%8F%E4%BB%93%E5%BA%93;r2c1;aws:ecr&n=ecs;be;ECS%20Fargate;%E8%BF%90%E8%A1%8C%E5%AE%B9%E5%99%A8;r2c2;aws:ecs&n=cd;be;CodeDeploy;%E9%87%91%E4%B8%9D%E9%9B%80%E5%8F%91%E5%B8%83;r3c2;aws:codedeploy&n=obs;be;CloudWatch;%E6%97%A5%E5%BF%97%E4%B8%8E%E5%91%8A%E8%AD%A6;r3c3;aws:cloudwatch&e=src;pipe;%E6%8E%A8%E9%80%81%E8%A7%A6%E5%8F%91&e=pipe;build&e=build;ecr;%E6%8E%A8%E9%80%81%E9%95%9C%E5%83%8F&e=build;obs;%E6%97%A5%E5%BF%97&e=ecr;ecs;%E6%8B%89%E5%8F%96%E9%95%9C%E5%83%8F&e=ecs;cd;%E9%83%A8%E7%BD%B2&e=cd;obs;%E6%8C%87%E6%A0%87&e=obs;pipe;%E5%9B%9E%E6%BB%9A;dash&b=%E6%B5%81%E6%B0%B4%E7%BA%BF;pipe%20build%20ecr%20ecs%20cd)

**2. 数据与依赖流（桑基图）** —— *"看看上个月的云成本花在了哪里。"*

![桑基图图库示例](https://x-cmd.com/draw?type=sankey&t=pipeline&labels=%E4%B8%9A%E5%8A%A1%E6%97%A5%E5%BF%97,%E9%87%87%E9%9B%86%E6%9C%8D%E5%8A%A1,%E6%B6%88%E6%81%AF%E9%98%9F%E5%88%97,%E5%AE%9E%E6%97%B6%E6%95%B0%E4%BB%93,%E7%A6%BB%E7%BA%BF%E6%95%B0%E4%BB%93,BI%20%E6%8A%A5%E8%A1%A8,%E6%8E%A8%E8%8D%90%E6%A8%A1%E5%9E%8B&links=%E4%B8%9A%E5%8A%A1%E6%97%A5%E5%BF%97>%E9%87%87%E9%9B%86%E6%9C%8D%E5%8A%A1:100;%E9%87%87%E9%9B%86%E6%9C%8D%E5%8A%A1>%E6%B6%88%E6%81%AF%E9%98%9F%E5%88%97:96;%E6%B6%88%E6%81%AF%E9%98%9F%E5%88%97>%E5%AE%9E%E6%97%B6%E6%95%B0%E4%BB%93:40;%E6%B6%88%E6%81%AF%E9%98%9F%E5%88%97>%E7%A6%BB%E7%BA%BF%E6%95%B0%E4%BB%93:56;%E5%AE%9E%E6%97%B6%E6%95%B0%E4%BB%93>BI%20%E6%8A%A5%E8%A1%A8:32;%E5%AE%9E%E6%97%B6%E6%95%B0%E4%BB%93>%E6%8E%A8%E8%8D%90%E6%A8%A1%E5%9E%8B:8;%E7%A6%BB%E7%BA%BF%E6%95%B0%E4%BB%93>%E6%8E%A8%E8%8D%90%E6%A8%A1%E5%9E%8B:30;%E7%A6%BB%E7%BA%BF%E6%95%B0%E4%BB%93>BI%20%E6%8A%A5%E8%A1%A8:12&title=%E6%95%B0%E6%8D%AE%E7%AE%A1%E9%81%93%E6%B5%81%E9%87%8F&unit=GB%2F%E5%A4%A9&w=880&h=540)

**3. 执行流程（Agent 循环）** —— *"演示 repoviz 处理一次请求的完整过程。"*

![流程图图库示例](https://x-cmd.com/draw/arch2?t=shadcn&title=repoviz%20%E4%B8%80%E6%AC%A1%E8%AF%B7%E6%B1%82%E7%9A%84%E6%89%A7%E8%A1%8C%E8%BF%87%E7%A8%8B&n=input;fe;%E7%94%A8%E6%88%B7%E8%AF%B7%E6%B1%82;%E4%BB%93%E5%BA%93%E4%B8%8E%E6%84%8F%E5%9B%BE;r0c0&n=scan;be;%E6%89%AB%E6%8F%8F%E4%BB%93%E5%BA%93;%E6%B8%85%E5%8D%95%E4%B8%8E%E5%85%A5%E5%8F%A3;r0c1&n=route;be;%E5%9B%BE%E8%A1%A8%E8%B7%AF%E7%94%B1;%E5%8C%B9%E9%85%8D%E6%84%8F%E5%9B%BE;r0c2&n=build;svc;%E6%9E%84%E9%80%A0%20URL;%E7%BC%96%E7%A0%81%E8%8A%82%E7%82%B9%E4%B8%8E%E8%BE%B9;r0c3&n=guard;sec;%E6%8A%A4%E6%A0%8F%E6%A0%A1%E9%AA%8C;%E9%95%BF%E5%BA%A6%E4%B8%8E%E8%BD%AC%E4%B9%89;r1c3&n=render;svc;%E7%94%9F%E6%88%90%E5%9B%BE%E7%89%87;SVG%20%E8%BE%93%E5%87%BA;r1c2&n=export;svc;%E6%9C%AC%E5%9C%B0%E5%AF%BC%E5%87%BA;SVG%20%C2%B7%20PNG%20%C2%B7%20HTML;r1c1&n=final;fe;%E6%9C%80%E7%BB%88%E7%AD%94%E5%A4%8D;%E5%9B%BE%2B%E9%93%BE%E6%8E%A5%2B%E8%A7%A3%E8%AF%BB;r1c0&n=refs;db;%E8%AF%AD%E6%B3%95%E5%8F%82%E8%80%83;references%2F%2A.md;r2c1&n=notes;svc;%E6%9E%B6%E6%9E%84%E8%A7%A3%E8%AF%BB;%E6%AF%8F%E5%BC%A0%E5%9B%BE%E8%A6%81%E7%82%B9;r2c2&e=input;scan&e=scan;route&e=route;build&e=build;guard&e=guard;render&e=render;export&e=export;final&e=route;refs;%E6%8C%89%E9%9C%80%E5%8A%A0%E8%BD%BD&e=refs;build;%E6%9F%A5%E8%AF%AD%E6%B3%95&e=render;notes&e=notes;final&e=final;input;%E5%8F%8D%E9%A6%88%E8%BF%AD%E4%BB%A3;dash&b=Agent%20%E4%B8%BB%E5%BE%AA%E7%8E%AF;input%20scan%20route%20build%20guard%20render%20export%20final&b=%E7%9F%A5%E8%AF%86%E5%BA%93;refs%20notes)

**4. 时序图** —— *"画出创建订单的接口调用时序。"*

![时序图图库示例](https://x-cmd.com/draw/seq?t=shadcn&title=%E4%B8%8B%E5%8D%95%E9%93%BE%E8%B7%AF%E6%97%B6%E5%BA%8F&n=c;fe;%E5%AE%A2%E6%88%B7%E7%AB%AF;;&n=gw;be;API%20%E7%BD%91%E5%85%B3;;&n=order;be;%E8%AE%A2%E5%8D%95%E6%9C%8D%E5%8A%A1;;&n=pay;be;%E6%94%AF%E4%BB%98%E6%9C%8D%E5%8A%A1;;&n=kafka;bus;%E6%B6%88%E6%81%AF%E9%98%9F%E5%88%97;;&e=c;gw;%E6%8F%90%E4%BA%A4%E8%AE%A2%E5%8D%95&e=gw;order;%E6%A0%A1%E9%AA%8C%E5%BA%93%E5%AD%98&e=order;gw;%E5%BA%93%E5%AD%98%E7%BB%93%E6%9E%9C;dash&e=order;pay;%E5%8F%91%E8%B5%B7%E6%94%AF%E4%BB%98&e=pay;order;%E6%94%AF%E4%BB%98%E6%88%90%E5%8A%9F;dash&e=order;kafka;%E8%AE%A2%E5%8D%95%E5%B7%B2%E5%88%9B%E5%BB%BA)

**5. ERD（数据表结构）** — *"把数据库表结构画成 ERD。"*

![ERD 图库示例](https://x-cmd.com/draw/erd?title=%E5%A4%9A%E7%A7%9F%E6%88%B7%20SaaS%20%E6%95%B0%E6%8D%AE%E6%A8%A1%E5%9E%8B&n=tenants;table;%E7%A7%9F%E6%88%B7;id%3Auuid%20%28pk%29%0Aslug%3Atext%20%28uk%29%0Aplan%3Atext%0Acreated_at%3Atimestamp;r0c0&n=users;table;%E7%94%A8%E6%88%B7;id%3Auuid%20%28pk%29%0Aemail%3Atext%20%28uk%29%0Acreated_at%3Atimestamp;r0c2&n=memberships;table;%E6%88%90%E5%91%98%E5%85%B3%E7%B3%BB;tenant_id%3Auuid%20%28fk%29%0Auser_id%3Auuid%20%28fk%29%0Arole%3Atext%0Ajoined_at%3Atimestamp;r1c1&n=projects;table;%E9%A1%B9%E7%9B%AE;id%3Auuid%20%28pk%29%0Atenant_id%3Auuid%20%28fk%29%0Aname%3Atext%0Aarchived_at%3Atimestamp;r2c0&n=tasks;table;%E4%BB%BB%E5%8A%A1;id%3Auuid%20%28pk%29%0Aproject_id%3Auuid%20%28fk%29%0Aassignee_id%3Auuid%20%28fk%29%0Atitle%3Atext%0Astatus%3Atext%0Adue_at%3Atimestamp;r2c2&n=comments;table;%E8%AF%84%E8%AE%BA;id%3Auuid%20%28pk%29%0Atask_id%3Auuid%20%28fk%29%0Aauthor_id%3Auuid%20%28fk%29%0Abody%3Atext%0Acreated_at%3Atimestamp;r3c1&e=tenants;memberships;1%3AN&e=users;memberships;1%3AN&e=tenants;projects;1%3AN&e=projects;tasks;1%3AN&e=users;tasks;1%3AN&e=tasks;comments;1%3AN&e=users;comments;1%3AN)

**6. 甘特图（发布计划）** — *"把 2.0 版本的发布计划排成甘特图。"*

![甘特图图库示例](https://x-cmd.com/draw/gantt2?title=%E5%8F%91%E5%B8%83%E8%AE%A1%E5%88%92&m=gantt%0A%20%20dateFormat%20YYYY-MM-DD%0A%20%20section%20%E6%A0%B8%E5%BF%83%0A%20%20%E6%89%AB%E6%8F%8F%E5%BC%95%E6%93%8E%20%3Adone%2C%20s1%2C%202026-11-02%2C%204d%0A%20%20%E5%9B%BE%E8%A1%A8%E8%B7%AF%E7%94%B1%20%3Aactive%2C%20s2%2C%20after%20s1%2C%203d%0A%20%20section%20%E5%AF%BC%E5%87%BA%0A%20%20HTML%20%E6%8A%A5%E5%91%8A%20%3As3%2C%20after%20s2%2C%205d)

**7. 思维导图** —— *"把 repoviz 的功能结构画成思维导图。"*

![思维导图图库示例](https://x-cmd.com/draw/mindmap?style=tree&title=repoviz%20%E5%8A%9F%E8%83%BD%E5%85%A8%E6%99%AF&n=repoviz%2F%E5%9B%BE%E8%A1%A8%2F%E6%9E%B6%E6%9E%84%E5%9B%BE&n=repoviz%2F%E5%9B%BE%E8%A1%A8%2F%E6%97%B6%E5%BA%8F%E5%9B%BE&n=repoviz%2F%E5%9B%BE%E8%A1%A8%2F%E6%A1%91%E5%9F%BA%E5%9B%BE&n=repoviz%2F%E5%9B%BE%E8%A1%A8%2F%E6%B5%81%E7%A8%8%E5%9B%BE&n=repoviz%2F%E5%9B%BE%E8%A1%A8%2F%E6%80%9D%E7%BB%B4%E5%AF%BC%E5%9B%BE&n=repoviz%2F%E5%9B%BE%E8%A1%A8%2F%E7%94%98%E7%89%B9%E5%9B%BE&n=repoviz%2F%E5%AF%BC%E5%87%BA%2FSVG&n=repoviz%2F%E5%AF%BC%E5%87%BA%2FPNG&n=repoviz%2F%E5%AF%BC%E5%87%BA%2FHTML%20%E6%8A%A5%E5%91%8A&n=repoviz%2F%E8%BE%93%E5%87%BA%2FMarkdown%20%E9%93%BE%E6%8E%A5)

> 更多图种（类图、数据流、状态机、用例图、雷达图、蝴蝶图、象限图、日历、二维码及全部度量图）见 [`references/`](references/) 与[图库 Issue](https://github.com/qiakai/repoviz/issues/1)，示例 URL 全部实测可用。


## 使用提示词（复制即用）

**默认模式——Markdown 链接（不在本地写任何文件）：**

```
把这个仓库的架构画成一张可以嵌进 README 的图。
```

**多图深潜模式：**

```
给这个代码库一份完整的可视化拆解：一张系统架构图、一张数据流桑基图、
以及核心请求链路的时序图。
```

**本地 SVG / PNG 导出：**

```
把架构图画出来，并在本地存成 SVG（再导出一张 2 倍分辨率的 PNG 放幻灯片里）。
```

**独立 HTML 报告：**

```
扫描这个仓库，生成一份独立 HTML 报告，包含架构图、数据流桑基图和你的分析备注，
要支持暗色模式，方便分享给团队。
```

**PR / 变更影响（变更架构图）：**

```
这个 PR 在架构上改了什么？基线是 main。把影响范围画成一张变更架构图，
再附一份 +/- 摘要供评审参考。
```

**图表就地嵌入 README：**

```
把架构图画出来，直接放进我的 README.md，并且保留一个以后可以随时更新的区块。
```

**短链与批量导出：**

```
把桑基图导出成 2 倍 PNG、架构图导出成 SVG 存到 ./assets，再给桑基图生成一个
永久短链——URL 太长了。
```

工作原理：agent 依据 `SKILL.md` 的路由表选图，带 token 预算地扫描清单与入口文件，
输出扁平百分号编码的渲染 URL；仅在明确要求时调用 `scripts/export.sh`（单个或
`--batch` 批量）、`scripts/shorten.sh`、`scripts/build_html.sh`（带可筛选的源码证据表、
便于打印 PDF）、`scripts/inject_readme.sh` 或 `scripts/validate.sh`。


## 隐私与安全

- **渲染只传输标签，不上传文件**。图表 URL 会把节点/连线标签发给 x-cmd.com
  渲染器用于画图；请像对待任何对外 URL 一样对待这些标签（它们可能出现在服务端
  访问日志里）。百分号编码不是加密——标签里不要放密钥、凭证或敏感的内部命名。
- **零上传、零安装**。默认模式不落任何本地文件；导出脚本只用 `curl` 下载渲染
  结果，可选回退也只调用本机已安装的 CLI——不会从软件包仓库拉取或执行任何内容。
  注意导出下载本身仍会请求渲染端（URL 携带标签）——本地文件 ≠ 离线渲染，后者
  需要本机安装 draw CLI。
- 涉密代码库建议优先使用本地 SVG/PNG 导出；在公开 README 里嵌入图表 URL 前要
  三思（图片代理会自动请求这些链接）。
- 短链是永久且公开的：`shorten.sh` 会把完整图表定义上传到 x-cmd.com，任何持有
  `/draw/c/<hash>` 链接的人都能渲染它。包含涉密系统命名的图表绝不要使用短链。
- 渲染白名单：导出/校验/报告脚本只请求 `https://x-cmd.com/draw...` 与
  `https://www.x-cmd.com/draw...`，其他域名会在发起网络请求前直接拒绝。
- **安装透明度**：快速安装命令将 `skills` CLI 锁定到 `1.8.1`
  （`npx skills@1.8.1 add qiakai/repoviz`），避免上游 CLI 未来版本被攻陷后
  供应链劫持。重新验证后可自行升级锁定版本。


## 仓库结构

```text
repoviz/
├── SKILL.md                          # 路由逻辑、扫描规则、证据与输出协议
├── references/                       # 按需加载的任务指南（示例 URL 实测）
│   ├── architecture.md               # archmap / arch2 语法：n=、e=、b=、网格与像素布局
│   ├── repository-ir.md              # IR schema、证据分级与 L1–L3 校验协议
│   ├── architecture-diff.md          # impact 模式：git diff -> 变更图 + +/- 摘要
│   ├── codebase-report.md            # 标准 9 段代码库报告结构
│   ├── flowchart.md / sankey.md       # 流程/时序/状态机与桑基图语法
│   ├── technical-diagrams.md         # ERD、类图、数据流、用例图语法
│   └── general-charts.md / incremental-scan.md
├── scripts/
│   ├── export.sh                     # URL -> 本地 .svg / .png（单个或 --batch）
│   ├── shorten.sh                    # ?type= 图表 JSON -> 永久短链（需显式同意）
│   ├── build_html.sh                 # URL + 备注 + 证据 -> 独立 HTML 报告
│   ├── inject_readme.sh              # 幂等插入/更新 README 标记区块
│   └── validate.sh                   # L1 渲染校验 + L2 IR 结构校验
├── docs/
│   └── assets/                       # 首屏 GIF、前后对比图与 CI 截图（仅 README 预览资产）
└── examples/github-actions/
    └── diagram-health.yml            # 可直接复制的零密钥 URL 巡检工作流
```

## 许可证

MIT——图表可任意嵌入。
