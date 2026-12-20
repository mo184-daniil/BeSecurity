---
name: besecurity-payments-attack
description: BeSecurity stage 2 for payments — test attacks with a stubbed payment provider and attacks on your own localhost or staging in test mode.
disable-model-invocation: true
---

# Payments: attack on yourself

The goal is to **prove** that money cannot be obtained dishonestly, and to leave tests in the project that will catch the hole if it comes back. `<набор>` is the folder two levels above this file (in the Claude Code plugin — `${CLAUDE_PLUGIN_ROOT}`; if it was not substituted — section «Where the kit is» of the main skill).

You need the money map from `besecurity-payments`. If there is none — run it first.

## Two methods

| | А. Test attacks in code (start with them) | Б. Live requests |
|---|---|---|
| How | The project's test framework calls the handler directly. The payment provider is a **stub** (a replaced function), the database is temporary | Requests to the running application; the payment provider is in its own test mode |
| Where | Nowhere: nothing goes out to the network | Only localhost or staging |
| What is needed | «ок» on a new test file in the project. No authorization file is needed: these are ordinary automated tests of your own code | All the gates from `besecurity-attack`: authorization file, window, test database, hosting rules |
| Who | The main session or `security-fixer` on an approved plan row | `security-pentester` |

**Never:** the production domain and the production webhook; real cards and payments; an attack on the payment provider itself; load. The test card on the provider's page is entered by the person.

## Method А step by step

1. See what the project is tested with, and write `tests/test_payment_attacks.*` in its style. You install no new packages.
2. **Cut off the network and production before the first run.** Requests to the payment provider go to the stub; any other way out fails the test. The database is temporary (a file, a container or a schema only for the test), the test itself sets its address. Set the variables (`ENV`, secrets, database) **before importing** the application: some routes are created at import. If you cannot prove the database is not production — do not run. You do not open `.env*`; secrets in the test are made-up words, not strings that look like keys.
3. **The stub behaves like the real payment provider.** Replace the HTTP client (`httpx`, `requests`, `fetch`), not your own wrapper function, and parse the URL as the server does: without `#…` and `?…`, with `../` resolved. Otherwise attack 8 shows nothing. The stub does not enforce the refund limit but records it: you are checking the application, not the stub.
4. **An honest payment — before every attack** (shared test setup, not the first test of the file): credited exactly once for the right amount. If it fails — the attacks mean nothing: a broken handler "repels" everything.
5. Run the attacks from the table that apply to the project on the **current** code. A red test is a proven hole: a row in the report and the plan. You do not touch the code to make it green — fixes by «ок».
6. After the fixes (stage 4) the same tests are green — the item is closed. The file stays in the project and runs with all the tests.

**Check the money, not the response code.** After every attack compare before and after: balance, access period, number of rows in the payment log, number of alerts to the owner. A 200 response without crediting is not a hole; a 400 after which the balance grew is a hole.

**An alert to the owner** in a test is a call to the notification function you replaced. If the project has none — count a log entry at "warning" level and above as an alert, and the absence of both is О19. Money, response code and alert are **separate tests**: otherwise a hole in the money gets lost among "no alert". In the report, the red money tests come first.

**Races.** "At once" means threads or parallel requests, not a loop. SQLite lets writes through one at a time and hides races: if production uses Postgres or MySQL — test on the same engine or write «гонка не проверена».

## Attacks

| № | What to send | What must happen | ID |
|---|---|---|---|
| 1 | Create a payment with your own price, someone else's plan, a product withdrawn from sale | price and plan come from the server catalog | О1, О14 |
| 2 | Quantity −1, 0, 0,5, 10⁹ — in the order **and in the debit** ("spend −1000"); a discount larger than the amount; `?coupon=A&coupon=B` | refused, the balance did not grow | О2, О10 |
| 3 | Open the success page without paying, with someone else's order number | nothing granted, nothing of others visible | О3, П2 |
| 4 | Webhook without a signature; with someone else's; with an empty one; with Cyrillic in the header. Separately: the secret is **not set** and the secret is **empty** (signature with an empty key) | no crediting; 400 or 401; alert | О4, О19 |
| 5 | Valid signature, but one character in the body changed; an old timestamp | refused | О4 |
| 6 | A real event **with a valid signature**: Cyrillic in the description, a fractional and a very small amount | accepted | О4, О19 |
| 7 | The same event twice; 10 times at once; different events about one payment; the webhook together with the success page | credited once | О5 |
| 8 | The ID of one paid payment with tails: `#1`, `%23`, `?a=1`, `&a=1`, `/`, `//`, `.`, a space, a line break, `../payments/<id>`, a different case, 500 characters, a number, a list | credited once, the rest refused | О11 |
| 9 | The stub answers with an object with a different `id`, without an amount, with error 500, with a timeout | not credited; on failure — 5xx | О11, О13 |
| 10 | Paid 1 ₽ for an order of 10 000 ₽; the right number in another currency; an unknown currency | not credited, alert | О10 |
| 11 | Status "pending", "frozen", "canceled", an unknown word | not credited | О10 |
| 12 | An event with a test flag under production settings | not credited, alert | О12 |
| 13 | A cheap product is paid, the metadata says an expensive one, a different quantity or another user | what was paid for is granted | О14 |
| 14 | The database fails after writing to the log and before crediting; then the event arrives again | first 5xx and rollback, then one credit | О13 |
| 15 | The user no longer exists | not "success": alert, the payment is not lost | О13, О19 |
| 16 | Underpayment; a second transfer to the same invoice; someone else's coin; a token with the same name and a different address | the full product is not granted, alert | О15 |
| 17 | The account is deleted or moved, the event is repeated; an event older than the retry period; a migration broken off between steps | no second credit; only one copy can be spent | О16 |
| 18 | A refund from a regular user; of someone else's payment; larger than paid; 10 refunds at once | refused; the money went out no more than once | О17 |
| 19 | Buy → spend → refund; the same refund twice; partial; for 0; a refund before payment; a refund of an unknown payment; a **forged refund** with someone else's ID, if notifications are unsigned | a debt, not zero; access removed once; an unknown one — alert; the forged one removed nothing | О9, О11 |
| 20 | "Paid" after "canceled"; non-payment of a renewal; cancel and a new subscription | access by the period, no second trial | О18, О6 |
| 21 | Empty body, `null`, `[]`, a string instead of an object, truncated JSON, 1 MB | any 4xx refusal, not 500 and not 200 | О20 |
| 22 | Two "Pay" clicks in a row; the provider answered 500 although the payment was created. Own API: a retry with the same `Idempotency-Key`, 10 at once, the same key with a different body | one charge; a different body — 422 | О21 |
| 23 | 3 minutes declared, an hour in the file; balance 1 and 20 tasks at once | charged by the actual amount; one went through | О22, О8 |
| 24 | Promo code, trial and refer-a-friend bonus — 20 times, 10 of them at once; invite yourself; attach a partner **after** payment | worked once; no percentage from past payments | О6, ЗЛ3, ЗЛ6 |
| 25 | Cancel a paid task twice, 10 times at once, at the moment it finishes | the reserve returned once | О22 |
| 26 | Every restriction around money (plan, term, country, the key's spending cap) — from someone who is not allowed | refused. If it went through — compare the field name with the model | П29, П24 |

An attack that has no place in the project (no crypto, subscription, balance) — write «n/a» with the reason, do not skip it silently.

## Report

Section «Этап 2 · оплата» in the report (the name is in `state.md`): method А or Б; the honest payment — passed or not; the table «№ → было → стало → пункт → имя теста»; what was not checked and why (races, own payment provider, staging). Evidence — `.besecurity/evidence/<ГГГГ-ММ-ДД>/`, secrets masked. A proven hole with live payments is a stop finding; the procedure — «Verdict» in `besecurity-payments`. Update `state.md`.

Green tests mean «эти атаки не прошли», not «оплата неуязвима»: write it that way.
