# 12. Сервер, если у тебя свой VPS (С1–С17)

> n/a на Vercel, Netlify, Supabase и других облаках — там сервером занимается платформа. Подробно, с порядком «не закрыть себе доступ» и командами — [server.md](../server.md); процедура — скилл `besecurity-server`. Команды — на сервере (Linux, bash). Docker на сервере — ещё и [20-docker.md](20-docker.md). Актуально на 04.12.2026. Оглавление — [INDEX.md](INDEX.md).

### С1 · Ты знаешь, ломают ли SSH · средне
- **Должно быть:** известно, сколько разных IP пытались войти за сутки.
- **Как проверить:** число уникальных IP (точнее, чем число строк: одна попытка с несуществующим логином пишет две строки, а после отключения паролей строк «Failed password» почти нет, хотя боты продолжают):
  `sudo journalctl -u ssh -u sshd --since "24 hours ago" | grep -E "Invalid user|Failed password|authenticating user" | grep -oE "[0-9a-fA-F.:]+ port [0-9]+" | awk '{print $1}' | sort -u | wc -l` (IPv4 и IPv6)
- **Как исправить:** это разведка, а не дыра. Десятки, сотни и даже тысячи попыток в сутки — обычный фон публичного IP. Защита — С3, С6, С7.
- **Источник:** DeMh8MwM2c_.

### С2 · Службы приложения работают не от root · критично
- **Должно быть:** у каждой службы свой пользователь, `.env` читает только он (`chmod 600`). Иначе любая дыра в коде отдаёт все ключи и весь сервер.
- **Как проверить:** `ps -eo user,comm | grep -Ei "node|python|uvicorn|gunicorn|java|bun|deno"` — в первой колонке не `root`; `systemctl show -p User <служба>`. Агент по репозиторию: `USER` в Dockerfile, `User=` в юните systemd.
- **Как исправить:** [server.md](../server.md), раздел 2 — отдельный пользователь, `User=` в юните, перезапуск, проверка сайта. Только по отдельному «да»: может уронить сайт.
- **Источник:** Р, DeMh8MwM2c_.

### С3 · SSH только по ключу · критично
- **Должно быть:** `PasswordAuthentication no`, `PermitRootLogin no` или `prohibit-password`.
- **Как проверить:** `sudo sshd -T | grep -Ei "passwordauthentication|permitrootlogin|^port"`.
- **Как исправить:** [server.md](../server.md), раздел 3: файл `00-hardening.conf`, `sshd -t`, проверка входа во втором окне.
- **Источник:** DeMh8MwM2c_.

### С4 · Наружу открыты только нужные порты — по IPv4 и по IPv6 · высоко
- **Должно быть:** наружу смотрят только SSH, 80, 443. База, Redis, панели — только `127.0.0.1`. Docker публикует порты в обход ufw. Фаервол работает и для IPv6: частая дыра — IPv4 закрыт строго, а IPv6 открыт целиком.
- **Как проверить:** `sudo ss -tlnp` (строки с `0.0.0.0`, `[::]` и `*`) и `sudo ufw status verbose` — у правил есть строки `(v6)`; для Docker — какие порты опубликованы на `0.0.0.0` и `[::]`. Кто слушает 80 и 443: если sslh — через него открыт и SSH. Снаружи, со своего компьютера: `nmap` по IPv4 и IPv6 ([server.md](../server.md), раздел 6) — изнутри не видно, что пропускает фаервол хостинга.
- **Как исправить:** слушать `127.0.0.1`; в Docker публиковать `-p 127.0.0.1:5432:5432`; закрыть лишнее в фаерволе. Порт SSH закрывать только после проверки «кто ещё ходит на порт 22» ([server.md](../server.md), раздел 5): туннели, sslh, деплой и бэкапы оборвутся. IPv6 в ufw включать по [server.md](../server.md), раздел 6: правило SSH для v6 — до включения фаервола, второе окно открыто.
- **Источник:** DeMh8MwM2c_; ACS: exploiting-ipv6-vulnerabilities, scanning-network-with-nmap-advanced.

### С5 · Фаервол панели хостинга совпадает с фаерволом сервера · средне
- **Должно быть:** оба пропускают одно и то же.
- **Как проверить:** человек: панель хостинга → Firewall / Security groups.
- **Как исправить:** привести к одному списку; при смене порта SSH — открыть новый порт в обоих.
- **Источник:** DeMh8MwM2c_.

### С6 · Fail2Ban с правилом sshd · средне
- **Должно быть:** Fail2Ban работает, твой IP в `ignoreip`.
- **Как проверить:** `sudo fail2ban-client status sshd`. SSH идёт и через sslh или stunnel без прозрачного режима — для этого пути Fail2Ban не работает (все входы видны с `::1` или `127.0.0.1`): пиши «✓ для прямого порта, путь через sslh защищает только вход по ключу (С3)».
- **Как исправить:** [server.md](../server.md), раздел 4 (на Debian 12 — `backend = systemd`; при sslh — «Если SSH приходит через sslh»: localhost из `ignoreip` не убирать). По желанию — правила для сайта по журналу nginx (фильтры `nginx-botsearch`, `nginx-http-auth`, `nginx-limit-req` есть в пакете). Сайт за Cloudflare — бан по журналу nginx не включать, пока не настроен настоящий IP посетителя ([server.md](../server.md), «Не делай»).
- **Источник:** DeMh8MwM2c_; ACS: detecting-port-scanning-with-fail2ban.

### С7 · CrowdSec с баунсером фаервола · средне
- **Должно быть:** CrowdSec и баунсер стоят, твой IP в allowlist. Если на сервере сайт — CrowdSec читает и журнал nginx.
- **Как проверить:** `sudo cscli metrics` и `sudo cscli decisions list`; `sudo cscli collections list` — для сайта есть `crowdsecurity/nginx` (с ней ставится `crowdsecurity/base-http-scenarios`) и по желанию `crowdsecurity/http-cve`.
- **Как исправить:** [server.md](../server.md), раздел 4. Без баунсера CrowdSec ничего не блокирует. Сайт за Cloudflare: баунсер фаервола забанит адреса Cloudflare, то есть всех посетителей — сначала настоящий IP ([server.md](../server.md), раздел 12), банить через `crowdsec-cloudflare-bouncer` или `crowdsec-nginx-bouncer`.
- **Источник:** DeMh8MwM2c_; ACS: analyzing-web-server-logs-for-intrusion; https://docs.crowdsec.net/u/bouncers/intro.

### С8 · — убран из чек-листа
Endlessh-ловушка даёт мало пользы и реальный риск занять порт SSH. Осталась как «по желанию» в [server.md](../server.md), раздел 4.

### С9 · Копии и команда отката · высоко
- **Должно быть:** перед любыми изменениями сделаны копии `sshd_config`, `sshd_config.d` и правил фаервола, записана команда отката.
- **Как проверить:** файлы `*.bak` на месте, команда отката записана в файле на компьютере человека.
- **Как исправить:** [server.md](../server.md), раздел 5, шаг 2 и «Откат».
- **Источник:** DeMh8MwM2c_.

### С10 · Обновления безопасности ставятся сами — и для сторонних пакетов · высоко
- **Должно быть:** unattended-upgrades включён (Debian/Ubuntu). Пакеты из сторонних репозиториев (Docker, nginx.org, NodeSource, PostgreSQL) тоже обновляются: unattended-upgrades по умолчанию берёт только репозитории самой системы. Система не снята с поддержки; после обновления ядра сервер перезагружен.
- **Как проверить:** `systemctl status unattended-upgrades`; в `/etc/apt/apt.conf.d/20auto-upgrades` стоит `APT::Periodic::Unattended-Upgrade "1";`. `apt list --upgradable` — нет зависших обновлений Docker и других сторонних пакетов. `cat /etc/os-release`: Ubuntu 20.04 и Debian 11 уже без обновлений безопасности, стандартная поддержка Ubuntu 22.04 — до мая 2027. Есть файл `/var/run/reboot-required` — ждёт перезагрузка.
- **Как исправить:** `sudo apt install unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades`. Сторонние пакеты и перезагрузка без сюрпризов — [server.md](../server.md), раздел 7. Уязвимость из каталога CISA KEV — в тот же день (Д1). С устаревшей системы — переезд на новый сервер, а не обновление живого.
- **Источник:** Р; ACS: implementing-patch-management-workflow; https://endoflife.date/ubuntu, https://endoflife.date/debian.

### С11 · Раз в месяц аудит Lynis · низко
- **Должно быть:** раз в месяц смотришь Warnings и Hardening index.
- **Как проверить:** `sudo lynis audit system`.
- **Как исправить:** чинить предупреждения; советы — выборочно, по плану и «делай». Сетевые настройки ядра (sysctl), которые советует Lynis, — по [server.md](../server.md), раздел 7. Совет `net.ipv4.ip_forward=0` на сервере с Docker или Tailscale не применять: сайт ляжет ([server.md](../server.md), «Не делай»).
- **Источник:** Р; ACS: hardening-linux-endpoint-with-cis-benchmark.

### С12 · Сервер не взломан уже сейчас · высоко
- **Должно быть:** нет лишних пользователей с правами root, чужих ключей SSH, незнакомых автозапусков, процессов из `/tmp` и майнера на 100% CPU.
- **Как проверить:** человек на сервере, только чтение: набор команд — [server.md](../server.md), раздел 8 (пользователи с UID 0, `/etc/ld.so.preload`, процессы из `/tmp` и `/dev/shm`, автозапуск через cron и systemd, входы `last`).
- **Как исправить:** нашлось подозрительное — сервер не «чистить» и ничего не удалять до снимка в панели хостинга; дальше план на случай взлома (группа 13). Чистка на месте оставляет взломщику запасные входы.
- **Источник:** ACS: analyzing-persistence-mechanisms-in-linux, analyzing-linux-system-artifacts, detecting-rootkit-activity, detecting-cryptomining-in-cloud.

### С13 · В authorized_keys только известные ключи, ключ деплоя урезан · высоко
- **Должно быть:** про каждый ключ в `authorized_keys` известно, чей он; ключей бывших ноутбуков и подрядчиков нет. Ключ, которым входит CI, может только запустить деплой (`restrict,command="…"`), а не получить терминал.
- **Как проверить:** отпечатки и подписи ключей: `for f in /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys; do echo "== $f"; sudo ssh-keygen -lf "$f"; done`. На своём компьютере: в `~/.ssh/config` нет `ForwardAgent yes`.
- **Как исправить:** [server.md](../server.md), раздел 9. Чужой ключ удалять только после входа своим ключом во втором окне; свой текущий ключ не трогать. Ключ деплоя урезать — и сразу проверить деплой.
- **Источник:** ACS: analyzing-persistence-mechanisms-in-linux, hardening-linux-endpoint-with-cis-benchmark; https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT.

### С14 · Нет тихих путей к root · высоко
- **Должно быть:** пользователь приложения и деплоя не в группе `docker` (она равна root) и без `NOPASSWD: ALL` в sudo. Нет лишних файлов с SUID и capabilities, скрипты cron и юниты systemd не может менять кто угодно.
- **Как проверить:** `id <пользователь>`, `getent group docker sudo`, `sudo -l -U <пользователь>`; остальное — [server.md](../server.md), раздел 9.
- **Как исправить:** убрать из группы docker только после того, как деплою дан узкий путь (одна разрешённая команда через sudo): иначе деплой из CI сломается. Порядок — [server.md](../server.md), раздел 9.
- **Источник:** ACS: performing-privilege-escalation-on-linux, performing-privilege-escalation-assessment, detecting-t1548-abuse-elevation-control-mechanism.

### С15 · Базы, Redis и панели не торчат наружу и спрашивают пароль · критично
- **Должно быть:** Postgres, MySQL, Redis, MongoDB, Elasticsearch, Docker API (2375/2376), Ollama (11434) и панели (Portainer, pgAdmin, Adminer, phpMyAdmin, Grafana, n8n, Uptime Kuma, MinIO, Coolify, Dokploy, Netdata, Jupyter) слушают только `127.0.0.1` или внутреннюю сеть Docker — и всё равно с паролем. Само приложение (Node на 3000, Python на 8000) доступно только через nginx. В официальном Docker-образе Redis защищённый режим выключен: `ports: "6379:6379"` = Redis в интернете без пароля.
- **Как проверить:** агент по репозиторию — `ports:` в `docker-compose*.yml` без `127.0.0.1:`, пароли по умолчанию (`postgres`, `password`, `changeme`, `admin`), `listen(3000)` без адреса; человек на сервере — команды [server.md](../server.md), раздел 6, «Сервисы без пароля».
- **Как исправить:** публиковать `127.0.0.1:5432:5432` или убрать `ports:` (контейнеры видят друг друга по имени сервиса); пароль или ACL в Redis; панели — через SSH-туннель или частную сеть (С16). Пересоздание контейнера — короткий простой; если кто-то ходил в базу снаружи напрямую (ноутбук, отчёты), сначала спросить.
- **Источник:** ACS: scanning-network-with-nmap-advanced, implementing-attack-surface-management, performing-ip-reputation-analysis-with-shodan; https://github.com/docker-library/redis (Dockerfile, protected-mode).

### С16 · (по желанию) Админка и SSH — только через частную сеть · средне
- **Должно быть:** SSH и панели доступны из твоей частной сети (Tailscale, WireGuard) или через Cloudflare Access, а публично открыты только 80 и 443.
- **Как проверить:** `tailscale status`; снаружи `nmap` (С4) не видит ни SSH, ни панелей.
- **Как исправить:** [server.md](../server.md), раздел 10. Публичный SSH закрывать только после входа через частную сеть во втором окне и по отдельному «да»; веб-консоль хостинга — запасной вход всегда. Срок ключа узла Tailscale (по умолчанию 180 дней) для сервера отключить, иначе вход через неё однажды пропадёт.
- **Источник:** ACS: deploying-tailscale-for-zero-trust-vpn, deploying-cloudflare-access-for-zero-trust; https://tailscale.com/kb/1028/key-expiry.

### С17 · Изменения важных файлов видны · низко
- **Должно быть:** снимок AIDE и регулярная сверка с ним; auditd следит за `/etc/passwd`, `/etc/shadow`, `/etc/sudoers*`, `/etc/ssh/sshd_config*`, `authorized_keys`, юнитами systemd и cron. Журналы копируются за пределы сервера: взломщик первым делом чистит локальные.
- **Как проверить:** `sudo auditctl -l` — правила загружены; `ls /var/lib/aide/` — база есть.
- **Как исправить:** [server.md](../server.md), раздел 11 (AIDE и auditd ставит человек сам). Wazuh и похожие системы для одного VPS тяжелы.
- **Источник:** ACS: implementing-file-integrity-monitoring-with-aide, analyzing-linux-audit-logs-for-intrusion, implementing-syslog-centralization-with-rsyslog.
