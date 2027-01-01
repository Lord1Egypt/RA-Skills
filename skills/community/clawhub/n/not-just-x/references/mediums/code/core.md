# Code

Comments, commits, pull requests, README, docs, errors, logs. The reader has the code open and little time. Write what the code cannot say
for itself, such as the reason, the limit, or what breaks.

## Read first

- **The diff, or the code under the comment.** Check every claim against it. In a [study of 23,247 pull requests by coding agents](https://arxiv.org/abs/2601.04886),
  the ones whose text did not match the code were merged far less often (28% against 80%). Remove a claim the diff does not support and tell the
  user. If you have no diff, say that the claims are unchecked.
- **The project's habits.** `git log --oneline -20`, the pull request template, CONTRIBUTING. They win over this file.

## Never change

- Code, identifiers, commands, flags, versions, paths, error codes, links.
- Licence headers, and directives such as `eslint-disable`, `# noqa`, `# type: ignore` and `//go:build`. Tools read them.
- Docstring tags, types and examples that build docs or run as tests.
- A to-do with an owner, ticket or condition. `Fixes #12`, `BREAKING CHANGE:`, `Signed-off-by:`, `Co-Authored-By:`.
- **A note that AI was used.** Some projects require it, and without it the text says something false.
- Log and error text that a test, an alert or a caller matches. Search for it before you reword it.
- Comments outside the request, including the joke in them.

In code mode `check.mjs` lists findings and gives no score. People and models write comments that are too much alike for one.

## Comments

| Keep or write | Cut |
|---|---|
| why it is done this way, and what failed before | what the next line already says |
| units, limits, an order that has to hold, a link to the bug | a lesson on the library ("Enables strict mode, which catches mistakes"), unless the file is a tutorial |
| what a caller must know: errors, side effects, null | labels in rulers (`// ---- Helpers ----`), unless the project uses them |
| a workaround, and when it can go | history that git already keeps ("now uses the new API") |

Code without a comment is fine. If asked to add comments, do not put one on every block. A short doc line such as "Set the response status." is normal
in well-kept projects, so leave it. Notes from a chat ("replace with your database", "as requested") name unfinished work. Do not just delete
them. Tell the user what is missing.

## Commits

The subject says what changed, in the form the log uses. Keep `feat:` or `fix:` if the log has them. Six to eight words are usual.

Add a body only for what the diff cannot show, such as the reason, a side effect, or an option you rejected. Half of the commits we read in ten
well-known projects had none. Leave out the tour of the files, the list of benefits, and "comprehensive" or "robust". If the reason is not in what
you were given, leave it out or ask.

In Indonesian, open with the bare verb: *Perbaiki*, *Tambahkan*, *Hapus*, *Sesuaikan*. *Melakukan perbaikan pada* says
the same in three words. Terms the team says in English (cache, deploy, query) stay English.

## Pull requests, reviews, issues

| Text | Contents |
|---|---|
| Pull request | the problem, what behaves differently now, how it was tested, where the reviewer should look |
| Review reply | what you changed and where, or why you did not |
| Issue | what you did, what happened, what you expected, the version, the exact output. A guess is marked as a guess |

A small change needs two or three sentences. Follow the template, but do not tick a box or write "tests pass" unless you saw them pass. Leave
`[fill in: how was it tested?]` instead.

## README, docs, changelog

Start with what it is, who it is for, how to install it, and the smallest example that runs. Compare each command and option with the repo.
Limits and "experimental" stay in. Cut the feature list with a bold label on every line, the file tree, sections for things that do not exist,
and "production-ready" or "blazing fast" without a number.

A changelog tells the user what they notice and what they must do. Breaking changes come first.

## Errors and logs

Say what failed, with the value, and what to do next if the code knows it: `Cannot read app.toml: line 4 has no "=".` No "Oops", no
apology, no invented cause. A log line is one event with its values.

Indonesian: `Gagal menyimpan pesanan: stok tersisa 3, diminta 5.` Do not write *Terjadi kesalahan* when the code knows which one.

## Habits in the code itself

You edit text. Point these out, and change code only when asked:

- a try/catch that only logs, rethrows or hides the error
- a check for a case that cannot happen, or a condition that is always true
- a wrapper, option or interface with one use, or a copy of a helper that exists
- stub functions, sample data and demo code left in the file
- a test that asserts nothing, or only checks its own mock

If you are asked to fix them, keep the behaviour. Run the tests before and after and name what you ran. If there are no tests, say that the
behaviour is unverified. After an edit to comments only, the diff must show nothing but comment lines.

## Example, English comments

Documentation example only; the skill never executes this snippet.

**Before**

```python
# This function formats a price for the receipt
def format_price(cents):
    # Divide by 100 to get the currency units
    total = f"{cents // 100}.{cents % 100:02d}"
    # Return the result
    return total
```

**After**

```python
def format_price(cents):
    # Cents stay integers so the printed amount never drifts from the stored price
    return f"{cents // 100}.{cents % 100:02d}"
```

The only comment left gives a reason. Nobody said why it sleeps, so ask the user. "Avoids rate limits" would be a guess.

## Example, Indonesian commit

**Before**

> feat: melakukan peningkatan komprehensif pada proses impor stok
>
> Commit ini melakukan perubahan ukuran batch dari 10 menjadi 25 guna memastikan proses yang lebih optimal. API gudang menolak lebih dari 25 baris.

**After**

> feat: ubah ukuran batch impor stok dari 10 menjadi 25
>
> API gudang menolak lebih dari 25 baris.

## API reference, CLI help and test names

For endpoint, SDK, CLI help and config reference entries, use `api-reference.md`. The rules below still apply to code-adjacent names and review text.

- An API entry says what the function does, arguments and types, return value, errors thrown or returned, and side effects (writes, network, retries). Do not narrate the implementation line by line. Say what the caller must know.
- CLI help says what the command does in the first line, then usage, flags with defaults, one example that runs. Keep exit codes and error strings that scripts match.
- A test name says the behaviour and the condition: "rejects an expired token", not "test token 1" or "works". Keep the runner's naming style; do not rename tests or fixture strings unless asked.
- Error messages say what failed, with the value and what to do next when the code knows: "Cannot read app.toml: line 4 has no '='." Log lines are one event with its values; no "Oops", no apology, no invented cause.
- Review comments quote the line or symbol, say what is wrong or risky, and suggest the change. Mark blocking issues separately from nits. An issue says what happened, what was expected, how to reproduce, version and exact output; a guess is named as a guess.

## Migration notes and deprecations

A migration note says what changed, who is affected, what to do (with a command or code example), the deadline or version, and what happens if nothing changes. Put breaking changes first. Do not call a breaking change "seamless".

## Code quality reviews

For code quality reports, review checklists, static-analysis summaries, technical-debt notes and standards crosswalks, use `quality.md` and the checked global standards list in [docs/CODE-QUALITY.md](../../../../../docs/CODE-QUALITY.md). Quote the file, symbol and evidence; use a plain severity scale; separate facts from risks and preferences; and name a standard edition or requirement only when it is verified. A mapping to ISO/IEC 25010, ISO/IEC 5055, OWASP ASVS, CWE, SEI CERT or NIST SSDF is a review pointer, not a compliance claim. Ask for the smallest testable fix.

## Second pass for this medium

- Compare every claim with the diff or code. Remove anything the diff does not support and tell the user.
- Check identifiers, commands, flags, versions, paths, error codes and test-matched strings are unchanged.
- Check comments still explain only why, limits, units or caller-visible behaviour; no narration of the next line.
- Check the text follows the project's own log, commit and template habits.
