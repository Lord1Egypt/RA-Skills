---
name: dotnet-conventions
description: >-
    Writes new C# and .NET code to current best practice for the project's target framework while
    leaving existing code untouched: neighbours set structure and naming, never quality. Use this
    skill whenever the user says "fix this C# bug", "fix this .NET issue", "add an endpoint", "add
    a service", "add a repository", "review this C# diff", "review my .cs changes", or mentions
    "EF Core migration", "async", "dependency injection" or a background worker in a .NET project,
    even if they don't explicitly say "conventions". Not for creating a new solution from scratch
    (that is dotnet-onion-api).
---

# .NET Conventions

New code follows current best practice for the project's target framework, taken from Microsoft's own guidance. Existing code sets the structure (layering, naming, folders, data-access technology) and stays as it is. For a new solution or project from scratch, use `dotnet-onion-api` if installed; otherwise these rules still apply to the code you write.

## Workflow

1. **Read the stack from files and state it in one line**: the `.csproj` target (`net472` or `net48` is .NET Framework, `net6.0` or later is modern .NET), `LangVersion`, the data-access path, whether dependencies are injected, whether neighbours are sync or async, and whether a test project exists. Anything you didn't read from a file is "assumed", not "detected".
2. **Stay within the target.** Don't raise `TargetFramework` or `LangVersion`, add a package, or switch a library (serializer, ORM, test framework).
3. **Read the reference for each area the change touches:**

   | Reference | Covers |
   |---|---|
   | [async-and-cancellation](references/async-and-cancellation.md) | I/O, blocking, `CancellationToken`, `ConfigureAwait` |
   | [errors](references/errors.md) | Catch, throw, rethrow, logging exceptions |
   | [di-and-settings](references/di-and-settings.md) | Injection, lifetimes, options, hosted services |
   | [data-and-http](references/data-and-http.md) | Data path, EF Core, SQL, `HttpClient`, serialization |
   | [aspnet-request-scope](references/aspnet-request-scope.md) | `HttpContext`, request bodies, large results |
   | [security](references/security.md) | Authorization, input, secrets |
   | [style-and-layout](references/style-and-layout.md) | Names, files, folders, syntax, comments |
   | [dotnet-framework](references/dotnet-framework.md) | Also read this for any `net4x` target |

4. **Match the neighbours' structure and naming, not their quality.** If the method beside yours swallows exceptions or blocks on I/O, yours doesn't, and the report flags the old one.
5. **Leave existing code alone.** When new code needs a better form of an existing method, add a sibling: `GetAsync(id, ct)` beside `Get`, with `Get` and its callers unchanged. The one permitted edit is an optional `CancellationToken ct = default` parameter on an existing async method that the new code calls. If best practice can't be reached without editing existing code, follow the neighbour for that one point and record it under `Deviations`.

   This limits quality improvements, not the task: when the user asks for a bug fix or a change to a method, edit that method and nothing around it.
6. **Add no public surface the task didn't name**: no extra endpoint, controller or public interface.

## Verify

Audit the lines you added, fix each real hit and rerun. Run this inside the repository:

```bash
bash <this skill's directory>/scripts/audit.sh
```

It covers modified and new untracked `.cs` files. It lists added `catch` blocks, blocking calls, `async void`, and async methods with no `CancellationToken` (test code is ignored for that last check). For an SDK-style project targeting `net5.0` or later it also builds with analyzers on and reports `CA1849` (blocking in async), `CA2016` (token not forwarded), `CA1031` (general catch), `CA2200` (`throw ex`) and `CA2000` (not disposed) on added lines. It says why it skipped a project.

It exits 1 when there is anything to check, not only when something is wrong. Every added `catch` is listed, including correct ones; each must log or rethrow. A missing token is expected on .NET Framework and a defect on modern .NET.

Then build and run the tests, and quote the summary line. A project you can't build here is `not built`, never `passed`.

## Tests

If a test project exists, add tests for the new behavior in its framework and style, with no new package. Assert computed values on the happy path and cover the not-found or failure path.

Run unit tests only; a test that needs a database or external service runs only when the user asks. Exclude those with the filter for the project's tag:

| Framework | Tag | Filter |
|---|---|---|
| xUnit | `[Trait("Category", "Integration")]` | `--filter "Category!=Integration"` |
| NUnit | `[Category("Integration")]` | `--filter "TestCategory!=Integration"` |
| MSTest | `[TestCategory("Integration")]` | `--filter "TestCategory!=Integration"` |

Compare the `Passed` total with the number of non-integration tests in the source. A larger total can mean an integration test ran; say so.

## Report

All five slots are required. Write `none` for an empty one.

```
Stack: <what you read, from which file>
Changed: <files, including each sibling or optional parameter you added>
Verified: <command + quoted summary line + names of new tests, or "not built: <why>">
Deviations: <each place the new code is not best practice, and why>
Flagged, not changed: <one line per defect you saw in existing code and left alone>
```
