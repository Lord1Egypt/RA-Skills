---
name: dotnet-onion-api
description: >-
    Scaffold a new .NET solution (Web API + Worker microservices) using ONION architecture and
    EF Core, codifying battle-tested layered patterns and explicitly avoiding the common pitfalls
    of legacy stored-procedure-centric codebases. Use this skill whenever the user asks to
    "create a new dotnet project", "scaffold a .NET API", "new C# solution", "add a worker
    microservice", "add a feature end-to-end", or mentions "ONION", "Clean Architecture", "Onion
    Architecture", or "the layered .NET patterns I like". Three modes: full solution scaffold,
    add a feature slice through all layers, add a BackgroundService worker microservice. Not for
    migrating a legacy codebase to this layout.
---

# .NET ONION API Scaffolder

Generate a .NET solution in the author's layered style: Domain, Application, Infrastructure and Api projects with dependencies pointing inward, EF Core for data, and `BackgroundService` workers.

| Mode | For | Output |
|------|-----|--------|
| `scaffold-solution` | A new solution or an empty directory | The full tree in [`references/solution-layout.md`](references/solution-layout.md), built and tested |
| `add-feature` | "add `<Entity>` end-to-end" | Entity, EF configuration, repository port and adapter, service, DTOs, controller, mapping profile, unit test |
| `add-worker` | "add a microservice for queue X" | A `Workers.<Name>` project that consumes the queue and shuts down gracefully |

If it is unclear whether the user wants a new solution or an addition to an existing one, ask once.

What to keep out of generated code, with reasons, is in [`references/anti-patterns.md`](references/anti-patterns.md).

## Step 1 — Resolve the target framework and versions

Run `dotnet --list-sdks` and use the highest installed LTS. If you aren't sure which releases are LTS, read `https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core`.

Resolve each package to the latest stable version for that framework with `dotnet package search <PackageId> --take 1` or `https://api.nuget.org/v3-flatcontainer/<package-id-lowercase>/index.json` (the last entry that isn't a preview). Never write a version from memory or a wildcard. Quote the framework and versions to the user before writing files, so they can object.

The resolved versions decide the API shape. Where a template and the installed package disagree, the package wins; read its surface under `~/.nuget/packages/` when unsure. Known drift:

- **EF Core 7+**: check constraints go through `ToTable(t => t.HasCheckConstraint(...))`.
- **Host builder**: use `Host.CreateApplicationBuilder`, not `CreateDefaultBuilder` callbacks.
- **OpenAPI**: from .NET 9 the project templates use `Microsoft.AspNetCore.OpenApi` (`AddOpenApi()`, `MapOpenApi()`) instead of Swashbuckle. The templates here show Swashbuckle. Wire one, and reference only that package.
- **AutoMapper 13+** registers itself; there is no separate dependency-injection package. **xUnit v3** ships as `xunit.v3` with different runner wiring.
- **Licenses**: AutoMapper 15+ and FluentAssertions 8+ are no longer under MIT or Apache terms, and commercial use can need a paid license. Say so when you quote the versions; the earlier majors (14 and 7) are the permissive alternative.
- **Solution file**: the .NET 10 SDK creates `.slnx` by default. Use the file it produced in the commands below.

## Step 2 — Gather inputs

Ask in one batch, skipping what the user already gave.

For `scaffold-solution`: the solution name (for example `Acme.Billing`, also the root namespace); a first entity, if any; authentication (JWT with HS256, JWT with RS256/JWKS, or none yet); worker names, if any. Serilog with OpenTelemetry, a Dockerfile, GitHub Actions and Testcontainers integration tests are added only on request.

For `add-feature`: the entity name, its properties (name, C# type, nullability), and whether it needs full CRUD or specific endpoints. For `add-worker`: the worker name, the trigger (Azure Storage Queue, Service Bus or timer) and the message type.

## Step 3 — Generate

Write `.csproj` and `.cs` files from the templates and replace `{{Solution}}`, `{{Feature}}`, `{{Worker}}` and `{{TFM}}`. Use `dotnet new` only for the solution file, because its project templates bring a different layout. If one runs anyway, the SDK wins on formats it owns and this layout wins on the rest; list each deviation in the report.

| Template | Covers |
|----------|--------|
| [`csproj-files.md`](references/templates/csproj-files.md) | Every project file and `Directory.Build.props` |
| [`program-cs.md`](references/templates/program-cs.md) | `Program.cs` and its extension methods |
| [`base-controller.cs.md`](references/templates/base-controller.cs.md) | `BaseController`, `IUserContext`, `UserContext`, error models |
| [`exception-middleware.cs.md`](references/templates/exception-middleware.cs.md) | Exception middleware and application exceptions |
| [`dbcontext.cs.md`](references/templates/dbcontext.cs.md) | `AppDbContext`, `IUnitOfWork`, registration, migration commands |
| [`appsettings.md`](references/templates/appsettings.md) | Settings files, options binding, secrets |
| [`feature-slice.md`](references/templates/feature-slice.md) | One entity through every layer |
| [`worker-program.cs.md`](references/templates/worker-program.cs.md) | Worker host, Service Bus and Storage Queue consumers |

Conventions:

- Controllers inherit `BaseController`, which carries `[Authorize]`, and return DTOs. A public endpoint puts `[AllowAnonymous]` on the action.
- Services take `IUserContext` through the constructor and hold no mutable user state. They orchestrate and don't reference EF.
- `Program.cs` only calls extension methods and stays under about 50 lines.
- Scrutor registers repositories and services as scoped by name suffix. Azure clients and other long-lived objects are registered explicitly as singletons.
- Settings bind through `AddOptions<T>()` with validation on start. JWT settings, validation errors and exceptions each have one place, shown in the templates.
- Every async method takes a `CancellationToken` as its last parameter and forwards it.
- Entities have a private parameterless constructor for EF, a public constructor that enforces invariants, and behavior methods.
- Multi-tenancy, when the user needs it, is a scoped tenant context and EF query filters.
- Leave out MediatR, CQRS, MassTransit, Polly, `Result<T>`, FluentValidation and domain events unless the user asks.
- Comments are rare: a framework bug with its link, or an invariant the names don't show. No XML doc comments on internal members.

### `scaffold-solution`

1. The solution file, `Directory.Build.props`, `global.json`, `.editorconfig` and `.gitignore`.
2. Domain, Application, Infrastructure and Api, in that order.
3. Checkpoint: `dotnet sln add` these four and `dotnet build`, so an error stays in the core projects before workers and tests exist.
4. Each worker, then the unit test project, then integration tests if requested. Add them to the solution.
5. A requested first entity, using the mode below.

### `add-feature`

1. Domain: `Domain/<Feature>s/<Feature>.cs`.
2. Application, in `Application/<Feature>s/`: `I<Feature>Repository`, `I<Feature>Service` and its implementation, `Dtos/`, and `Mapping/<Feature>Profile.cs`.
3. Infrastructure: `EntityConfigurations/<Feature>Configuration.cs`, `Repositories/<Feature>Repository.cs`, and the `DbSet` on `AppDbContext`.
4. Api: `Controllers/<Feature>sController.cs`.
5. Tests: `<Feature>ServiceTests.cs` with xUnit and NSubstitute, covering the happy path and one validation or edge case.

### `add-worker`

1. Create `src/<Solution>.Workers.<Worker>/` with the project file, `Program.cs`, `Worker.cs` and the settings files.
2. Reference Application and Infrastructure, never Api.
3. Drive the loop with `stoppingToken`: the Service Bus processor, or `ReceiveMessagesAsync` inside `while (!stoppingToken.IsCancellationRequested)` for a Storage Queue.
4. Add it to the solution.

## Step 4 — Verify and report

Grep the generated tree first. Every command must return nothing, apart from the exception noted; fix a hit and re-run it.

```bash
grep -rn "Thread.Sleep\|while (true)" src/                        # polling-loop workers
grep -rnE "catch\s*(\(\s*Exception[^)]*\))?\s*\{\s*\}" src/       # swallowed exceptions
grep -rn "ExpandoObject\|DataRow\|SqlDataAdapter" src/            # sproc-era / reflection data access
grep -rn "GetService<" src/*/Program.cs                           # hosted services booted by hand
grep -rn "Newtonsoft" src/                                        # unless a dependency demanded it
grep -rln "public async Task" src/ | xargs grep -Ln "CancellationToken"   # async surface with no ct; ExceptionHandlerMiddleware.cs is expected
grep -rn "System.Data.Entity\|\"EntityFramework\"" src/           # EF6 leaking into an EF Core solution
grep -rn "CreateDefaultBuilder" src/                               # mixed host-builder idioms
grep -rn "/// <summary>" src/                                      # XML doc blocks on internal members
```

Check the dependency rule with `grep "ProjectReference" src/*/*.csproj`: Domain has none, Application references only Domain, and Api and Workers don't reference each other.

Then run `dotnet build` and `dotnet test` from the solution root. A scaffold that hasn't compiled is not delivered. Paste the lines that prove it (`Build succeeded.`, `0 Error(s)`, the `Passed!` summary). If something is red, say exactly what.

When a command fails, fix the first error (later ones usually cascade), change one thing and retry. If the same step fails twice, stop and show the user the error verbatim, because more files on a broken base make it harder to diagnose. `NETSDK1045` means the target framework is newer than the installed SDK: pick the highest installed LTS, and don't install an SDK unless asked.

Don't run `dotnet ef migrations add` or `dotnet ef database update` unless the user confirmed a reachable database. Give the migration command as a next step.

Report the solution path, projects, framework, package versions, proof lines, deviations and next steps, including `dotnet ef migrations add Initial -p src/<Solution>.Infrastructure -s src/<Solution>.Api`.
