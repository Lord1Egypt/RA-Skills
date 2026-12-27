# Dependency injection and settings

Sources: Dependency injection guidelines; ASP.NET Core best practices.

## Injection and lifetimes

- Use constructor injection: no `new` of a service you can inject, no `GetService` to fetch a dependency, no static access. Don't call `BuildServiceProvider` while registering; use the overload that hands you the `IServiceProvider`.
- Default to transient. Scoped is for a request or unit of work, such as a `DbContext`. Singleton is for expensive or shared state, and must be thread-safe.
- A singleton must not hold a scoped service. Scope validation in development catches this.
- The container disposes what it creates, so don't dispose an injected service. An instance you create and register yourself (`AddSingleton(new X())`) is yours to dispose.
- Don't register an `IDisposable` as transient, or resolve scoped or transient disposables from the root provider: they live until the application ends. Use a factory or a scope.
- Factories can't be async, and blocking inside one can deadlock. Resolve synchronously, then call an async method.

## Settings

- Use an options class with `AddOptions<T>().Bind(section).ValidateDataAnnotations().ValidateOnStart()`, injected as `IOptions<T>`, or `IOptionsMonitor<T>` when values reload. Services don't read `IConfiguration` directly.
- Put no URL, interval or key in code, including as a fallback for a missing setting. `configuration["Job:ApiUrl"] ?? "https://api.example.invalid/latest"` hides a broken deployment; validation on start reports it.

## Hosted services

- Derive from `BackgroundService` and register with `AddHostedService<T>()`.
- A hosted service is a singleton. Create a scope per unit of work with `IServiceScopeFactory.CreateAsyncScope()`.
- Loop on `stoppingToken`, and handle a failed iteration as shown in [errors.md](errors.md#worker-loop).
