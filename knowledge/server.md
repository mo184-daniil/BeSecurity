# Защита своего сервера (VPS)

> Нужен, только если приложение работает на своём сервере: Hetzner, Timeweb, Selectel, DigitalOcean и т. п. На Vercel, Netlify, Supabase и других облаках сервером занимается платформа — тогда пропусти.
> Здесь подробности к пунктам С1–С11 ([12-server.md](checklist/12-server.md)). Процедура с остановками — скилл `besecurity-server` ([SKILL.md](../skills/besecurity-server/SKILL.md)), в Claude Code его выполняет агент `server-hardening`.
> Команды — для Debian и Ubuntu, выполняются на сервере (bash). Актуально на 02.12.2026.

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
| 1 | Разведка без изменений: раздел 1, ОС, порт SSH, какой фаервол, открытые порты (`sudo ss -tlnp`), вход по паролю, от кого работают службы, **кто ещё ходит на порт 22** (выше) | Ты видишь план и говоришь «делай» |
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

## 7. Обновления и аудит (С10, С11)

**Автообновления безопасности:**

```
sudo apt install unattended-upgrades && sudo dpkg-reconfigure -plow unattended-upgrades
```

Проверка: в `/etc/apt/apt.conf.d/20auto-upgrades` стоит `APT::Periodic::Unattended-Upgrade "1";`. Обновления ядра требуют перезагрузки: если есть файл `/var/run/reboot-required`, перезагрузи сервер в спокойное время.

**Аудит раз в месяц** — [Lynis](https://github.com/CISOfy/lynis) (GPL-3.0):

```
sudo apt install lynis && sudo lynis audit system
```

В конце отчёта — Warnings, Suggestions и Hardening index. Чини предупреждения, советы применяй выборочно: часть из них для твоего сервера лишняя. Агент разбирает отчёт и предлагает план, а применяет только по «делай».

## Источники

- Рилс DeMh8MwM2c_ ([SOURCES.md](../SOURCES.md)): команда «ломают ли меня», инструменты против ботов, промпт с остановкой.
- Endlessh: порт по умолчанию 2222 и комментарии в [util/endlessh.service](https://github.com/skeeto/endlessh/blob/master/util/endlessh.service) про порты ниже 1024.
- Ubuntu: [SSH через сокет с 22.10](https://discourse.ubuntu.com/t/sshd-now-uses-socket-based-activation-ubuntu-22-10-and-later/30189); в 24.04 порт читается из `sshd_config` через генератор systemd. На своей версии проверяй командой `ss -tlnp`.
- Docker: [правила обходят ufw](https://docs.docker.com/engine/network/packet-filtering-firewalls/) и [публикация только на 127.0.0.1](https://docs.docker.com/engine/network/port-publishing/).
- Fail2Ban на Debian 12 без `auth.log`: [debian-user, 03.2024](https://lists.debian.org/debian-user/2024/03/msg00347.html).
- Fail2Ban, `ignoreself` и `ignoreip`: комментарии в [config/jail.conf](https://github.com/fail2ban/fail2ban/blob/master/config/jail.conf).
- sslh: без прозрачного режима сервер видит адрес sslh, прозрачный режим и его сложность — [doc/tproxy.md](https://github.com/yrutschle/sslh/blob/master/doc/tproxy.md).
- CrowdSec: [установка](https://docs.crowdsec.net/u/getting_started/installation/linux), [allowlists](https://docs.crowdsec.net/docs/local_api/centralized_allowlists).
