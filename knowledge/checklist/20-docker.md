# 20. Docker, если сервис работает в контейнерах (Н1–Н6)

> Необязательная группа: n/a, если в проекте нет `Dockerfile` и `docker-compose*.yml` / `compose*.yaml`, а также на Vercel, Netlify и других платформах, где контейнерами занимается хостинг. На своём VPS идёт вместе с группой 12: порты Docker — С4 и С15, пользователь в контейнере — С2. Команды на сервере и порядок «с копией и откатом» — [server.md](../server.md), раздел 13. Каждый пункт здесь — про одно: взломщик, попавший в контейнер, не должен получить сам сервер и ключи. Актуально на 04.12.2026. Оглавление — [INDEX.md](INDEX.md).

### Н1 · Контейнер не получает ключей от сервера · критично
- **Должно быть:** в compose-файлах нет `privileged: true`, `network_mode: host`, `pid: host`, `cap_add` с `SYS_ADMIN` или `ALL`, монтирования `/var/run/docker.sock`, `/` или `/etc` хоста. У сервисов приложения `security_opt: ["no-new-privileges:true"]`. Каждый из этих пунктов даёт взломщику контейнера дорогу на сам сервер.
- **Как проверить:** агент — grep по `docker-compose*.yml` и `compose*.yaml`; человек на сервере — `docker inspect` из [server.md](../server.md), раздел 13.
- **Как исправить:** docker.sock нужен Traefik, Portainer, Watchtower, Coolify, Dokploy — давать его через прокси сокета с минимумом разрешённых команд (например, docker-socket-proxy); пометка `:ro` на сокете не помогает — команды Docker остаются доступны целиком. Менять по одному сервису: копия compose-файла, `docker compose up -d`, проверка сайта; откат — старый файл и снова `docker compose up -d`.
- **Источник:** ACS: hardening-docker-containers-for-production, escaping-containers-to-host, detecting-container-escape-attempts; https://docs.docker.com/engine/security/

### Н2 · Права контейнера урезаны · средне
- **Должно быть:** у своего приложения `cap_drop: [ALL]`, `read_only: true` с `tmpfs: [/tmp]`, лимиты `mem_limit` и `pids_limit`, `restart: unless-stopped`.
- **Как проверить:** агент — compose-файл; человек — `docker stats --no-stream` (сколько памяти берёт каждый контейнер).
- **Как исправить:** начинать со своего приложения на порту выше 1024. Образы баз и nginx вслепую не урезать: Postgres при старте меняет владельца своих файлов и без нужных capabilities не поднимется, nginx на порту 80 нужен `NET_BIND_SERVICE`, а `read_only` ломает всё, что пишет на диск. Один параметр за раз, после каждого — проверка сайта; откат — прошлый compose-файл.
- **Источник:** ACS: hardening-docker-containers-for-production, performing-container-image-hardening, detecting-container-drift-at-runtime; https://docs.docker.com/reference/compose-file/services/

### Н3 · Docker и runc без известных побегов из контейнера · высоко
- **Должно быть:** runc не старше 1.1.12 (CVE-2024-21626, «Leaky Vessels») и с исправлениями CVE-2025-31133, CVE-2025-52565, CVE-2025-52881 — версии 1.2.8, 1.3.3, 1.4.0 или новее. Docker стоит из официального репозитория Docker и обновляется (С10).
- **Как проверить:** человек на сервере — `docker version` (версии Engine, containerd и runc) или `runc --version`.
- **Как исправить:** обновить Docker из репозитория Docker (`apt list --upgradable`). Обновление перезапускает контейнеры — ночью или с `live-restore` (Н4).
- **Источник:** ACS: escaping-containers-to-host; https://github.com/opencontainers/runc/security/advisories/GHSA-xr7r-f8xq-vfvv, https://github.com/opencontainers/runc/security/advisories/GHSA-9493-h29p-rfm2

### Н4 · Демон Docker настроен безопасно · высоко
- **Должно быть:** Docker API не слушает сеть: порты 2375 и 2376 — это root на сервере. У журналов контейнеров есть лимит, иначе они растут, пока не забьют диск. Включены `live-restore` и `no-new-privileges`.
- **Как проверить:** человек на сервере — `sudo ss -tlnp | grep -E ':2375|:2376'` → пусто; `cat /etc/docker/daemon.json`; `sudo du -sh /var/lib/docker/containers`.
- **Как исправить:** [server.md](../server.md), раздел 13 — файл целиком, с копией и проверкой JSON, ночью: перезапуск Docker перезапускает все контейнеры. Не дописывать файл через `tee -a` ([server.md](../server.md), «Не делай»). Управлять Docker со своего компьютера — через `docker context` по SSH, а не открытым портом.
- **Источник:** ACS: hardening-docker-daemon-configuration, performing-docker-bench-security-assessment; https://docs.docker.com/reference/cli/dockerd/

### Н5 · В образе нет секретов · критично
- **Должно быть:** `.dockerignore` исключает `.env*`, `.git` и ключи; в Dockerfile нет `ARG` и `ENV` со значениями ключей — их видит любой, у кого есть образ (`docker history`); в публичных образах на Docker Hub и GHCR нет `.env`.
- **Как проверить:** агент — Dockerfile с `COPY . .` или `ADD .`, а `.dockerignore` нет или в нём нет `.env`; строки `ARG`/`ENV` с `KEY`, `SECRET`, `TOKEN`, `PASSWORD`. Человек — `docker history --no-trunc <образ>`; видимость пакетов в GitHub → Packages.
- **Как исправить:** секреты для сборки — `RUN --mount=type=secret` (BuildKit), для запуска — `env_file` или переменные хостинга. Ключ уже попал в опубликованный образ — сначала перевыпустить (К3), потом удалить образ.
- **Источник:** ACS: scanning-docker-images-with-trivy, securing-container-registry-images; https://docs.docker.com/build/building/secrets/

### Н6 · Образ проверен, база свежая и с версией · средне
- **Должно быть:** `FROM` с версией (`node:24-slim`, по желанию с `@sha256:`), а не `latest`; сборка в два этапа, в итоговом образе нет компиляторов и исходников; Dependabot обновляет `FROM`.
- **Как проверить:** агент — `FROM … :latest` или без тега, `image:` без версии в compose. Если сканер уже стоит — `trivy image --severity HIGH,CRITICAL <образ>` или `grype <образ>` (Trivy взламывали в марте 2026 — версия по [tools.md](../tools.md)); `hadolint Dockerfile`.
- **Как исправить:** slim или distroless база, пересборка раз в месяц; в `.github/dependabot.yml` — `package-ecosystem: "docker"` (для compose-файлов у Dependabot есть отдельная экосистема Docker Compose).
- **Источник:** ACS: performing-container-image-hardening, implementing-container-image-minimal-base-with-distroless, scanning-container-images-with-grype; https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference
