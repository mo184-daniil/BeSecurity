# 12. Server, if you have your own VPS (С1–С17)

> n/a on Vercel, Netlify, Supabase and other clouds — there the platform takes care of the server. In detail, with the «do not lock yourself out» order and the commands — [server.md](../server.md); the procedure — the `besecurity-server` skill. Commands run on the server (Linux, bash). Docker on the server — also [20-docker.md](20-docker.md). Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md).

### С1 · You know whether SSH is under attack · средне
- **Must be:** it is known how many different IPs tried to log in over a day.
- **How to check:** the number of unique IPs (more accurate than the number of lines: one attempt with a non-existent login writes two lines, and after passwords are turned off there are almost no «Failed password» lines, although the bots keep going):
  `sudo journalctl -u ssh -u sshd --since "24 hours ago" | grep -E "Invalid user|Failed password|authenticating user" | grep -oE "[0-9a-fA-F.:]+ port [0-9]+" | awk '{print $1}' | sort -u | wc -l` (IPv4 and IPv6)
- **How to fix:** this is reconnaissance, not a hole. Tens, hundreds and even thousands of attempts a day are the normal background of a public IP. Protection — С3, С6, С7.
- **Source:** DeMh8MwM2c_.

### С2 · App services do not run as root · критично
- **Must be:** each service has its own user, only that user reads `.env` (`chmod 600`). Otherwise any hole in the code gives away all the keys and the whole server.
- **How to check:** `ps -eo user,comm | grep -Ei "node|python|uvicorn|gunicorn|java|bun|deno"` — no `root` in the first column; `systemctl show -p User <служба>`. The agent, from the repository: `USER` in the Dockerfile, `User=` in the systemd unit.
- **How to fix:** [server.md](../server.md), section 2 — a separate user, `User=` in the unit, restart, check the site. Only after a separate «да»: it can take the site down.
- **Source:** Р, DeMh8MwM2c_.

### С3 · SSH by key only · критично
- **Must be:** `PasswordAuthentication no`, `PermitRootLogin no` or `prohibit-password`.
- **How to check:** `sudo sshd -T | grep -Ei "passwordauthentication|permitrootlogin|^port"`.
- **How to fix:** [server.md](../server.md), section 3: the `00-hardening.conf` file, `sshd -t`, check login in a second window.
- **Source:** DeMh8MwM2c_.

### С4 · Only the needed ports are open to the outside — over IPv4 and over IPv6 · высоко
- **Must be:** only SSH, 80, 443 face outward. The database, Redis, panels — only `127.0.0.1`. Docker publishes ports bypassing ufw. The firewall works for IPv6 too: a common hole is IPv4 closed strictly while IPv6 is fully open.
- **How to check:** `sudo ss -tlnp` (lines with `0.0.0.0`, `[::]` and `*`) and `sudo ufw status verbose` — the rules have `(v6)` lines; for Docker — which ports are published on `0.0.0.0` and `[::]`. Who listens on 80 and 443: if sslh — SSH is open through it too. From outside, from your own computer: `nmap` over IPv4 and IPv6 ([server.md](../server.md), section 6) — from inside you cannot see what the hosting firewall lets through.
- **How to fix:** listen on `127.0.0.1`; in Docker publish `-p 127.0.0.1:5432:5432`; close the extra ports in the firewall. Close the SSH port only after the «Who else uses port 22» check ([server.md](../server.md), section 5): tunnels, sslh, deploys and backups will break. Turn on IPv6 in ufw following [server.md](../server.md), section 6: the SSH rule for v6 — before turning on the firewall, with a second window open.
- **Source:** DeMh8MwM2c_; ACS: exploiting-ipv6-vulnerabilities, scanning-network-with-nmap-advanced.

### С5 · The hosting panel firewall matches the server firewall · средне
- **Must be:** both let through the same things.
- **How to check:** the person: hosting panel → Firewall / Security groups.
- **How to fix:** bring them to one list; when changing the SSH port — open the new port in both.
- **Source:** DeMh8MwM2c_.

### С6 · Fail2Ban with the sshd rule · средне
- **Must be:** Fail2Ban works, your IP is in `ignoreip`.
- **How to check:** `sudo fail2ban-client status sshd`. If SSH also comes through sslh or stunnel without transparent mode — Fail2Ban does not work for that path (all logins are seen from `::1` or `127.0.0.1`): write «✓ для прямого порта, путь через sslh защищает только вход по ключу (С3)».
- **How to fix:** [server.md](../server.md), section 4 (on Debian 12 — `backend = systemd`; with sslh — «If SSH comes through sslh»: do not remove localhost from `ignoreip`). Optionally — rules for the site based on the nginx log (the filters `nginx-botsearch`, `nginx-http-auth`, `nginx-limit-req` come with the package). Site behind Cloudflare — do not turn on bans based on the nginx log until the visitor's real IP is set up ([server.md](../server.md), «Do not»).
- **Source:** DeMh8MwM2c_; ACS: detecting-port-scanning-with-fail2ban.

### С7 · CrowdSec with a firewall bouncer · средне
- **Must be:** CrowdSec and the bouncer are installed, your IP is in the allowlist. If the server hosts a site — CrowdSec reads the nginx log too.
- **How to check:** `sudo cscli metrics` and `sudo cscli decisions list`; `sudo cscli collections list` — for the site there is `crowdsecurity/nginx` (`crowdsecurity/base-http-scenarios` is installed with it) and optionally `crowdsecurity/http-cve`.
- **How to fix:** [server.md](../server.md), section 4. Without a bouncer CrowdSec blocks nothing. Site behind Cloudflare: the firewall bouncer will ban Cloudflare addresses, that is, all visitors — first the real IP ([server.md](../server.md), section 12), ban through `crowdsec-cloudflare-bouncer` or `crowdsec-nginx-bouncer`.
- **Source:** DeMh8MwM2c_; ACS: analyzing-web-server-logs-for-intrusion; https://docs.crowdsec.net/u/bouncers/intro.

### С8 · — removed from the checklist
The Endlessh trap gives little benefit and a real risk of taking the SSH port. It remains as «optional» in [server.md](../server.md), section 4.

### С9 · Backup copies and a rollback command · высоко
- **Must be:** before any changes, copies of `sshd_config`, `sshd_config.d` and the firewall rules are made, and the rollback command is written down.
- **How to check:** the `*.bak` files are in place, the rollback command is written in a file on the person's computer.
- **How to fix:** [server.md](../server.md), section 5, step 2 and «Rollback».
- **Source:** DeMh8MwM2c_.

### С10 · Security updates install themselves — for third-party packages too · высоко
- **Must be:** unattended-upgrades is on (Debian/Ubuntu). Packages from third-party repositories (Docker, nginx.org, NodeSource, PostgreSQL) are updated too: by default unattended-upgrades takes only the system's own repositories. The system is not out of support; after a kernel update the server has been rebooted.
- **How to check:** `systemctl status unattended-upgrades`; `/etc/apt/apt.conf.d/20auto-upgrades` has `APT::Periodic::Unattended-Upgrade "1";`. `apt list --upgradable` — no stuck updates of Docker and other third-party packages. `cat /etc/os-release`: Ubuntu 20.04 and Debian 11 no longer get security updates, standard support for Ubuntu 22.04 — until May 2027. If there is a `/var/run/reboot-required` file — a reboot is pending.
- **How to fix:** `sudo apt install unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades`. Third-party packages and a reboot without surprises — [server.md](../server.md), section 7. A vulnerability from the CISA KEV catalog — the same day (Д1). From an outdated system — move to a new server, do not upgrade the live one.
- **Source:** Р; ACS: implementing-patch-management-workflow; https://endoflife.date/ubuntu, https://endoflife.date/debian.

### С11 · A Lynis audit once a month · низко
- **Must be:** once a month you look at Warnings and Hardening index.
- **How to check:** `sudo lynis audit system`.
- **How to fix:** fix the warnings; suggestions — selectively, per the plan and «делай». Kernel network settings (sysctl) that Lynis suggests — per [server.md](../server.md), section 7. Do not apply the `net.ipv4.ip_forward=0` suggestion on a server with Docker or Tailscale: the site will go down ([server.md](../server.md), «Do not»).
- **Source:** Р; ACS: hardening-linux-endpoint-with-cis-benchmark.

### С12 · The server is not already hacked · высоко
- **Must be:** no extra users with root rights, no other people's SSH keys, unfamiliar autostart entries, processes from `/tmp` or a miner at 100% CPU.
- **How to check:** the person on the server, read-only: the set of commands — [server.md](../server.md), section 8 (users with UID 0, `/etc/ld.so.preload`, processes from `/tmp` and `/dev/shm`, autostart via cron and systemd, `last` logins).
- **How to fix:** if you found something suspicious — do not «clean» the server and do not delete anything before a snapshot in the hosting panel; then the break-in plan (group 13). Cleaning in place leaves the attacker spare ways in.
- **Source:** ACS: analyzing-persistence-mechanisms-in-linux, analyzing-linux-system-artifacts, detecting-rootkit-activity, detecting-cryptomining-in-cloud.

### С13 · Only known keys in authorized_keys, the deploy key is restricted · высоко
- **Must be:** for every key in `authorized_keys` it is known whose it is; there are no keys of former laptops and contractors. The key CI logs in with can only start the deploy (`restrict,command="…"`), not get a terminal.
- **How to check:** fingerprints and labels of the keys: `for f in /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys; do echo "== $f"; sudo ssh-keygen -lf "$f"; done`. On your own computer: `~/.ssh/config` has no `ForwardAgent yes`.
- **How to fix:** [server.md](../server.md), section 9. Delete someone else's key only after logging in with your own key in a second window; do not touch your current key. Restrict the deploy key — and check the deploy right away.
- **Source:** ACS: analyzing-persistence-mechanisms-in-linux, hardening-linux-endpoint-with-cis-benchmark; https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT.

### С14 · No quiet paths to root · высоко
- **Must be:** the app and deploy user is not in the `docker` group (it equals root) and has no `NOPASSWD: ALL` in sudo. No extra files with SUID and capabilities; cron scripts and systemd units cannot be changed by just anyone.
- **How to check:** `id <пользователь>`, `getent group docker sudo`, `sudo -l -U <пользователь>`; the rest — [server.md](../server.md), section 9.
- **How to fix:** remove from the docker group only after the deploy has been given a narrow path (one allowed command via sudo): otherwise deploy from CI breaks. The order — [server.md](../server.md), section 9.
- **Source:** ACS: performing-privilege-escalation-on-linux, performing-privilege-escalation-assessment, detecting-t1548-abuse-elevation-control-mechanism.

### С15 · Databases, Redis and panels are not exposed to the outside and require a password · критично
- **Must be:** Postgres, MySQL, Redis, MongoDB, Elasticsearch, Docker API (2375/2376), Ollama (11434) and panels (Portainer, pgAdmin, Adminer, phpMyAdmin, Grafana, n8n, Uptime Kuma, MinIO, Coolify, Dokploy, Netdata, Jupyter) listen only on `127.0.0.1` or the internal Docker network — and still with a password. The app itself (Node on 3000, Python on 8000) is reachable only through nginx. In the official Redis Docker image protected mode is off: `ports: "6379:6379"` = Redis on the internet without a password.
- **How to check:** the agent, from the repository — `ports:` in `docker-compose*.yml` without `127.0.0.1:`, default passwords (`postgres`, `password`, `changeme`, `admin`), `listen(3000)` without an address; the person on the server — the commands in [server.md](../server.md), section 6, «Services without a password».
- **How to fix:** publish `127.0.0.1:5432:5432` or remove `ports:` (containers see each other by service name); a password or ACL in Redis; panels — through an SSH tunnel or a private network (С16). Recreating a container is a short downtime; if someone connected to the database directly from outside (a laptop, reports), ask first.
- **Source:** ACS: scanning-network-with-nmap-advanced, implementing-attack-surface-management, performing-ip-reputation-analysis-with-shodan; https://github.com/docker-library/redis (Dockerfile, protected-mode).

### С16 · (optional) Admin panels and SSH — only through a private network · средне
- **Must be:** SSH and panels are reachable from your private network (Tailscale, WireGuard) or through Cloudflare Access, and only 80 and 443 are publicly open.
- **How to check:** `tailscale status`; from outside, `nmap` (С4) sees neither SSH nor the panels.
- **How to fix:** [server.md](../server.md), section 10. Close public SSH only after logging in through the private network in a second window and after a separate «да»; the hosting web console is always the backup way in. Turn off Tailscale node key expiry (180 days by default) for the server, otherwise login through the private network will one day disappear.
- **Source:** ACS: deploying-tailscale-for-zero-trust-vpn, deploying-cloudflare-access-for-zero-trust; https://tailscale.com/kb/1028/key-expiry.

### С17 · Changes to important files are visible · низко
- **Must be:** an AIDE snapshot and regular comparison against it; auditd watches `/etc/passwd`, `/etc/shadow`, `/etc/sudoers*`, `/etc/ssh/sshd_config*`, `authorized_keys`, systemd units and cron. Logs are copied off the server: an attacker cleans the local ones first.
- **How to check:** `sudo auditctl -l` — rules are loaded; `ls /var/lib/aide/` — the database exists.
- **How to fix:** [server.md](../server.md), section 11 (the person installs AIDE and auditd themselves). Wazuh and similar systems are too heavy for one VPS.
- **Source:** ACS: implementing-file-integrity-monitoring-with-aide, analyzing-linux-audit-logs-for-intrusion, implementing-syslog-centralization-with-rsyslog.
