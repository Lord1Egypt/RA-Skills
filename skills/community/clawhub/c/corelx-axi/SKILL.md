---
name: corelx-axi
description: Inspect and automate CorelDRAW documents, page layout, vector objects, text, prepress, and verified CDR exports through CorelX CLI.
---
# CorelX AXI

Inspect CorelDRAW and create verified, editable design copies from the shell.

Run `corelx-axi` for current connection and workspace status.
Discover operations by keyword, then inspect their input schemas:

- `corelx-axi operations --query <keyword>`
- `corelx-axi schema <operation> --full --format json`
- `corelx-axi documents`
- `corelx-axi batch --input <plan.json>`

The batch plan is a JSON array of {operation,args} objects. Start with
create_document or open_template_copy, then pass doc_id "@last" for
later owned operations. Use shape_id "@last" only where the previous
operation produced a shape. IDs and revisions expire after the batch.

Preview validates the plan without launching CorelDRAW or changing artwork.
After the human authorizes the operation, run:

```powershell
corelx-axi batch --input plan.json --confirm --request-id <unique-id>
```

Use the same request ID and arguments to retrieve its recorded result.
Do not retry uncertain outcomes under a new ID before checking the
workspace. Outputs are new copies under .corelx-axi/output; the original
document is never a mutation target. For a trusted input CDR, explicitly
grant it using --cdr-file and open_template_copy with asset "local-cdr".
Windows and CorelDRAW 2025 are required for live work. Use --full for
untruncated data; use --format json for automation. No session hook or
skill is installed by normal commands.
