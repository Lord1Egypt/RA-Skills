# Android REPL Smoke Flow

Use this checklist only on the phone and test app selected by the user. Do not take screenshots, save UI dumps, transfer files or upload a workflow. Use fictional text. Successful actions can leave selectors in the local session log.

## Preconditions

- Android REPL app installed
- API service running
- controlling machine on the same LAN
- `agent-android` available on `PATH`

## Checklist

1. Save the device URL:

```text
set url http://<device-ip>:8080
```

2. Check service health:

```bash
agent-android --health --url http://<device-ip>:8080
```

3. List launcher apps:

```bash
agent-android --apps --url http://<device-ip>:8080
```

4. Launch the target app.
5. List the current UI tree.
6. Perform one tap.
7. Perform one text input if relevant.
8. Navigate back.

## Success Criteria

- the device responds
- launcher apps are visible
- launch succeeds
- the UI tree refreshes after actions
- the user can complete at least one inspect -> act -> inspect loop


