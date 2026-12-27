# Errors

Sources: Best practices for exceptions; .NET coding conventions; rules CA1031, CA2200, CA2201, CA1510 to CA1513, CA2219, CA2254.

## Catch and rethrow

- Catch only what you can handle, by specific type. Otherwise let the caller see it.
- Never turn every failure into null, a default or an empty list: a database outage then looks like "not found". Returning null for an expected not-found is fine.
- A general `catch (Exception)` needs an exception filter, or a rethrow as its last statement (CA1031).
- Read the body of an existing method before calling it. If it swallows exceptions, call the layer below it and flag it.
- Rethrow with `throw;`, not `throw ex;`, which resets the stack trace (CA2200). Outside a catch block use `ExceptionDispatchInfo.Capture(ex).Throw()`. When wrapping, keep the original as the inner exception.

## Throw

- Prefer predefined types, but not the reserved ones such as `NullReferenceException` or `IndexOutOfRangeException` (CA2201). Add a custom exception only when none fits.
- Use `ArgumentNullException.ThrowIfNull` and the related helpers where the target has them (CA1510 to CA1513).
- In a method that returns a task, validate arguments before the async part, so the exception is thrown at the call.
- Don't throw from `finally` (CA2219), `Equals`, `GetHashCode`, `ToString` or a static constructor.

## Logging

Pass the exception object and a message template: `_logger.LogError(ex, "Refresh of {Source} failed", source)`. An interpolated template loses the structured values (CA2254).

## Worker loop

Log a failed iteration and let shutdown through. Without the filter, shutdown is logged as an error and swallowed.

```csharp
catch (Exception ex) when (ex is not OperationCanceledException)
{
    _logger.LogWarning(ex, "Refresh failed; keeping the previous value");
}
```
