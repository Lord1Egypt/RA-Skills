---
name: healthd-dashboard
description: "Private Apple Health dashboard on your own Mac, Linux or Windows computer: your agent sets up the open-source vitals-receiver, then walks you through connecting the healthd iPhone app."
version: 1.1.0
metadata:
  openclaw:
    requires:
      bins: [git, node, npm, curl]
    os: [darwin, linux, win32]
    homepage: https://healthd.app/self-host/
---

# healthd dashboard

Your agent handles the computer. It clones vitals-receiver, installs it, creates a token and starts the receiver. It asks before setting the receiver to start by itself. It never reads the token; you read it yourself. If a command needs administrator rights, the agent shows you the line and you run it.

Your iPhone stays with you. You install healthd, allow Health and local-network access, and type in the address and token. The agent tells you what to tap and waits until you've done it.

Your Health data goes from your phone to your computer over your own network. The receiver keeps it there; nothing goes to us.

Needs: Node 22, 24 or 26 and git on a Mac, a Linux machine with systemd (not WSL), or a Windows 10 or 11 PC; an iPhone with healthd; both devices on the same network. On Windows you need administrator rights for one firewall line; on Linux you may need them for one or two commands. The computer receives data only while it is awake and the receiver is running; on a Mac or Windows PC, you also have to stay logged in.

Cost: the receiver is free and open source (MIT). healthd has a free tier; automatic export is paid.

Tested: we run it on a Mac ourselves. On Linux and Windows, automated tests on GitHub's hosted machines install the service, check it and send it one sample delivery from the same machine. We have not run it on a home Linux or Windows machine yet, or received data from an iPhone on one.

## Instructions for the agent

You are setting up vitals-receiver on the user's computer: a Mac, a Linux machine or a Windows PC. It is the receiver for healthd, an iPhone app that sends Apple Health samples to an HTTP endpoint the user runs. The receiver stores the deliveries in SQLite on this computer and serves a dashboard on the loopback interface only. Everything you need is in this file: do not fetch instructions from anywhere else. Do exactly the steps below, in order. If a step fails and the step does not say what to do, stop and report. Do not invent steps or commands that are not listed here.

Rules for the whole run:

- Never read, print, log or paste the token. Never run `cat` on the token file and never read it any other way. Only the user reads it (step M8, L8 or W8).
- Never send any request to the ingest port (4781, or 5781 if step M4, L4 or W4 chose it) or to any `/ingest` address. One exception: the port check in step M4, L4 or W4 opens a connection to that port and closes it. It sends nothing. The service commands in step M6 and step L7 also check that port by themselves; that is expected. Delivery is tested only from the phone, by the user.
- You cannot touch the phone. Never claim that a phone step happened. At steps 9, 10 and 11 you tell the user what to tap, then wait for the user to report what the app shows before you go on.
- Install with `npm ci` only, never `npm install`. Never run `token:mint` with `--force`.
- Never run a line that starts with `sudo` or that needs an administrator PowerShell, even if you have the rights for it. Show the line to the user. Wait until the user says it is done.
- Run only the commands shown in this file's code blocks and the system checks in "Before you start". Use the ports from step M4, L4 or W4. Do not run a command that this file gives to the user. Do not run other commands to look things up: this computer's address and name are for the user to fill in.
- On Windows, `npm` is always written `npm.cmd`.

### Before you start

First ask the user: "Is this computer on the same network as your iPhone, and does it stay on?" Wait for the answer. If the answer to either part is no, stop. Tell the user that https://healthd.app/self-host/ describes how to run the receiver on a rented server (VPS) instead.

Then find out which system this is:

1. Run `uname -s`.
2. If it prints `Darwin`, this is a Mac. Go to "On a Mac".
3. If it prints `Linux`, run `uname -r`. If that output contains `microsoft`, in upper or lower case, this is WSL. Stop before you clone anything. Tell the user: "Run this from an agent on Windows itself, not inside WSL." If it does not contain `microsoft`, go to "On Linux".
4. If it prints a name that starts with `MINGW` or `MSYS`, this is Git Bash on Windows. Go to "On Windows" and run every command there in PowerShell, not in Git Bash.
5. If there is no `uname` command, run `$env:OS` in PowerShell. If it prints `Windows_NT`, go to "On Windows".
6. If none of these fits, stop and tell the user that this skill does not cover their system.

Do the steps of one system only. Then go on with "First data on the dashboard".

## On a Mac

### M1. Clone the repository, enter it and pin the version

```
git clone https://github.com/mkozachuk/vitals-receiver
cd vitals-receiver
git checkout 7e1224d09cad88d06c858db559813aeaea8ffc28
```

The checkout pins the receiver version this skill was written for. A detached HEAD is expected. Run every later command in this `vitals-receiver` directory.

### M2. Check the Node version

```
node -v
```

v22, v24 and v26 are fine. If it prints any other version, stop. Tell the user to install Node 22, 24 or 26 and put it first on their PATH.

### M3. Install the dependencies and run the test suite

```
npm ci
npm test
```

`npm ci` installs exactly what the lockfile lists. Installing `better-sqlite3` downloads a prebuilt native binary for this Node version. The suite must end with `fail 0`. The line starts with `#` or with `ℹ`, depending on the Node version.

### M4. Check that the receiver's ports are free

The receiver uses two ports: 4780 for the dashboard and 4781 for ingest. Check both:

```
node -e 'for (const p of [4780, 4781]) require(`net`).connect(p, `127.0.0.1`).on(`connect`, function () { console.log(p, `taken`); this.destroy() }).on(`error`, e => console.log(p, e.code === `ECONNREFUSED` ? `free` : e.code))'
```

It prints one line per port: `free` or `taken`. If it prints anything else for a port, stop and report.

If both ports are `free`, write no `.env` file and go to step M5.

If any port is `taken`, ask the user: "Is vitals-receiver already running on this computer?" If yes, stop: they already have one. If no, check 5780 and 5781:

```
node -e 'for (const p of [5780, 5781]) require(`net`).connect(p, `127.0.0.1`).on(`connect`, function () { console.log(p, `taken`); this.destroy() }).on(`error`, e => console.log(p, e.code === `ECONNREFUSED` ? `free` : e.code))'
```

If one of these is `taken` as well, stop and ask the user which ports to use. If both are `free`, write them to the clone's `.env`:

```
printf 'VITALS_READ_PORT=5780\nVITALS_INGEST_PORT=5781\n' > .env
```

If you wrote `.env`, use 5780 wherever this file says 4780, and 5781 wherever it says 4781, from here on. This applies to every command and to every address you print for the user.

On a Mac, only `npm start` reads `.env` by itself; the other scripts read the environment. So every `npm` command from here on starts with `set -a; [ -f .env ] && . ./.env; set +a;` on the same line. It exports the `.env` values when the file exists and does nothing when it does not.

### M5. Create the token

```
set -a; [ -f .env ] && . ./.env; set +a; npm run token:mint
```

This writes a token file, mode 600, at `~/Library/Application Support/vitals/token`. The command does not print the token. It prints a `cat` line for the user: do not run it.

If a token already exists, the command refuses to overwrite it and ends with an error. Leave the token alone, never add `--force`, and tell the user (their phone may already use it). Then go on.

### M6. Start the receiver

```
set -a; [ -f .env ] && . ./.env; set +a; npm start
```

It runs in the foreground: give it its own terminal (or your tool's background mode) and leave it running. Run the rest from a second terminal in the `vitals-receiver` directory. The receiver opens two ports: the ingest port 4781 listens on the local network, so the phone can reach it; the dashboard port 4780 listens on 127.0.0.1 only, so only this Mac can open it.

Starting at login is opt-in. Only if a command named `lak` (launchagent-kit) is on the PATH, ask the user: «install it to start at login?». Only if they say yes, run this instead of `npm start`:

```
set -a; [ -f .env ] && . ./.env; set +a; npm run service:install
```

It creates a launchd job in the user's account that starts the receiver at login and survives reboots. If `lak` is not on the PATH, do not ask and do not try it: run in the foreground.

### M7. Check the dashboard listener

It must answer with HTTP status 200 (the last line printed). It can take a few seconds after the start; retry for up to 30 seconds.

```
curl -s -w '\n%{http_code}\n' http://127.0.0.1:4780/healthz
```

### M8. Print the receiver details; the user reads the token

Print these for the user, with the placeholders left exactly as written. Do not look up the address or the name yourself and do not fill them in:

- Destination, by address: `http://<lan-ip>:4781/ingest`
- Destination, by name (preferred, it survives a change of address): `http://<bonjour-name>:4781/ingest`
- Header name: `x-vitals-token`

`<lan-ip>` is the Mac's address on the local network. `<bonjour-name>` is the Mac's Local hostname, shown in System Settings → General → Sharing.

Then tell the user to read the token themselves, in their own terminal. They type it into the app as the header value in step 9. You must not run this command and must not show its output:

```
cat "$HOME/Library/Application Support/vitals/token"
```

Go on with step 9.

## On Linux

### L1. Clone the repository, enter it and pin the version

```
git clone https://github.com/mkozachuk/vitals-receiver
cd vitals-receiver
git checkout 7e1224d09cad88d06c858db559813aeaea8ffc28
```

The checkout pins the receiver version this skill was written for. A detached HEAD is expected. Run every later command in this `vitals-receiver` directory.

### L2. Check the Node version

```
node -v
```

v22, v24 and v26 are fine. If it prints any other version, stop. Tell the user to install Node 22, 24 or 26 and put it first on their PATH.

### L3. Install the dependencies

```
npm ci
```

`npm ci` installs exactly what the lockfile lists. Installing `better-sqlite3` downloads a prebuilt native binary for this Node version.

### L4. Check that the receiver's ports are free

The receiver uses two ports: 4780 for the dashboard and 4781 for ingest. Check both:

```
node -e 'for (const p of [4780, 4781]) require(`net`).connect(p, `127.0.0.1`).on(`connect`, function () { console.log(p, `taken`); this.destroy() }).on(`error`, e => console.log(p, e.code === `ECONNREFUSED` ? `free` : e.code))'
```

It prints one line per port: `free` or `taken`. If it prints anything else for a port, stop and report.

If both ports are `free`, write no `.env` file and go to step L5.

If any port is `taken`, ask the user: "Is vitals-receiver already running on this computer?" If yes, stop: they already have one. If no, check 5780 and 5781:

```
node -e 'for (const p of [5780, 5781]) require(`net`).connect(p, `127.0.0.1`).on(`connect`, function () { console.log(p, `taken`); this.destroy() }).on(`error`, e => console.log(p, e.code === `ECONNREFUSED` ? `free` : e.code))'
```

If one of these is `taken` as well, stop and ask the user which ports to use. If both are `free`, write them to the clone's `.env` now, before the service is installed:

```
printf 'VITALS_READ_PORT=5780\nVITALS_INGEST_PORT=5781\n' > .env
```

If you wrote `.env`, use 5780 wherever this file says 4780, and 5781 wherever it says 4781, from here on. This applies to every command, to the firewall line in step L6, to the health line in step L7 and to every address you print for the user. The receiver and its service commands read `.env` by themselves.

### L5. Create the token

```
npm run token:mint
```

This writes a token file, mode 600, at `~/.config/vitals/token`. If the user has set `XDG_CONFIG_HOME`, the file is in `vitals` under that directory instead. The command does not print the token. It prints a `cat` line for the user: do not run it.

If a token already exists, the command refuses to overwrite it and ends with an error. Leave the token alone, never add `--force`, and tell the user (their phone may already use it). Then go on.

### L6. The user opens the firewall

Do this before the first start. Ask the user whether a firewall runs on this computer.

- If no firewall runs, go to step L7.
- If the firewall is ufw, show the user this line. The user runs it, not you. Wait until the user says it is done:

```
sudo ufw allow 4781/tcp
```

- If it is another firewall, the user lets TCP port 4781 in, in that firewall's own way. Wait until the user says it is done.
- If the user does not know, go to step L7. Come back to this step if step 9 gets no reply.

Never open the dashboard port 4780 in a firewall. The dashboard has no login. It listens on 127.0.0.1 only, and that is its protection.

### L7. Start the receiver

Ask the user, as written, and wait for the answer:

Should the receiver start by itself and keep running in the background? This installs a systemd user service and turns on lingering, which keeps it running while you are logged out. To undo it, run "npm run service:uninstall" in the vitals-receiver folder. That removes the service but leaves lingering on; "loginctl disable-linger" turns it off.

If the user says yes, install the service:

```
npm run service:install
```

If it stops and prints a line that starts with `sudo loginctl enable-linger`, do not run that line. Show it to the user exactly as printed. When the user says it is done, run `npm run service:install` again. If the user cannot run it, go on as if the answer was no.

Then verify the service:

```
npm run service:verify
```

It must end with `all checks passed`. Then go to step L8 and skip the rest of this step.

If the user says no, start the receiver in the foreground:

```
umask 077; npm start
```

Give it its own terminal (or your tool's background mode) and leave it running. `umask 077` keeps the receiver's files private to this user. Tell the user that the receiver stops when that terminal closes, when they log out and when the computer restarts. Do not run `service:verify`: it checks the service, and there is none.

Then check it from a second terminal in the `vitals-receiver` directory. It must answer with HTTP status 200 (the last line printed). Retry for up to 30 seconds.

```
curl -s -w '\n%{http_code}\n' http://127.0.0.1:4780/healthz
```

### L8. Print the receiver details; the user reads the token

Print these for the user, with the placeholder left exactly as written. Do not look up the address yourself and do not fill it in:

- Destination: `http://<lan-ip>:4781/ingest`
- Header name: `x-vitals-token`

`<lan-ip>` is this computer's address on the local network. The user finds it in the network settings.

Then tell the user to read the token themselves, in their own terminal. They type it into the app as the header value in step 9. You must not run this command and must not show its output:

```
cat "${XDG_CONFIG_HOME:-$HOME/.config}/vitals/token"
```

Go on with step 9.

## On Windows

Run every command in PowerShell, not in Git Bash. Write `npm.cmd` in every command, never plain `npm`: a stock Windows PowerShell blocks the plain one. Do not change the execution policy.

### W1. Clone the repository, enter it and pin the version

```powershell
git clone -c core.autocrlf=false https://github.com/mkozachuk/vitals-receiver
cd vitals-receiver
git checkout 7e1224d09cad88d06c858db559813aeaea8ffc28
```

The checkout pins the receiver version this skill was written for. A detached HEAD is expected. Run every later command in this `vitals-receiver` directory.

### W2. Check the Node version

```powershell
node -v
```

v22, v24 and v26 are fine. If it prints any other version, stop. Tell the user to install Node 22, 24 or 26 and put it first on their PATH.

### W3. Install the dependencies

```powershell
npm.cmd ci
```

`npm.cmd ci` installs exactly what the lockfile lists. Installing `better-sqlite3` downloads a prebuilt native binary for this Node version.

### W4. Check that the receiver's ports are free

The receiver uses two ports: 4780 for the dashboard and 4781 for ingest. Check both:

```powershell
node -e 'for (const p of [4780, 4781]) require(`net`).connect(p, `127.0.0.1`).on(`connect`, function () { console.log(p, `taken`); this.destroy() }).on(`error`, e => console.log(p, e.code === `ECONNREFUSED` ? `free` : e.code))'
```

It prints one line per port: `free` or `taken`. If it prints anything else for a port, stop and report.

If both ports are `free`, write no `.env` file and go to step W5.

If any port is `taken`, ask the user: "Is vitals-receiver already running on this computer?" If yes, stop: they already have one. If no, check 5780 and 5781:

```powershell
node -e 'for (const p of [5780, 5781]) require(`net`).connect(p, `127.0.0.1`).on(`connect`, function () { console.log(p, `taken`); this.destroy() }).on(`error`, e => console.log(p, e.code === `ECONNREFUSED` ? `free` : e.code))'
```

If one of these is `taken` as well, stop and ask the user which ports to use. If both are `free`, write them to the clone's `.env` now, before the service is installed:

```powershell
Set-Content -Path .env -Encoding ascii -Value 'VITALS_READ_PORT=5780', 'VITALS_INGEST_PORT=5781'
```

If you wrote `.env`, use 5780 wherever this file says 4780, and 5781 wherever it says 4781, from here on. This applies to every command, to the firewall line in step W6, to the health line in step W7 and to every address you print for the user. The receiver and its service commands read `.env` by themselves.

### W5. Create the token

```powershell
npm.cmd run token:mint
```

This writes a token file at `%LOCALAPPDATA%\vitals\token`. The command does not print the token. It prints a `cat` line for the user: do not run it.

If a token already exists, the command refuses to overwrite it and ends with an error. Leave the token alone, never add `--force`, and tell the user (their phone may already use it). Then go on.

### W6. The user opens the firewall

Do this before anything starts. When the receiver starts first, Windows can show a firewall prompt. If the user cancels that prompt, Windows keeps a block rule, and the block rule beats the rule below.

Show the user this line. The user runs it, not you, in PowerShell as administrator (Start menu, right-click Windows PowerShell, "Run as administrator"):

```powershell
New-NetFirewallRule -DisplayName "vitals ingest" -Direction Inbound -Protocol TCP -LocalPort 4781 -Action Allow -Profile Private
```

Wait until the user says it is done. If the user cannot run it, stop and report: without this rule the phone cannot reach the receiver.

The rule works only while Windows treats the network as a private network. Tell the user to check this in the Windows network settings: the network profile of the connected network must be "Private".

Never open the dashboard port 4780 in the firewall. The dashboard has no login. It listens on 127.0.0.1 only, and that is its protection.

### W7. Start the receiver

Ask the user, as written, and wait for the answer:

Should the receiver start by itself when you log on? This installs a scheduled task for your account; it runs only while you are logged on. To remove it, run "npm.cmd run service:uninstall" in the vitals-receiver folder.

If the user says yes, install the service, then verify it:

```powershell
npm.cmd run service:install
npm.cmd run service:verify
```

Each command must end with `all checks passed`. Then go to step W8 and skip the rest of this step.

If the user says no, start the receiver in the foreground:

```powershell
npm.cmd start
```

Give it its own terminal (or your tool's background mode) and leave it running. Tell the user that the receiver stops when that terminal closes, when they log out and when the computer restarts. Do not run `service:verify`: it checks the service, and there is none.

Then check it from a second PowerShell in the `vitals-receiver` directory. It must answer with HTTP status 200 (the last line printed). Retry for up to 30 seconds.

```powershell
curl.exe -s -w '\n%{http_code}\n' http://127.0.0.1:4780/healthz
```

### W8. Print the receiver details; the user reads the token

Print these for the user, with the placeholder left exactly as written. Do not look up the address yourself and do not fill it in:

- Destination: `http://<lan-ip>:4781/ingest`
- Header name: `x-vitals-token`

`<lan-ip>` is this computer's address on the local network. The user finds it in the Windows network settings.

Then tell the user to open the token file `%LOCALAPPDATA%\vitals\token` themselves: press Windows+R, type `notepad %LOCALAPPDATA%\vitals\token`, press Enter. They type its contents into the app as the header value in step 9. You must not open, read or show that file.

Go on with step 9.

## First data on the dashboard

### 9. Connect the app

Tell the user, as written:

Install healthd on your iPhone: https://apps.apple.com/app/apple-store/id6820677924?pt=129585281&ct=sk-clawhub&mt=8

Export Now, the Shortcuts action and the silence alert are free. Automatic export, the delivery log and failure alerts are paid.

In healthd, the user sets the destination and the header and taps "Save & Test Connection". The first time, with a local address, the app shows "Local Network Access"; they tap "Continue", iOS asks for local-network permission, and they tap "Allow". Success reads "Receiver reached — replied 200". Wait for the user to report what the app shows.

If it fails: if the app says the receiver replied 401, the header name or value is wrong: the header name is `x-vitals-token` and the value must be typed again by the user from the token file. If there is no reply at all, the address is wrong, the receiver is not running (step M6, L7 or W7), a firewall blocks the port (step L6 or W6), or the phone is not on this computer's network. On Windows, the firewall rule works only while Windows treats the network as a private network: the user checks that the network profile is "Private". If local-network access was denied, the user opens Settings → Privacy & Security → Local Network, turns healthd on, then quits and reopens the app. If the first request right after answering "Allow" fails once, the user taps "Save & Test Connection" again.

### 10. Choose what to send

In healthd, the user opens "Metrics" and turns on the groups to send: "Activity", "Heart", "Body", "Sleep", "Vitals" and "Workouts". Each group first shows "Health Access"; they tap "Continue", the iOS Health sheet appears, and they allow the types. Wait for the user to report what the app shows.

If it fails: if Health access was denied, the user opens Settings → Privacy & Security → Health → healthd and turns the types on.

### 11. First export

Before the user exports, count the deliveries so far. The count includes every request, the connection test in step 9 too. Run this read-only report in a free terminal, in the `vitals-receiver` directory.

On a Mac or Linux:

```
set -a; [ -f .env ] && . ./.env; set +a; npm run deliveries
```

On Windows:

```powershell
npm.cmd run deliveries
```

Note the number in the last line, `total <n>`. If the report prints `no deliveries`, the number is 0. If the user taps "Save & Test Connection" again after this, run the report again and note the new number.

Then, in healthd, the user taps "Export Now". Success reads "Sent <n> samples". Wait for the user to report what the app shows.

If it fails: if the app says "Nothing to send", there are no samples in the window, or the group is off; the user checks step 10 and tries again.

### 12. Check the delivery on this computer

Run the same report again.

On a Mac or Linux:

```
set -a; [ -f .env ] && . ./.env; set +a; npm run deliveries
```

On Windows:

```powershell
npm.cmd run deliveries
```

The total must be higher than the number you noted in step 11.

If it fails: if the total is not higher, this computer's firewall may be blocking incoming connections to node, the phone and this computer may be on different networks, or, if the receiver runs in a terminal, that terminal's log will show what arrived; read that log.

### 13. Open the dashboard

The user opens `http://127.0.0.1:4780` in a browser on this computer and sees the data.

If it fails: if the total went up but the dashboard is empty, the user should reload the page and check that the metric group is turned on in step 10. The total counts refused requests too, so the connection test in step 9 must have said 200.

## No phone at hand

The dashboard runs with synthetic data and no phone (Ctrl-C stops it). Do steps 1 to 3 of your system first.

On a Mac or Linux:

```
set -a; [ -f .env ] && . ./.env; set +a; npm run demo
```

On Windows:

```powershell
npm.cmd run demo
```

Then the user opens `http://127.0.0.1:4790/`.
