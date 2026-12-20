---
name: besecurity-server
description: BeSecurity: protecting your own VPS over SSH so that you do not lock yourself out; changes nothing without «делай».
disable-model-invocation: true
---

# Your own server (VPS): plan, then «делай»

`<набор>` is the folder two levels above this file (in a Claude Code plugin — `${CLAUDE_PLUGIN_ROOT}`; if the text still literally contains `${CLAUDE_PLUGIN_ROOT}`, find the file with the Glob `**/plugins/cache/besecurity/besecurity/*/knowledge/server.md` in `~/.claude` or in the folder from `CLAUDE_CODE_PLUGIN_CACHE_DIR` / `CLAUDE_CONFIG_DIR`). All commands, configs and the order of steps — [server.md](../../knowledge/server.md); items С1–С11 — [12-server.md](../../knowledge/checklist/12-server.md).

The main goal is **to lock out neither the person nor their site**. Not only people reach the server over SSH: tunnels (autossh, sslh, stunnel), deploys from CI, backups, other servers. Close a port they use — and the site may stop opening. The person is not an admin: explain every command in one line.

## How to connect

- Claude Code on the person's computer: every command is `ssh -o BatchMode=yes -o ConnectTimeout=10 [-p ПОРТ] пользователь@сервер 'команда'`. `BatchMode=yes` — never ask for a password: if key login does not work, the command fails at once instead of hanging. Then help the person set up key login (server.md, section 3) — they do it themselves.
- You have no login, and the person does not want to set it up — give them the recon commands in one block (server.md, section 1 and «Who else uses port 22» in section 5). They run them in their SSH window and send the output; you write the plan from the output. The steps after «делай» they also run themselves, one at a time, and send the output of each.
- The agent runs on the server itself — commands directly.
- `sudo` asks for a password — you do not enter passwords and do not set up `NOPASSWD: ALL`. You show the command, the person runs it in their window and sends the output.
- The person's SSH window is not yours: you do not close it and do nothing in it that would drop it.

## If you are a subagent

You cannot ask in the middle of the work: you do only recon, write the plan and finish. Changes — only if your task has «делай», and only up to the nearest WAIT. You do not write the file `.besecurity/server-<дата>.md`: return its text, the main session will write the file.

## Steps

1. **Recon (you change nothing).** The number of unique IPs with failed logins per day and the top 10 (server.md, section 1); the OS and its version; the SSH port and `systemctl is-active ssh.socket` (this tells you how to restart); `sudo sshd -T | grep -Ei '^port|^listenaddress|passwordauthentication|permitrootlogin'`; the firewall and the ports open to the outside (`sudo ss -tlnp`); whether Docker publishes ports on `0.0.0.0`; who the app's services run as (`ps`, units, Docker); whether Fail2Ban, CrowdSec, unattended-upgrades are installed; whether the host has a web console (ask).
   - **Who else uses SSH** — the commands in server.md, section 5, «Who else uses port 22»: successful logins over the week and from which addresses, live connections of sshd, sslh, stunnel, autossh, their configs, the keys in `authorized_keys`, cron. A login from `::1` or `127.0.0.1` is a local proxy (sslh, stunnel) or a tunnel, not a person. Who listens on 80 and 443: if sslh is there, SSH sits on that port too.
   - **Ask the person** with one question: «Кто ещё заходит на сервер по SSH, кроме тебя: туннели, деплой из GitHub Actions или другого CI, бэкапы, другие серверы, твои скрипты?» The answer and the command output — into the plan.

   A summary in plain words and a plan following the steps of server.md, section 5. **WAIT for «делай».**
2. **Snapshot and backups.** Ask for a server snapshot in the hosting panel. Backups of `sshd_config`, `sshd_config.d` and the firewall rules — only if there are no backups yet (step 2 of the table). Show `ls -l` of the backups.
3. **Key-only login** (section 3). `sudo sshd -t` before the restart. **WAIT**: the person logs in in a second window.
4. **Second port 22022, 22 stays** (steps 4–5 of the table; not 2222). Open the port in ufw and remind the person to open it in the hosting panel's firewall. Restart: if `ssh.socket` is active — `sudo systemctl daemon-reload && sudo systemctl restart ssh.socket`, otherwise `sudo systemctl restart ssh`. `sudo ss -tlnp` shows both ports. **WAIT**: the person has logged in on 22022 themselves in a second window and said so.
5. **Port 22** (step 7 of the table) — only based on the recon results:
   - Only the person uses 22 — remove 22. Endlessh — only if the person asked for it themselves (section 4). **WAIT** for confirmation of login on 22022.
   - Local services use 22 (sslh, stunnel hand SSH to `::1:22` or `127.0.0.1:22`) — 22 is not needed from outside, but do not remove it entirely either: keep it only on localhost (`ListenAddress`, server.md, section 5) or first move the service to 22022 in its config. A separate plan and a separate «да».
   - 22 is used from outside (a tunnel from another server, deploys, backups) — first the person moves each of them to 22022 and checks that it works; only then is 22 closed.
   - Not sure, or the person does not know — **you do not touch 22**. Key-only login (step 3) is already the main protection: port 22 with keys is no more dangerous than 22022.
6. **Fail2Ban** with `ignoreip` and port 22022 (`backend = systemd` on Debian 12). Check: `sudo fail2ban-client status sshd`. If SSH also comes through sslh or stunnel without transparent mode — write honestly that Fail2Ban does not protect this path (server.md, section 4, «If SSH comes through sslh»), and that the protection there is key-only login.
7. **CrowdSec**: download the install script to a file, show it, run it after «да» (not `curl | sh` blindly); the firewall bouncer; `cscli collections list` — whether `linux` and `sshd` are there; your own IP in the allowlist; the person is not among the bans.
8. **Auto-updates** (section 7). If `/var/run/reboot-required` exists — the person does the reboot themselves.
9. **Services not as root** (section 2) — a separate plan and a separate «да»: it can take the site down. After it — check the site.

Every step: command → a "what it does" line → output → the check from the server.md table. The check failed — stop, roll back this step, report.

## Not allowed

- Touching ports 80 and 443, the app itself and its database (except step 9 after «да»). If sslh listens on 80 or 443 — you do not touch its config either: both the site and SSH go through it.
- Turning off the firewall entirely, `ufw reset`, `iptables -F`.
- Printing the contents of `.env` and other files with keys.
- Removing port 22 or turning on Endlessh until the person has confirmed login on the new port themselves **and** until it is found out that nobody else uses 22 (step 5).
- Removing `127.0.0.1/8 ::1` from Fail2Ban's `ignoreip` or turning off `ignoreself` if SSH comes through sslh or stunnel: the ban will land on localhost and cut off all SSH through them.
- Installing anything except: fail2ban, crowdsec, the crowdsec bouncer, unattended-upgrades, lynis, endlessh (the last one — only on request).

## At the end

Write `.besecurity/server-<ГГГГ-ММ-ДД>.md` on the person's computer (not on the server):

- what was there at recon (unique IPs per day, top IPs, open ports, what runs as root, **who else uses SSH and through which port**) and what it is now;
- the status of the services and autostart (`systemctl is-enabled fail2ban crowdsec`);
- how to log in now: `ssh -p 22022 пользователь@сервер`; what is left on 22 and why;
- **the rollback command** for their system (sample and order — server.md, section 5) and how to unban yourself (section 4);
- items С1–С17: ✓ / ✗ / ?; if the server has Docker — also Н1–Н4, if the site is behind Cloudflare — А11;
- if the person allowed installing Lynis — the main warnings of `sudo lynis audit system` and which of them are worth doing.

Update `.besecurity/state.md`.
