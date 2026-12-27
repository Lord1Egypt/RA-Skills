# Patterns to keep out of generated code

Each of these came from legacy codebases this layout replaces.

## Data access

| Don't generate | Why | Generate instead |
|---|---|---|
| Stored procedures as the main data path, behind an ADO.NET wrapper | Business logic hides in the database, untyped and untestable | EF Core and LINQ. Use `FromSqlInterpolated` or `ExecuteSqlInterpolated` only for a measured hotspot or an existing procedure |
| `dynamic` or `ExpandoObject` mapped to SQL parameters | Fails at runtime and truncates silently | Typed request records |
| Reflection mappers from `DataRow` to objects | Slow, ignore nullability and swallow conversion errors | EF materialization, or a LINQ `Select` into a DTO |
| EF6 (`EntityFramework` 6.x) | Maintenance mode | EF Core with `Microsoft.EntityFrameworkCore.SqlServer` |
| EF, Dapper and ADO.NET side by side | Three connection stories and three ways to fail | EF Core. Dapper only as an escape hatch for a read-heavy query that needs it |

## Tenancy and user context

| Don't generate | Why | Generate instead |
|---|---|---|
| A base service with a settable `User` property | Any caller can overwrite it, and a wrong lifetime leaks it across requests | A scoped `IUserContext` with no setters |
| Repository folders per tenant | Duplicates code and needs per-tenant registration | One repository, with an `ITenantStrategy` port or an EF query filter on the tenant ID |
| A default tenant assigned before the claims are read | Broken or anonymous requests reach a real tenant's data | Reject a request with no tenant. Branch explicitly for a public path |

## Hosting and registration

| Don't generate | Why | Generate instead |
|---|---|---|
| A console app polling in `while (true)` | No graceful shutdown, scopes or host logging | `BackgroundService` with `stoppingToken` in every await |
| `GetService<Listener>()` in `Program.cs` to start a loop from a constructor | Forget the call and the listener is silently dead | `AddHostedService<T>()` |
| One scan that registers every class as scoped | Azure clients and other singletons get the wrong lifetime | Scrutor scans filtered by name suffix, with singletons registered explicitly |
| Settings bound with `Get<AppSettings>()` into a singleton | Skips validation and reload | `AddOptions<AppSettings>().Bind(...).ValidateDataAnnotations().ValidateOnStart()`, consumed as `IOptions<T>` or `IOptionsSnapshot<T>` |

## API and code

| Don't generate | Why | Generate instead |
|---|---|---|
| An empty `catch`, or one that returns `-1` | Failures look like success | Let it reach the exception middleware, or catch the specific type and handle it |
| Newtonsoft.Json with PascalCase output | JavaScript clients expect camelCase | System.Text.Json defaults. Add Newtonsoft only when a dependency needs it |
| Async methods without a `CancellationToken` | Work continues after the client disconnects | `CancellationToken ct = default` last, forwarded to every awaited call |
| A controller that inherits `ControllerBase` to escape `[Authorize]` | Loses every other shared behavior too | `BaseController`, with `[AllowAnonymous]` on the action |
| Commented-out code | It goes stale | Delete it; git has the history |
