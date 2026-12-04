# Защита своего сервера (VPS)

> Нужен, только если приложение работает на своём сервере: Hetzner, Timeweb, Selectel, DigitalOcean и т. п. На Vercel, Netlify, Supabase и других облаках сервером занимается платформа — тогда пропусти.
> Здесь подробности к пунктам С1–С17 ([12-server.md](checklist/12-server.md)), к А11 «сервер за Cloudflare» ([09-exposed.md](checklist/09-exposed.md)) и к Н1–Н4 ([20-docker.md](checklist/20-docker.md)). Процедура с остановками — скилл `besecurity-server` ([SKILL.md](../skills/besecurity-server/SKILL.md)), в Claude Code его выполняет агент `server-hardening`.
> Команды — для Debian и Ubuntu, выполняются на сервере (bash). Программы, которых нет в списке установки скилла (nmap, rkhunter, AIDE, auditd, Tailscale, cloudflared, Trivy), помечены «ставит человек сам»: агент только подсказывает команду. Актуально на 04.12.2026.

## Не делай: три ловушки, которые роняют сайт или закрывают вход

1. **`net.ipv4.ip_forward=0` на сервере с Docker или Tailscale.** Такой совет есть в CIS и бывает в отчёте Lynis. Docker при старте сам включает пересылку пакетов (так написано в его документации): без неё у контейнеров нет сети, и сайт в контейнере ложится. Tailscale в роли exit node или subnet router тоже перестаёт работать. Остальные сетевые настройки из раздела 7 такой беды не несут.
2. **Бан на фаерволе по журналу nginx, когда сайт за Cloudflare.** Все посетители приходят на сервер с адресов Cloudflare. Fail2Ban или баунсер CrowdSec для фаервола забанят такой адрес — и сайт пропадёт для всех, кто идёт через этот узел Cloudflare. Сначала настоящий IP посетителя в nginx (раздел 12), а банить — в самом Cloudflare (`crowdsec-cloudflare-bouncer`) или в nginx (`crowdsec-nginx-bouncer`). Бан по SSH (jail `sshd`) это не затрагивает: SSH идёт мимо Cloudflare.
3. **Дописывать `/etc/docker/daemon.json` через `echo … | tee -a`.** Файл — один JSON-объект; второй кусок в конце делает его битым, и после перезапуска Docker не стартует вместе со всеми контейнерами. Правка — только целиком, с копией и проверкой (раздел 13).

## 1. Ломают ли меня — одна команда (С1)

Зайди на сервер по SSH и посчитай, сколько **разных IP** пытались войти за сутки:

```
sudo journalctl -u ssh -u sshd --since "24 hours ago" | grep -E "Invalid user|Failed password|authenticating user" | grep -oE "[0-9a-fA-F.:]+ port [0-9]+" | awk '{print $1}' | sort -u | wc -l
```

Почему не число строк: попытка с несуществующим логином пишет две строки («Invalid user …» и «Failed password for invalid user …»), а после отключения входа по паролю строк «Failed password» почти нет, хотя боты продолжают стучаться. Адрес берётся из слов «<адрес> port <номер>» — так считаются и IPv4, и IPv6.

Топ-10 IP (каждая попытка может считаться дважды по той же причине):

```
sudo journalctl -u ssh -u sshd --since "24 hours ago" | grep -E "Failed password|Invalid user" | grep -Eo "from [0-9a-fA-F.:]+" | sort | uniq -c | sort -rn | head -10
```

Если `journalctl` ничего не вывел, журнал может лежать в файле `/var/log/auth.log` (замени `sudo journalctl …` на `sudo cat /var/log/auth.log`). На Debian 12 и новее без rsyslog этого файла нет — тогда только `journalctl`.

**Как читать.** Десятки, сотни и даже тысячи попыток в сутки — обычный фон публичного IP. Боты круглосуточно перебирают пароли на всех серверах, за тобой лично никто не охотится. Опасно другое: если вход по паролю включён, рано или поздно бот его подберёт. Главная защита — вход только по ключу (раздел 3). Fail2Ban и CrowdSec лишь убирают шум и отсекают ботов заранее.

## 2. Главное: службы не от root (С2)

Это важнее портов и ловушек. Если приложение работает от root, любая дыра в его коде (загрузка файла, SSRF — запрос сервера по адресу от атакующего, инъекция) сразу даёт взломщику весь сервер: все ключи из всех `.env`, базу, бэкапы и другие проекты на той же машине. Если приложение работает от отдельного пользователя, взломщик получает только его права.

**Проверка:**

```
ps -eo user,comm | grep -Ei "node|python|uvicorn|gunicorn|java|bun|deno"
```

В первой колонке не должно быть `root`. Для Docker: `docker ps -q | xargs -r docker inspect --format '{{.Name}} user={{.Config.User}}'`. Пустое `user=` значит root внутри контейнера.

**Как исправить** (только по отдельному «да»: может сломать запуск приложения):

1. Создай пользователя под приложение: `sudo useradd --system --create-home --shell /usr/sbin/nologin app`.
2. Передай ему папку приложения: `sudo chown -R app:app /opt/app`.
3. Закрой `.env` от всех остальных: `sudo chmod 600 /opt/app/.env`. Если ключи передаются через `EnvironmentFile=`, файл может принадлежать root: systemd читает его сам до запуска службы.
4. Укажи пользователя в юните systemd (`sudo systemctl edit --full имя-службы`):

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

5. `sudo systemctl daemon-reload && sudo systemctl restart имя-службы`, затем снова проверь сайт и команду `ps` из начала раздела.
6. Оценка защиты службы: `systemd-analyze security имя-службы`. Чем ниже число, тем лучше. Дополнительные строки (`ProtectSystem=strict`, `ProtectHome=true`, `ReadWritePaths=`) добавляй по одной и после каждой проверяй, что приложение работает.

Приложение должно слушать `127.0.0.1`, а наружу его отдаёт nginx или Caddy. Тогда порт 80 или 443 службе не нужен, и права root ей тоже не нужны.

**Docker:** в Dockerfile укажи `USER` (не root), не монтируй `/var/run/docker.sock` в контейнеры приложения. Порты публикуй только на localhost: `-p 127.0.0.1:5432:5432`. Docker по умолчанию публикует порт на все адреса сервера, и его правила срабатывают раньше ufw, поэтому `ufw deny` такой порт **не закрывает** (это написано в документации Docker).

## 3. Вход только по ключу (С3)

1. Убедись, что вход по ключу работает. Во **втором окне** зайди на сервер. Если пароль не спросили, ключ работает.
2. Если входишь как root, сначала создай своего пользователя с sudo и проверь вход под ним во втором окне.
3. Создай файл `/etc/ssh/sshd_config.d/00-hardening.conf`:

```
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
```

Имя начинается с `00`, потому что sshd берёт **первое** найденное значение. На Ubuntu в облаке часто лежит `50-cloud-init.conf` с `PasswordAuthentication yes`, и файл с номером меньше его перебивает.

4. Проверь синтаксис: `sudo sshd -t` (пустой вывод — всё в порядке). Перезапусти: `sudo systemctl restart ssh`.
5. Посмотри, что применилось: `sudo sshd -T | grep -Ei "passwordauthentication|permitrootlogin|^port"`.
6. Во втором окне снова зайди. Первое окно не закрывай, пока не убедился, что вход работает.

## 4. Инструменты против ботов (С6, С7)

| | [Fail2Ban](https://github.com/fail2ban/fail2ban) (С6) | [CrowdSec](https://github.com/crowdsecurity/crowdsec) (С7) |
|---|---|---|
| Что делает | После N неверных попыток банит IP на время | Знает атакующие IP по данным с других серверов и банит их заранее, плюс свои срабатывания |
| Бесплатно | да, GPL-2.0 | да, MIT (консоль с расширенными функциями платная) |
| Установка | `sudo apt install fail2ban` | см. ниже: сначала скачать и прочитать скрипт |
| Чем опасен | Банит и тебя, если ошибёшься паролем | Банит и тебя, если твой IP попал в общие списки |
| Как не закрыть себе вход | Твой IP в `ignoreip` | Твой IP в allowlist |
| Проверка | `sudo fail2ban-client status sshd` | `sudo cscli decisions list`, `sudo cscli metrics` |
| Разбан себя | `sudo fail2ban-client set sshd unbanip ТВОЙ.IP` | `sudo cscli decisions delete --ip ТВОЙ.IP` |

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

`backend = systemd` нужен на свежем Debian 12: там нет файла `/var/log/auth.log`, и без этой строки служба не стартует с ошибкой «Have not found any log file for sshd jail». На Debian 13 пакет уже сам ставит systemd по умолчанию — строка не помешает. `port` укажи тот, на котором реально работает SSH (до смены порта — `ssh`). Если у тебя меняется IP (мобильный интернет), вместо `ignoreip` рассчитывай на разбан через веб-консоль хостинга.

**Если SSH приходит через sslh или stunnel.** sslh — программа, которая держит один порт (обычно 443 или 80) и по первым байтам отдаёт соединение сайту или SSH. В обычном режиме sslh сам соединяется с sshd, и sshd видит адрес sslh — `::1` или `127.0.0.1`, а не адрес того, кто входит (так написано в документации sslh). У stunnel то же. Что из этого следует:

- Fail2Ban свои адреса не банит: `127.0.0.1/8 ::1` стоят в `ignoreip`, а `ignoreself = true` включён по умолчанию (комментарий в `jail.conf`). Поэтому перебор через sslh Fail2Ban не видит и не банит. «Fail2Ban стоит» — правда только для прямого порта SSH; в отчёте так и пиши.
- Убрать localhost из `ignoreip` и выключить `ignoreself` нельзя: первый же бан ляжет на `::1` и отрежет весь SSH через sslh, вместе с туннелями.
- Безопасный вариант — вход только по ключу (раздел 3): перебирать пароль бессмысленно, и путь через sslh защищён без Fail2Ban. Fail2Ban на прямом порту тогда лишь убирает шум.
- Видеть настоящие адреса за sslh можно в его прозрачном режиме (`transparent: true`). Но это правки iptables и маршрутизации, которые документация sslh сама называет очень капризными, и после перезагрузки их надо восстанавливать. Только отдельным планом, по документу `doc/tproxy.md` в репозитории sslh и с открытой веб-консолью хостинга. Как он поведёт себя на твоём сервере — [не проверено].

**CrowdSec.** Официальный способ — скрипт с install.crowdsec.net, но не запускай его вслепую через `curl | sh`: сначала скачай и прочитай.

```
curl -s https://install.crowdsec.net -o crowdsec-install.sh
less crowdsec-install.sh
sudo sh crowdsec-install.sh
sudo apt install crowdsec crowdsec-firewall-bouncer-iptables
```

Какие коллекции поставились, смотри сам: `sudo cscli collections list` — нужны `crowdsecurity/linux` и `crowdsecurity/sshd` (что установщик ставит их сам — [не проверено]; если их нет — `sudo cscli collections install crowdsecurity/sshd`). Свой IP добавь в allowlist (появились в CrowdSec 1.6.6; команды — по [документации](https://docs.crowdsec.net/docs/local_api/centralized_allowlists)):

```
sudo cscli allowlists create my_ips -d "мои адреса"
sudo cscli allowlists add my_ips ТВОЙ.IP
```

Без баунсера CrowdSec только находит атаки, но ничего не блокирует. Баунсер для фаервола — пакет `crowdsec-firewall-bouncer-iptables` (или `-nftables`).

**Endlessh — по желанию, в чек-лист не входит.** Ловушка на 22-м порту: очень медленно шлёт бесконечное приветствие, и бот висит часами. Уменьшает шум в журнале, но защищает тебя не он, а вход по ключу. Риск — занять порт настоящего SSH. Если всё же ставишь: сначала перенеси SSH на другой порт и проверь вход (раздел 5); **не бери 2222** — это порт Endlessh по умолчанию. Чтобы Endlessh слушал порт 22 (ниже 1024), в комментариях юнита автора три шага: `setcap 'cap_net_bind_service=+ep'` на бинарник, раскомментировать `AmbientCapabilities=CAP_NET_BIND_SERVICE`, закомментировать `PrivateUsers=true`. Юнит правь через `sudo systemctl edit endlessh`, иначе обновление пакета затрёт правки; в README пакета Debian предложена socket-активация. Код не развивается: тег 1.1 от 31.01.2020, последний коммит 30.04.2021 (пакет в Debian — 1.1). Живой форк с метриками — [endlessh-go](https://github.com/shizunge/endlessh-go).

## 5. Порядок, чтобы не закрыть себе доступ (С9)

Главное правило: **одно окно SSH всегда остаётся открытым**, пока новый способ входа не проверен во втором окне. И второе: порт SSH закрывается, только когда известно, **кто ещё на нём**.

### Кто ещё ходит на порт 22

По SSH на сервер ходят не только люди. Туннель с другого сервера, sslh (один порт на сайт и SSH), stunnel, autossh, деплой из CI, бэкапы — если закрыть их порт, сайт или бэкапы молча перестанут работать. Перед шагом 7 посмотри (ничего не меняется):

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

И спроси себя (агент — человека): кто ещё заходит по SSH — туннели, деплой, бэкапы, другие серверы, свои скрипты?

| Что нашлось | Что делать с портом 22 |
|---|---|
| Ходишь только ты | Шаг 7 как написано |
| Локальная служба (sslh, stunnel отдают SSH на `::1:22` или `127.0.0.1:22`) | Снаружи 22 не нужен, но совсем не убирай: оставь его только на localhost (ниже) или сначала переведи службу на новый порт в её конфиге и проверь сайт и SSH через неё. Если sslh слушает 80 или 443 — SSH сидит и на этом порту, закрытие 22 его не уберёт |
| Кто-то снаружи (туннель с другого сервера, деплой, бэкап) | Сначала переведи каждого на новый порт (`-p 22022`, `Port 22022` в его настройках) и проверь, что он работает. Только потом шаг 7 |
| Непонятно | 22 не трогай. Вход только по ключу (раздел 3) уже главная защита: 22 с ключами не опаснее 22022 |

**22 только для localhost.** В `00-hardening.conf` вместо строки `Port 22`:

```
ListenAddress 0.0.0.0:22022
ListenAddress [::]:22022
ListenAddress 127.0.0.1:22
ListenAddress [::1]:22
```

Адрес с портом в `ListenAddress` значит «слушать этот порт только здесь». Дальше — как в шагах 5–6: `sudo sshd -t`, перезапуск, `sudo ss -tlnp` (22 только на `127.0.0.1` и `[::1]`), вход по 22022 во втором окне, проверка сайта и SSH через sslh. Как это читает `ssh.socket` на Ubuntu 24.04 — [не проверено]: смотри по `ss -tlnp`.

| Шаг | Что делаем | Проверка, прежде чем идти дальше |
|---|---|---|
| 0 | Найди в панели хостинга **веб-консоль** (VNC, serial console) и, если есть, сделай снимок сервера | Консоль открывается и пускает тебя |
| 1 | Разведка без изменений: раздел 1, ОС, порт SSH, какой фаервол, открытые порты (`sudo ss -tlnp`), вход по паролю, от кого работают службы, **кто ещё ходит на порт 22** (выше), следы взлома (раздел 8) | Ты видишь план и говоришь «делай» |
| 2 | Копии — **только если копий ещё нет** (иначе повторный запуск положит новую копию внутрь старой): `[ -e /etc/ssh/sshd_config.bak ] \|\| sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak`, `[ -e /etc/ssh/sshd_config.d.bak ] \|\| sudo cp -r /etc/ssh/sshd_config.d /etc/ssh/sshd_config.d.bak`; правила фаервола: `sudo iptables-save > ~/iptables.bak` или `sudo nft list ruleset > ~/nft.bak`, `sudo ufw status numbered > ~/ufw.txt` | Файлы на месте |
| 3 | Вход только по ключу (раздел 3) | Вход во втором окне по ключу работает |
| 4 | Добавь второй порт SSH, **22 не убирай**: в `00-hardening.conf` строки `Port 22` и `Port 22022` (если в основном `/etc/ssh/sshd_config` есть незакомментированная `Port 22`, закомментируй её, иначе 22 потом не уберётся). Открой порт: `sudo ufw allow 22022/tcp`. **Открой его и в фаерволе панели хостинга**, если он там есть (С5) | `sudo sshd -t` без ошибок |
| 5 | Перезапусти SSH. Ubuntu 22.04 и Debian: `sudo systemctl restart ssh`. Ubuntu 24.04 и новее: `sudo systemctl daemon-reload && sudo systemctl restart ssh.socket` (там SSH запускается через сокет, и обычный рестарт порт не меняет) | `sudo ss -tlnp` показывает и 22, и 22022 |
| 6 | Во втором окне: `ssh -p 22022 пользователь@сервер` | **Ты сам подтвердил, что вход работает** |
| 7 | Только теперь и **только если на 22 больше никто не ходит** (таблица выше) убери `Port 22`, перезапусти SSH как в шаге 5. Ходят локальные службы — 22 только для localhost; непонятно — 22 оставь. По желанию — Endlessh на 22 (раздел 4), только если 22 свободен совсем | Вход по 22022 во втором окне работает; сайт открывается; туннели, деплой и бэкапы работают |
| 8 | Fail2Ban с `ignoreip` и `port = 22022` (SSH через sslh — раздел 4, «Если SSH приходит через sslh») | `sudo fail2ban-client status sshd` показывает jail |
| 9 | CrowdSec, баунсер, allowlist | `sudo cscli decisions list -i ТВОЙ.IP` пусто |
| 10 | Службы приложения не от root (раздел 2) | Сайт работает, `ps` без root |
| 11 | Автообновления (раздел 7) | `systemctl status unattended-upgrades` |
| 12 | Итог: статус служб и автозапуск (`systemctl is-enabled fail2ban crowdsec`), как теперь входить, команда отката | Записано в файл на твоём компьютере |

**Откат** (агент пишет точный вариант под твою систему). Порядок важен: сначала освободить порт 22 от Endlessh, потом вернуть конфиг SSH, проверить его и только потом перезапускать; в конце вернуть Fail2Ban на стандартный порт.

```
sudo systemctl disable --now endlessh 2>/dev/null
sudo cp /etc/ssh/sshd_config.bak /etc/ssh/sshd_config
sudo rm -rf /etc/ssh/sshd_config.d && sudo cp -r /etc/ssh/sshd_config.d.bak /etc/ssh/sshd_config.d
sudo sshd -t && sudo systemctl daemon-reload && sudo systemctl restart ssh.socket
sudo sed -i 's/^port *= *22022/port    = ssh/' /etc/fail2ban/jail.local && sudo systemctl restart fail2ban
```

Строка с `ssh.socket` — для Ubuntu 24.04 и новее; на Debian и Ubuntu 22.04 вместо неё: `sudo sshd -t && sudo systemctl restart ssh`. Если `sshd -t` выдал ошибку — не перезапускай, сначала исправь конфиг.

Если доступ всё-таки потерян, зайди через веб-консоль хостинга, выполни откат или разбань себя командами из таблицы раздела 4.

## 6. Порты и фаервол (С4, С5)

```
sudo ss -tlnp
```

Наружу (адрес `0.0.0.0` или `[::]`) должны смотреть только SSH, 80 и 443. Если на 80 или 443 слушает sslh, а не nginx или Caddy, — через этот порт открыт и SSH (раздел 5, «Кто ещё ходит на порт 22»). База, Redis, панели администрирования, порты приложения — только `127.0.0.1`. Фаервол сервера и фаервол в панели хостинга должны пропускать одно и то же: если они расходятся, ты либо открыт больше, чем думаешь, либо не войдёшь после смены порта. Docker-порты — см. раздел 2.

### IPv6 (С4)

Сначала посмотри (ничего не меняется):

```
ip -6 addr show scope global      # есть ли у сервера IPv6
sudo ss -tlnp                      # строки с [::] и * — эти программы слушают и IPv6
grep IPV6 /etc/default/ufw         # должно быть IPV6=yes
sudo ufw status verbose            # у каждого правила есть строка (v6)
```

Без ufw — `sudo ip6tables -S` или `sudo nft list ruleset`. Если IPv6 у сервера есть, а фаервол для него пустой, всё, что слушает `[::]`, открыто миру.

Как включить IPv6 в ufw, не закрыв себе вход (только по отдельному «да»):

1. Веб-консоль хостинга открыта, копия правил сделана (раздел 5, шаг 2). Ты вошёл по IPv4: `echo $SSH_CONNECTION` — первый адрес без двоеточий.
2. В `/etc/default/ufw` поставь `IPV6=yes`.
3. Правила, добавленные при `IPV6=no`, есть только для IPv4 — добавь заново порт SSH (тот, на котором он реально работает), 80 и 443: `sudo ufw allow 22022/tcp`, `sudo ufw allow 80/tcp`, `sudo ufw allow 443/tcp`. Уже существующее для IPv4 ufw пропустит, для IPv6 — допишет.
4. `sudo ufw reload` — фаервол перечитает настройки, не выключаясь (`ufw disable` здесь не нужен: пока он выключен, сервер открыт целиком). Затем `sudo ufw status verbose` — у каждого правила есть строка `(v6)`.
5. Во втором окне войди заново, проверь сайт; снаружи — `nmap -6` (ниже).

Фаервол всё время включён: вход по IPv4 (шаг 1) правило IPv6 не обрежет. Откат: `IPV6=no` в `/etc/default/ufw`, затем `sudo ufw reload`. Что ufw именно так дописывает IPv6 к существующим правилам на твоей версии — [не проверено]: смотри вывод `ufw status verbose`.

### Проверка снаружи (С4, С15)

Изнутри видно, что слушает сервер, но не видно, что пропускает фаервол хостинга. Проверь со своего компьютера и **только свой сервер** ([nmap](https://nmap.org) ставит человек сам):

```
nmap -Pn --top-ports 1000 <IPv4 сервера>
nmap -6 -Pn --top-ports 1000 <IPv6 сервера>
```

Открыты должны быть только SSH, 80 и 443. Все порты — `-p-` вместо `--top-ports 1000`, это долго. Сайт за Cloudflare — сканируй IP самого сервера, а не домен.

### Сервисы без пароля (С15)

Только чтение:

```
sudo ss -tlnp | grep -vE '127\.0\.0\.1|\[::1\]'                       # что слушает не только localhost
sudo -u postgres psql -c "SHOW listen_addresses;"                     # нужно localhost
sudo grep -v '^#' /etc/postgresql/*/main/pg_hba.conf | grep -w trust  # нужно пусто
redis-cli ping                                                        # PONG без пароля — пароля нет
docker ps --format '{{.Names}}  {{.Ports}}'                           # 0.0.0.0:… или [::]:… у баз и панелей — открыто миру
```

Не должны смотреть наружу: 5432 (Postgres), 3306 (MySQL), 6379 (Redis), 27017 (MongoDB), 9200 (Elasticsearch), 2375 и 2376 (Docker API — это root на сервере), 11434 (Ollama), 9000 и 9001 (Portainer, MinIO), 3000, 8000, 8080 (само приложение и панели). В официальном Docker-образе Redis защищённый режим выключен — опубликованный порт 6379 без пароля открыт всем. Панель нужна тебе самому — открывай её через туннель: `ssh -L 9000:127.0.0.1:9000 пользователь@сервер`, затем `http://localhost:9000` у себя.

## 7. Обновления и аудит (С10, С11)

**Автообновления безопасности:**

```
sudo apt install unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades
```

Проверка: в `/etc/apt/apt.conf.d/20auto-upgrades` стоит `APT::Periodic::Unattended-Upgrade "1";`. Обновления ядра требуют перезагрузки: если есть файл `/var/run/reboot-required`, перезагрузи сервер в спокойное время.

**Сторонние репозитории (С10).** В стандартном `/etc/apt/apt.conf.d/50unattended-upgrades` разрешены только репозитории самой системы. Docker, nginx.org, NodeSource и PostgreSQL из своих репозиториев сами не обновляются. Варианты:

- раз в месяц, ночью: `sudo apt update && apt list --upgradable`, затем `sudo apt upgrade`. Обновление Docker перезапускает все контейнеры — короткий простой;
- или разрешить их источник: файл `/etc/apt/apt.conf.d/51unattended-upgrades-local` со строкой `Unattended-Upgrade::Origins-Pattern { "origin=<имя>"; };` — имя видно в `apt-cache policy docker-ce` (поле `o=`). Проверка без установки: `sudo unattended-upgrade --dry-run --debug` — в выводе есть нужный пакет.

**Перезагрузка после обновления ядра.** Вручную в спокойное время или сама: в тот же `51unattended-upgrades-local` строки `Unattended-Upgrade::Automatic-Reboot "true";` и `Unattended-Upgrade::Automatic-Reboot-Time "04:00";`. Перед этим один раз перезагрузи сервер вручную и убедись, что всё поднимается само: `systemctl is-enabled <служба>` — `enabled`, у контейнеров `restart: unless-stopped`, сайт открывается.

**Устаревшая система.** `cat /etc/os-release`. На 04.12.2026: Ubuntu 20.04 — стандартная поддержка закончилась в мае 2025; Debian 11 — LTS закончилась 31.08.2026; Ubuntu 22.04 — стандартная поддержка до мая 2027, переезд пора планировать. Для Ubuntu есть Ubuntu Pro с продлёнными исправлениями; по условиям на [ubuntu.com/pro](https://ubuntu.com/pro) она бесплатна для личного использования на пяти машинах — подходит ли это под твой VPS, читай там же. Переезд — новый сервер на свежей системе по этому чек-листу и перенос данных, а не обновление живого сервера на месте.

**Сетевые настройки ядра (С11).** Отдельным файлом — так их легко откатить:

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

Применить: `sudo sysctl --system`, затем проверить сайт и вход во втором окне. Откат: удалить файл и перезагрузиться. `rp_filter = 1` при нескольких сетевых интерфейсах или WireGuard может резать нужный трафик — тогда `2`. Строку `net.ipv4.ip_forward = 0` сюда **не** добавлять (раздел «Не делай»).

**Аудит раз в месяц** — [Lynis](https://github.com/CISOfy/lynis) (GPL-3.0):

```
sudo apt install lynis && sudo lynis audit system
```

В конце отчёта — Warnings, Suggestions и Hardening index. Чини предупреждения, советы применяй выборочно: часть из них для твоего сервера лишняя. Агент разбирает отчёт и предлагает план, а применяет только по «делай».

## 8. Не взломан ли уже сервер (С12)

Только чтение, ничего не меняется. На взломанном VPS обычно находятся майнер, чужой ключ SSH и автозапуск, который всё это возвращает.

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

Подозрительный юнит: `dpkg -S /etc/systemd/system/<имя>.service` — ответ «not found» значит, файл не из пакета: выясни, кто и зачем его создал. Ключи SSH — раздел 9. Команды `lastlog` в новых Debian может не быть.

По желанию — rkhunter (ставит человек сам): `sudo apt install rkhunter`, сразу после установки `sudo rkhunter --propupd` (запоминает текущее состояние файлов), проверка — `sudo rkhunter --check --sk --rwo` (без пауз, только предупреждения). Если сервер уже под подозрением, `--propupd` запомнит и подменённые файлы — такому результату не доверяй. Ложные тревоги у rkhunter бывают: каждое предупреждение разбирай.

Нашлось подозрительное — **ничего не удаляй и не «чини»**: сначала снимок сервера в панели хостинга, потом план на случай взлома (группа 13, [13-monitoring.md](checklist/13-monitoring.md)).

## 9. Ключи SSH и тихие пути к root (С13, С14)

**Чьи ключи пускает сервер.** Отпечаток и подпись каждого ключа:

```
for f in /root/.ssh/authorized_keys /home/*/.ssh/authorized_keys; do echo "== $f"; sudo ssh-keygen -lf "$f"; done
```

Отпечаток своего ключа — на своём компьютере: `ssh-keygen -lf ~/.ssh/id_ed25519.pub`. Его не трогай. Незнакомую строку убирай так: копия файла (`sudo cp authorized_keys authorized_keys.bak`), удалить строку, во **втором окне** войти своим ключом. Оказалось, это был ключ деплоя или бэкапа, — верни строку из копии.

**Ключ деплоя только для деплоя.** В начало его строки в `authorized_keys`:

```
restrict,command="/home/deploy/deploy.sh" ssh-ed25519 AAAA… github-actions
```

`restrict` отключает терминал и все пересылки, `command=` запускает только этот скрипт, что бы ни прислал CI. Сразу после правки запусти деплой. Если CI с этим ключом ещё копирует файлы (`rsync`, `scp`), так урезать нельзя — тогда отдельный пользователь `deploy` без sudo и без группы docker.

**Ещё строки в `00-hardening.conf`** (раздел 3): `MaxAuthTries 4`, `LoginGraceTime 60`, `X11Forwarding no`. Затем `sudo sshd -t`, перезапуск, вход во втором окне. Без отдельного плана не ставь:

- `AllowUsers` — забудешь в списке себя или пользователя деплоя, и вход пропадёт;
- `AllowTcpForwarding no` — оборвутся туннели и autossh (раздел 5).

На своём компьютере вместо `ForwardAgent yes` (пока ты подключён, root на сервере может пользоваться твоими ключами) — `ProxyJump`. Ключи — с паролем; по желанию аппаратный ключ `ssh-keygen -t ed25519-sk` (нужен OpenSSH 8.2+ с обеих сторон).

**Тихие пути к root (С14)** — только чтение:

```
id <пользователь>; getent group docker sudo        # группа docker = root на сервере
sudo -l -U <пользователь>                          # NOPASSWD: ALL — плохо
sudo find / -xdev -perm -4000 -type f 2>/dev/null  # файлы с SUID; про незнакомый — dpkg -S <путь>
sudo getcap -r / 2>/dev/null                       # файлы с capabilities
sudo find /etc/cron* /etc/systemd/system /usr/local/bin -perm -o+w -type f   # может менять кто угодно
```

Как убрать пользователя деплоя из группы docker, не сломав деплой (по отдельному «да»):

1. Скрипт деплоя `/usr/local/bin/deploy.sh`: владелец root, права `755` — менять его может только root.
2. Разрешение на одну команду: `sudo visudo -f /etc/sudoers.d/deploy`, строка `deploy ALL=(root) NOPASSWD: /usr/local/bin/deploy.sh`. Проверка: `sudo visudo -c` — ошибка в sudoers ломает sudo для всех.
3. В CI заменить `docker compose …` на `sudo /usr/local/bin/deploy.sh`, прогнать деплой.
4. Только теперь `sudo gpasswd -d deploy docker` и ещё раз деплой. Откат: `sudo usermod -aG docker deploy`.

Права на запись для всех снимай `sudo chmod o-w <файл>`. SUID снимай, только если точно понятно, что файл не системный.

## 10. Админка через частную сеть (С16, по желанию)

Tailscale ставит человек сам — по [инструкции Tailscale](https://tailscale.com/kb/1031/install-linux). Порядок, чтобы не потерять вход:

1. Веб-консоль хостинга открыта; публичный SSH пока не трогаем.
2. Tailscale на сервере и на своём компьютере, обе машины в одной сети.
3. В админке Tailscale для сервера выключить срок ключа (Machines → меню сервера → Disable Key Expiry): по умолчанию ключ узла истекает через 180 дней, и сервер выпадет из сети.
4. Во **втором окне**: `ssh пользователь@<имя-сервера-в-сети-Tailscale>`. Работает — дальше.
5. Панели (Portainer, Grafana, pgAdmin) публикуй только на `127.0.0.1` или адрес Tailscale и открывай через эту сеть.
6. Закрыть публичный SSH — отдельное решение и отдельное «да». Оставить его с входом по ключу (С3) и Fail2Ban тоже нормально: тогда частная сеть нужна для панелей.

Для веб-панелей есть и другой путь — Cloudflare Access или Tunnel (раздел 12): вход через Cloudflare, сама панель из интернета не видна.

## 11. Растяжки: AIDE и auditd (С17)

Ставит человек сам: `sudo apt install aide auditd`.

**auditd** записывает, кто менял важные файлы. Правила — в `/etc/audit/rules.d/besecurity.rules`:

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

Ключи пользователей добавь строками `-w /home/<пользователь>/.ssh/ -p wa -k sshkeys`. Загрузить: `sudo augenrules --load`, проверить: `sudo auditctl -l`. Искать: `sudo ausearch -k sshkeys`, сводка — `sudo aureport --summary`.

**AIDE** делает снимок файлов системы и сверяет с ним. `sudo aideinit` создаёт базу и предлагает заменить ею текущую (`/var/lib/aide/aide.db`). Как пакет запускает регулярную сверку на твоей версии — [не проверено]: посмотри `systemctl list-timers | grep -i aide` и `ls /etc/cron.daily/`. После обновлений системы AIDE покажет много изменений — это нормально; базу обновляют тем же `aideinit`.

**Журналы за пределами сервера.** Взломщик первым делом чистит локальные журналы. Простые варианты — пересылка rsyslog на другой сервер или облачный сборщик журналов. Wazuh и похожие системы для одного VPS тяжелы.

## 12. Сайт за Cloudflare (А11, С6, С7)

**Настоящий IP посетителя.** Без него в журнале nginx и в приложении — адреса Cloudflare: баны (С6, С7) бьют по всем сразу, лимиты по IP не работают. Файл `/etc/nginx/conf.d/cloudflare-realip.conf`:

```
# по строке set_real_ip_from на каждый диапазон из https://www.cloudflare.com/ips-v4 и https://www.cloudflare.com/ips-v6
set_real_ip_from 173.245.48.0/20;
# …
real_ip_header CF-Connecting-IP;
```

`sudo nginx -t && sudo systemctl reload nginx` (reload сайт не роняет; если `nginx -t` выдал ошибку — не перезагружай). Проверка: в `access.log` — адреса посетителей, а не Cloudflare. Откат: удалить файл, снова reload. Диапазоны Cloudflare меняются редко, но меняются — сверяй раз в квартал. Заголовку `CF-Connecting-IP` можно верить, только когда сервер закрыт от прямых запросов (ниже): иначе его подделает любой.

**Сервер не отвечает в обход Cloudflare (А11).** Проверка со своего компьютера: `curl -sk --resolve <домен>:443:<IP сервера> https://<домен>/ -o /dev/null -w "%{http_code}\n"` — `000` (соединения нет) значит, закрыто. Способы, от простого к сложному:

1. **SSL-режим Full (strict)** в Cloudflare (SSL/TLS → Overview) и настоящий сертификат на сервере (Let's Encrypt или Cloudflare Origin CA). В режиме Flexible Cloudflare ходит к серверу по открытому HTTP.
2. **Authenticated Origin Pulls** — сервер принимает только запросы с сертификатом Cloudflare. Порядок по документации Cloudflare: в nginx `ssl_client_certificate <сертификат Cloudflare>;` и `ssl_verify_client optional;` → включить переключатель в панели (SSL/TLS → Origin Server) → убедиться, что сайт работает → только теперь `ssl_verify_client on;`. Если сразу поставить `on`, сайт ляжет.
3. **Фаервол пускает 80 и 443 только с адресов Cloudflare.** Риски: nginx в Docker с опубликованными портами ufw не слушается (раздел 2) — нужна цепочка `DOCKER-USER`; список адресов надо обновлять; уйдёшь с Cloudflare — сайт пропадёт, пока не вернёшь общие правила. Порядок: сначала `sudo ufw allow from <диапазон> to any port 443 proto tcp` для каждого диапазона (и то же для 80), проверка сайта, только потом `sudo ufw delete allow 443/tcp` (и 80). SSH эти правила не трогают, но перед правкой фаервола всё равно копия правил и второе окно (раздел 5).
4. **Cloudflare Tunnel** (`cloudflared` ставит человек сам) — сервер сам подключается к Cloudflare, входящие 80 и 443 не нужны вовсе. Старые правила закрывай только после проверки сайта через туннель.

Ещё: все DNS-записи сайта идут через Cloudflare (оранжевое облако); IP сервера не светится в записях «DNS only» — `mail.`, `direct.`, MX на тот же сервер, старые поддомены. API-токен Cloudflare — на одну зону, а не Global API Key (К14).

## 13. Docker на сервере (Н1–Н4)

**Что запущено и с какими правами** — только чтение:

```
docker ps -q | xargs -r docker inspect --format '{{.Name}} privileged={{.HostConfig.Privileged}} net={{.HostConfig.NetworkMode}} pid={{.HostConfig.PidMode}} caps={{.HostConfig.CapAdd}} mounts={{range .Mounts}}{{.Source}} {{end}}'
docker version                           # версии Engine, containerd и runc (Н3)
sudo ss -tlnp | grep -E ':2375|:2376'    # Docker API в сети — должно быть пусто (Н4)
sudo du -sh /var/lib/docker/containers   # сколько занимают журналы контейнеров
```

Плохо (Н1): `privileged=true`, `net=host`, `pid=host`, `SYS_ADMIN` в caps, среди mounts — `/var/run/docker.sock`, `/` или `/etc`.

**Настройки демона (Н4)** — только по отдельному «да» и ночью: перезапуск Docker перезапускает все контейнеры.

1. Копия: `[ -e /etc/docker/daemon.json.bak ] || sudo cp /etc/docker/daemon.json /etc/docker/daemon.json.bak`. Файла не было — запомни это для отката.
2. Записать файл **целиком**. Если в нём уже есть ключи (например, `registry-mirrors`), сохранить их:

```json
{
  "log-driver": "json-file",
  "log-opts": { "max-size": "10m", "max-file": "3" },
  "live-restore": true,
  "no-new-privileges": true
}
```

3. Проверка: `python3 -m json.tool /etc/docker/daemon.json`. Ошибка значит, что Docker с таким файлом не стартует, — исправь до перезапуска.
4. `sudo systemctl restart docker`, затем `docker ps` и проверка сайта.
5. Лимит журналов действует только на пересозданные контейнеры: `docker compose up -d --force-recreate` в папке проекта.

Откат: вернуть копию (или удалить файл, если его не было) и `sudo systemctl restart docker`. Ключ `hosts` в daemon.json не добавляй: при запуске через systemd адрес уже задан флагом `-H`, и Docker откажется стартовать. Управлять Docker со своего компьютера — по SSH: `docker context create <имя> --docker "host=ssh://пользователь@сервер"`, без открытого порта. `no-new-privileges` не даёт программам в контейнерах повышать права через SUID; если какой-то образ после этого не стартует — убери ключ и разберись с образом.

## Источники

- Рилс DeMh8MwM2c_ ([SOURCES.md](../SOURCES.md)): команда «ломают ли меня», инструменты против ботов, промпт с остановкой.
- Endlessh: порт по умолчанию 2222 и комментарии в [util/endlessh.service](https://github.com/skeeto/endlessh/blob/master/util/endlessh.service) про порты ниже 1024.
- Ubuntu: [SSH через сокет с 22.10](https://discourse.ubuntu.com/t/sshd-now-uses-socket-based-activation-ubuntu-22-10-and-later/30189); в 24.04 порт читается из `sshd_config` через генератор systemd. На своей версии проверяй командой `ss -tlnp`.
- Docker: [правила обходят ufw](https://docs.docker.com/engine/network/packet-filtering-firewalls/) и [публикация только на 127.0.0.1](https://docs.docker.com/engine/network/port-publishing/).
- Fail2Ban на Debian 12 без `auth.log`: [debian-user, 03.2024](https://lists.debian.org/debian-user/2024/03/msg00347.html).
- Fail2Ban, `ignoreself` и `ignoreip`: комментарии в [config/jail.conf](https://github.com/fail2ban/fail2ban/blob/master/config/jail.conf).
- sslh: без прозрачного режима сервер видит адрес sslh, прозрачный режим и его сложность — [doc/tproxy.md](https://github.com/yrutschle/sslh/blob/master/doc/tproxy.md).
- CrowdSec: [установка](https://docs.crowdsec.net/u/getting_started/installation/linux), [allowlists](https://docs.crowdsec.net/docs/local_api/centralized_allowlists), [баунсеры для Cloudflare и nginx](https://docs.crowdsec.net/u/bouncers/intro), [коллекция nginx](https://app.crowdsec.net/hub/author/crowdsecurity/collections/nginx).
- Разделы 6–13 — идеи из библиотеки ACS (mukul975/Anthropic-Cybersecurity-Skills, Apache-2.0, с Anthropic не связана), пересказаны своими словами: exploiting-ipv6-vulnerabilities, scanning-network-with-nmap-advanced, implementing-patch-management-workflow, hardening-linux-endpoint-with-cis-benchmark, analyzing-persistence-mechanisms-in-linux, detecting-rootkit-activity, detecting-cryptomining-in-cloud, performing-privilege-escalation-on-linux, deploying-tailscale-for-zero-trust-vpn, implementing-file-integrity-monitoring-with-aide, analyzing-linux-audit-logs-for-intrusion, implementing-ddos-mitigation-with-cloudflare, implementing-mtls-for-zero-trust-services, hardening-docker-daemon-configuration, escaping-containers-to-host.
- Docker: [ключи daemon.json и запрет `hosts` при systemd](https://docs.docker.com/reference/cli/dockerd/); Docker сам включает IP forwarding — [packet filtering](https://docs.docker.com/engine/network/packet-filtering-firewalls/). Redis в официальном образе без защищённого режима — Dockerfile в [docker-library/redis](https://github.com/docker-library/redis).
- unattended-upgrades: стандартный список источников и ключи `Automatic-Reboot` — [50unattended-upgrades.Ubuntu](https://github.com/mvo5/unattended-upgrades/blob/master/data/50unattended-upgrades.Ubuntu). Сроки поддержки: [Ubuntu](https://ubuntu.com/about/release-cycle), [Debian](https://endoflife.date/debian); [Ubuntu Pro](https://ubuntu.com/pro).
- OpenSSH: `restrict`, `command=` — [sshd(8), AUTHORIZED_KEYS FILE FORMAT](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT).
- Tailscale: [срок ключа узла](https://tailscale.com/kb/1028/key-expiry), [установка](https://tailscale.com/kb/1031/install-linux).
- Cloudflare: [режимы SSL](https://developers.cloudflare.com/ssl/origin-configuration/ssl-modes/), [Authenticated Origin Pulls](https://developers.cloudflare.com/ssl/origin-configuration/authenticated-origin-pull/set-up/zone-level/), [адреса Cloudflare](https://www.cloudflare.com/ips/), [Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/).
- Fail2Ban: фильтры `nginx-*` — [config/filter.d](https://github.com/fail2ban/fail2ban/tree/master/config/filter.d). AIDE: [aideinit(8)](https://manpages.debian.org/bookworm/aide-common/aideinit.8.en.html).
