# 20. Docker, if the service runs in containers (Н1–Н6)

> Optional group: n/a if the project has no `Dockerfile` and no `docker-compose*.yml` / `compose*.yaml`, and also on Vercel, Netlify and other platforms where the hosting takes care of containers. On your own VPS it goes together with group 12: Docker ports — С4 and С15, the user inside the container — С2. Commands on the server and the order "with a backup and a rollback" — [server.md](../server.md), section 13. Every item here is about one thing: an attacker who got into a container must not get the server itself and the keys. Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md).

### Н1 · The container gets no keys to the server · критично
- **Must be:** the compose files have no `privileged: true`, `network_mode: host`, `pid: host`, `cap_add` with `SYS_ADMIN` or `ALL`, no mount of `/var/run/docker.sock`, `/` or `/etc` of the host. The application's services have `security_opt: ["no-new-privileges:true"]`. Each of these gives an attacker who broke into the container a way onto the server itself.
- **How to check:** agent — grep over `docker-compose*.yml` and `compose*.yaml`; the person on the server — `docker inspect` from [server.md](../server.md), section 13.
- **How to fix:** docker.sock is needed by Traefik, Portainer, Watchtower, Coolify, Dokploy — give it through a socket proxy with a minimum of allowed commands (for example, docker-socket-proxy); the `:ro` flag on the socket does not help — Docker commands stay available in full. Change one service at a time: a copy of the compose file, `docker compose up -d`, check the site; rollback — the old file and `docker compose up -d` again.
- **Source:** ACS: hardening-docker-containers-for-production, escaping-containers-to-host, detecting-container-escape-attempts; https://docs.docker.com/engine/security/

### Н2 · The container's rights are cut down · средне
- **Must be:** your own app has `cap_drop: [ALL]`, `read_only: true` with `tmpfs: [/tmp]`, the limits `mem_limit` and `pids_limit`, `restart: unless-stopped`.
- **How to check:** agent — the compose file; the person — `docker stats --no-stream` (how much memory each container takes).
- **How to fix:** start with your own app on a port above 1024. Do not cut down database and nginx images blindly: Postgres changes the owner of its files at start and will not come up without the capabilities it needs, nginx on port 80 needs `NET_BIND_SERVICE`, and `read_only` breaks everything that writes to disk. One parameter at a time, after each — check the site; rollback — the previous compose file.
- **Source:** ACS: hardening-docker-containers-for-production, performing-container-image-hardening, detecting-container-drift-at-runtime; https://docs.docker.com/reference/compose-file/services/

### Н3 · Docker and runc without known container escapes · высоко
- **Must be:** runc not older than 1.1.12 (CVE-2024-21626, «Leaky Vessels») and with the fixes for CVE-2025-31133, CVE-2025-52565, CVE-2025-52881 — versions 1.2.8, 1.3.3, 1.4.0 or newer. Docker is installed from the official Docker repository and gets updated (С10).
- **How to check:** the person on the server — `docker version` (Engine, containerd and runc versions) or `runc --version`.
- **How to fix:** update Docker from the Docker repository (`apt list --upgradable`). The update restarts the containers — at night or with `live-restore` (Н4).
- **Source:** ACS: escaping-containers-to-host; https://github.com/opencontainers/runc/security/advisories/GHSA-xr7r-f8xq-vfvv, https://github.com/opencontainers/runc/security/advisories/GHSA-9493-h29p-rfm2

### Н4 · The Docker daemon is configured safely · высоко
- **Must be:** the Docker API does not listen on the network: ports 2375 and 2376 are root on the server. Container logs have a limit, otherwise they grow until they fill the disk. `live-restore` and `no-new-privileges` are on.
- **How to check:** the person on the server — `sudo ss -tlnp | grep -E ':2375|:2376'` → empty; `cat /etc/docker/daemon.json`; `sudo du -sh /var/lib/docker/containers`.
- **How to fix:** [server.md](../server.md), section 13 — the whole file, with a backup and a JSON check, at night: restarting Docker restarts all containers. Do not append to the file with `tee -a` ([server.md](../server.md), «Do not»). Manage Docker from your own computer — through `docker context` over SSH, not through an open port.
- **Source:** ACS: hardening-docker-daemon-configuration, performing-docker-bench-security-assessment; https://docs.docker.com/reference/cli/dockerd/

### Н5 · No secrets in the image · критично
- **Must be:** `.dockerignore` excludes `.env*`, `.git` and keys; the Dockerfile has no `ARG` and `ENV` with key values — anyone who has the image sees them (`docker history`); public images on Docker Hub and GHCR have no `.env`.
- **How to check:** agent — a Dockerfile with `COPY . .` or `ADD .`, while `.dockerignore` is missing or has no `.env`; `ARG`/`ENV` lines with `KEY`, `SECRET`, `TOKEN`, `PASSWORD`. The person — `docker history --no-trunc <образ>`; package visibility in GitHub → Packages.
- **How to fix:** secrets for the build — `RUN --mount=type=secret` (BuildKit), for running — `env_file` or the hosting's variables. If a key has already got into a published image, first reissue it (К3), then delete the image.
- **Source:** ACS: scanning-docker-images-with-trivy, securing-container-registry-images; https://docs.docker.com/build/building/secrets/

### Н6 · The image is scanned, the base is fresh and has a version · средне
- **Must be:** `FROM` with a version (`node:24-slim`, optionally with `@sha256:`), not `latest`; a two-stage build, the final image has no compilers and no source code; Dependabot updates `FROM`.
- **How to check:** agent — `FROM … :latest` or without a tag, `image:` without a version in compose. If a scanner is already installed — `trivy image --severity HIGH,CRITICAL <образ>` or `grype <образ>` (Trivy was hacked in March 2026 — version as in [tools.md](../tools.md)); `hadolint Dockerfile`.
- **How to fix:** a slim or distroless base, rebuild once a month; in `.github/dependabot.yml` — `package-ecosystem: "docker"` (for compose files Dependabot has a separate Docker Compose ecosystem).
- **Source:** ACS: performing-container-image-hardening, implementing-container-image-minimal-base-with-distroless, scanning-container-images-with-grype; https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference
