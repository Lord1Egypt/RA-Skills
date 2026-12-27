# Links and folders the app adds, updates or removes

For apps that manage folders outside their own data (agent skills, plugins, themes, templates). The person has to be able
to take everything back, and the app must never reach further than what it showed.

## Links

- On Windows make a **junction** (`junction` crate): a symbolic link needs special rights. On macOS and Linux use a symlink.
  `symlink_metadata().file_type().is_symlink()` is true for both.
- `junction::create` makes the folder first. If the rest fails (a network target can't work), an empty folder stays and
  blocks the name, so remove it on error, but only after checking that nothing was there before.
- Removing a junction is `remove_dir`, never `remove_dir_all`.
- **A whole parent folder can be a link to another one.** Then two paths are the same folder, and removing "one" removes both.
  Compare folders by `canonicalize(parent) + name`, and tell the person about every other place where it is gone too.
- To find links that would lead nowhere afterwards, walk like the system does: replace the topmost link in the path, repeat,
  and note each place on the way. Comparing only the final target misses links that pass through the removed one.
- `canonicalize` gives `\\?\C:\...` and, for shares, `\\?\UNC\server\...`. The second has to become `\\server\...`.

## The Recycle Bin

- `SHFileOperationW` with `FOF_ALLOWUNDO` can delete for good (no bin on that drive, too big) and still report success.
  Use `IFileOperation` with `FOFX_RECYCLEONDELETE` and a progress sink: refuse in `PreDeleteItem` when
  `TSF_DELETE_RECYCLE_IF_POSSIBLE` is not set, and in `PostDeleteItem` a new item says that it really is in the bin. The
  `windows` crate is already in a Tauri build; `#[implement]` also needs `windows-core` as a direct dependency.
- macOS: `NSFileManager.trashItemAtURL`. Linux: `gio trash --`. Both fail when there is no trash, and that is right.
- Give checks and tests a folder of their own as the bin. Keep one ignored test for the real one.

## Update a folder in place

1. Write all new versions next to their places under a name that starts with a dot, for every folder, before the first old one goes.
2. Move the old folder to the bin, then rename the new one into place. Try again for a few seconds, a virus scanner can hold it.
3. If that fails, say where the new version is. Never clear such a folder by itself later, it can be all that is left.
4. Copy files that only the person has with `fs::copy`, so their permissions stay.
5. Refuse a folder with links or a `.git` inside, because the update would lose them.

## Do what was shown

- Show the plan, send it back, work it out again and refuse if it differs. For an update also compare the ids of the files.
- Where something came from belongs to its **folder**, not to its name. Two agents can have different ones with the same name.
  Note "not from a repo" as well, or the next one with that name inherits the old source.
- Check names before writing anything: names Windows can't hold, and two that differ only in case.
- Write down what was finished even if a later step failed.

## Checks

- A throwaway home folder for the whole program, set by the same variable as the data folder. Take links off before clearing it.
- To test "from GitHub" without the network, give the program `GIT_CONFIG_COUNT` with `url.<folder>.insteadOf`. The bare repo
  has to be named like the address, with `.git` if the app adds it.
- Let someone else read this code before it runs on a real home folder. That found more than the tests did.
