---
name: mind
description: Write, port and explain MIND programs for mindc v0.10.9, with examples that build, the limits of each backend, and verifiable MIC@3 evidence artifacts.
metadata:
  short-description: Write MIND v0.10.9 source
  version: 1.0.5
  compiler-release: 0.10.9
---

# Write MIND Code

Use this skill when a user asks for a `.mind` program, a port to MIND, or an explanation of MIND syntax. Target the public compiler release **v0.10.9** unless the user names another version. MIND is a young language: do not guess syntax or library names from another language. Look them up (see "Look it up") and compile what you write.

## Commands

```bash
mindc main.mind                                  # parse and type-check
mindc build main.mind --out app                  # build a program
mindc build main.mind --backend mlir --out app   # build with the MLIR backend
mindc main.mind --emit-evidence main.mic3        # write a MIC@3 artifact with evidence
mindc verify main.mic3                           # check that artifact
```

Release files for Linux, macOS and Windows: https://github.com/star-ga/mind/releases. Installation: https://mindlang.dev/docs/installation

## Two backends

- **native**: the default of `mindc build` on x86-64 Linux. It needs no other tool. It builds a subset of the language. For a program outside this subset it writes no file and ends with exit status 3. It never changes the backend by itself.
- **mlir** (`--backend mlir`): builds more of the language. It needs `mlir-opt`, `mlir-translate` and `clang` on the PATH.

Say which backend an example needs. If you are not sure, tell the user to try the native backend first and to add `--backend mlir` after exit status 3.

## A program that both backends build

```mind
fn add(a: i64, b: i64) -> i64 {
    return a + b;
}

fn sum_to(n: i64) -> i64 {
    let mut total: i64 = 0;
    for i in 0..n {
        total = add(total, i);
    }
    return total;
}

fn main() -> i64 {
    print("sum = ", sum_to(5));
    return 0;
}
```

It prints `sum = 10`. The `i64` that `main` returns is the exit status, so always write `fn main() -> i64`.

An `Option` or a `Result` with `match` also builds with both backends:

```mind
fn half(n: i64) -> Option<i64> {
    if n % 2 == 0 { return Some(n / 2); }
    return None;
}

fn main() -> i64 {
    match half(10) {
        Some(x) => { print("half = ", x); 0 },
        None => 1,
    }
}
```

## A program that needs `--backend mlir`

Traits, generic functions, closures and an `enum` of your own:

```mind
trait Area {
    fn area(self) -> i64;
}

struct Rect {
    w: i64,
    h: i64,
}

impl Area for Rect {
    fn area(self) -> i64 { return self.w * self.h; }
}

fn largest<T>(a: T, b: T) -> T {
    if a > b { return a; }
    return b;
}

fn main() -> i64 {
    let r = Rect { w: 3, h: 4 };
    let n: i64 = 10;
    let plus = |n; x: i64| -> i64 { x + n };
    print("area = ", r.area());
    print("largest = ", largest(2, 7));
    print("plus = ", plus(3));
    return 0;
}
```

A closure names the variables that it captures before the semicolon: `|n; x: i64| -> i64 { x + n }`.

## Limits of v0.10.9

- There is no `defer`, no `dyn Trait` and no garbage collector. A function or a closure is not a value: `let g = f;` is refused.
- `String` is a row of bytes. The operator `+` does not join strings: use `string_push_str` of `std.string`.
- Automatic differentiation is a compile-time step for the documented tensor operations: `mindc file.mind --func main --autodiff --emit-grad-ir`. It does not cover the whole language.
- Evidence is written only with `--emit-evidence`. Signing is opt-in and needs a key. Never call an artifact signed when no key was used.
- State determinism only for the paths that https://mindlang.dev/docs/determinism names.

## Look it up

- All documentation as text: https://mindlang.dev/llms.txt and https://mindlang.dev/llms-full.txt
- Each page as Markdown: add `.md` to its address, for example https://mindlang.dev/docs/language.md
- Search by MCP: https://mcp.mindlang.dev/mcp (read-only). Its first line names the release that its index holds.
- Error codes: https://mindlang.dev/docs/errors

## Output rules

Give one small complete program and name the backend that it needs. Use code fences with `mind`. Name your assumptions when you port from another language. Tell the user to compile and test before use. When the compiler refuses a program, quote its error code and do not invent a feature around it.
