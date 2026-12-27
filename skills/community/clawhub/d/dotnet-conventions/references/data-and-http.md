# Data access and HTTP

Sources: EF Core efficient querying; ASP.NET Core best practices; HttpClient guidelines; rule CA2100.

## Choosing the data path

- If the project already references Entity Framework (Core or EF6) and the query is simple, use EF with LINQ: a filter, a sort, a projection, a page, or a join of a few tables. Don't add a stored procedure or raw SQL for it.
- A stored procedure is right when the task names one, or when the query isn't simple: several statements, temp tables, heavy aggregation, bulk work, or set-based logic that LINQ translates badly.
- A project with no EF reference keeps its own path (ADO.NET, procedures, Dapper). Adding EF is a package change.
- Leave existing procedure calls as they are.
- When a task names a procedure for data that a simple EF query would return, say which path you chose and why under `Deviations`.

## EF Core

- Use the async APIs, and filter, sort, aggregate, project and page in the database. Use keyset paging for deep pages.
- Read-only queries use `AsNoTracking()`. It skips identity resolution, so a row referenced twice comes back as two instances.
- Load related data with `Include` or a projection, not lazy loading or a query in a loop. Use `AsSplitQuery()` when including several collections, to avoid a cartesian explosion.
- Raw SQL is a last resort. Interpolated `FromSql` and `ExecuteSql` are parameterized; `FromSqlRaw` with a concatenated string is not.
- `EndsWith`, or an expression over a column, can't use an ordinary index.
- Add compiled queries or `DbContext` pooling only after measuring.

## ADO.NET

- Use parameterized commands or procedures, and never build command text from input. CA2100 can miss this, so check by eye.
- Dispose connections, commands and readers with `using`, and use the async variants on modern .NET.

## HttpClient

- Never create one per request: sockets stay in `TIME_WAIT` and can run out.
- On modern .NET use `IHttpClientFactory`, preferably a typed client, or one long-lived client with `SocketsHttpHandler.PooledConnectionLifetime` set so DNS changes are picked up. For .NET Framework see [dotnet-framework.md](dotnet-framework.md).
- Avoid the factory when the code needs cookies, because pooled handlers share a `CookieContainer`.
- Pass `ct`, set a timeout, and use the project's existing resilience approach. Don't add a package for retries.

## Serialization

Keep the serializer the project uses. If it supports only sync reads, buffer the data asynchronously first.
