# ASP.NET Core request scope

Source: ASP.NET Core best practices.

## Bodies and results

- Read bodies with async APIs (`ReadFormAsync`, `ReadToEndAsync`, `DeserializeAsync` on the stream), not `Request.Form` or a sync read, which Kestrel rejects by default.
- Stream large bodies. Reading one into a single `string` or `byte[]` lands on the large-object heap and lets a caller exhaust memory.
- `Request.ContentLength` can be null, which means unknown. A check such as `> limit` is then false and lets the request through.
- Page large collections, with a cap on page size.
- Return a materialized list or `IAsyncEnumerable<T>`. The serializer enumerates a lazy `IEnumerable` synchronously.

## HttpContext

- Read `IHttpContextAccessor.HttpContext` at the point of use and null-check it. Don't store it in a field.
- It isn't thread-safe and isn't valid after the request ends. Copy the values you need before starting parallel or background work, and give background work its own scope from `IServiceScopeFactory` instead of a captured `DbContext`.
- Status and headers can't change once the body has started: check `Response.HasStarted` or use `OnStarting`. Don't call `next()` after writing the body.

## Long work and hot paths

- Work that outlasts a reasonable request goes to a hosted service, a queue or another process, and the client learns the result asynchronously.
- Add caching, pooling, `ArrayPool` or compiled queries only for a measured hot path.
