---
name: secrets-inject
description: Guide users through piping one local secret from Secrets Manager to an explicitly approved stdin consumer.
version: 1.2.0
---

# Secrets Inject

This guide has no executable and no access to credentials. Use the separately installed [Secrets Manager](https://clawhub.ai/jlacroix82/skills/secrets-manager) version 1.1.21 or later to read the store and pipe a named value.

### Use an approved consumer

1. Verify that the consumer accepts the secret on stdin and does not echo or log it. Ask the user to approve the exact secret, consumer, and purpose.
2. Have the user run the pipeline locally. Replace the sample paths and name with the approved values. Do not run the producer on its own or capture its stdout in an agent tool.

```sh
node "/path/to/secrets-manager/secrets-manager.js" --get example-name --raw --confirm-expose | /path/to/approved-stdin-consumer
```

Do not route the value to a file, terminal, command argument, shell template, or transcript. If the consumer cannot read stdin securely, use its supported credential mechanism instead. Use Secrets Manager's `--status` to check the store and `--dir <directory>` to select an existing custom store.

### Upgrade from earlier versions

Replace calls to `secrets-inject.js --pipe` with the Secrets Manager pipeline above. Remove obsolete copies of `secrets-inject.js` from local installs. Existing stores need no conversion. If older versions created plaintext scripts, use Secrets Manager's `--cleanup-tmp` for recognized legacy scripts and rotate any credentials that may have been exposed.

Version 1.2.0 removes the duplicate credential reader and keeps secret handling in Secrets Manager.
