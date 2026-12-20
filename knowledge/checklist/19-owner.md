# 19. You yourself: phishing, session theft, mail (ВЛ1–ВЛ5)

> Always needed. The shortest way into a solo developer's product is not a hole in the code but their own accounts: email, GitHub, hosting, registrar, Telegram. These items are for the person: the agent cannot see them in the code and puts «?». The base is М5 (2FA and the list of main accounts) and ТГ14 (the Telegram account). If something has already happened — [incident.md](../incident.md). Current as of 04.12.2026. Table of contents — [INDEX.md](INDEX.md).

### ВЛ1 · Into dashboards — only from a bookmark and through a password manager · высоко
- **Must be:** you log in to the dashboards of your hosting, registrar, payment provider, GitHub and email only from your own bookmark, not from a link in an email or a message. Passwords are filled in by a password manager: on a fake domain it fills in nothing — that is the "stop" signal.
- **How to check:** the person: there are bookmarks to the main dashboards; each dashboard has its own password in the manager.
- **How to fix:** create the bookmarks. An email «домен истекает», «оплата не прошла», «нарушение правил» — open the dashboard from the bookmark and look there. If the manager did not fill in the password, do not type it by hand.
- **Source:** ACS: performing-adversary-in-the-middle-phishing-detection, performing-initial-access-with-evilginx3.

### ВЛ2 · For the main dashboards — a passkey or a physical key · высоко
- **Must be:** email, GitHub, registrar, DNS hosting and hosting are protected by a passkey or a physical key (FIDO2), where the dashboard offers it. Proxy phishing (Evilginx and the like) steals both the password and the code from the app, while a passkey does not work on someone else's domain. Continuation of М5.
- **How to check:** the person: in the security settings of each dashboard — is there a passkey or a key.
- **How to fix:** add a passkey (phone or password manager) or two physical keys — a main one and a spare; recovery codes — into the password manager or on paper.
- **Source:** ACS: performing-adversary-in-the-middle-phishing-detection, performing-initial-access-with-evilginx3, implementing-hardware-security-key-authentication, implementing-passwordless-authentication-with-fido2.

### ВЛ3 · You do not enter other people's device codes and do not give rights to unknown apps · высоко
- **Must be:** a stranger's request «введите этот код на github.com/login/device» (or microsoft.com/devicelogin) is an attacker logging in to your account. You enter such codes only for your own devices and programs. Rights («доступ к репозиториям», «к почте») you give only to apps you know; unneeded ones are removed.
- **How to check:** the person, once a quarter: GitHub → Settings → Applications (Authorized OAuth Apps, GitHub Apps), Personal access tokens, SSH and GPG keys, Security log; in each repository — Deploy keys; Google — myaccount.google.com/connections.
- **How to fix:** revoke what is unknown and unused; tokens — with minimal rights and an expiry date.
- **Source:** ACS: attacking-oauth-with-device-code-phishing, detecting-suspicious-oauth-application-consent, performing-oauth-scope-minimization-review.

### ВЛ4 · There is no stealer on your computer · высоко
- **Must be:** a stealer is malware that takes passwords and cookies from the browser; with a stolen cookie someone logs in to a dashboard without the password and 2FA. Programs — only from official sites: no cracked versions, fly-by-night extensions or "test assignments" from strangers (someone else's repository with `npm install`).
- **How to check:** the person: every browser extension is familiar and needed; the system's built-in antivirus is on.
- **How to fix:** remove unneeded extensions; run other people's repositories only in a separate virtual machine or in a cloud environment (GitHub Codespaces). If you suspect a stealer — from a clean device change the passwords of the main accounts, press «выйти на всех устройствах», reissue tokens (К3), then [incident.md](../incident.md).
- **Source:** ACS: detecting-oauth-token-theft, hunting-saas-sso-token-abuse; Р.

### ВЛ5 · Your email has no forwarding rules set by someone else · высоко
- **Must be:** having taken over the email, an attacker sets a rule «письма со словами "сброс", "код", "invoice" пересылать на чужой адрес и удалять» and leaves — you notice nothing. The recovery email is the master key to all dashboards (М5).
- **How to check:** the person, once a quarter: Gmail → Настройки → «Фильтры и заблокированные адреса» and «Пересылка и POP/IMAP»; Outlook — «Правила» and «Пересылка»; Яндекс Почта — «Правила обработки писем»; in the same place — the list of devices and active sessions.
- **How to fix:** delete unknown rules and forwarding addresses, end other people's sessions, change the password and check the second factor (ВЛ2).
- **Source:** ACS: detecting-email-forwarding-rules-attack, detecting-email-account-compromise.
