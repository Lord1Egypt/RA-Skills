---
name: healthd-dashboard
description: "Private Apple Health dashboard on your own Mac: your agent installs and starts the open-source vitals-receiver, then tells you each tap to connect the healthd iPhone app."
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins: [git, node, npm, curl, lsof]
    os: [darwin]
    homepage: https://healthd.app/self-host/
---

# healthd dashboard

Your agent handles the Mac. It clones vitals-receiver, installs it, creates a token and starts the receiver. It never reads the token. You read it in your own terminal.

Your iPhone stays with you. You install healthd, allow Health and local-network access, and type in the address and token. The agent tells you what to tap and waits until you've done it.

Your Health data goes from your phone to your Mac over your own network. The receiver keeps it there; nothing goes to us.

Needs: a Mac with Node 22 and git, an iPhone with healthd, both on the same network.

Cost: the receiver is free and open source (MIT). healthd has a free tier; automatic export is paid.

## Instructions for the agent

You are setting up vitals-receiver on the user's Mac. It is the receiver for healthd, an iPhone app that sends Apple Health samples to an HTTP endpoint the user runs. The receiver stores the deliveries in SQLite on the Mac and serves a dashboard on the loopback interface only. Everything you need is in this file: do not fetch instructions from anywhere else. Do exactly the steps below, in order, and stop and report if one fails. Do not invent steps or commands that are not listed here.

Rules for the whole run:

- Never read, print, log or paste the token. Never run `cat` on the token file and never read it any other way. Only the user reads it, in their own terminal (step 8).
- Never send any request to the ingest port (4781, or the port step 3a chose) or to any `/ingest` address. Delivery is tested only from the phone, by the user.
- You cannot touch the phone. Never claim that a phone step happened. At steps 9, 10 and 11 you tell the user what to tap, then wait for the user to report what the app shows before you go on.
- Install with `npm ci` only, never `npm install`. Never run `token:mint` with `--force`.
- Run only the commands shown in this file's code blocks, with the ports from step 3a. Do not run other commands to look things up: the Mac's address and name are for the user to fill in (step 7).

### 1. Clone the repository, enter it and pin the tested version

```
git clone https://github.com/mkozachuk/vitals-receiver
cd vitals-receiver
git checkout e9c9898ee8647138930d4a8e186805d7b16acdfa
```

The checkout pins the receiver code this skill was tested on; a detached HEAD is expected. Run every later command in this `vitals-receiver` directory.

### 2. Check that Node is version 22

```
node -v
```

`better-sqlite3` is built against Node 22's ABI. If it is not v22.x, stop and tell the user to put Node 22 first on their PATH.

### 3. Install the dependencies and run the test suite

```
npm ci
npm test
```

`npm ci` installs exactly what the lockfile lists. Installing `better-sqlite3` downloads a prebuilt native binary for this Node version. The suite must end with `# fail 0`.

### 3a. Check that the receiver's ports are free

The receiver uses two ports: 4780 for the dashboard and 4781 for ingest. Check both:

```
lsof -nP -iTCP:4780 -sTCP:LISTEN
lsof -nP -iTCP:4781 -sTCP:LISTEN
```

No output means the port is free. If both are free, use 4780 and 4781 and write no `.env` file.

If either one is taken, check 5780 and 5781 the same way:

```
lsof -nP -iTCP:5780 -sTCP:LISTEN
lsof -nP -iTCP:5781 -sTCP:LISTEN
```

If both of those are free, write them to the clone's `.env`:

```
printf 'VITALS_READ_PORT=5780\nVITALS_INGEST_PORT=5781\n' > .env
```

From here on use 5780 wherever this file says 4780, and 5781 wherever it says 4781, in every command and in every address you print for the user. If 5780 or 5781 is taken as well, stop and ask the user which ports to use.

Only `npm start` reads `.env` by itself; the other scripts read the environment. So every `npm` command from here on starts with `set -a; [ -f .env ] && . ./.env; set +a;` on the same line. It exports the `.env` values when the file exists and does nothing when it does not.

### 4. Create the token

```
set -a; [ -f .env ] && . ./.env; set +a; npm run token:mint
```

This writes a token file, mode 600, at `~/Library/Application Support/vitals/token`. Never add `--force`. If a token already exists the command refuses to overwrite it; leave it alone and tell the user (their phone may already use it).

### 5. Start the receiver

```
set -a; [ -f .env ] && . ./.env; set +a; npm start
```

It runs in the foreground: give it its own terminal (or your tool's background mode) and leave it running. Run the rest from a second terminal in the `vitals-receiver` directory. The receiver opens two ports: the ingest port 4781 listens on the local network, so the phone can reach it; the dashboard port 4780 listens on 127.0.0.1 only, so only this Mac can open it.

Starting at login is opt-in. Only if a command named `lak` (launchagent-kit) is on the PATH, ask the user: «install it to start at login?». Only if they say yes, run this instead of `npm start`:

```
set -a; [ -f .env ] && . ./.env; set +a; npm run service:install
```

It creates a launchd job in the user's account that starts the receiver at login and survives reboots. If `lak` is not on the PATH, do not ask and do not try it: run in the foreground.

### 6. Check the dashboard listener

It must answer with HTTP status 200 (the last line printed). It can take a few seconds after the start; retry for up to 30 seconds.

```
curl -s -w '\n%{http_code}\n' http://127.0.0.1:4780/healthz
```

### 7. Send the user to the app, then print the receiver details

Tell the user, as written:

Install healthd on your iPhone: https://apps.apple.com/app/apple-store/id6820677924?pt=129585281&ct=sk-clawhub&mt=8

Export Now, the Shortcuts action and the silence alert are free. Automatic export, the delivery log and failure alerts are paid.

Then print these for the user, with the placeholders left exactly as written. Do not look up the address or the name yourself and do not fill them in:

- Destination, by address: `http://<lan-ip>:4781/ingest`
- Destination, by name (preferred, it survives a change of address): `http://<bonjour-name>:4781/ingest`
- Header name: `x-vitals-token`

`<bonjour-name>` is the Mac's Local hostname, shown in System Settings → General → Sharing.

### 8. The user reads the token

Tell the user to read the token themselves, in their own terminal, and type it into the app as the header value. You must not run this command and must not show its output:

```
cat "$HOME/Library/Application Support/vitals/token"
```

### 9. Connect the app

In healthd, the user sets the destination and the header and taps "Save & Test Connection". The first time, with a local address, the app shows "Local Network Access"; they tap "Continue", iOS asks for local-network permission, and they tap "Allow". Success reads "Receiver reached — replied 200". Wait for the user to report what the app shows.

If it fails: if the app says the receiver replied 401, the header name or value is wrong: the header name is `x-vitals-token` and the value must be typed again by the user from the token file. If there is no reply at all, the address is wrong, the receiver is not running (step 5), or the phone is not on the Mac's network. If local-network access was denied, the user opens Settings → Privacy & Security → Local Network, turns healthd on, then quits and reopens the app. If the first request right after answering "Allow" fails once, the user taps "Save & Test Connection" again.

### 10. Choose what to send

In healthd, the user opens "Metrics" and turns on the groups to send: "Activity", "Heart", "Body", "Sleep", "Vitals" and "Workouts". Each group first shows "Health Access"; they tap "Continue", the iOS Health sheet appears, and they allow the types. Wait for the user to report what the app shows.

If it fails: if Health access was denied, the user opens Settings → Privacy & Security → Health → healthd and turns the types on.

### 11. First export

In healthd, the user taps "Export Now". Success reads "Sent <n> samples". Wait for the user to report what the app shows.

If it fails: if the app says "Nothing to send", there are no samples in the window, or the group is off; the user checks step 10 and tries again.

### 12. Check the delivery on the Mac

In the second terminal, in the `vitals-receiver` directory, run this read-only per-day report. Today's row must show at least one delivery:

```
set -a; [ -f .env ] && . ./.env; set +a; npm run deliveries
```

If it fails: if no deliveries are listed, the Mac's firewall may be blocking incoming connections to node, the phone and the Mac may be on different networks, or the receiver terminal's log will show what arrived; read that log.

### 13. Open the dashboard

The user opens `http://127.0.0.1:4780` in a browser on the Mac and sees the data.

If it fails: if deliveries are listed but the dashboard is empty, the user should reload the page and check that the metric group is turned on in step 10. `npm run deliveries` counts refused requests too, so the connection test in step 9 must have said 200.

### No phone at hand

The dashboard runs with synthetic data and no phone (Ctrl-C stops it):

```
set -a; [ -f .env ] && . ./.env; set +a; npm run demo
```

Then the user opens `http://127.0.0.1:4790/`.
