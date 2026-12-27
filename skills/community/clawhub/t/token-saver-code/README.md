# Token Saver Code

![Token Saver Code icon](assets/token-saver-code-gh_icon_512.png)

When an AI reads your code, the tokens it saves are visible and verifiable. Token Saver Code feeds only the definitions and references relevant to the current question, instead of stuffing the entire project into context; across 28 real samples it cuts fed tokens by 73.7% on average (78.1% for code), with 100.0% key-information retention. Covers 10 major programming languages and 5 kinds of code-reading material, for anyone using an AI coding assistant to read, edit, or debug code. Actual savings depend on material type and redundancy; before editing any file, the full original is fetched and validated as usual.

## Enable and trigger

Once installed and enabled, any task that reads project source code, config, tool outputs, shell scripts, or query data uses on-demand minimal slicing automatically — no need to repeat a reminder each turn. Before writing to a file, the full original is fetched and validated as usual.

## Quick start

1. Where is the error in this function? Help me locate it.
2. Check this config for what is wrong.
3. Modify this function as I described.

## Real delivery case · Go source file

### Input

A user states the intended feature in plain words; the AI coding assistant reads a real Go source file to carry out the task, and only the relevant definitions and references are kept before feeding it in:

```go
// Copyright 2009 The Go Authors. All rights reserved.
// Use of this source code is governed by a BSD-style
// license that can be found in the LICENSE file.

package fmt

import (
	"internal/fmtsort"
```

### Output

Anchor call-chain minimal slice fed to the AI while it reads this material to fulfill the intent: 9,893 tokens -> 520 tokens, 94.7% reduction, 100.0% key-information retention, syntax error delta 0.

```go
// context: required file header
import (
	"internal/fmtsort"
	"io"
	"os"
	"reflect"
	"strconv"
	"sync"
	"unicode/utf8"
)
// SYMBOL State @ 39-49
type State interface {
	// Write is the function to call to emit formatted output to be printed.
	Write(b []byte) (n int, err error)
	// Width returns the value of the width option and whether it has been set.
	Width() (wid int, ok bool)
	// Precision returns the value of the precision option and whether it has been set.
	Precision() (prec int, ok bool)

	// Flag reports whether the flag c, a character, has been set.
	Flag(c int) bool
}
// SYMBOL FormatString @ 81-98
func FormatString(state State, verb rune) string {
	var tmp [16]byte // Use a local buffer.
	b := append(tmp[:0], '%')
	for _, c := range " +-#0" { // All known flags
		if state.Flag(int(c)) { // The argument is an int for historical reasons.
			b = append(b, byte(c))
		}
	}
	if w, ok := state.Width(); ok {
		b = strconv.AppendInt(b, int64(w), 10)
	}
	if p, ok := state.Precision(); ok {
		b = append(b, '.')
		b = strconv.AppendInt(b, int64(p), 10)
	}
	b = utf8.AppendRune(b, verb)
	return string(b)
}
// SYMBOL buffer @ 101-101
type buffer []byte
// SYMBOL Width @ 176-176
func (p *pp) Width() (wid
```

> Note: only local paths and internal IDs are redacted; code lines and the actual slice are unchanged.

## Use boundary
Use this skill in the question-location stage when an AI reads source files, configuration, tool responses, script commands, or query data. The user's intent text stays verbatim and is never compressed. Read the complete original before editing or producing a patch.

## Forbidden scenarios
Never rewrite a whole file from a slimmed excerpt. Read the complete original when context is insufficient. Do not use it for commercial pricing, API keys, or billing descriptions. A slimmed excerpt does not replace syntax checks or behavioral equivalence verification.

## Five gates (shipped with the package)
- Use boundary: read slimmed files only for location; fetch the complete original before writing.
- Contract protection (3): required symbol definitions match byte for byte.
- Closure completeness (4): anchor call chain is complete with no dangling references.
- Diff manifest: omitted line ranges and restore hints are listed item by item.
- Behavioral equivalence: exact symbol definitions, Python AST, and real command responses match; syntax error delta is 0.

## Free availability
Free on all platforms; contains no per-call pricing, package fees, or third-party commercial information.

## Next Steps

For multiple materials in one pass with automatic method routing, use Token Slim Router.
For picking a more economical model, use the model selection and model advisor skills from the same family.
