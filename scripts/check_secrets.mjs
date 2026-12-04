#!/usr/bin/env node
// BeSecurity · сторож ключей. Ключей в репозитории быть не должно: ни в файлах, ни в истории git.
// Запускай из корня СВОЕГО проекта. Нужен Node 18+; git — если он есть.
//
//   node check_secrets.mjs             файлы проекта (под git и ещё не добавленные) → пункт К1
//   node check_secrets.mjs --staged    то, что сейчас уйдёт в коммит (для хука)     → пункт К6
//   node check_secrets.mjs --history   вся история: все ветки, теги и stash (--all)  → пункт К2
//   node check_secrets.mjs --help      эта справка
//
// Нет git (папка ещё не репозиторий или git не установлен) — скрипт не падает, а обходит файлы сам,
// пропуская node_modules, .git, .besecurity, .berkn, .beseo, и пишет «истории git нет — проверены только файлы».
// Файлы .env, *.pem, *.key и т. п. в этом режиме не открываются: на диске им место, в git — нет.
//
// Хук pre-commit (один раз, в корне своего проекта). Сначала скопируй этот файл в .githooks/check_secrets.mjs.
// Папка хуков — та, что в `git config core.hooksPath`; не задана — .githooks. Хук уже есть — не перезаписывай его:
// команды ниже дописывают строку в конец. Если хук кончается на `exec …` или `exit 0`, строку перенеси выше них —
// после exec и exit ничего не выполняется.
//   bash:
//     mkdir -p .githooks && { [ -f .githooks/pre-commit ] || printf '#!/bin/sh\n' > .githooks/pre-commit; }
//     grep -q check_secrets .githooks/pre-commit || printf '\nnode .githooks/check_secrets.mjs --staged || exit 1\n' >> .githooks/pre-commit
//     chmod +x .githooks/pre-commit && git config core.hooksPath .githooks
//   PowerShell (пишет переводы строк \n, как нужно sh):
//     New-Item -ItemType Directory -Force .githooks | Out-Null; $h = Join-Path $PWD '.githooks/pre-commit'
//     if (-not (Test-Path $h)) { [IO.File]::WriteAllText($h, "#!/bin/sh`n") }
//     if (-not (Select-String -Quiet check_secrets $h)) { [IO.File]::AppendAllText($h, "`nnode .githooks/check_secrets.mjs --staged || exit 1`n") }
//     git config core.hooksPath .githooks
// Если core.hooksPath уже указывает на другую папку (например .husky), пиши хук туда и `git config` не меняй.
//
// Найденное печатается замаскированным (тип и первые 4 символа): проверка ключей не должна сама класть их в журнал.
// Код выхода 1 — нашлись совпадения (это не поломка скрипта), 2 — ошибка запуска (неизвестный флаг).
// Ключ уже попал в git — считай его утёкшим: сначала перевыпусти у провайдера (пункт К3), потом чисти историю.
// Удалить файл недостаточно — ключ остаётся в истории.
//
// Это быстрый первый проход: ~30 шаблонов по префиксу ключа плюс общий — длинное случайное значение у переменной
// с именем *SECRET*, *TOKEN*, *API_KEY* и т. п. Глубже — Betterleaks, Gitleaks, TruffleHog (knowledge/tools.md).

import { execFileSync } from 'node:child_process';
import { existsSync, lstatSync, openSync, readSync, closeSync, readdirSync, readFileSync, writeSync } from 'node:fs';
import { join } from 'node:path';

// [тип, шаблон]. Флаг g обязателен: в одной строке бывает несколько ключей.
// Если в шаблоне есть группы, (?<name>…) — имя переменной, (?<value>…) — сам ключ; иначе ключ — всё совпадение.
// Форматы новых шаблонов сверены с правилами Gitleaks (config/gitleaks.toml) и детекторами TruffleHog.
const PATTERNS = [
  ['AWS ключ', /\b(?:AKIA|ASIA)[0-9A-Z]{16}\b/g],
  ['Anthropic', /\bsk-ant-[A-Za-z0-9_-]{20,}/g],
  // sk-proj-… и sk-… у OpenAI; тот же вид у многих совместимых API (OpenRouter sk-or-v1-…, DeepSeek и др.).
  ['OpenAI или совместимый (sk-…)', /\bsk-(?!ant-)(?:proj-)?[A-Za-z0-9_-]{32,}/g],
  ['GitHub', /\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}/g],
  ['GitLab', /\bglpat-[A-Za-z0-9_-]{20,}/g],
  ['Groq', /\bgsk_[A-Za-z0-9]{40,}/g],
  ['Hugging Face', /\b(?:hf|api_org)_[A-Za-z]{34}\b/g],
  ['Perplexity', /\bpplx-[A-Za-z0-9]{48}\b/g],
  ['Telegram бот', /\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b/g],
  ['закрытый ключ', /-----BEGIN [A-Z ]*PRIVATE KEY-----/g],
  ['Slack', /\bxox[abpr]-[A-Za-z0-9-]{20,}/g],
  ['Google API', /\bAIza[0-9A-Za-z_-]{35}\b/g],
  // Секрет клиента Google OAuth: GOCSPX- и 28 символов.
  ['Google OAuth (секрет клиента)', /\bGOCSPX-[A-Za-z0-9_-]{24,}/g],
  ['Stripe/Paddle секрет', /\b(?:sk|rk)_live_[A-Za-z0-9]{20,}|\bpdl_(?:live|sdbx)_apikey_[A-Za-z0-9_]{20,}/g],
  ['вебхук-секрет', /\bwhsec_[A-Za-z0-9+/]{20,}/g],
  ['Resend', /\bre_[A-Za-z0-9]{8}_[A-Za-z0-9]{20,}/g],
  ['SendGrid', /\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b/g],
  ['npm', /\bnpm_[A-Za-z0-9]{36}\b/g],
  ['PyPI', /\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{50,}/g],
  ['DigitalOcean', /\bdo[op]_v1_[a-f0-9]{64}\b/g],
  ['Notion', /\bntn_[0-9]{11}[A-Za-z0-9]{35}\b/g],
  ['Linear', /\blin_api_[A-Za-z0-9]{40}\b/g],
  ['Supabase service_role (старый ключ)', /\beyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9\.eyJ[A-Za-z0-9_-]*cm9sZSI6InNlcnZpY2Vfcm9sZS[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+/g],
  // Новые ключи Supabase: sb_publishable_… — публичный (не ищем), sb_secret_… — секретный.
  ['Supabase secret (новый ключ)', /\bsb_secret_[A-Za-z0-9_-]{20,}/g],
  ['строка базы с паролем', /\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis):\/\/[^\s:/@]+:(?<value>[^\s@/]{6,})@/g],
  // У ЮKassa и CloudPayments нет надёжного префикса ключа, поэтому ищем по имени переменной:
  // YOOKASSA_SECRET_KEY = "…", cloudpayments_api_secret: '…' и т. п. со значением от 16 символов.
  ['ЮKassa секрет', /(?<name>(?:yoo_?kassa|u_?kassa|yandex_?kassa)[A-Za-z0-9_]*(?:secret|key|password)[A-Za-z0-9_]*)["']?\s*[:=]\s*["']?(?<value>[A-Za-z0-9_-]{16,})/gi],
  ['CloudPayments секрет', /(?<name>cloud_?payments[A-Za-z0-9_]*(?:secret|password|api_?key)[A-Za-z0-9_]*)["']?\s*[:=]\s*["']?(?<value>[A-Za-z0-9_-]{16,})/gi],
];

// Общий шаблон для ключей без префикса (NOWPayments, Hetzner, Modal, свои секреты панели и т. п.): переменная
// с «секретным» именем и длинным значением. Чтобы не ловить код вида TOKEN = get_token_from_settings(), значение
// проверяется отдельно (genericValueOk): 20+ символов, есть буква и цифра, похоже на случайную строку.
const GENERIC = /(?<name>[A-Za-z0-9_]*(?:secret|token|api_?key|access_?key|private_?key|auth_?key)[A-Za-z0-9_]*)["']?\s*[:=]\s*(?:(?<q>["'])(?<qvalue>[A-Za-z0-9_\-+/=.~]{20,})\k<q>|(?<value>[A-Za-z0-9_\-+/=~]{20,})(?![A-Za-z0-9_\-+/=.~(\[]))/gi;

// Файлы, которым в репозитории не место вовсе — по имени, что бы ни было внутри.
// Кроме .env и ключей: состояние Terraform, сохранённые пароли git, баз, PyPI, rclone и S3, базы паролей KeePass,
// ключи PuTTY и Java (debug.keystore из шаблона React Native — не секрет, его пропускаем).
const BAD_NAMES = /(^|\/)(\.env(\.[\w-]+)?|id_rsa|id_ed25519|id_ecdsa|id_dsa|.*\.pem|.*\.p12|.*\.pfx|.*\.key|.*\.ppk|.*\.jks|.*\.keystore|.*\.kdbx|.*\.tfstate(\.backup)?|.*\.tfvars|\.git-credentials|\.pgpass|\.netrc|\.htpasswd|\.pypirc|\.s3cfg|rclone\.conf)$/;
const OK_NAMES = /(^|\/)(\.env\.(example|sample|template)|debug\.keystore)$/;

// Само найденное значение похоже на пример из документации, заглушку или маску. Смотрим только значение, а не
// всю строку: настоящий ключ рядом со словом «placeholder» или в <input placeholder="…"> — всё равно ключ.
const EXAMPLE_VALUE = /EXAMPLE|x{4,}|X{4,}|\*{3,}|…|\.\.\.|<|>|your[_-]?|change[_-]?me|placeholder|dummy|sample|redacted|replace[_-]?me|insert[_-]?/i;
const looksLikeExample = v => EXAMPLE_VALUE.test(v) || new Set(v).size < 6;

function entropy(s) {
  const n = {};
  for (const c of s) n[c] = (n[c] || 0) + 1;
  return Object.values(n).reduce((e, k) => e - (k / s.length) * Math.log2(k / s.length), 0);
}
// Для общего шаблона: буква и цифра, энтропия от 3,5 бит на символ (порог общего правила Gitleaks), не «test».
// Путь к файлу (/run/secrets/…, ./keys/…) — не ключ.
const genericValueOk = v => /[A-Za-z]/.test(v) && /[0-9]/.test(v) && entropy(v) >= 3.5 && !/test/i.test(v)
  && !/^\.{0,2}\//.test(v);

// Грубый отбор для самого git (его ERE не знает «(?:», «\d», «\b»). Точная проверка — PATTERNS и GENERIC.
const ROUGH = 'AKIA|ASIA|sk-|gh[opsu]_|github_pat_|glpat-|gsk_|hf_|api_org_|pplx-|:AA|PRIVATE KEY|xox[abpr]-|AIza|GOCSPX-|'
  + '_live_|_apikey_|whsec_|re_|SG[.]|npm_|pypi-|do[op]_v1_|ntn_|lin_api_|eyJhbGci|sb_secret_|[Kk][Aa][Ss][Ss][Aa]|'
  + '[Cc]loud_?[Pp]ayments|CLOUD_?PAYMENTS|://[^ ]*:[^ ]*@|[Ss][Ee][Cc][Rr][Ee][Tt]|[Tt][Oo][Kk][Ee][Nn]|'
  + '[Aa][Pp][Ii]_?[Kk][Ee][Yy]|[Aa][Cc][Cc][Ee][Ss][Ss]_?[Kk][Ee][Yy]|[Pp][Rr][Ii][Vv][Aa][Tt][Ee]_?[Kk][Ee][Yy]|'
  + '[Aa][Uu][Tt][Hh]_?[Kk][Ee][Yy]';

const HELP = `BeSecurity · check_secrets.mjs — ищет ключи в своём проекте (запускать из корня проекта).

  node check_secrets.mjs             файлы проекта                 (пункт К1)
  node check_secrets.mjs --staged    то, что уйдёт в коммит        (пункт К6, для хука)
  node check_secrets.mjs --history   вся история git: все ветки, теги и stash (пункт К2)

Нет git — любой режим обходит файлы сам (без node_modules, .git, .besecurity, .berkn, .beseo)
и пишет «истории git нет — проверены только файлы». Файлы .env, *.pem, *.key при этом не открываются.
Вывод маскирует найденное (тип и первые 4 символа). Код выхода: 0 — чисто, 1 — нашлись совпадения,
2 — неизвестный флаг. Ключ нашёлся в git — сначала перевыпусти его у провайдера (К3), потом чисти историю.
Как поставить хук pre-commit, не затерев свой (bash и PowerShell), — в шапке файла.`;

// Печать сразу, мимо буфера: строка прогресса видна, даже пока git занят, а вывод перенаправлен.
const say = s => writeSync(1, s + '\n');

// Правило набора: тип и первые 4 символа, не больше.
const mask = s => s.length <= 10 ? s.slice(0, 2) + '…' : s.slice(0, 4) + '…(' + s.length + ' зн.)';

function git(...args) {
  return execFileSync('git', ['-c', 'core.quotepath=false', ...args],
                      { encoding: 'utf8', maxBuffer: 1 << 30, stdio: ['ignore', 'pipe', 'pipe'] });
}

const found = [];
const foundValues = new Set(); // всё найденное: проход по stash не повторяет ключи, которые уже нашла история
function checkLine(line, where, skipKnown = false) {
  const values = [];
  const add = (what, name, value) => {
    if (looksLikeExample(value) || values.some(v => v.includes(value) || value.includes(v))) return;
    values.push(value);
    if (skipKnown && foundValues.has(value)) return;
    foundValues.add(value);
    found.push(`${where}: ${what} ${name ? name + '=' : ''}${mask(value)}`);
  };
  for (const [what, re] of PATTERNS)
    for (const m of line.matchAll(re)) add(what, m.groups?.name, m.groups?.value ?? m[0]);
  for (const m of line.matchAll(GENERIC)) {
    const value = m.groups.qvalue ?? m.groups.value;
    if (genericValueOk(value)) add('секрет по имени переменной', m.groups.name, value);
  }
}

const mode = process.argv[2] || '';
if (mode === '--help' || mode === '-h') { console.log(HELP); process.exit(0); }
if (mode && !['--staged', '--history'].includes(mode)) {
  console.log(`Неизвестный флаг ${mode}.\n\n${HELP}`);
  process.exit(2);
}

// Без git обходим файлы сами. Пропускаем зависимости и рабочие папки наборов Be*: там отчёты с масками ключей.
const SKIP_DIRS = new Set(['node_modules', '.git', '.besecurity', '.berkn', '.beseo']);
const MAX_FILE = 2 * 1024 * 1024; // больше 2 МБ — это сборка или данные, а не код
let skippedByName = 0;

function* walk(dir, rel = '') {
  let entries = [];
  try { entries = readdirSync(dir, { withFileTypes: true }); } catch { return; }
  for (const e of entries) {
    const r = rel ? `${rel}/${e.name}` : e.name;
    if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name)) yield* walk(join(dir, e.name), r); }
    else if (e.isFile()) yield r;
  }
}

function isBinary(path) {
  const buf = Buffer.alloc(8000);
  let n = 0;
  try { const fd = openSync(path, 'r'); n = readSync(fd, buf, 0, buf.length, 0); closeSync(fd); } catch { return true; }
  return buf.subarray(0, n).includes(0);
}

function scanFilesWithoutGit() {
  const rough = new RegExp(ROUGH);
  for (const f of walk('.')) {
    if (BAD_NAMES.test(f) && !OK_NAMES.test(f)) { skippedByName++; continue; } // .env и ключи не открываем
    let size = 0;
    try { size = lstatSync(f).size; } catch { continue; }
    if (size > MAX_FILE || isBinary(f)) continue;
    let text = '';
    try { text = readFileSync(f, 'utf8'); } catch { continue; }
    if (!rough.test(text)) continue;
    text.split(/\r?\n/).forEach((line, i) => { if (rough.test(line)) checkLine(line, `${f}:${i + 1}`); });
  }
}

let hasGit = true;
try {
  git('rev-parse', '--is-inside-work-tree');
} catch {
  hasGit = false;
}

if (!hasGit) {
  const why = existsSync('.git') ? 'git не запустился (установлен ли он?)' : 'истории git нет';
  console.log(`· ${why} — проверены только файлы (папка: ${process.cwd()})`);
  if (mode === '--history') console.log('· [К2] историю проверить нельзя: её нет. После git init и первого коммита запусти --history.');
  if (mode === '--staged') console.log('· [К6] коммитов нет — проверяю файлы целиком.');
  scanFilesWithoutGit();
  if (skippedByName) console.log(`· не открывались по имени (.env, *.pem, *.key …): ${skippedByName}. Перед git init проверь, что они в .gitignore (К5).`);
} else if (mode === '--staged') {
  for (const f of git('diff', '--cached', '--name-only', '--diff-filter=AM').split('\n').filter(Boolean))
    if (BAD_NAMES.test(f) && !OK_NAMES.test(f)) found.push(`${f}: такой файл в репозиторий не кладут`);
  let file = '';
  for (const s of git('diff', '--cached', '-U0', '--no-color').split('\n')) {
    if (s.startsWith('+++ ')) { file = s.slice(6); continue; }
    if (s.startsWith('+') && !s.startsWith('+++')) checkLine(s, file);
  }
} else if (mode === '--history') {
  try {
    git('rev-parse', '--verify', 'HEAD');
  } catch {
    console.log('✓ коммитов пока нет — проверять в истории нечего');
    process.exit(0);
  }
  say('· смотрю всю историю git (все ветки, теги и stash) — на большом репозитории до минуты…');
  let commit = '', file = '';
  const out = git('log', '--all', '-p', '-U0', '--no-color', '--format=COMMIT %h %ad', '--date=short',
                  '-G', ROUGH);
  for (const s of out.split('\n')) {
    if (s.startsWith('COMMIT ')) { commit = s.slice(7); continue; }
    if (s.startsWith('+++ ')) { file = s.slice(6); continue; }
    if (s.startsWith('+') && !s.startsWith('+++')) checkLine(s, `${commit} ${file}`);
  }
  for (const f of new Set(git('log', '--all', '--format=', '--name-only', '--diff-filter=A').split('\n')))
    if (f && BAD_NAMES.test(f) && !OK_NAMES.test(f)) found.push(`история: ${f} — такой файл в репозиторий не кладут`);
  // stash: `log --all` видит только последний stash@{0} и в нём только то, что было в индексе (git add) или
  // новыми файлами (stash -u). Правки без git add (обычный `git stash`) и старые stash@{1…} — по журналу refs/stash:
  // рабочая копия в момент stash против коммита, на котором его сделали, и новые файлы (третий родитель).
  let stashes = [];
  try { stashes = git('log', '-g', '--format=%gd %H %P', 'refs/stash').split('\n').filter(Boolean); } catch { /* stash нет */ }
  for (const row of stashes) {
    const [name, saved, base, , untracked] = row.split(' ');
    const diffs = [git('diff', '-U0', '--no-color', base, saved)];
    if (untracked) diffs.push(git('show', '-U0', '--no-color', '--format=', untracked));
    for (const out of diffs) {
      for (const s of out.split('\n')) {
        if (s.startsWith('+++ ')) { file = s.slice(6); continue; }
        if (s.startsWith('+') && !s.startsWith('+++')) checkLine(s, `${name} ${file}`, true);
      }
    }
  }
} else {
  // Файлы под git и новые, ещё не добавленные (кроме тех, что в .gitignore): сразу после git init под git нет
  // ни одного файла, но первый же коммит заберёт их все.
  for (const f of git('ls-files', '--cached', '--others', '--exclude-standard').split('\n').filter(Boolean))
    if (BAD_NAMES.test(f) && !OK_NAMES.test(f)) found.push(`${f}: такой файл в репозиторий не кладут`);
  let out = '';
  try {
    out = git('grep', '--untracked', '-I', '-n', '-E', ROUGH);
  } catch (e) { out = e.status === 1 ? '' : (() => { throw e; })(); }
  for (const s of out.split('\n').filter(Boolean)) {
    const [f, n] = s.split(':', 2);
    checkLine(s.slice(f.length + n.length + 2), `${f}:${n}`);
  }
}

const where = !hasGit ? 'в файлах проекта'
  : ({ '--staged': 'в коммите', '--history': 'в истории git' }[mode] || 'в файлах репозитория');
const id = !hasGit ? 'К1' : ({ '--staged': 'К6', '--history': 'К2' }[mode] || 'К1');
if (found.length) {
  console.log(`✗ [${id}] ключи ${where}: ${found.length}`);
  for (const s of found.slice(0, 40)) console.log('  ' + s);
  if (found.length > 40) console.log(`  … и ещё ${found.length - 40}`);
  console.log('\nКлючи живут только в переменных окружения на сервере (и .env в .gitignore). Убери из файла.');
  console.log('Если ключ уже ушёл в git — он утёк: перевыпусти его у провайдера (К3), потом чисти историю.');
  console.log('Код выхода 1: нашлись совпадения — это находки, а не поломка скрипта.');
  process.exit(1);
}
console.log(`✓ [${id}] ключей ${where} нет`);
