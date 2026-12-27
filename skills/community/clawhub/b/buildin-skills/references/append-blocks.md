# Append a nested block

Check the parent with `buildin block get` and `buildin block children`. Use the
[keyed append instructions](collaboration.md) for CLI version detection and
safe retry. Place the following body in children.json, including on older CLIs.

```json
{
  "children": [
    {
      "type": "toggle",
      "toggle": {
        "rich_text": [
          {
            "type": "text",
            "text": {
              "content": "Report"
            }
          }
        ]
      },
      "children": [
        {
          "type": "table",
          "table": {
            "table_width": 1
          },
          "children": [
            {
              "type": "table_row",
              "table_row": {
                "cells": [
                  [
                    {
                      "type": "text",
                      "text": {
                        "content": "Total"
                      }
                    }
                  ]
                ]
              }
            }
          ]
        }
      ]
    }
  ]
}
```

Every block needs a supported type and its matching object. Keep children beside
type, never under table or toggle. Use table_row and one cell per column, with
each cell containing a rich text array. Use explicit text, mention or equation
types. Remove code.color and divider.color. Use 1–128 visible ASCII characters
without spaces for the idempotency key. Keep the exact request and credential on
an uncertain outcome. Do not switch between raw and normalized payloads on retry.

CLI 0.3.23 and later can move a single misplaced child array out of a toggle,
callout or table and infer a missing plain text type. Resolve conflicting arrays
before writing. Raw API calls and older CLIs require canonical structure.
If MCP is in use, ask `buildin_help` for a compact example with
`{"query":"buildin_append_block_children","block_type":"table"}`. Omit block_type and use detail=input for the full schema.
Pass the JSON above under body, with block_id and optional idempotency_key outside it.
Use the first invalidFields path to correct a rejected write, indexing from zero.
