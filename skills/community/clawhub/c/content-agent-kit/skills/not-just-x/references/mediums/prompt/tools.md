# Tool descriptions
Use when: tool and function descriptions, parameter docs, agent instructions for calling tools, side effects and error cases.

## Specific checks
- Read the tool list, schema, permissions and failure modes first. Say when to call the tool, what each input means (type, required or optional, default), side effects, permission or confirmation needs, return value and error cases.
- No marketing adjectives. "Alat hebat ini dapat digunakan untuk membantu pengguna dalam mengelola data pelanggan secara efisien" says nothing a caller can check.
- Keep tool names, function names, argument names, JSON schema keys, types, enums, required fields, commands, paths and placeholders exact.
- Keep precise thresholds, limits, defaults and examples that tests rely on.
- Name the subject of "it": what is searched, what is returned, which fields appear. State order when calls depend on each other.
- Say what to do when a required input is missing, ambiguous or conflicting. State whether the tool changes data (writes, sends, deletes) and whether it needs confirmation.
- Write in the language and style of the surrounding tool definitions. In Indonesian, follow the draft's level (*Anda* or imperative) and keep English for technical keys and field names.

## Avoid
- "Alat hebat ini...", "powerful tool that helps users efficiently manage...", "seamlessly integrates with...".
- Hidden side effects ("Also sends an email to the customer" left out because it reads badly).
- Vague parameters ("query: the search query") with no type, required flag, minimum or default.

## Example
Before: "Alat hebat ini dapat digunakan untuk membantu pengguna dalam mengelola data pelanggan secara efisien."
After: "Cari pelanggan berdasarkan email atau nomor telepon. `query` wajib diisi, minimal 3 karakter. Mengembalikan maksimal 20 pelanggan dengan field `id`, `name`, `email`. Panggil saat pengguna menyebut nama atau email pelanggan; jangan panggil tanpa `query`."
