# .NET Framework (net4x)

Read this in addition to the other references when the target is .NET Framework. Their rules hold unless this file says otherwise, but modern-only APIs don't exist here.

Sources: async/await best practices (Cleary, 2013 archive); Using Asynchronous Methods in ASP.NET 4.5; EF6 async, performance, DbContext and related-data pages; Dependency Injection in ASP.NET Web API 2; HttpClient guidelines. Not researched: web.config transforms and secrets, Web Forms and MVC 5 beyond async, WCF.

## Async

- New I/O code is async when the whole new call path can be async without editing an existing method. An action that calls an external API qualifies, and so does a path whose sync data helper gets an async sibling. Stay sync, and record it under `Deviations`, only when async would mean editing an existing method or the host can't await, as with Web Forms page events.
- Never block on async. ASP.NET has a synchronization context that runs one piece of code at a time, so the continuation waits for the blocked thread and the request deadlocks.
- In Web Forms use `RegisterAsyncTask`, not async page events, whose order isn't guaranteed.
- Don't pass an async lambda where an `Action` is expected; it becomes `async void`.
- Use `ConfigureAwait(false)` in library and context-free code, never where the code after the `await` needs `HttpContext.Current` or builds the response, which includes the `return` of a controller action.
- New async methods take a trailing `CancellationToken ct = default` and forward it. Web Forms async tasks receive a token when `AsyncTimeout` is set. Don't invent a cancellation source for an entry point that has none.

## EF6

- The data path rule in [data-and-http.md](data-and-http.md#choosing-the-data-path) applies: with EF6 referenced, a simple query is LINQ on the existing context, not a new procedure.
- One `DbContext` per request, disposed by whatever created it and never shared across threads.
- Lazy loading is on for `virtual` navigation properties. In new code use `Include` or a projection, don't touch navigation properties in a loop, and turn lazy loading off before serializing an entity.
- `Include` can't filter, and many of them in one query make a large payload, so split the query.
- Use the async methods (`using System.Data.Entity;`) only where the async rule above allows it. Microsoft notes they often bring no benefit.
- For bulk changes use `AddRange` and `RemoveRange`. If you switch `AutoDetectChangesEnabled` off for a loop, switch it back on.

## Dependency injection (Web API 2)

Controllers are created per request through `IDependencyResolver`, with a container supplying constructor dependencies. If the project registers a resolver, register and inject. If existing controllers build their own dependencies, follow them for that point and flag it.

## HttpClient

- Microsoft's guidance is `IHttpClientFactory`, which needs the `Microsoft.Extensions.Http` package. If the project doesn't reference it, use one shared `HttpClient` for the application's lifetime, and record under `Deviations` that DNS changes aren't picked up until connections are recycled.
- ASP.NET limits outbound connections per endpoint to 12 times the CPU count. Raise `ServicePointManager.DefaultConnectionLimit` in `Application_Start` only for a measured need.

## Language version

- Don't set `LangVersion` to `latest`; a language version newer than the target's is unsupported.
- With no `LangVersion` set, .NET Framework projects default to C# 7.3; confirm with `#error version`. That rules out nullable reference types, switch expressions, ranges, `using` declarations, file-scoped namespaces, records, `init` and `required`. The framework also lacks `ArgumentNullException.ThrowIfNull`, `Task.WaitAsync` and `IAsyncEnumerable`.

## Configuration and logging

Use what the project uses (`appSettings`, its logging library). Don't introduce `IOptions` or `ILogger`.
