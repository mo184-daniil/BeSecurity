#!/usr/bin/env node
// BeSecurity · сторож ключей. Ключей в репозитории быть не должно: ни в файлах, ни в истории git.
// Запускай из корня СВОЕГО проекта. Нужен Node 18+; git — если он есть.
//
//   node check_secrets.mjs             файлы проекта (под git и ещё не добавленные) → пункт К1
//   node check_secrets.mjs --staged    то, что сейчас уйдёт в коммит (для хука)     → пункт К6
//   node check_secrets.mjs --history   вся история: текущая ветка и ветки remote    → пункт К2
//   node check_secrets.mjs --help      эта справка
//
// Нет git (папка ещё не репозиторий или git не установлен) — скрипт не падает, а обходит файлы сам,
// пропуская node_modules, .git, .besecurity, .berkn, .beseo, и пишет «истории git нет — проверены только файлы».
// Файлы .env, *.pem, *.key и т. п. в этом режиме не открываются: на диске им место, в git — нет.
//
// Хук pre-commit (один раз, в корне своего проекта). Сначала скопируй этот файл в .githooks/check_secrets.mjs.
//   bash:
//     mkdir -p .githooks && printf '#!/bin/sh\nnode .githooks/check_secrets.mjs --staged\n' > .githooks/pre-commit
//     chmod +x .githooks/pre-commit && git config core.hooksPath .githooks
//   PowerShell:
//     New-Item -ItemType Directory -Force .githooks | Out-Null
//     Set-Content -NoNewline -Encoding ascii .githooks/pre-commit "#!/bin/sh`nnode .githooks/check_secrets.mjs --staged`n"
//     git config core.hooksPath .githooks
//
// Найденное печатается замаскированным: проверка ключей не должна сама класть их в журнал.
// Код выхода 1 — нашлись совпадения (это не поломка скрипта), 2 — ошибка запуска (неизвестный флаг).
// Ключ уже попал в git — считай его утёкшим: сначала перевыпусти у провайдера (пункт К3), потом чисти историю.
// Удалить файл недостаточно — ключ остаётся в истории.
//
// Это быстрый первый проход по ~18 шаблонам. Глубже — Betterleaks, Gitleaks, TruffleHog (knowledge/tools.md).

import { execFileSync } from 'node:child_process';
import { existsSync, lstatSync, openSync, readSync, closeSync, readdirSync, readFileSync, writeSync } from 'node:fs';
import { join } from 'node:path';

const PATTERNS = [
  ['AWS ключ', /\b(?:AKIA|ASIA)[0-9A-Z]{16}\b/],
  ['Anthropic', /\bsk-ant-[A-Za-z0-9_-]{20,}/],
  ['OpenAI', /\bsk-(?!ant-)(?:proj-)?[A-Za-z0-9_-]{32,}/],
  ['GitHub', /\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}/],
  ['Groq', /\bgsk_[A-Za-z0-9]{40,}/],
  ['Telegram бот', /\b\d{8,10}:AA[A-Za-z0-9_-]{33}\b/],
  ['закрытый ключ', /-----BEGIN [A-Z ]*PRIVATE KEY-----/],
  ['Slack', /\bxox[abpr]-[A-Za-z0-9-]{20,}/],
  ['Google API', /\bAIza[0-9A-Za-z_-]{35}\b/],
  ['Stripe/Paddle секрет', /\b(?:sk|rk)_live_[A-Za-z0-9]{20,}|\bpdl_(?:live|sdbx)_apikey_[A-Za-z0-9_]{20,}/],
  ['вебхук-секрет', /\bwhsec_[A-Za-z0-9+/]{20,}/],
  ['Resend', /\bre_[A-Za-z0-9]{8}_[A-Za-z0-9]{20,}/],
  ['SendGrid', /\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b/],
  ['Supabase service_role (старый ключ)', /\beyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9\.eyJ[A-Za-z0-9_-]*cm9sZSI6InNlcnZpY2Vfcm9sZS[A-Za-z0-9_-]*\.[A-Za-z0-9_-]+/],
  // Новые ключи Supabase: sb_publishable_… — публичный (не ищем), sb_secret_… — секретный.
  ['Supabase secret (новый ключ)', /\bsb_secret_[A-Za-z0-9_-]{20,}/],
  ['строка базы с паролем', /\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis):\/\/[^\s:/@]+:[^\s@/]{6,}@/],
  // У ЮKassa и CloudPayments нет надёжного префикса ключа, поэтому ищем по имени переменной:
  // YOOKASSA_SECRET_KEY = "…", cloudpayments_api_secret: '…' и т. п. со значением от 16 символов.
  ['ЮKassa секрет', /(?:yoo_?kassa|u_?kassa|yandex_?kassa)[A-Za-z0-9_]*(?:secret|key|password)[A-Za-z0-9_]*["']?\s*[:=]\s*["']?[A-Za-z0-9_-]{16,}/i],
  ['CloudPayments секрет', /cloud_?payments[A-Za-z0-9_]*(?:secret|password|api_?key)[A-Za-z0-9_]*["']?\s*[:=]\s*["']?[A-Za-z0-9_-]{16,}/i],
];

// Файлы, которым в репозитории не место вовсе — по имени, что бы ни было внутри.
const BAD_NAMES = /(^|\/)(\.env(\.[\w-]+)?|id_rsa|id_ed25519|.*\.pem|.*\.p12|.*\.pfx|.*\.key)$/;
const OK_NAMES = /(^|\/)\.env\.(example|sample|template)$/;

// Нарочно похожие на ключи строки: примеры из документации, заглушки и маски в отчётах.
const EXAMPLES = /AKIAIOSFODNN7EXAMPLE|AKIA…|AKIA\*+|xxxxxxxx|<[^>]*(ключ|key|token)[^>]*>|your[_-]?(secret|key|token)|changeme|placeholder/i;

// Грубый отбор для самого git (его ERE не знает «(?:», «\d», «\b»). Точная проверка — PATTERNS.
const ROUGH = 'AKIA|ASIA|sk-|gh[opsu]_|github_pat_|gsk_|:AA|PRIVATE KEY|xox[abpr]-|AIza|_live_|_apikey_|whsec_|re_|SG[.]|eyJhbGci|sb_secret_|[Kk][Aa][Ss][Ss][Aa]|[Cc]loud_?[Pp]ayments|CLOUD_?PAYMENTS|://[^ ]*:[^ ]*@';

const HELP = `BeSecurity · check_secrets.mjs — ищет ключи в своём проекте (запускать из корня проекта).

  node check_secrets.mjs             файлы проекта                 (пункт К1)
  node check_secrets.mjs --staged    то, что уйдёт в коммит        (пункт К6, для хука)
  node check_secrets.mjs --history   вся история git               (пункт К2)

Нет git — любой режим обходит файлы сам (без node_modules, .git, .besecurity, .berkn, .beseo)
и пишет «истории git нет — проверены только файлы». Файлы .env, *.pem, *.key при этом не открываются.
Вывод маскирует найденное. Код выхода: 0 — чисто, 1 — нашлись совпадения, 2 — неизвестный флаг.
Ключ нашёлся в git — сначала перевыпусти его у провайдера (К3), потом чисти историю.
Как поставить хук pre-commit (bash и PowerShell) — в шапке файла.`;

// Печать сразу, мимо буфера: строка прогресса видна, даже пока git занят, а вывод перенаправлен.
const say = s => writeSync(1, s + '\n');

const mask = s => s.length <= 10 ? s.slice(0, 2) + '…' : s.slice(0, 8) + '…(' + s.length + ' зн.)';

function git(...args) {
  return execFileSync('git', ['-c', 'core.quotepath=false', ...args],
                      { encoding: 'utf8', maxBuffer: 1 << 30, stdio: ['ignore', 'pipe', 'pipe'] });
}

const found = [];
function checkLine(line, where) {
  if (EXAMPLES.test(line)) return;
  for (const [what, re] of PATTERNS) {
    const m = line.match(re);
    if (m) found.push(`${where}: ${what} ${mask(m[0])}`);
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
  say('· смотрю всю историю git (текущая ветка и ветки remote) — на большом репозитории до минуты…');
  let commit = '', file = '';
  const out = git('log', 'HEAD', '--remotes', '-p', '-U0', '--no-color', '--format=COMMIT %h %ad', '--date=short',
                  '-G', ROUGH);
  for (const s of out.split('\n')) {
    if (s.startsWith('COMMIT ')) { commit = s.slice(7); continue; }
    if (s.startsWith('+++ ')) { file = s.slice(6); continue; }
    if (s.startsWith('+') && !s.startsWith('+++')) checkLine(s, `${commit} ${file}`);
  }
  for (const f of new Set(git('log', 'HEAD', '--remotes', '--format=', '--name-only', '--diff-filter=A').split('\n')))
    if (f && BAD_NAMES.test(f) && !OK_NAMES.test(f)) found.push(`история: ${f} — такой файл в репозиторий не кладут`);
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
