# Custom Router Modules, Upgrades & Kubernetes Operations

## 1. Custom Go Modules & Retiring Forks
- Prefer native Cosmo Router YAML config first; drop fork patches whenever an upstream router release adds native support (e.g., response header expressions).
- When writing a custom Go module:
  - Pin Go toolchain and OpenTelemetry packages to match the target Cosmo Router release's `go.mod`.
  - Instrument outbound HTTP calls using `ctx.Request().Context()` and W3C trace propagation.
  - Hook `RouterOnRequest` (not post-planning middleware) if you must inspect planning/validation errors.

## 2. Kubernetes Readiness, Timeouts & Air-Gapped Fallback
- Align Kubernetes liveness/readiness probe timeouts with router `shutdown_delay` and control-plane startup timeouts so slow initial config fetches do not trigger CrashLoopBackOff.
- For air-gapped or high-availability clusters, publish verified static execution configs (with real control-plane subgraph IDs) as a startup fallback.
