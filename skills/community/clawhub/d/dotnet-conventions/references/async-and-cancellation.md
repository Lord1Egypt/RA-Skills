# Async and cancellation

Sources: ASP.NET Core best practices; async guidance (David Fowler); code-analysis rules CA1849, CA2016, CA2007. For `net4x`, [dotnet-framework.md](dotnet-framework.md) sets the async policy.

- New code that does I/O is async along the whole new call path, even when the neighbours are sync. If the layer below has only a sync method, add an async sibling.
- Every new async method that does I/O takes `CancellationToken ct` last and forwards it to every call that accepts one (CA2016). Controller actions take `ct` too; it binds to request abort.
- If an existing async method on your call path takes no token, add `CancellationToken ct = default` to it and list it under `Changed`. Touch only the methods your code calls.
- No `.Result`, `.Wait()` or `.GetAwaiter().GetResult()` (CA1849), no `async void` outside event handlers, and no `Task.Run` to make a sync API look async.
- For a timeout, use a linked `CancellationTokenSource` with `CancelAfter`, or `Task.WaitAsync(timeout, ct)` on .NET 6 or later.
- Catch `OperationCanceledException`, not `TaskCanceledException`, which is only one of its subclasses.
- Create a `TaskCompletionSource` with `TaskCreationOptions.RunContinuationsAsynchronously`.
- Avoid fire-and-forget. Where it can't be avoided, discard explicitly (`_ =`), copy the values it needs first and handle its exceptions. Long work belongs in a hosted service.
- Use `ValueTask` only after measuring.

## ConfigureAwait

ASP.NET Core application code has no synchronization context, so use a plain `await` and leave CA2007 off. Library code that can run anywhere uses `ConfigureAwait(false)`.
