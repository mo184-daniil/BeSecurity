# Securing your own server (VPS)

> Needed only if the app runs on your own server: Hetzner, Timeweb, Selectel, DigitalOcean and the like. On Vercel, Netlify, Supabase and other clouds the platform looks after the server — then skip this.
> This file holds the details for items С1–С17 ([12-server.md](checklist/12-server.md)), А11 "server behind Cloudflare" ([09-exposed.md](checklist/09-exposed.md)) and Н1–Н4 ([20-docker.md](checklist/20-docker.md)). The procedure with its stops is the skill `besecurity-server` ([SKILL.md](../skills/besecurity-server/SKILL.md)); in Claude Code the agent `server-hardening` runs it.
> The commands are for Debian and Ubuntu and run on the server (bash). Programs that are not in the skill's install list (nmap, rkhunter, AIDE, auditd, Tailscale, cloudflared, Trivy) are marked "the person installs it themselves": the agent only suggests the command. Current as of 04.12.2026.

## Do not: three traps that take the site down or lock you out

1. **`net.ipv4.ip_forward=0` on a server with Docker or Tailscale.** CIS gives this advice and it shows up in Lynis reports. Docker turns packet forwarding on by itself at start (its documentation says so): without it containers have no network and a site in a container goes down. Tailscale as an exit node or subnet router stops working too. The other network settings from section 7 do not cause this problem.
2. **A firewall ban based on the nginx log when the site is behind Cloudflare.** All visitors reach the server from Cloudflare addresses. Fail2Ban or the CrowdSec firewall bouncer will ban such an address — and the site disappears for everyone who comes through that Cloudflare node. First set up the visitor's real IP in nginx (section 12), and ban in Cloudflare itself (`crowdsec-cloudflare-bouncer`) or in nginx (`crowdsec-nginx-bouncer`). A ban by SSH (jail `sshd`) is not affected: SSH goes around Cloudflare.
3. **Appending to `/etc/docker/daemon.json` with `echo … | tee -a`.** The file is one JSON object; a second piece at the end makes it broken, and after a restart Docker does not start, taking all containers with it. Edit only the whole file, with a backup and a check (section 13).

## 1. Is anyone attacking me — one command (С1)

Log in to the server over SSH and count how many **different IPs** tried to log in in the last 24 hours:

```
sudo journalctl -u ssh -u sshd --since "24 hours ago" | grep -E "Invalid user|Failed password|authenticating user" | grep -oE "[0-9a-fA-F.:]+ port [0-9]+" | awk '{print $1}' | sort -u | wc -l
```

Why not the number of lines: an attempt with a non-existent login writes two lines ("Invalid user …" and "Failed password for invalid user …"), and after password login is turned off there are almost no "Failed password" lines, even though bots keep knocking. The address is taken from the words "<address> port <number>" — so both IPv4 and IPv6 are counted.

Top 10 IPs (each attempt may be counted twice for the same reason):

```
sudo journalctl -u ssh -u sshd --since "24 hours ago" | grep -E "Failed password|Invalid user" | grep -Eo "from [0-9a-fA-F.:]+" | sort | uniq -c | sort -rn | head -10
```

If `journalctl` printed nothing, the log may be in the file `/var/log/auth.log` (replace `sudo journalctl …` with `sudo cat /var/log/auth.log`). On Debian 12 and newer without rsyslog this file does not exist — then only `journalctl`.

**How to read it.** Tens, hundreds and even thousands of attempts a day are the normal background of a public IP. Bots try passwords around the clock on every server; nobody is hunting you personally. The real danger is different: if password login is on, a bot will sooner or later guess it. The main defence is key-only login (section 3). Fail2Ban and CrowdSec only remove noise and cut bots off in advance.

## 2. Most important: services not as root (С2)

This matters more than ports and traps. If the app runs as root, any hole in its code (file upload, SSRF — the server making a request to an address chosen by the attacker, injection) immediately gives the attacker the whole server: all keys from all `.env` files, the database, backups and other projects on the same machine. If the app runs as a separate user, the attacker gets only that user's rights.

**Check:**

```
ps -eo user,comm | grep -Ei "node|python|uvicorn|gunicorn|java|bun|deno"
```

The first column must not be `root`. For Docker: `docker ps -q | xargs -r docker inspect --format '{{.Name}} user={{.Config.User}}'`. An empty `user=` means root inside the container.

**How to fix** (only after a separate «да»: it can break the app's startup):

1. Create a user for the app: `sudo useradd --system --create-home --shell /usr/sbin/nologin app`.
2. Give it the app folder: `sudo chown -R app:app /opt/app`.
3. Close `.env` to everyone else: `sudo chmod 600 /opt/app/.env`. If the keys are passed through `EnvironmentFile=`, the file may belong to root: systemd reads it itself before the service starts.
4. Set the user in the systemd unit (`sudo systemctl edit --full имя-службы`):

```ini
[Service]
User=app
Group=app
WorkingDirectory=/opt/app
EnvironmentFile=/opt/app/.env
ExecStart=/opt/app/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
NoNewPrivileges=true
PrivateTmp=true
```

5. `sudo systemctl daemon-reload && sudo systemctl restart имя-службы`, then check the site again and the `ps` command from the start of the section.
6. Rate the service's protection: `systemd-analyze security имя-службы`. The lower the number, the better. Add the extra lines (`ProtectSystem=strict`, `ProtectHome=true`, `ReadWritePaths=`) one at a time and after each one check that the app works.

The app must listen on `127.0.0.1`, and nginx or Caddy serves it to the outside. Then the service does not need port 80 or 443, and it does not need root rights either.

**Docker:** put `USER` (not root) in the Dockerfile, do not mount `/var/run/docker.sock` into app containers. Publish ports only on localhost: `-p 127.0.0.1:5432:5432`. By default Docker publishes a port on all addresses of the server, and its rules fire before ufw, so `ufw deny` does **not close** such a port (this is stated in the Docker documentation).

## 3. Key-only login (С3)

1. Make sure key login works. In a **second window** log in to the server. If you were not asked for a password, the key works.
2. If you log in as root, first create your own user with sudo and check login as that user in the second window.
3. Create the file `/etc/ssh/sshd_config.d/00-hardening.conf`:

```
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
```

The name starts with `00` because sshd takes the **first** value it finds. On Ubuntu in the cloud there is often a `50-cloud-init.conf` with `PasswordAuthentication yes`, and a file with a lower number overrides it.

4. Check the syntax: `sudo sshd -t` (empty output — all is well). Restart: `sudo systemctl restart ssh`.
5. See what was applied: `sudo sshd -T | grep -Ei "passwordauthentication|permitrootlogin|^port"`.
6. Log in again in the second window. Do not close the first window until you are sure login works.

## 4. Tools against bots (С6, С7)

| | [Fail2Ban](https://github.com/fail2ban/fail2ban) (С6) | [CrowdSec](https://github.com/crowdsecurity/crowdsec) (С7) |
|---|---|---|
| What it does | After N wrong attempts bans the IP for a while | Knows attacking IPs from data of other servers and bans them in advance, plus its own detections |
| Free | yes, GPL-2.0 | yes, MIT (the console with extended features is paid) |
| Install | `sudo apt install fail2ban` | see below: first download and read the script |
| Danger | Bans you too if you mistype the password | Bans you too if your IP landed in the shared lists |
| How not to lock yourself out | Your IP in `ignoreip` | Your IP in the allowlist |
| Check | `sudo fail2ban-client status sshd` | `sudo cscli decisions list`, `sudo cscli metrics` |
| Unban yourself | `sudo fail2ban-client set sshd unbanip ТВОЙ.IP` | `sudo cscli decisions delete --ip ТВОЙ.IP` |

**Fail2Ban:** `/etc/fail2ban/jail.local`

```ini
[DEFAULT]
ignoreip = 127.0.0.1/8 ::1 ТВОЙ.IP
bantime  = 1h
findtime = 10m
maxretry = 5

[sshd]
enabled = true
port    = 22022
backend = systemd
```

`backend = systemd` is needed on fresh Debian 12: there is no `/var/log/auth.log` file there, and without this line the service fails to start with the error "Have not found any log file for sshd jail". On Debian 13 the package already sets systemd by default — the line does no harm. Set `port` to the one SSH really runs on (before changing the port — `ssh`). If your IP changes (mobile internet), instead of `ignoreip` rely on unbanning through the hosting web console.

**If SSH comes through sslh or stunnel.** sslh is a program that holds one port (usually 443 or 80) and, by the first bytes, hands the connection to the site or to SSH. In the normal mode sslh itself connects to sshd, and sshd sees the address of sslh — `::1` or `127.0.0.1` — not the address of whoever is logging in (the sslh documentation says so). stunnel is the same. What follows:

- Fail2Ban does not ban its own addresses: `127.0.0.1/8 ::1` are in `ignoreip`, and `ignoreself = true` is on by default (a comment in `jail.conf`). So Fail2Ban does not see or ban brute-forcing through sslh. "Fail2Ban is installed" is true only for the direct SSH port; write it that way in the report.
- You cannot remove localhost from `ignoreip` and turn off `ignoreself`: the very first ban would land on `::1` and cut off all SSH through sslh, tunnels included.
- The safe option is key-only login (section 3): guessing a password is pointless, and the path through sslh is protected without Fail2Ban. Fail2Ban on the direct port then only removes noise.
- Real addresses behind sslh can be seen in its transparent mode (`transparent: true`). But this means iptables and routing changes that the sslh documentation itself calls very fiddly, and after a reboot they have to be restored. Only as a separate plan, following `doc/tproxy.md` in the sslh repository and with the hosting web console open. How it will behave on your server — [не проверено].

**CrowdSec.** The official way is the script from install.crowdsec.net, but do not run it blindly through `curl | sh`: first download and read it.

```
curl -s https://install.crowdsec.net -o crowdsec-install.sh
less crowdsec-install.sh
sudo sh crowdsec-install.sh
sudo apt install crowdsec crowdsec-firewall-bouncer-iptables
```

See for yourself which collections got installed: `sudo cscli collections list` — you need `crowdsecurity/linux` and `crowdsecurity/sshd` (that the installer installs them itself — [не проверено]; if they are missing — `sudo cscli collections install crowdsecurity/sshd`). Add your IP to the allowlist (they appeared in CrowdSec 1.6.6; commands are from the [documentation](https://docs.crowdsec.net/docs/local_api/centralized_allowlists)):

```
sudo cscli allowlists create my_ips -d "мои адреса"
sudo cscli allowlists add my_ips ТВОЙ.IP
```

Without a bouncer CrowdSec only detects attacks and blocks nothing. The firewall bouncer is the package `crowdsec-firewall-bouncer-iptables` (or `-nftables`).

**Endlessh — optional, not part of the checklist.** A trap on port 22: it very slowly sends an endless greeting, and the bot hangs for hours. It reduces noise in the log, but it is not what protects you — key-only login is. The risk is taking the port of the real SSH. If you still install it: first move SSH to another port and check login (section 5); **do not pick 2222** — it is Endlessh's default port. For Endlessh to listen on port 22 (below 1024), the comments in the author's unit give three steps: `setcap 'cap_net_bind_service=+ep'` on the binary, uncomment `AmbientCapabilities=CAP_NET_BIND_SERVICE`, comment out `PrivateUsers=true`. Edit the unit through `sudo systemctl edit endlessh`, otherwise a package update wipes the edits; the Debian package README suggests socket activation. The code is not developed: tag 1.1 of 31.01.2020, last commit 30.04.2021 (the package in Debian is 1.1). A live fork with metrics is [endlessh-go](https://github.com/shizunge/endlessh-go).

## 5. Order of steps so you do not lock yourself out (С9)

The main rule: **one SSH window always stays open** until the new way of logging in has been checked in a second window. And the second: the SSH port is closed only when you know **who else is on it**.

### Who else uses port 22

Not only people use SSH to reach the server. A tunnel from another server, sslh (one port for the site and SSH), stunnel, autossh, deploys from CI, backups — if you close their port, the site or backups silently stop working. Before step 7 look (nothing changes):

```
# успешные входы за неделю: кто и откуда; ::1 и 127.0.0.1 — это sslh, stunnel или туннель на самом сервере
sudo journalctl -u ssh -u sshd --since "7 days ago" | grep -oE "Accepted [a-z-]+ for [^ ]+ from [0-9a-fA-F.:]+" | sort | uniq -c | sort -rn
# кто слушает порты: sshd, sslh или stunnel на 22, 80, 443
sudo ss -tlnp
# живые соединения SSH и прокси
sudo ss -tnp | grep -E 'sshd|sslh|stunnel|autossh'
# службы-посредники и куда они отдают SSH (строки с портом 22)
systemctl list-units --type=service --all | grep -Ei 'sslh|stunnel|autossh|tunnel'
sudo grep -rnE '(^|[^0-9])22([^0-9]|$)' /etc/sslh* /etc/default/sslh /etc/stunnel 2>/dev/null
sudo grep -rln autossh /etc/systemd/system 2>/dev/null
# чьи ключи пускает сервер (последнее слово строки — подпись ключа: deploy@…, github-actions, backup…)
sudo sh -c 'cat /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys 2>/dev/null' | awk '{print $NF}'
# задачи по расписанию (бэкапы, rsync)
sudo crontab -l 2>/dev/null; ls /etc/cron.d
```

And ask yourself (the agent asks the person): who else logs in over SSH — tunnels, deploys, backups, other servers, your own scripts?

| What you found | What to do with port 22 |
|---|---|
| Only you log in | Step 7 as written |
| A local service (sslh, stunnel hand SSH to `::1:22` or `127.0.0.1:22`) | 22 is not needed from outside, but do not remove it entirely: keep it only on localhost (below) or first move the service to the new port in its config and check the site and SSH through it. If sslh listens on 80 or 443 — SSH sits on that port too, closing 22 does not remove it |
| Someone from outside (a tunnel from another server, deploy, backup) | First move each of them to the new port (`-p 22022`, `Port 22022` in their settings) and check that it works. Only then step 7 |
| Unclear | Do not touch 22. Key-only login (section 3) is already the main defence: 22 with keys is no more dangerous than 22022 |

**22 for localhost only.** In `00-hardening.conf`, instead of the line `Port 22`:

```
ListenAddress 0.0.0.0:22022
ListenAddress [::]:22022
ListenAddress 127.0.0.1:22
ListenAddress [::1]:22
```

An address with a port in `ListenAddress` means "listen on this port only here". Then as in steps 5–6: `sudo sshd -t`, restart, `sudo ss -tlnp` (22 only on `127.0.0.1` and `[::1]`), login on 22022 in the second window, check the site and SSH through sslh. How `ssh.socket` on Ubuntu 24.04 reads this — [не проверено]: look at `ss -tlnp`.

| Step | What we do | Check before moving on |
|---|---|---|
| 0 | Find the hosting panel's **web console** (VNC, serial console) and, if there is one, take a server snapshot | The console opens and lets you in |
| 1 | Recon with no changes: section 1, the OS, the SSH port, which firewall, open ports (`sudo ss -tlnp`), password login, who the services run as, **who else uses port 22** (above), signs of a break-in (section 8) | You see the plan and say «делай» |
| 2 | Backups — **only if there are no backups yet** (otherwise a repeated run puts a new copy inside the old one): `[ -e /etc/ssh/sshd_config.bak ] \|\| sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak`, `[ -e /etc/ssh/sshd_config.d.bak ] \|\| sudo cp -r /etc/ssh/sshd_config.d /etc/ssh/sshd_config.d.bak`; firewall rules: `sudo iptables-save > ~/iptables.bak` or `sudo nft list ruleset > ~/nft.bak`, `sudo ufw status numbered > ~/ufw.txt` | The files are in place |
| 3 | Key-only login (section 3) | Key login works in the second window |
| 4 | Add a second SSH port, **do not remove 22**: in `00-hardening.conf` the lines `Port 22` and `Port 22022` (if the main `/etc/ssh/sshd_config` has an uncommented `Port 22`, comment it out, otherwise 22 cannot be removed later). Open the port: `sudo ufw allow 22022/tcp`. **Open it in the hosting panel's firewall too**, if there is one (С5) | `sudo sshd -t` with no errors |
| 5 | Restart SSH. Ubuntu 22.04 and Debian: `sudo systemctl restart ssh`. Ubuntu 24.04 and newer: `sudo systemctl daemon-reload && sudo systemctl restart ssh.socket` (SSH starts through a socket there, and an ordinary restart does not change the port) | `sudo ss -tlnp` shows both 22 and 22022 |
| 6 | In the second window: `ssh -p 22022 пользователь@сервер` | **You yourself confirmed that login works** |
| 7 | Only now, and **only if nobody else uses 22** (table above), remove `Port 22`, restart SSH as in step 5. If local services use it — 22 for localhost only; if unclear — leave 22. Optionally Endlessh on 22 (section 4), only if 22 is completely free | Login on 22022 works in the second window; the site opens; tunnels, deploys and backups work |
| 8 | Fail2Ban with `ignoreip` and `port = 22022` (SSH through sslh — section 4, "If SSH comes through sslh or stunnel") | `sudo fail2ban-client status sshd` shows the jail |
| 9 | CrowdSec, bouncer, allowlist | `sudo cscli decisions list -i ТВОЙ.IP` is empty |
| 10 | App services not as root (section 2) | The site works, `ps` shows no root |
| 11 | Auto-updates (section 7) | `systemctl status unattended-upgrades` |
| 12 | Summary: status of services and autostart (`systemctl is-enabled fail2ban crowdsec`), how to log in now, the rollback command | Written to a file on your computer |

**Rollback** (the agent writes the exact version for your system). Order matters: first free port 22 from Endlessh, then restore the SSH config, check it and only then restart; at the end return Fail2Ban to the standard port.

```
sudo systemctl disable --now endlessh 2>/dev/null
sudo cp /etc/ssh/sshd_config.bak /etc/ssh/sshd_config
sudo rm -rf /etc/ssh/sshd_config.d && sudo cp -r /etc/ssh/sshd_config.d.bak /etc/ssh/sshd_config.d
sudo sshd -t && sudo systemctl daemon-reload && sudo systemctl restart ssh.socket
sudo sed -i 's/^port *= *22022/port    = ssh/' /etc/fail2ban/jail.local && sudo systemctl restart fail2ban
```

The line with `ssh.socket` is for Ubuntu 24.04 and newer; on Debian and Ubuntu 22.04 use this instead: `sudo sshd -t && sudo systemctl restart ssh`. If `sshd -t` printed an error — do not restart, fix the config first.

If access is lost anyway, log in through the hosting web console, run the rollback or unban yourself with the commands from the table in section 4.

## 6. Ports and firewall (С4, С5)

```
sudo ss -tlnp
```

Only SSH, 80 and 443 must face outward (address `0.0.0.0` or `[::]`). If sslh, not nginx or Caddy, listens on 80 or 443, SSH is open through that port too (section 5, "Who else uses port 22"). The database, Redis, admin panels, app ports — only `127.0.0.1`. The server firewall and the firewall in the hosting panel must allow the same things: if they differ, you are either more exposed than you think or you will not get in after changing the port. Docker ports — see section 2.

### IPv6 (С4)

First look (nothing changes):

```
ip -6 addr show scope global      # есть ли у сервера IPv6
sudo ss -tlnp                      # строки с [::] и * — эти программы слушают и IPv6
grep IPV6 /etc/default/ufw         # должно быть IPV6=yes
sudo ufw status verbose            # у каждого правила есть строка (v6)
```

Without ufw — `sudo ip6tables -S` or `sudo nft list ruleset`. If the server has IPv6 and the firewall for it is empty, everything that listens on `[::]` is open to the world.

How to turn on IPv6 in ufw without locking yourself out (only after a separate «да»):

1. The hosting web console is open, a copy of the rules is made (section 5, step 2). You are logged in over IPv4: `echo $SSH_CONNECTION` — the first address has no colons.
2. In `/etc/default/ufw` set `IPV6=yes`.
3. Rules added while `IPV6=no` exist only for IPv4 — add again the SSH port (the one it really runs on), 80 and 443: `sudo ufw allow 22022/tcp`, `sudo ufw allow 80/tcp`, `sudo ufw allow 443/tcp`. What already exists for IPv4 ufw will skip, and for IPv6 it will add.
4. `sudo ufw reload` — the firewall rereads its settings without turning off (`ufw disable` is not needed here: while it is off, the whole server is open). Then `sudo ufw status verbose` — every rule has a `(v6)` line.
5. In the second window log in again, check the site; from outside — `nmap -6` (below).

The firewall stays on the whole time: your IPv4 login (step 1) will not be cut by the IPv6 rule. Rollback: `IPV6=no` in `/etc/default/ufw`, then `sudo ufw reload`. That ufw appends IPv6 to existing rules exactly this way on your version — [не проверено]: look at the output of `ufw status verbose`.

### Check from outside (С4, С15)

From inside you see what the server listens on, but not what the hosting firewall lets through. Check from your computer and **only your own server** ([nmap](https://nmap.org) is installed by the person themselves):

```
nmap -Pn --top-ports 1000 <IPv4 сервера>
nmap -6 -Pn --top-ports 1000 <IPv6 сервера>
```

Only SSH, 80 and 443 must be open. For all ports use `-p-` instead of `--top-ports 1000`; it takes long. If the site is behind Cloudflare, scan the IP of the server itself, not the domain.

### Services without a password (С15)

Read only:

```
sudo ss -tlnp | grep -vE '127\.0\.0\.1|\[::1\]'                       # что слушает не только localhost
sudo -u postgres psql -c "SHOW listen_addresses;"                     # нужно localhost
sudo grep -v '^#' /etc/postgresql/*/main/pg_hba.conf | grep -w trust  # нужно пусто
redis-cli ping                                                        # PONG без пароля — пароля нет
docker ps --format '{{.Names}}  {{.Ports}}'                           # 0.0.0.0:… или [::]:… у баз и панелей — открыто миру
```

These must not face outward: 5432 (Postgres), 3306 (MySQL), 6379 (Redis), 27017 (MongoDB), 9200 (Elasticsearch), 2375 and 2376 (Docker API — this is root on the server), 11434 (Ollama), 9000 and 9001 (Portainer, MinIO), 3000, 8000, 8080 (the app itself and panels). In the official Redis Docker image protected mode is off — a published port 6379 without a password is open to everyone. If you need the panel yourself, open it through a tunnel: `ssh -L 9000:127.0.0.1:9000 пользователь@сервер`, then `http://localhost:9000` on your side.

## 7. Updates and audit (С10, С11)

**Automatic security updates:**

```
sudo apt install unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades
```

Check: `/etc/apt/apt.conf.d/20auto-upgrades` has `APT::Periodic::Unattended-Upgrade "1";`. Kernel updates need a reboot: if the file `/var/run/reboot-required` exists, reboot the server at a quiet time.

**Third-party repositories (С10).** The standard `/etc/apt/apt.conf.d/50unattended-upgrades` allows only the system's own repositories. Docker, nginx.org, NodeSource and PostgreSQL from their own repositories do not update themselves. Options:

- once a month, at night: `sudo apt update && apt list --upgradable`, then `sudo apt upgrade`. A Docker update restarts all containers — a short outage;
- or allow their origin: a file `/etc/apt/apt.conf.d/51unattended-upgrades-local` with the line `Unattended-Upgrade::Origins-Pattern { "origin=<имя>"; };` — the name is visible in `apt-cache policy docker-ce` (field `o=`). Check without installing: `sudo unattended-upgrade --dry-run --debug` — the needed package is in the output.

**Reboot after a kernel update.** By hand at a quiet time, or automatic: in the same `51unattended-upgrades-local` the lines `Unattended-Upgrade::Automatic-Reboot "true";` and `Unattended-Upgrade::Automatic-Reboot-Time "04:00";`. Before that, reboot the server once by hand and make sure everything comes up by itself: `systemctl is-enabled <служба>` — `enabled`, containers have `restart: unless-stopped`, the site opens.

**Outdated system.** `cat /etc/os-release`. As of 04.12.2026: Ubuntu 20.04 — standard support ended in May 2025; Debian 11 — LTS ended 31.08.2026; Ubuntu 22.04 — standard support until May 2027, time to plan a move. For Ubuntu there is Ubuntu Pro with extended fixes; by the terms at [ubuntu.com/pro](https://ubuntu.com/pro) it is free for personal use on five machines — whether that fits your VPS, read there. The move is a new server on a fresh system following this checklist and a transfer of the data, not an in-place upgrade of the live server.

**Kernel network settings (С11).** In a separate file — so they are easy to roll back:

```
# /etc/sysctl.d/99-besecurity.conf
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv6.conf.all.accept_redirects = 0
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.all.rp_filter = 1
net.ipv4.tcp_syncookies = 1
net.ipv4.conf.all.log_martians = 1
```

Apply: `sudo sysctl --system`, then check the site and login in the second window. Rollback: delete the file and reboot. `rp_filter = 1` with several network interfaces or WireGuard can cut needed traffic — then `2`. Do **not** add the line `net.ipv4.ip_forward = 0` here (section "Do not").

**Audit once a month** — [Lynis](https://github.com/CISOfy/lynis) (GPL-3.0):

```
sudo apt install lynis && sudo lynis audit system
```

At the end of the report — Warnings, Suggestions and Hardening index. Fix the warnings, apply the suggestions selectively: some of them are unnecessary for your server. The agent reads the report and proposes a plan, and applies it only on «делай».

## 8. Is the server already compromised (С12)

Read only, nothing changes. On a hacked VPS you usually find a miner, a foreign SSH key and an autostart that brings it all back.

```
awk -F: '$3==0' /etc/passwd                     # пользователи с правами root: должен быть только root
ls -l /etc/ld.so.preload 2>/dev/null            # файла быть не должно: через него прячут процессы
sudo ls -l /proc/*/exe 2>/dev/null | grep -E '/tmp|/dev/shm|deleted'   # программы из /tmp или удалённые с диска
ps aux --sort=-%cpu | head                      # незнакомый процесс на 100% CPU — часто майнер
sudo ss -tulpn                                  # незнакомые программы на портах
systemctl list-unit-files --state=enabled       # что запускается при старте
systemctl list-timers --all                     # задачи systemd по расписанию
sudo ls -la /etc/cron.* /etc/cron.d /var/spool/cron/crontabs   # задачи cron всех пользователей
last -a | head -50                              # входы: только твои адреса
```

A suspicious unit: `dpkg -S /etc/systemd/system/<имя>.service` — the answer "not found" means the file is not from a package: find out who created it and why. SSH keys — section 9. The `lastlog` command may be missing in newer Debian.

Optionally — rkhunter (the person installs it themselves): `sudo apt install rkhunter`, right after installing `sudo rkhunter --propupd` (remembers the current state of files), check — `sudo rkhunter --check --sk --rwo` (no pauses, warnings only). If the server is already under suspicion, `--propupd` will remember the replaced files too — do not trust such a result. rkhunter gives false alarms: look into every warning.

If you found something suspicious — **do not delete or "fix" anything**: first a server snapshot in the hosting panel, then the break-in plan (group 13, [13-monitoring.md](checklist/13-monitoring.md)).

## 9. SSH keys and quiet paths to root (С13, С14)

**Whose keys the server lets in.** The fingerprint and comment of each key:

```
for f in /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys; do echo "== $f"; sudo ssh-keygen -lf "$f"; done
```

The fingerprint of your own key is on your computer: `ssh-keygen -lf ~/.ssh/id_ed25519.pub`. Do not touch it. Remove an unfamiliar line like this: a copy of the file (`sudo cp authorized_keys authorized_keys.bak`), delete the line, log in with your own key in the **second window**. If it turned out to be a deploy or backup key — put the line back from the copy.

**A deploy key only for deploying.** At the start of its line in `authorized_keys`:

```
restrict,command="/home/deploy/deploy.sh" ssh-ed25519 AAAA… github-actions
```

`restrict` turns off the terminal and all forwarding, `command=` runs only this script, whatever CI sends. Right after the edit, run a deploy. If CI still copies files with this key (`rsync`, `scp`), it cannot be cut down like this — then use a separate user `deploy` without sudo and without the docker group.

**More lines in `00-hardening.conf`** (section 3): `MaxAuthTries 4`, `LoginGraceTime 60`, `X11Forwarding no`. Then `sudo sshd -t`, restart, login in the second window. Do not set these without a separate plan:

- `AllowUsers` — if you forget yourself or the deploy user in the list, login is gone;
- `AllowTcpForwarding no` — tunnels and autossh break (section 5).

On your own computer, instead of `ForwardAgent yes` (while you are connected, root on the server can use your keys) — `ProxyJump`. Keys with a passphrase; optionally a hardware key `ssh-keygen -t ed25519-sk` (needs OpenSSH 8.2+ on both sides).

**Quiet paths to root (С14)** — read only:

```
id <пользователь>; getent group docker sudo        # группа docker = root на сервере
sudo -l -U <пользователь>                          # NOPASSWD: ALL — плохо
sudo find / -xdev -perm -4000 -type f 2>/dev/null  # файлы с SUID; про незнакомый — dpkg -S <путь>
sudo getcap -r / 2>/dev/null                       # файлы с capabilities
sudo find /etc/cron* /etc/systemd/system /usr/local/bin -perm -o+w -type f   # может менять кто угодно
```

How to remove the deploy user from the docker group without breaking deploys (after a separate «да»):

1. The deploy script `/usr/local/bin/deploy.sh`: owner root, mode `755` — only root can change it.
2. Permission for one command: `sudo visudo -f /etc/sudoers.d/deploy`, line `deploy ALL=(root) NOPASSWD: /usr/local/bin/deploy.sh`. Check: `sudo visudo -c` — an error in sudoers breaks sudo for everyone.
3. In CI replace `docker compose …` with `sudo /usr/local/bin/deploy.sh`, run a deploy.
4. Only now `sudo gpasswd -d deploy docker` and another deploy. Rollback: `sudo usermod -aG docker deploy`.

Take away write permission for everyone with `sudo chmod o-w <файл>`. Remove SUID only if you clearly understand that the file is not a system one.

## 10. Admin access through a private network (С16, optional)

The person installs Tailscale themselves — by the [Tailscale instructions](https://tailscale.com/kb/1031/install-linux). The order, so as not to lose access:

1. The hosting web console is open; public SSH is not touched for now.
2. Tailscale on the server and on your computer, both machines in one network.
3. In the Tailscale admin, turn off key expiry for the server (Machines → the server's menu → Disable Key Expiry): by default a node key expires after 180 days, and the server drops out of the network.
4. In the **second window**: `ssh пользователь@<имя-сервера-в-сети-Tailscale>`. It works — go on.
5. Publish panels (Portainer, Grafana, pgAdmin) only on `127.0.0.1` or the Tailscale address and open them through this network.
6. Closing public SSH is a separate decision and a separate «да». Leaving it with key-only login (С3) and Fail2Ban is also fine: then the private network is needed for panels.

For web panels there is another way — Cloudflare Access or Tunnel (section 12): login goes through Cloudflare, the panel itself is not visible from the internet.

## 11. Extras: AIDE and auditd (С17)

The person installs them themselves: `sudo apt install aide auditd`.

**auditd** records who changed important files. Rules go in `/etc/audit/rules.d/besecurity.rules`:

```
-w /etc/passwd -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/sudoers -p wa -k sudoers
-w /etc/sudoers.d/ -p wa -k sudoers
-w /etc/ssh/sshd_config -p wa -k sshd
-w /etc/ssh/sshd_config.d/ -p wa -k sshd
-w /root/.ssh/ -p wa -k sshkeys
-w /etc/systemd/system/ -p wa -k units
-w /etc/cron.d/ -p wa -k cron
```

Add the users' keys with lines `-w /home/<пользователь>/.ssh/ -p wa -k sshkeys`. Load: `sudo augenrules --load`, check: `sudo auditctl -l`. Search: `sudo ausearch -k sshkeys`, summary — `sudo aureport --summary`.

**AIDE** takes a snapshot of the system files and compares against it. `sudo aideinit` creates the database and offers to replace the current one (`/var/lib/aide/aide.db`) with it. How the package runs the regular comparison on your version — [не проверено]: look at `systemctl list-timers | grep -i aide` and `ls /etc/cron.daily/`. After system updates AIDE will show many changes — this is normal; the database is updated with the same `aideinit`.

**Logs off the server.** The first thing an attacker does is clean the local logs. Simple options are forwarding rsyslog to another server or a cloud log collector. Wazuh and similar systems are heavy for one VPS.

## 12. Site behind Cloudflare (А11, С6, С7)

**The visitor's real IP.** Without it, the nginx log and the app show Cloudflare addresses: bans (С6, С7) hit everyone at once, per-IP limits do not work. File `/etc/nginx/conf.d/cloudflare-realip.conf`:

```
# по строке set_real_ip_from на каждый диапазон из https://www.cloudflare.com/ips-v4 и https://www.cloudflare.com/ips-v6
set_real_ip_from 173.245.48.0/20;
# …
real_ip_header CF-Connecting-IP;
```

`sudo nginx -t && sudo systemctl reload nginx` (reload does not take the site down; if `nginx -t` printed an error — do not reload). Check: `access.log` shows visitor addresses, not Cloudflare. Rollback: delete the file, reload again. Cloudflare ranges change rarely, but they do change — compare once a quarter. The `CF-Connecting-IP` header can be trusted only when the server is closed to direct requests (below): otherwise anyone can forge it.

**The server does not answer around Cloudflare (А11).** Check from your computer: `curl -sk --resolve <домен>:443:<IP сервера> https://<домен>/ -o /dev/null -w "%{http_code}\n"` — `000` (no connection) means it is closed. Ways, from simple to complex:

1. **SSL mode Full (strict)** in Cloudflare (SSL/TLS → Overview) and a real certificate on the server (Let's Encrypt or Cloudflare Origin CA). In Flexible mode Cloudflare connects to the server over plain HTTP.
2. **Authenticated Origin Pulls** — the server accepts only requests with a Cloudflare certificate. Order per the Cloudflare documentation: in nginx `ssl_client_certificate <сертификат Cloudflare>;` and `ssl_verify_client optional;` → turn on the switch in the panel (SSL/TLS → Origin Server) → make sure the site works → only now `ssl_verify_client on;`. If you set `on` right away, the site goes down.
3. **The firewall lets 80 and 443 in only from Cloudflare addresses.** Risks: nginx in Docker with published ports ignores ufw (section 2) — the `DOCKER-USER` chain is needed; the address list has to be updated; if you leave Cloudflare the site disappears until you restore the general rules. Order: first `sudo ufw allow from <диапазон> to any port 443 proto tcp` for each range (and the same for 80), check the site, only then `sudo ufw delete allow 443/tcp` (and 80). These rules do not touch SSH, but before editing the firewall still make a copy of the rules and open the second window (section 5).
4. **Cloudflare Tunnel** (the person installs `cloudflared` themselves) — the server itself connects to Cloudflare, incoming 80 and 443 are not needed at all. Close the old rules only after checking the site through the tunnel.

Also: all DNS records of the site go through Cloudflare (orange cloud); the server IP does not show in "DNS only" records — `mail.`, `direct.`, MX to the same server, old subdomains. The Cloudflare API token is for one zone, not the Global API Key (К14).

## 13. Docker on the server (Н1–Н4)

**What is running and with what rights** — read only:

```
docker ps -q | xargs -r docker inspect --format '{{.Name}} privileged={{.HostConfig.Privileged}} net={{.HostConfig.NetworkMode}} pid={{.HostConfig.PidMode}} caps={{.HostConfig.CapAdd}} mounts={{range .Mounts}}{{.Source}} {{end}}'
docker version                           # версии Engine, containerd и runc (Н3)
sudo ss -tlnp | grep -E ':2375|:2376'    # Docker API в сети — должно быть пусто (Н4)
sudo du -sh /var/lib/docker/containers   # сколько занимают журналы контейнеров
```

Bad (Н1): `privileged=true`, `net=host`, `pid=host`, `SYS_ADMIN` in caps, among mounts — `/var/run/docker.sock`, `/` or `/etc`.

**Daemon settings (Н4)** — only after a separate «да» and at night: restarting Docker restarts all containers.

1. Copy: `[ -e /etc/docker/daemon.json.bak ] || sudo cp /etc/docker/daemon.json /etc/docker/daemon.json.bak`. If the file did not exist — remember that for the rollback.
2. Write the file **whole**. If it already has keys (for example `registry-mirrors`), keep them:

```json
{
  "log-driver": "json-file",
  "log-opts": { "max-size": "10m", "max-file": "3" },
  "live-restore": true,
  "no-new-privileges": true
}
```

3. Check: `python3 -m json.tool /etc/docker/daemon.json`. An error means Docker will not start with such a file — fix it before restarting.
4. `sudo systemctl restart docker`, then `docker ps` and check the site.
5. The log limit applies only to recreated containers: `docker compose up -d --force-recreate` in the project folder.

Rollback: restore the copy (or delete the file if it did not exist) and `sudo systemctl restart docker`. Do not add the `hosts` key to daemon.json: when started through systemd the address is already set by the `-H` flag, and Docker will refuse to start. To manage Docker from your own computer — over SSH: `docker context create <имя> --docker "host=ssh://пользователь@сервер"`, without an open port. `no-new-privileges` stops programs in containers from raising their rights through SUID; if some image does not start after this — remove the key and sort out the image.

## Sources

- Reel DeMh8MwM2c_ ([SOURCES.md](../SOURCES.md)): the "is anyone attacking me" command, tools against bots, the prompt with a stop.
- Endlessh: default port 2222 and the comments in [util/endlessh.service](https://github.com/skeeto/endlessh/blob/master/util/endlessh.service) about ports below 1024.
- Ubuntu: [SSH through a socket since 22.10](https://discourse.ubuntu.com/t/sshd-now-uses-socket-based-activation-ubuntu-22-10-and-later/30189); in 24.04 the port is read from `sshd_config` through a systemd generator. On your version check with the command `ss -tlnp`.
- Docker: [rules bypass ufw](https://docs.docker.com/engine/network/packet-filtering-firewalls/) and [publishing only on 127.0.0.1](https://docs.docker.com/engine/network/port-publishing/).
- Fail2Ban on Debian 12 without `auth.log`: [debian-user, 03.2024](https://lists.debian.org/debian-user/2024/03/msg00347.html).
- Fail2Ban, `ignoreself` and `ignoreip`: comments in [config/jail.conf](https://github.com/fail2ban/fail2ban/blob/master/config/jail.conf).
- sslh: without transparent mode the server sees the address of sslh; transparent mode and its complexity — [doc/tproxy.md](https://github.com/yrutschle/sslh/blob/master/doc/tproxy.md).
- CrowdSec: [installation](https://docs.crowdsec.net/u/getting_started/installation/linux), [allowlists](https://docs.crowdsec.net/docs/local_api/centralized_allowlists), [bouncers for Cloudflare and nginx](https://docs.crowdsec.net/u/bouncers/intro), [nginx collection](https://app.crowdsec.net/hub/author/crowdsecurity/collections/nginx).
- Sections 6–13 — ideas from the ACS library (mukul975/Anthropic-Cybersecurity-Skills, Apache-2.0, not affiliated with Anthropic), retold in our own words: exploiting-ipv6-vulnerabilities, scanning-network-with-nmap-advanced, implementing-patch-management-workflow, hardening-linux-endpoint-with-cis-benchmark, analyzing-persistence-mechanisms-in-linux, detecting-rootkit-activity, detecting-cryptomining-in-cloud, performing-privilege-escalation-on-linux, deploying-tailscale-for-zero-trust-vpn, implementing-file-integrity-monitoring-with-aide, analyzing-linux-audit-logs-for-intrusion, implementing-ddos-mitigation-with-cloudflare, implementing-mtls-for-zero-trust-services, hardening-docker-daemon-configuration, escaping-containers-to-host.
- Docker: [daemon.json keys and the ban on `hosts` under systemd](https://docs.docker.com/reference/cli/dockerd/); Docker itself turns on IP forwarding — [packet filtering](https://docs.docker.com/engine/network/packet-filtering-firewalls/). Redis in the official image without protected mode — the Dockerfile in [docker-library/redis](https://github.com/docker-library/redis).
- unattended-upgrades: the standard origins list and the `Automatic-Reboot` keys — [50unattended-upgrades.Ubuntu](https://github.com/mvo5/unattended-upgrades/blob/master/data/50unattended-upgrades.Ubuntu). Support dates: [Ubuntu](https://ubuntu.com/about/release-cycle), [Debian](https://endoflife.date/debian); [Ubuntu Pro](https://ubuntu.com/pro).
- OpenSSH: `restrict`, `command=` — [sshd(8), AUTHORIZED_KEYS FILE FORMAT](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT).
- Tailscale: [node key expiry](https://tailscale.com/kb/1028/key-expiry), [installation](https://tailscale.com/kb/1031/install-linux).
- Cloudflare: [SSL modes](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/), [Authenticated Origin Pulls](https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/set-up/zone-level/), [Cloudflare addresses](https://www.cloudflare.com/ips/), [Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/).
- Fail2Ban: `nginx-*` filters — [config/filter.d](https://github.com/fail2ban/fail2ban/tree/master/config/filter.d). AIDE: [aideinit(8)](https://manpages.debian.org/bookworm/aide-common/aideinit.8.en.html).
