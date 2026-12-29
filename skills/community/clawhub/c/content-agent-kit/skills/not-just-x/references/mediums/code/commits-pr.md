# Commits, pull requests and issues
Use when: commit messages, PR titles and descriptions, review replies, review comments and issue reports.

## Specific checks
- Read the diff before writing a claim. In a study of 23,247 pull requests by coding agents, the ones whose text did not match the code were merged far less often (28% against 80%). If you have no diff, say the claims are unchecked.
- Follow the project's habits: `git log --oneline -20`, the pull request template, CONTRIBUTING. They win over this file.
- Commit subject: what changed, in the form the log uses. Keep `feat:` or `fix:` if the log has them; six to eight words are usual. Add a body only for what the diff cannot show (the reason, a side effect, a rejected option). If the reason is not given, leave it out or ask.
- In Indonesian, open with the bare verb: *Perbaiki*, *Tambahkan*, *Hapus*, *Sesuaikan*. *Melakukan perbaikan pada* says the same in three words. Keep terms the team says in English (cache, deploy, query).
- Pull request: the problem, what behaves differently now, how it was tested, where the reviewer should look. A small change needs two or three sentences.
- Never tick a box or write "tests pass" unless you saw them pass. Leave `[fill in: how was it tested?]` instead.
- Review reply: what you changed and where, or why you did not. Review comment: quote the line or symbol, say what is wrong or risky, suggest the change, and mark blocking issues separately from nits.
- Issue: what you did, what happened, what you expected, the version, the exact output. A guess is marked as a guess.
- Keep `Fixes #12`, `BREAKING CHANGE:`, `Signed-off-by:`, `Co-Authored-By:`, any AI-use note, error codes, paths and versions exact.

## Avoid
- "feat: various improvements", "comprehensive refactor", "robust and scalable", a tour of the files, a list of benefits.
- "Tests pass" when you did not run them; a PR description that describes a diff you never checked.
- "Melakukan peningkatan komprehensif pada proses impor stok" and other report-noun subjects.

## Example
Before: "feat: melakukan peningkatan komprehensif pada proses impor stok\n\nCommit ini melakukan perubahan ukuran batch dari 10 menjadi 25 guna memastikan proses yang lebih optimal. API gudang menolak lebih dari 25 baris."
After: "feat: ubah ukuran batch impor stok dari 10 menjadi 25\n\nAPI gudang menolak lebih dari 25 baris."
