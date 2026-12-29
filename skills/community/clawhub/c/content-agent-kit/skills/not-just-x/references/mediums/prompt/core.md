# Prompts and agent instructions

System prompts, developer instructions, tool and function descriptions, RAG answers, structured-output contracts, refusal and
uncertainty instructions, and evaluation rubrics. A prompt is a work order: it should be specific enough to check. It is not a
place for boosting adjectives, and it is not a way to bypass safeguards.

## Read first

- **What the agent does, with which tools, for whom, and what output it must return.** Read the schema, tool list, permissions and
  failure modes before editing.
- **What must never be weakened.** Safety rules, privacy and secret rules, permission limits, refusal conditions, destructive-action
  confirmations, citation and uncertainty rules, required schema keys, tool names and API signatures.
- **Where the prompt runs.** System, developer or user message; short context window; language of the user. Keep the same output
  language rule unless asked to change it.

## Never change

- Tool names, function names, argument names, JSON schema keys, types, enums, required fields, commands, paths and placeholders.
- Safety, privacy, permission and refusal constraints. Do not make an instruction vaguer, softer or easier to bypass.
- A precise threshold, limit, date, version or example that tests rely on.
- The output language and format unless the user asks.

## What to fix

- **Vague role filler.** "You are a helpful assistant", "world-class expert", "comprehensive", "delve", "ensure", "It is important
  to" say nothing. Replace with role, audience, task and boundaries.
- **Ambiguity.** Name the subject of "it", "this" and "the above"; define order when steps depend on each other; say what to do when
  input is missing or conflicting.
- **Missing contract.** State the output format, keys, length, language and what to do when unsure. If the draft already asks for JSON
  and code parses it, name the schema and say "no markdown fence, no extra keys"; do not invent extra constraints, tools or policies
  the draft did not ask for.
- **Contradictions and repetition.** Remove rules that fight each other; state a rule once, in the section that owns it.
- **Unverifiable style demands.** Replace "be engaging", "sound human" or "be creative" with checkable rules and one or two short
  examples. Do not add hype, emoji or exclamation marks to a system prompt.
- **Tool descriptions.** Say when to call the tool, what each input means (type, required/optional, default), side effects,
  permission or confirmation needs, return value and error cases. No marketing adjectives.
- **RAG and citations.** Use only the provided sources; cite the source id or URL next to the claim; if the answer is not in the
  sources, say so instead of guessing; quote limits and conflict handling stay explicit.
- **Rubrics and judges.** One observable criterion per line, PASS/FAIL or a labelled scale, quote exact evidence. No double-barrelled
  questions and no "looks good".

## Examples

**System prompt, English**

> Before: You are a world-class, helpful AI assistant. Please ensure you provide comprehensive, engaging and high-quality answers
> to the user's questions. It is important to be accurate.
>
> After: You answer questions about the Acme billing API using only the supplied documentation. Cite the page title with each
> answer. If the documentation does not cover the question, say "Not in the docs" and name what is missing. Keep answers under 120
> words.

**Tool description, Indonesian**

> Before: Alat hebat ini dapat digunakan untuk membantu pengguna dalam mengelola data pelanggan secara efisien.
>
> After: Cari pelanggan berdasarkan email atau nomor telepon. `query` wajib diisi, minimal 3 karakter. Mengembalikan maksimal 20
> pelanggan dengan field `id`, `name`, `email`. Panggil saat pengguna menyebut nama atau email pelanggan; jangan panggil tanpa
> `query`.

## Second pass for this medium

- Can two people follow every instruction and produce the same format? Check a concrete output against the contract.
- Are all safety, privacy, refusal, tool-name and schema constraints intact and still easy to find?
- Is any sentence only a boast ("powerful", "expert", "comprehensive") that can be replaced by a concrete rule?
- Does the model know what to do when input is missing, conflicting or outside the sources?
