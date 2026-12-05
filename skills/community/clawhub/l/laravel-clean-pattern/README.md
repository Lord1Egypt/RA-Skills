# 🚀 Clawhub Laravel Clean Pattern Master Skill

<p align="center">
  <img src="assets/logo.svg" width="220" alt="Laravel Clean Pattern Logo" />
</p>

<p align="center">
  <b>The gold standard for production-grade Laravel APIs and Clean Architecture.</b><br />
  Built with SOLID Principles, Design Patterns, Repository Pattern, Centralized API Responses, Scoped Caching, Zero N+1 Queries, and Hardened Auth.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-2.9.0-blue?style=for-the-badge" alt="Version" />
  <img src="https://img.shields.io/badge/Laravel-12.x-FF2D20?style=for-the-badge&logo=laravel&logoColor=white" alt="Laravel" />
  <img src="https://img.shields.io/badge/PHP-8.3+-777BB4?style=for-the-badge&logo=php&logoColor=white" alt="PHP" />
  <img src="https://img.shields.io/badge/Architecture-SOLID%20%2B%20Patterns-green?style=for-the-badge" alt="SOLID + Design Patterns" />
</p>

<p align="center">
  <a href="https://clawhub.ai/yahongie2014/laravel-clean-pattern">
    <b>Visit Repository on Clawhub.ai</b>
  </a>
</p>

---

## 🌟 Overview

The **Laravel Clean Pattern Master Skill** is a single, **project-agnostic Antigravity Plugin & Master Skill** for bootstrapping **any new Laravel project** (SaaS, E-Commerce, Marketplace, Booking, Fintech, Mobile/SPA API) or refactoring existing backends. It enforces SOLID principles, Design Patterns, strict separation of concerns, zero N+1 queries, full EN/AR localization, Day-1 security hardening, middleware & AES-256-GCM response encryption, and Postman API collections — backed by copy-paste blueprints and executable audit scripts.

## 🏗️ Core Architecture (5-Layer Clean Pattern)

Every backend feature follows a strict, predictable **5-Layer Clean Pattern**:

1.  **`FormRequest` (Gatekeeper)**: Input normalization (`prepareForValidation`), `Rule::enum` validation, and authenticated user resolution.
2.  **`Controller` (Orchestrator)**: Thin HTTP layer — zero Eloquent queries, zero `DB::transaction`, zero raw `response()->json()`.
3.  **`RepositoryInterface` + `Repository` (Persistence)**: All Eloquent queries, `DB::transaction` + `lockForUpdate`, `with()` / `withCount()` eager loading, bound in `AppServiceProvider`.
4.  **`Service` (Reusable Domain Logic)**: Single-responsibility DI services (`scoped` for per-request memoization, Cache + DB fallback, cross-cutting notifications).
5.  **`ApiResource` + `ApiResponse` (Contract)**: Strict typed JSON shaping (`whenLoaded()`), masked private fields, and unified `{ success, message, data }` envelopes.

## 🚀 Key Features

-   **🧩 Plug-and-Play Insert/Eject Modules**: Every domain (`Auth`, `Users`, `Catalog`, `Orders`, `Billing`) lives in its own self-contained `app/Modules/<ModuleName>/` with clean Repository Pattern, auto-discovery (`ModuleRegistryProvider`), Null Object fallbacks, and zero cross-module model leaks — drop in to insert, remove/disable to eject cleanly.
-   **🧭 SOLID Principles & Design Patterns**: Enforces SRP, OCP, LSP, ISP, and DIP with pragmatic Laravel implementations of **Repository**, **Strategy**, **Decorator**, **Pipeline**, **Action**, **Factory/DTO**, **Value Object**, and **Observer/Events**.
-   **🧱 Strict Repository Pattern**: Interface + implementation split with automated controller auditing (`audit-controllers.cjs`).
-   **📦 Centralized API Responses**: Single `App\Support\ApiResponse` & base `Controller` helpers with zero raw `response()->json()` calls (`audit-responses.cjs`).
-   **⚡ Zero N+1 Queries**: `Model::preventLazyLoading`, `with()` / `withCount()`, batched `Cache::many()`, and request-scoped memoization (`$this->app->scoped`).
-   **🏷️ Typed Backed Enums**: PHP 8.1+ Enums with `label()`, `options()`, `fromCode()`, and live API rate delegation with static fallback.
-   **🛡️ Auth & Project Security Hardening**: Day-1 security bootstrap checklist (secrets, `$fillable`, SQLi/IDOR/SSRF prevention, CORS & cookie hardening, upload validation, `composer audit`), cross-identifier lockouts (`user_id` + `phone` + `email`), CAPTCHA escalation, and layered IP + phone rate limiting.
-   **🔐 Multi-Language, Security Headers & Encrypted Responses**: Global middleware stack (`SetAppLocale` → `SecurityHeaders` → `EncryptBrowserResponses`) with deterministic EN/AR locale negotiation, conditional HSTS, and opt-in **AES-256-GCM** encrypted JSON responses (`BrowserResponseCrypto`).
-   **📮 Postman Collection Automation**: Standard Postman v2.1.0 collection generation & maintenance for every API project with `base_url`, `api_prefix`, `token`, `locale` variables and auto-token login scripts.
-   **📡 Events & Real-Time Broadcasting**: `ShouldBroadcastNow`, `PrivateChannel` auth, minimal payloads, and non-blocking `Model::saved` queued jobs.
-   **📦 First-Party Local Composer Packages**: Migrating dependencies into `packages/<vendor>/<name>` with PSR-4 autoloading and Laravel auto-discovery.

## 📁 Directory Structure

```text
Laravel-Clean-Pattern/
├── assets/
│   └── logo.svg                                    # Brand logo
├── plugin.json                                     # Native Antigravity plugin manifest
├── SKILL.md                                        # Root Master Skill (Clawhub / standalone)
├── README.md                                       # Documentation & quickstart
├── rules/
│   └── AGENTS.md                                   # Consolidated clean-architecture rules
└── skills/
    └── laravel-clean-pattern/                      # Single Self-Contained Master Skill
        ├── SKILL.md                                # Complete merged skill guide & workflow
        ├── examples/
        │   ├── ModuleServiceProviderTemplate.php
        │   ├── StrategyAndDecoratorTemplate.php
        │   ├── MiddlewareSecurityLocaleCrypto.php
        │   ├── postman_collection.template.json
        │   ├── RepositoryTemplate.php
        │   ├── ApiResponse.php
        │   └── ScopedSnapshotService.php
        └── scripts/
            ├── audit-controllers.cjs
            ├── audit-responses.cjs
            └── audit-translations.cjs
```

## ⚙️ Installation & Verification

### Install via Clawhub CLI (Recommended)

```bash
bun clawdhub install laravel-clean-pattern
```

Or with npm / npx:

```bash
npx clawdhub install laravel-clean-pattern
```

### Manual Antigravity Plugin Install

```bash
# Workspace-scoped (shared via Git)
cp -r Laravel-Clean-Pattern .agents/plugins/laravel-clean-pattern

# Global (macOS / Linux)
cp -r Laravel-Clean-Pattern ~/.gemini/config/plugins/laravel-clean-pattern
```

```powershell
# Global (Windows PowerShell)
Copy-Item -Recurse -Force Laravel-Clean-Pattern "$env:USERPROFILE\.gemini\config\plugins\laravel-clean-pattern"
```

### Run Automated Architecture Audits

```bash
# Verify 0 raw response()->json() calls in controllers & services
node Laravel-Clean-Pattern/skills/laravel-clean-pattern/scripts/audit-responses.cjs .

# Verify thin controllers (0 direct DB/Eloquent queries)
node Laravel-Clean-Pattern/skills/laravel-clean-pattern/scripts/audit-controllers.cjs app/Http/Controllers

# Verify 100% EN/AR translation key & placeholder parity
node Laravel-Clean-Pattern/skills/laravel-clean-pattern/scripts/audit-translations.cjs . en,ar
```

## 🔗 Documentation

- **Master Skill Guide (Clawhub Root)**: [SKILL.md](./SKILL.md)
- **Plugin Skill Guide (Antigravity)**: [skills/laravel-clean-pattern/SKILL.md](./skills/laravel-clean-pattern/SKILL.md)
- **Plugin Manifest**: [plugin.json](./plugin.json)
- **Consolidated Architecture Rules**: [rules/AGENTS.md](./rules/AGENTS.md)
- **Companion Mobile Skill**: [clawhub.ai/yahongie2014/react-native-clean-pattern](https://clawhub.ai/yahongie2014/react-native-clean-pattern)

---

## 👨‍💻 Author

**yahongie2014 (coder79)**
- **Clawhub**: [@yahongie2014](https://clawhub.ai/yahongie2014/laravel-clean-pattern)
- **GitHub**: [yahongie2014](https://github.com/yahongie2014)
- **Website**: [coder79.me](https://coder79.me)

---
*Generated by Antigravity · Laravel Clean Pattern Plugin v2.9.0*
