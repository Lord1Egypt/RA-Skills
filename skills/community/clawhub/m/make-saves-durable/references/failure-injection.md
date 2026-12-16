# Failure injection checklist

Run each against disposable data, and check the final state and a reload, not only the error message.

- Disk full on the temporary write, on the sync, and on the rename.
- Process killed between the temporary write and the rename; between the rename and cleanup.
- Two writers started within the same millisecond; the second one is stale.
- Read-only destination; destination path that does not exist; path with spaces and non-ASCII characters.
- A very large file, so the write takes long enough to interrupt on purpose.
- A request repeated after a timeout: the second attempt must not duplicate or lose the first.
