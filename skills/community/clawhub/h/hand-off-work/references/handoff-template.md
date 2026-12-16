# Handoff template

Read when writing a handoff. Fill every line; write "none" instead of deleting one.

```markdown
## Handoff: <task name>

**Where:** <checkout, branch or files> at <commit or date>. Started from <base>; the base is <still current / moved to X>.
**Ready:** <what works and can be used now>
**Not ready:** <what is missing or known broken>
**Run:** <command> on <revision>: <result, with the line that shows it>
**Not run:** <cases or paths not tried, and why>
**Limits:** <things deliberately left alone, assumptions, data used>
**Next:** <the next action>, by <receiver>, starting when <trigger>
**Open questions:** <for the requester or the receiver>
```

- The "Run" line names the revision: a pass on an older revision is a pass of something else.
- Handing work back to the requester: add what they will see and what they must do first.
- Handing work to your next session: the same note, plus what you would have said aloud.
