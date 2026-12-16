# Saving, recovery and files in a replay

- A chooser can close while the write is still going: wait for the final file, then read its contents.
- With several documents or users, give each edit distinct content and compare every saved result after switching,
  undoing or closing.
- After interrupting an editor or job, record which recovery files existed and verify each restored item separately.
- Open fixtures that really are in a supported format, and keep their hashes so a repeat uses the same bytes.
- Inject a write failure, or kill only the process you started ([make-saves-durable](../../make-saves-durable/SKILL.md)).
