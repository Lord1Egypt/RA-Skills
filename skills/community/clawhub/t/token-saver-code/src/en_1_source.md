## Delivery case | Source files (Go)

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
