# Showing git history in the app

For a page with the commits of one or more repos, their branches and what each commit changed. It uses `git2` with `default-features = false` (no network code) and only reads.

## The branch of a commit is worked out

Git does not record on which branch a commit was made. "Every branch that contains it" is slow, and for old commits it is all of them.

1. Order the branch tips: the default branch (`refs/remotes/origin/HEAD`, else `main` or `master`), then local ones with the newest first, then those of a remote. Skip symbolic ones such as `origin/HEAD`.
2. Follow the first parents of each tip in that order. The first tip that reaches a commit gives it its name.
3. The other parents of a merge get the name in the merge's message (`Merge branch 'x'`, `Merge pull request #1 from someone/x`), so work of deleted branches keeps its name.
4. Stop at the time of the oldest commit on the page, or a page of 50 walks the whole repo.

After a fast-forward the commits count as made on the main branch. Say so in the docs.

## What a commit changed

- Compare with the first parent only. For a merge that is what it brought in. A first commit is compared with nothing.
- `DiffOptions::max_size` keeps huge files out; they count as binary. Whether a file is text is known only after `Patch::from_diff`, so ask the flags after that.
- `find_similar` finds renames but compares files with each other. Skip it for commits with about a thousand files or more.
- Limit the files, the lines per commit and the lines per file, and read a long file (a lock file) when it is clicked.
- A file that changes its type comes as a deletion and an addition with the same path, so a path is not a unique key.
- Git's title is the whole first paragraph, not the first line. Cut the paragraph off the message, or the second line shows twice.

## The list

- Ask every repo for as many commits as the page shows, then merge and cut, so nothing in between is missing. Answers of parallel reads come in any order: sort before merging.
- Two folders of one project can be checkouts of the same repo. Drop double commits by project and id.
- One repo that can't be read is named in a line above the list and does not hide the others.
- Draw lines in blocks of about 150 with `content-visibility: auto` and a `contain-intrinsic-size`.
- Take a folder from the page only if it belongs to the project it names.

Check it on repos with merged and deleted branches, a detached head, no commits, a rename and a picture, and compare `git for-each-ref` and `git status` before and after to prove that nothing was written. Measured with 17 real repos: the list 0.35 s, one repo about 50 ms, a commit about 0.5 s.
