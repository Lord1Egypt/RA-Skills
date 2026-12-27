## Delivery case | Source files (JavaScript)

### Real input (excerpt)

A user describes the intended feature in plain words; the AI coding assistant reads a real Go source file, and keeps only the relevant definitions and references before feeding it in:

```go
// context: required file header
package fmt

import (
	"internal/fmtsort"
```

### Real output (excerpt)

Anchor call-chain minimal slice fed to the AI: 21,102 -> 105 tokens, 99.5% reduction, 100.0% key-information retention, syntax error delta -4.
