# Laravel Clean Architecture Rules (Agent Instructions)

You MUST enforce these architectural rules—grounded in **SOLID principles** and **Design Patterns**—on every Laravel feature, refactor, or bug fix. For detailed step-by-step blueprints and audit scripts, activate the **`laravel-clean-pattern`** skill (`skills/laravel-clean-pattern/SKILL.md`).

---

## 1. Plug-and-Play Modular Architecture (Insert / Eject) & SOLID Design Patterns
- **MUST (Modular Monolith)** when starting a new project, split every business domain into a self-contained, plug-and-play module under `app/Modules/<ModuleName>/` (`Providers`, `Config`, `Routes`, `Http/{Controllers,Requests,Resources}`, `Actions`, `Data`, `Enums`, `Events`, `Listeners`, `Models`, `Policies`, `Repositories/{Contracts,*}`, `Services`, `Database/{Migrations,Factories}`, `Lang/{en,ar}`) and keep only cross-cutting infrastructure in `app/Shared/`.
- **MUST (Insertable / Ejectable)** auto-discover modules via a single `App\Shared\Providers\ModuleRegistryProvider` (with `config/modules.php` toggles) so dropping a folder into `app/Modules/` inserts it and deleting/disabling it cleanly ejects it with **zero** global route, migration, translation, or DI container edits.
- **MUST** keep every module's Clean Repository Pattern self-contained: bind `*RepositoryInterface` → `*Repository`, load `Routes/api.php`, `Database/Migrations`, `Lang/{en,ar}`, `Config`, `Policies`, and `Event::listen` exclusively inside `<ModuleName>ServiceProvider`.
- **NEVER** query another module's Eloquent `Model` directly or couple ejectable modules with hard DB foreign keys; communicate across modules strictly via `app/Shared/Contracts/*Interface` (with a **Null Object** fallback when ejected) or Domain Events + module-local queued `Listener`s.
- **MUST (SRP)** give every class one clear reason to change: `FormRequest` (validation/normalization), `Controller` (HTTP orchestration), `Repository` (persistence), `Service` / `Action` (domain workflow), `JsonResource` (serialization). Never create "God" controllers, models, or services.
- **MUST (OCP)** extend varying behaviors (payment gateways, pricing tiers, notification channels, exporters, filter pipelines) via contracts + **Strategy**, **Decorator**, or Laravel **`Pipeline`** bindings instead of growing `if/elseif` or `switch` chains.
- **MUST (LSP)** ensure every interface implementation honors parameter types, return types, nullability, and exceptions; **NEVER** branch on concrete types with `instanceof` or throw "not supported" stubs.
- **MUST (ISP)** prefer small, focused interfaces (e.g., splitting read vs. write contracts when consumers only read) over bloated multi-domain interfaces.
- **MUST (DIP)** depend on abstractions (`Contracts\*Interface`) injected via `private readonly` constructor promotion and bound in `AppServiceProvider::register()`; **NEVER** instantiate repositories/SDKs with `new` or abuse Service Locator (`app(...)`) inside domain logic.
- **MUST** use immutable `final readonly` **DTOs** / **Value Objects** (e.g., `Money`, `NormalizedPhone`) and single-use **`app/Actions/*Action.php`** classes when coordinating multiple repositories, avoiding primitive obsession and untyped array passing.

## 2. Controllers & Repository Pattern
- **MUST** keep controllers thin: resolve the authenticated user, accept a validated `FormRequest`, delegate to an injected `*RepositoryInterface` or `*Service`, and return a standardized `Controller` JSON helper.
- **NEVER** call `Model::query()`, `Model::where()`, `Model::find()`, `Model::create()`, `DB::transaction()`, or `Schema::hasTable()` inside any controller.
- **MUST** split every persistence domain into `app/Repositories/Contracts/<Domain>RepositoryInterface.php` and `app/Repositories/<Domain>Repository.php`, bound in `AppServiceProvider::register()`.
- **MUST** wrap multi-step state transitions in `DB::transaction(...)` with `->lockForUpdate()` inside the repository to prevent race conditions.

## 3. Centralized API Responses & Full Multi-Language Translation (Default `en` / `ar`)
- **NEVER** call `response()->json(...)` directly in `app/Http/Controllers/**` or `app/Services/**`.
- **MUST** return all JSON responses through `App\Support\ApiResponse` or base `Controller` helpers (`jsonSuccess`, `jsonCreated`, `jsonOk`, `jsonError`, `jsonUnauthorized`, `jsonForbidden`, `jsonNotFound`).
- **NEVER** hardcode user-facing English or Arabic strings in Controllers, Services, FormRequests, API Resources, Backed Enum `label()` methods, Notifications, Mailables, or Exceptions — **MUST** translate every string via `__('messages.<key>', [...])`.
- **MUST** maintain 100% key and placeholder (`:name`, `:count`, `:seconds`) parity across default locales **`en` and `ar`** (`lang/en/messages.php`, `lang/ar/messages.php`, and `lang/ar/validation.php`) whenever adding or editing any message.

## 4. Backed Enums & Value Objects
- **MUST** use PHP 8.1+ Backed Enums (`app/Enums/*.php`) instead of magic status, currency, region, or pricing strings.
- **MUST** provide `label()`, `options()`, and safe `fromCode(?string)` helpers on domain enums, and cast enum columns in Eloquent `casts()`.
- **MUST** prevent circular recursion when an enum delegates to a live service (e.g., `Currency::exchangeRate()` → `ExchangeRateService::rateFor()` → terminal `Currency::defaultRate()`).

## 5. FormRequests & Validation
- **NEVER** call `$request->validate(...)` inline in controllers.
- **MUST** create dedicated `app/Http/Requests/**` classes using array-syntax rules (`Rule::enum(...)`, `confirmed`, `different:current_password`), `prepareForValidation()` normalization, and an `authenticatedUser(): User` helper for bearer-token routes.

## 6. API Resources
- **NEVER** return raw Eloquent models from API endpoints.
- **MUST** shape payloads through `app/Http/Resources/*Resource.php` with explicit scalar casting (`(int)`, `(float)`, `(bool)`), ISO-8601 timestamps, `$this->whenLoaded(...)` / `$this->whenCounted(...)`, and viewer-aware `$this->when($isOwner, ...)` guards for private fields.

## 7. Reusable Services, Scoped Caching & N+1 Prevention
- **MUST** isolate single-responsibility domain logic into constructor-injected `app/Services/*Service.php` classes.
- **MUST** register per-request memoized services with `$this->app->scoped(...)` and provide `flushMemoryCache(bool $syncContainer = true)` on writes.
- **MUST** persist critical external API snapshots to both `Cache` and DB (`app_configs`) so live data survives `cache:clear`, with a cooldown-guarded lazy fetch on first miss outside unit tests.
- **MUST** enforce `Model::preventLazyLoading(! app()->isProduction())`, eager-load relations with explicit columns (`with(['owner:id,name'])`), eager-load counts (`withCount('items as items_count')`), batch cache reads (`Cache::many()`), and chunk bulk writes (`upsert()` / `array_chunk`).

## 8. Events, Real-Time Broadcasting & Queued Hooks
- **MUST** broadcast sensitive user events only on `PrivateChannel('user.' . $id)` authorized in `routes/channels.php`, with explicit `broadcastAs()` and minimal `broadcastWith()` payloads.
- **MUST** wrap non-critical `event(...)` broadcasts in `try/catch` so socket outages never break core HTTP writes.
- **NEVER** perform synchronous external HTTP calls inside `Model::saved` / `Model::created` hooks; guard with `wasRecentlyCreated || wasChanged(...)` + `Cache::add` lock and dispatch a queued `Job`.

## 9. Auth Security Hardening & New-Project Security Bootstrap
- **MUST** track auth/OTP failures across all linked identifiers (`user_id`, normalized `phone`, lowercased `email`) with progressive CAPTCHA escalation and `429` lockouts (`Retry-After`).
- **MUST** layer per-IP and per-normalized-phone `RateLimiter` rules on auth endpoints.
- **MUST** verify `Hash::check($current, $user->password)` on authenticated password changes and never leak account existence on password-reset endpoints.
- **MUST** on every new project: keep `.env` out of Git, set `APP_DEBUG=false` in production, define explicit `$fillable` (never `$guarded = []` on user-mutable models), whitelist sort columns (zero raw SQL interpolation), enforce Policy/ownership checks (prevent IDOR), lock down `config/cors.php` origins (never `*` with credentials), harden session cookies (`secure`, `http_only`, `same_site`, `encrypt`), validate & rename file uploads (`Str::uuid()`), block SSRF to private/metadata IPs, and run `composer audit`.

## 10. Local Composer Packages
- **MUST** place owned extracted packages under `packages/<vendor>/<name>/` with PSR-4 autoloading, `extra.laravel.providers`, and a root `composer.json` `path` repository, removing all legacy vendor references.

## 11. Multi-Language, Security Headers & Encrypted Responses Middleware
- **MUST** register global middleware in `bootstrap/app.php` in order: `trustProxies(at: '*')` → `SetAppLocale` → `SecurityHeaders` → `EncryptBrowserResponses`.
- **MUST** negotiate multi-language locales in `SetAppLocale` via `X-App-Locale` → `?lang=` → `Accept-Language` → default fallback (`en`), strictly whitelisting supported locales before calling `app()->setLocale(...)`.
- **MUST** attach `X-Frame-Options: SAMEORIGIN`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, and `Permissions-Policy` in `SecurityHeaders`, and emit `Strict-Transport-Security` **ONLY when `$request->isSecure()`**.
- **MUST** isolate opt-in response encryption in an injectable `BrowserResponseCrypto` service (`aes-256-gcm`, 32-byte ephemeral key in a TTL-bound `Crypt::encryptString` `X-Transport-Token`, fresh 12-byte IV + 16-byte GCM tag) and preserve headers/cookies while skipping admin, Livewire, Telescope, binary/streamed, `204`, and non-JSON responses.
- **NEVER** treat payload encryption as a substitute for HTTPS/TLS, authentication, or server-side authorization.

## 12. Postman Collection for API Projects
- **MUST** create and maintain a valid Postman Collection v2.1.0 (`postman/<project-slug>.postman_collection.json`) whenever the project exposes API endpoints in `routes/api.php`.
- **MUST** define collection variables (`base_url`, `api_prefix`, `token`, `locale`), collection-level Bearer auth (`noauth` on public routes), `Accept: application/json`, and `X-App-Locale: {{locale}}` headers.
- **MUST** group requests by domain/controller, match `FormRequest` payloads/query params, attach an auto-save `token` test script to Login/Register endpoints, and update the collection whenever any API route or payload contract changes.

---

## Mandatory Verification Before Finishing Any Task
1. Run `php -l` on every modified PHP file.
2. Run controller, response & translation parity audits:
   - `node skills/laravel-clean-pattern/scripts/audit-controllers.cjs app/Http/Controllers`
   - `node skills/laravel-clean-pattern/scripts/audit-responses.cjs .`
   - `node skills/laravel-clean-pattern/scripts/audit-translations.cjs . en,ar`
3. Run targeted PHPUnit tests (`php artisan test`), including `DB::enableQueryLog()` O(1) query checks for N+1-sensitive code.
4. If `routes/api.php` was created or modified, update `postman/<project-slug>.postman_collection.json` and verify it is valid JSON.
