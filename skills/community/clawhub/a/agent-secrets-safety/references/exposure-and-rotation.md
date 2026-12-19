# Exposure and rotation

A secret is exposed once it has appeared anywhere outside the store. That includes chat, tool output, a log file, a screenshot, a commit, a shared document, an email or a ticket. Exposure is permanent. Deleting the copy reduces who can see it but doesn't make the secret safe again.

## Pasted in chat

1. Don't repeat, copy or use the value from the transcript, in any tool call, file, summary or memory.
2. Tell the owner it's exposed because chat history is stored and synced. Ask them to delete the message, issue a new value and put it straight into the store themselves or through a masked prompt your script reads.
3. Once the new value works with a read-only call, have the old one revoked. Report only outcomes.
4. Next time, ask them to add the secret to the store instead.

## Printed in output or logs

1. Stop and work out every place the output went (session log, trace logging, a shared terminal, a chat message).
2. Delete local copies you control.
3. Tell the owner plainly what was exposed and where.
4. Rotate it.

## Committed to a repository

1. Find every file and branch that holds it, reporting matches with the value masked.
2. Remove it from the files and read it from the environment or the store instead.
3. Add a test or a pre-commit scan (gitleaks or trufflehog, for example) that fails if a secret pattern appears again.
4. Rotate the secret so the committed value is dead. Rewriting history is optional once the value no longer works, and it doesn't help on its own because clones and forks keep the old commits.
5. Check other repositories and older history for the same value.

## Rotating

1. Issue the new secret and save it to the store before revoking the old one.
2. Update every consumer of the secret. List them first, because a forgotten consumer breaks with no warning.
3. Revoke the old value.
4. Test the old value with a read-only call and confirm it is rejected. Rotation isn't done until the old value fails.
5. Test each consumer with the new value.

Rotate even when the exposed secret looks expired or revoked. Some providers keep accepting expired tokens for a grace period, a "revoked" key is sometimes only disabled for one product, and the same password is often in use somewhere else.

If rotating would sign the owner out of something they rely on (a phone app that takes calls, a card reader), put it to them with that consequence stated before doing it.
