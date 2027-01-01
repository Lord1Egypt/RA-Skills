---
name: blood-aichteeteapee
description: Build Blood HTTP services and MCP endpoints with aichteeteapee, and answer requests with its error responses, codes and constants.
homepage: https://psyb0t.github.io/blood-aichteeteapee/
user-invocable: true
---

# aichteeteapee

Start with the [agent index](https://psyb0t.github.io/blood-aichteeteapee/llms.txt). Read the [server](https://psyb0t.github.io/blood-aichteeteapee/server.md), [MCP endpoint](https://psyb0t.github.io/blood-aichteeteapee/mcp.md), [API](https://psyb0t.github.io/blood-aichteeteapee/api.md) and [error codes](https://psyb0t.github.io/blood-aichteeteapee/codes.md) pages before writing a handler.

## Errors

- Fail with `ctxerrors.Error` tagged by a common code, such as `ctxerrors.code(.NotFound, "user $id")`.
- Answer it with `Reply.from_error(err)` in a server, or with `ErrorCode.from_error(err).status()` and `ErrorResponse.from_error(err).encode()`. The body never carries the error's text; put it on the request log with `.with_log_error("$err")`.
- For a fixed answer, use `Reply.error(.MissingContentType)` or `ErrorResponse.of(.MissingContentType)`.
- Add validation details with `.with_details(value)` and a custom message with `.with_message("...")`.
- Use the `STATUS_*`, `HEADER_*`, `CONTENT_TYPE_*` and `LOG_FIELD_*` constants instead of literals. Check a request's Content-Type with `is_json`.

## Server

- Implement `serbewr.Handler`: `handle` answers a request, `refuse` answers a body over the limit or a failed bearer check. Return `refusal.reply()` unless the clients expect another error shape.
- Route with `Router.new<R>()`, `add(path, methods, route)` and `find(method, path, query)`; answer `.MethodNotAllowed`, `.Redirect` and `.NotFound` with `Reply.method_not_allowed`, `Reply.redirect(307, ...)` and `Reply.error(.NotFound)`.
- Read settings with `Config.from_env(ENV_PREFIX)`; set `request_id` (client IDs must be UUIDs unless `request_id_check` is `.Ulid`, `.UuidOrUlid` or `.SafeText`), `security_headers`, `cors` and `bearer` on the config in code. Start with `serbewr.run(cfg, handler)`.
- Handlers run inside the event loop and are cloned per worker: no sleeping, file reads, outbound calls or shared state. For files and upstream calls, return `Reply.offloaded(...)` and start with `run_offloading`; `StaticRoute` serves a directory that way.
- Group routes under a prefix with `Group` and `Router.add_prefix`; guard them with `BasicAuth`, `JwtBearerAuth` (HS256/384/512 or EdDSA keys given in code, no RSA or ECDSA) or `RequireAuth`, and check bodies with `enforce_content_type`.
- Add a `healthcheck` argument that returns `serbewr.healthcheck(cfg.port, "/health")` and use it as the container health command.
- Test with `http.listen_shards(http.LOOPBACK, 0, 1)` and `serve_listeners(cfg, handler, listeners.borrowed(), stop)` in a `scope { fork { ... } }`, then raise `stop`.

## MCP

- Implement `emseepee.Tools`: `list` returns the tools, `call` runs one. Return `.Result { json }` for the result object, or `.Frame { json }` when the response bytes must match another server.
- Route the MCP path with every HTTP method to `emseepee.handle(info, mut tools, req, rx)`, or through `emseepee.Route` to check the Origin header first. Protect it with `emseepee.Protection` for OAuth resource metadata and scope checks.

## Reverse proxy

- Add a `prawxxey.ProxyRoute` and the `prawxxey.Proxy` offload layer; `Upstream.Plain` talks HTTP/1.1 directly, `Upstream.Client` goes through an `http.Client` for https.
- Caching is off (`ProxyCache.None`) until you set `ProxyCache.Memory(n)`. Upstream failures answer 502 and keep the reason in the log.

## HTTP client

- Make one `klhayyent.Client.new(base_url, options)` and share it between tasks; call `get`, `post`, `send` and the rest with a target relative to the base URL.
- A non-2xx answer fails with `HttpError` carrying the response and the matching aichteeteapee error; other failures are `ctxerrors.Error`. Transport, TLS and cookies come from the caller's `http.Client` layers.

## WebSockets

- Route the WebSocket path to `dabluveees.upgrade(UpgradeConfig.new(), "<hub>", req, rx)`; set `check_origin` (`.SameHost` by default, `.Any`, `.Allow { origins }`) and `subprotocols` on the config.
- Start with `dabluveees.run(cfg, handler, move hubs, events)`, which stops on SIGINT or SIGTERM like `serbewr.run`; use `run_until(..., stop, ...)` or `serve_listeners(cfg, handler, listeners, stop, move hubs, events)` in tests.
- For `Hub.unix_bridge(name, sockets_dir)`, each connection gets `<id>_output` and `<id>_input` unix sockets; `Events.handle` sees only the `wsunixbridge.init` event carrying both paths.
- Implement `dabluveees.Events`: `handle(mut e, mut hub, client, event)` runs in the loop and must not block. Answer with `hub.new_event(type, data)` and `send`, `broadcast_to_all` or `broadcast_to_clients`. `EchoEvents` answers `echo.request`.
- `Event.data` and metadata values are JSON text. `Event.encode` writes Go's `encoding/json` output; `Event.decode` follows Go's `Unmarshal`.
