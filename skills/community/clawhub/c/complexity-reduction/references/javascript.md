# JavaScript & TypeScript Complexity Reference

Read this when reducing JavaScript or TypeScript complexity, especially when selecting refactoring patterns or using the bundled fallback measurement script.

## Fallback Measurement Script

When no repository-specific complexity tool (ESLint `complexity`, SonarJS, CodeScene, CI command) is available, use the bundled fallback script resolved relative to this skill's `SKILL.md`:

```bash
node <skill-dir>/scripts/measure-js.js path/to/file.js
node <skill-dir>/scripts/measure-js.js path/to/file.js --all
node <skill-dir>/scripts/measure-js.js path/to/file.js --breakdown
```

Prefer the repository's authoritative tool whenever available. `scripts/measure-js.js` is an intentionally dependency-free, regex-based **approximate cyclomatic ranking aid** — not an AST parser and not a cognitive-complexity analyzer. Never use it to claim parity with or close SonarJS or CodeScene cognitive-complexity findings.

**Supported function forms:**
- `[export] [default] [async] function name(...) { }` — function declarations
- `[export] const name = [async] (...) => { }` / `[export] const name = [async] arg => { }` — block-bodied arrow functions
- `[async] methodName(...) { }` — ES6 class methods (including private `_` / `#` methods)

Control statements (`if`, `for`, `while`, `switch`, `catch`) are excluded from method detection.

## Complexity Sources

The fallback script starts each function at base complexity `1` and adds `+1` for each matched decision point:

| Pattern | Example | Notes |
| --- | --- | --- |
| `if` statement | `if (x) { }` | `+1` per `if` (including `else if`, counted once) |
| Ternary | `x ? a : b` | `+1` per ternary |
| Logical AND | `if (a && b)` | `+1` per `&&` |
| Logical OR | `if (a \|\| b)` | `+1` per `\|\|` |
| Nullish coalescing | `a ?? b` | `+1` per `??` |
| `for` / `while` loop | `for (...)` / `while (...)` | `+1` per loop |
| `case` in `switch` | `case 'A':` | `+1` per `case` |
| `catch` block | `catch (e) { }` | `+1` per `catch` |
| Optional chaining | `obj?.prop` | `+1` per `?.` |

**Known limitations:**
- Uses regex and brace counting rather than an AST parser.
- Tokens inside strings, comments, or regex literals may be over-counted.
- Does not compute nesting-weighted **cognitive complexity**.
- Use for relative triage only, not as an authoritative release gate.

## Refactoring Patterns

Apply **in-place restructuring first**, then extract domain-meaningful helpers only when decision density or clarity genuinely improves.

| Complexity Source | Preferred Pattern | Priority |
| --- | --- | --- |
| Deeply nested `if` blocks (>= 2 levels) | Early Returns / Guard Clauses (in-place) | High |
| Long `switch` or `if / else if` chain (>= 4 static cases) | Dispatch Map / Lookup Table (in-place) | High |
| Multi-clause `if` with >= 2 `&&` / `\|\|` operators | Condition Extraction (`should*` / `is*` / `has*`) | High |
| Sequential multi-step branch with nested conditionals | Cohesive Handler (`handle*` / `process*`) | High |
| Repeated conditional object assembly across branches | Data Table or Shared Builder (`build*`) | Medium |

### 1. Early Returns / Guard Clauses (In-Place)

Flattens nesting and directly lowers cognitive complexity; often reveals further simplification without adding helpers.

```javascript
// Before: deep nesting
function processData(data) {
  if (data) {
    if (data.isValid) {
      if (data.items.length > 0) {
        return transformItems(data.items);
      }
    }
  }
  return null;
}

// After: flat guard clauses
function processData(data) {
  if (!data || !data.isValid || data.items.length === 0) {
    return null;
  }
  return transformItems(data.items);
}
```

### 2. Dispatch Map / Lookup Table (In-Place)

Replaces static `switch` or `if / else if` chains with `O(1)` lookup, directly reducing both cyclomatic and cognitive complexity.

```javascript
// Before: complexity 5 (base 1 + 4 cases)
function handleAction(action, data) {
  switch (action) {
    case 'CREATE': return createItem(data);
    case 'UPDATE': return updateItem(data);
    case 'DELETE': return deleteItem(data);
    case 'FETCH': return fetchItem(data);
    default: throw new Error(`Unknown action: ${action}`);
  }
}

// After: complexity 2 (base 1 + 1 guard)
const ACTION_HANDLERS = {
  CREATE: createItem,
  UPDATE: updateItem,
  DELETE: deleteItem,
  FETCH: fetchItem,
};

function handleAction(action, data) {
  const handler = ACTION_HANDLERS[action];
  if (!handler) throw new Error(`Unknown action: ${action}`);
  return handler(data);
}
```

### 3. Condition Extraction (Domain Predicate)

Use when a compound condition has >= 2 boolean operators and expresses a clear business rule.

```javascript
// Before: complexity +3 in caller
if (!result.success && result.error === 'NOT_FOUND' && result.details?.phase === 'fetch') {
  return reconcile(result);
}

// After: complexity +1 in caller; predicate carries domain meaning
function shouldReconcilePageDeletion(result) {
  return (
    !result.success &&
    result.error === 'NOT_FOUND' &&
    result.details?.phase === 'fetch'
  );
}

if (shouldReconcilePageDeletion(result)) {
  return reconcile(result);
}
```

### 4. Cohesive Sequential Handler

Use when a branch performs a multi-step sequence with its own nested conditionals (e.g., cleanup, rollback, or retry flow).

```javascript
async function handleConfirmedDeletion(result, ctx) {
  const clearResult = await ctx.storage.clear(ctx.url);
  if (clearResult.skipped) {
    ctx.logger.warn('Skipped', { reason: clearResult.reason });
    return { ...result, errorCode: 'CLEANUP_SKIPPED', error: ctx.messages.SKIPPED };
  }
  if (!clearResult.cleared) {
    ctx.logger.error('Failed', { attempts: clearResult.attempts });
    ctx.retry.rearm(ctx.pageId);
  }
  return { ...result, errorCode: 'PAGE_DELETED', error: ctx.messages.DELETED };
}
```

### 5. Data-Driven Response Table (Instead of Wrapper Builders)

Pure object-construction wrappers (`buildPendingResponse`, `buildConfirmedResponse`) do **not** reduce cyclomatic complexity if the caller still keeps an `if` branch for each variant. Collapse repeated state-to-payload branches into a lookup table instead:

```javascript
// Before: 2 branches in caller
if (state === 'PENDING') {
  return { ...result, errorCode: 'PAGE_DELETION_PENDING', error: MESSAGES.PENDING };
}
if (state === 'CONFIRMED') {
  return { ...result, errorCode: 'PAGE_DELETED', error: MESSAGES.DELETED };
}

// After: 1 own-property lookup + 1 guard, no extra wrapper functions
const DELETION_RESPONSES = Object.assign(Object.create(null), {
  PENDING: { errorCode: 'PAGE_DELETION_PENDING', error: MESSAGES.PENDING },
  CONFIRMED: { errorCode: 'PAGE_DELETED', error: MESSAGES.DELETED },
});

const responseMeta = Object.hasOwn(DELETION_RESPONSES, state)
  ? DELETION_RESPONSES[state]
  : undefined;
if (responseMeta) {
  return { ...result, ...responseMeta };
}
```

## Anti-Patterns

- **Score-only 1-line helpers:** Extracting `isNull(x)` or `buildPendingObj(result)` adds indirection without reducing decision density.
- **Shifting the warning:** Moving a complexity-12 block verbatim into a single helper leaves a complexity-12 warning in the file.
- **Technical / generic names:** `checkCondition1`, `step2`, `helperA` hide domain intent; rename by business meaning or keep inline.
- **Premature abstraction:** Splitting linear sequential steps (`validate`, `transform`, `save`) into one-line pass-through wrappers adds noise with zero complexity reduction.
