# What kudo does not do, and what it cannot see

Tell the user the points that matter for their job. A check that did not run is "not assessed". That is never the same as "no problem".

## By design

- **No login, no exploit, no denial of service, no password guessing.** So kudo does not see what is only visible after a login, such as shares of Windows or the settings of an SSH server.
- **No tests of web applications.** Injection, cross-site scripting, broken access control and logic errors need another kind of test.
- **A version number is only a hint.** Vendors fix holes without a new version. Such a report stays an open question until the owner names the installed package. For the same reason, the checks for known vulnerabilities are never shown as complete.
- **No new hosts.** kudo scans what is on the list. Other names that it comes across are reported, not scanned.

## What stays open

| Situation | What happens |
|---|---|
| A firewall blocks the scanner partway | kudo asks some ports again. What is silent then is only partly known. Scan again from another address |
| A website refuses most requests, or answers everything in the same way | Its checks are open, with the reason |
| A host answers on more than 1,000 ports | Usually a firewall that answers for everything. kudo notes it and runs no other tool there |
| Printers | Ports 9100 to 9107 get no data, because real printers would print it |
| Services on IPv6 | Some checks run only for IPv4. In Docker Desktop on a Mac, IPv6 targets usually cannot be reached |
| Remote Desktop | Its TLS settings stay open. kudo says whether Network Level Authentication is required |
| Programs that nobody can name | They are listed as open questions for the owner |
| Names that change their address during the scan | kudo stays at the approved addresses, and says so at the end |

## About the review

- It was measured on an invented scan with known answers: in eight reviews, all 96 decisions were right. Seven of them were done by Claude and one by Codex. A real scan is larger and less clear. The approval of a person is the safety net.
- Two reviews can rate the same issue differently by one level.
- The agents can write an explanation that sounds right and is not. kudo checks the IDs, the evidence and the numbers, but not every sentence. Read the texts before you approve them.
- The final approval is a name that somebody typed. It is no signature.
- A text in the logs can try to instruct an agent. kudo looks for such texts and reports them, and the agents know that they must not follow them. In Claude Code, they could do little: they only read, and only the files of their task. In other programs, an agent can have a shell and the network.
- **kudo masks the secrets that it recognises,** such as passwords behind a name, keys, tokens and hashes. It cannot recognise all of them, and it does not mask personal data. So the AI service can get some of it, and the consent of the client has to cover that.

## About the machine

- While a scan runs, every account on the machine can see the targets in the list of running programs. Scan from a machine on which only you have an account.
- The scanners read what strangers send. They run in a container that sees only the folder of this one job and has no rights on the machine, except for raw network packets. In this folder it can write only where a scan writes. So a scanner that has been taken over could change the lists and the results of this job, also those of earlier scans, but no review, no report and no approval of a finding. On Linux, the container uses the network of the machine, so such a scanner could also reach services that listen only there. Some scanners contain parts with known holes that have no fix yet. Keep the skill up to date, and scan from a machine that has no other tasks.
- The guard in Claude Code asks before a scan, keeps the original output closed, and lets only kudo change its results. It stops mistakes and simple tricks. It is no sandbox. It recognises a job in the folder `engagements`. In another folder, named with `--folder`, it protects only names that kudo itself gives, such as `R-20261228-01`. Other programs have no guard: there, only the instructions of the skill ask the user first.

## How long it takes

A scan with 14 addresses and 39 websites took 44 minutes. Nuclei needs about three minutes for each website, four at a time, so 100 websites take more than an hour. `--quick` shortens only the port scan. A review of a small scan takes about half an hour.
