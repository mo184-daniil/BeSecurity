# 4. Payments and business logic (О1–О23)

> n/a while the product is free (О8 and О22 apply to free credits and limits too). All active checks — only on localhost or staging and only in the provider's test mode. A Telegram bot with digital goods sells for Stars: "paid" is set only by the `successful_payment` update on the server, not by an event in the Mini App. Specifics of ЮKassa, CloudPayments, Robokassa, Stripe, Paddle, Stars and crypto — [payments.md](../payments.md), the section of your provider. To check only payments, without the rest of the checklist — the `besecurity-payments` skill. Current as of 15.12.2026. Table of contents — [INDEX.md](INDEX.md).

### О1 · The server calculates the price · критично
- **Must be:** the server calculates the price, amount and quantity from its own catalog. Only the product or plan ID comes from the browser.
- **How to check:** agent: where the amount comes from when a payment is created. Staging: change the price in the request through DevTools → the server calculates its own.
- **How to fix:** take the amount from your own plans table by ID; ignore the price field from the request.
- **Source:** 12·4, 27·19.

### О2 · Limits on quantity, amount and discount · высоко
- **Must be:** no "−1 item", zero, fractions or overflow — both in the order and in **spending**: "spend −1000 minutes" adds 1000.
- **How to check:** agent: validation in the order and at every deduction (`balance - :n where balance >= :n` lets a negative `n` through). Staging: order and spend −1, 0 and 0,5 → refused.
- **How to fix:** a schema on the server: an integer, minimum 1, a reasonable maximum; the discount is not more than the amount.
- **Source:** 12·4.

### О3 · Only the server sets "paid" · критично
- **Must be:** the status changes only after the webhook is verified or after a request to the provider's API. The "payment succeeded" page does not turn anything on by itself.
- **How to check:** agent: who writes the payment status. Staging: open the success page without paying → the plan does not change.
- **How to fix:** turn on access only in the handler of a verified webhook (О4) or after a server-side status request.
- **Source:** 12·5, Р.

### О4 · The payment webhook verifies the signature · критично
- **Must be:** the signature is checked against the raw request body before any action. No signature, a wrong one, or the secret not set in the settings — refuse, not "skip". ЮKassa has no signature at all — instead, a status request through the API (О11). How your provider signs — [payments.md](../payments.md).
- **How to check:**
  - The agent shows the verification code: the body is raw, not rebuilt from JSON; a constant-time comparison (`timingSafeEqual`, `compare_digest`), not `==`; there is a time tolerance if the provider offers one.
  - ✗ this too: `if (secret && …)` or `try/except` that let the event through without a secret or on an error; a check only by IP or by a secret address.
  - Staging: POST to the webhook without a signature and with a wrong signature → 400 or 401.
- **How to fix:** the provider's official library for signature verification; read the body raw (before JSON parsing); secret not set — the service does not start or the webhook answers 5xx; when in doubt — request the payment status again through the API.
- **Source:** 20·16, 27·19, Р — [payments.md](../payments.md), the providers' documentation.

### О5 · A repeated event does not credit a second time · высоко
- **Must be:** one payment credits once, however many events about it arrive: a repeat of the same event, two different events about one payment, the webhook and the success page at the same time.
- **How to check:**
  - Agent: a unique index on the payment ID **in the database**, not an "already there?" check in code before writing; the key is taken from verified data (О11), not from the body of an unsigned webhook.
  - The two granting paths (webhook and `/success`, webhook and background reconciliation) use one function and one key.
  - Staging: send one test event twice and 10 times at once → credited once.
- **How to fix:** a unique index on the pair "provider + payment ID"; inserting into the journal and crediting — in one transaction (О13); an index conflict = "already processed", answer with success.
- **Source:** Р — [Stripe: event retries](https://docs.stripe.com/webhooks).

### О6 · A promo code and a trial period cannot be applied twice · высоко
- **Must be:** including by parallel requests.
- **How to check:** agent: a lock or a unique index. Staging: 20 requests for one promo code, 10 of them at once → one worked.
- **How to fix:** a unique index "user + promo code" or a transaction with a row lock.
- **Source:** 12·6.

### О7 · Payments match the provider's dashboard · средне
- **Must be:** payments in the app and in the dashboard match both ways. An extra "payment" in the database is a sign of a forged webhook; an extra one in the dashboard — a person paid and got nothing. The amount and ID are compared, not only the count.
- **How to check:** the person: reconcile the past week, then once a month. Better — a background job once a day: the list of payments through the provider's API against your own journal.
- **How to fix:** find the mismatch, check О3–О5, О11, О13. The provider repeats events only for a short time (see [payments.md](../payments.md)) — without reconciliation, what was lost will not come back.
- **Source:** Р.

### О8 · Balance, credits and limits are deducted in one operation · высоко
- **Must be:** "check the remainder" and "deduct" are one database query. 20 simultaneous requests with a balance of 1 give one action. This applies to AI credits, free limits, money withdrawals, gift codes, votes and code attempt counters (П20); promo codes — О6.
- **How to check:**
  - The agent looks for the pattern "read the balance → `if (balance > 0)` → work → write `balance - 1`".
  - In Supabase — a deduction from the browser or in two queries; no unique index where an action is allowed once.
  - Staging: 20 parallel "spend a credit" requests from a test account with a balance of 1 → one went through.
- **How to fix:**
  - `update users set credits = credits - 1 where id = $1 and credits >= 1 returning credits`; an empty response — refuse. In Supabase — the same in a Postgres function (RPC).
  - Or `select … for update` in a transaction; unique indexes; idempotency keys (О5).
- **Source:** ACS: exploiting-race-condition-vulnerabilities, testing-for-business-logic-vulnerabilities.

### О9 · A refund, dispute and cancellation take away access and bonuses · высоко
- **Must be:** on a money refund, a dispute (chargeback), cancellation or downgrade of a subscription, access, credits, points and referral bonuses are removed. If the credits are already spent, the balance goes negative (a debt), it does not stop at zero, and with a negative balance nothing can be bought with the balance. A partial refund removes a part. The referral reward is credited only after the invited person pays, and not to yourself.
- **How to check:**
  - Agent: the webhook handles only a successful payment. Stripe events `charge.refunded`, `charge.dispute.created`, `customer.subscription.deleted`, `customer.subscription.updated`, ЮKassa `refund.succeeded`, CloudPayments Refund and Cancel, Paddle `adjustment.*` it does not handle — ✗.
  - `max(0, balance - amount)` on a refund: spent the credits, got the money back through the bank — the goods are free.
  - The refund amount is not read (a partial refund removes everything) or "0" is confused with "not specified"; a refund for an unknown payment silently disappears.
  - A bot selling for Stars does not handle the service message `refunded_payment`. The bonus is credited when the invited person signs up.
- **How to fix:** handle these events and remove the rights in the same transaction that writes the refund to the journal; a refund is also unique by ID (О5). Allow a negative balance, forbid spending while negative. A refund for an unknown payment — an alert (О19). A Stars refund made by the bot itself (`refundStarPayment`) also removes access. The bonus — in the handler of a verified payment, with a rollback on refund.
- **Source:** ACS: testing-for-business-logic-vulnerabilities; [Stripe: event types](https://docs.stripe.com/api/events/types), [Telegram Bot API](https://core.telegram.org/bots/api#refundstarpayment); Р.

### О10 · The payment confirmation is checked against the order · высоко
- **Must be:** before granting, the server compares the verified payment data with **its own** order: the amount and currency are equal; the shop (account) is yours; the order and the user are the ones we grant to (О14); the status — the money is charged, not held. One coupon per order, unless intended otherwise.
- **How to check:**
  - Agent: access is granted without checking the amount, currency and status (`amount_total`, `currency`, `payment_status`, `OutSum`, `Amount`); the order number is taken from the success page address (`/success?order=`).
  - The currency is not checked: 100 rubles and 100 dollars are the same number. Kopecks and rubles are mixed up. Money in a `float`.
  - Granting on "held" money: ЮKassa `waiting_for_capture`, `AUTHORIZED` — these can still be canceled.
  - Several coupons in one request (`?coupon=A&coupon=B`).
  - Stripe: `checkout.session.completed` also arrives for delayed payment methods — with the status `unpaid`.
- **How to fix:** grant only from the webhook, by the checked fields; amounts — integer kopecks or a decimal type. Did not match — do not grant, and an alert (О19). In Stripe — when `payment_status` is not `unpaid`, and for delayed methods — on the `checkout.session.async_payment_succeeded` event. The success page only shows the status.
- **Source:** ACS: testing-for-business-logic-vulnerabilities, performing-http-parameter-pollution-attack; [Stripe: order fulfillment](https://docs.stripe.com/checkout/fulfillment); [OWASP WSTG: currency](https://wstg.owasp.org/latest/14-Business_Logic/10-Payment_Functionality).

### О11 · The payment ID from an unsigned webhook is verified · критично · if notifications are not signed (ЮKassa)
- **Must be:** the server takes only the ID from the notification, checks its format, requests the payment through the API and works **only with the response**. Otherwise one real payment is credited many times: `<id>#1`, `<id>?x=1`, `../payments/<id>` open the same payment in the API, but in the journal they are different numbers, and the repeat protection (О5) lets them through. The same with a refund: a forged `refund.succeeded` with someone else's ID takes away what a person bought.
- **How to check:**
  - Agent: the ID from the body is put into the address (`f"/payments/{id}"`, `` `/payments/${id}` ``) without a format check; the journal key or the order is taken from the notification body, not from the API response; a refund event is processed without a request to the API.
  - Staging (the provider is a stub): one paid payment and the ID with the tails `#1`, `%23`, `?a=1`, `/`, `../payments/<id>`, a space, a different case → credited once.
- **How to fix:** the format — a strict mask on the whole string (`fullmatch`, `^[0-9A-Za-z-]{1,64}$`), anything else — 400; the `id` in the API response equals the requested one, otherwise refuse; the journal key, amount, currency, status and order number — only from the response. A limit on this address — О20.
- **Source:** Р — [ЮKassa: notifications](https://yookassa.ru/developers/using-api/webhooks).

### О12 · A test payment does not grant real goods · критично
- **Must be:** the live server does not accept test-mode payments: with a test card you pay for free. Keys, webhook secrets and passwords for test and live are different and not mixed; there are no demo paths ("pay without money") in the live build.
- **How to check:**
  - Agent: the test flag is not read — Stripe `livemode`, ЮKassa `test`, CloudPayments `TestMode`, Robokassa `IsTest`, a test network for crypto.
  - Look for `sandbox`, `test_mode`, `mock`, `fake`, `dev-pay`, `skip_payment`, `BYPASS`, `grant`: routes and flags that give a payment without money, and what turns them off.
  - The "sandbox" flag is on by default if the variable is not set — ✗.
  - The person: the live server's settings have only live keys.
- **How to fix:** in live, an event with the test flag — refuse and an alert; the mode comes from one variable, an unknown value — the service does not start; demo routes are not built into live at all, not "hidden".
- **Source:** [Stripe: livemode](https://docs.stripe.com/api/events/object), [OWASP WSTG: test cards in production](https://wstg.owasp.org/latest/14-Business_Logic/10-Payment_Functionality); Р.

### О13 · Payment and crediting — one transaction, a failure is not lost · высоко
- **Must be:** the "payment processed" record and the crediting either went through together or did not go through at all. If it broke halfway, the server answers with an error, and the provider sends the event again. Otherwise a person paid and got nothing, while the system considers the payment processed.
- **How to check:**
  - Agent: the journal and the balance are written in different `commit`s; the `200`/`ok` response is in `except`, `catch` or `finally`; an email or a call to someone else's API — inside the transaction.
  - `UPDATE` does not check how many rows it changed: the user is deleted or moved — the crediting "went through" into nowhere.
  - Any database error is taken as "already processed".
  - Staging: cut the database between the journal and the crediting → a 5xx response, the repeat credits exactly once.
- **How to fix:** one transaction: insert into the journal → credit → exactly one row changed, otherwise rollback. Success to the provider — only after the commit. "Repeat" — only on a unique index conflict and when the record really exists. Emails and receipts — after the commit.
- **Source:** Р.

### О14 · The order on the server decides what to grant and to whom · критично
- **Must be:** before payment, the server creates an order on its side (who, what, amount, currency) and passes only its number to the provider. The plan, quantity and recipient are taken from the order or from the purchased line items in the provider's data. Labels set by the browser or the link address are the buyer's request, not a fact.
- **How to check:**
  - Agent: `plan`, `credits` or `quantity` is granted from `metadata`, `customData`, `custom`, `Shp_*`, `client_reference_id` that are assembled in the browser or sit in the link. Paid for the cheap plan, set the label of the expensive one — ✗.
  - The cart or plan can be changed after the payment is created; an old invoice at the previous price is valid forever.
  - The quantity per price is not limited: paid for two, got one — or the other way round.
  - Staging: pay with a test card for a cheap product with the label of an expensive one → the cheap one is granted.
- **How to fix:** the server creates the payment and sets the labels itself; when granting, compare the purchased line item (`price.id`, quantity) with your own plans table. The order does not change after the payment is created, a new cart — a new order. An invoice lives for hours, not months.
- **Source:** [Stripe: payment link parameters](https://docs.stripe.com/payment-links/url-parameters), [Paddle: customData](https://developer.paddle.com/build/transactions/custom-data), [OWASP WSTG: delayed request](https://wstg.owasp.org/latest/14-Business_Logic/10-Payment_Functionality).

### О15 · Underpayment, an extra payment and another coin do not give the full goods · высоко · if you accept crypto or transfers
- **Must be:** the goods are granted for the full amount, in the right coin and once per invoice. An underpayment, a second transfer to the same address and a transfer in another coin go to manual review with an alert (О19).
- **How to check:**
  - Agent: the status `finished` is accepted without comparing the received amount with the required one; `partially_paid` counts as payment.
  - `parent_payment_id` (NOWPayments) is not looked at: sent one more dollar to the old address — a new "done" arrived with the same order, and the order was credited in full once more.
  - A jetton is recognized by name or symbol, not by the contract address; the order number from the transfer comment is accepted without checking the amount.
- **How to fix:** check the coin, network, contract address and received amount; the exchange rate tolerance is an explicit number, not "roughly"; the invoice is closed after the first credit. Confirmations — no fewer than the network's documentation advises.
- **Source:** [NOWPayments API](https://documenter.getpostman.com/view/7907941/2s93JusNJt), [TON: accepting jettons](https://docs.ton.org/applications/payments/jettons).

### О16 · The payment journal survives deletion, migration and rollback · высоко
- **Must be:** the memory that a payment is already credited is not lost when the account is deleted, moved to another database or country, or the database is restored from a backup. If it is lost — a repeated notification credits the old payment again. If the migration broke off halfway, there is still exactly one balance.
- **How to check:**
  - Agent: `ON DELETE CASCADE` from the user to payments; deleting or moving an account does not move the journal; the journal lives in Redis or a cache with an expiry; cleanup of old records is shorter than the provider's retry period.
  - There are several databases or regions, and each has its own unique index. A deleted user's ID goes to a new one (SQLite without `AUTOINCREMENT`).
  - Migration between databases — two separate `commit`s without a migration status and a job that finishes an interrupted one — ✗: a crash between them leaves two live accounts with a balance.
  - Staging: pay, delete or move the account, repeat the same event → no second credit. Stop the process between migration steps → only one copy can spend.
- **How to fix:** when an account is deleted, anonymize its payments, do not erase them; migrate together with the journal. Two databases cannot be tied by one transaction, so the order is: freeze the old account (spending — refuse, the webhook — 5xx) → copy → turn on the new one → zero the old one; every step can be repeated, a background job finishes an interrupted one. The second lock: a payment older than the retry period (usually 1–3 days) is not credited automatically, it goes to an alert. After restoring the database from a backup — reconciliation (О7) before turning on the webhook.
- **Source:** Р.

### О17 · Refunds, payouts and manual credits — only the owner can make them · критично
- **Must be:** only the owner can refund money, withdraw a balance and grant credits by hand, after a role check on the server. The refund amount is not more than the paid amount minus what was already refunded. Payouts have a limit and confirmation by a person.
- **How to check:**
  - Agent: routes and functions `refund`, `payout`, `withdraw`, `transfer`, `add_credits`, `grant` — is there a check of the role (П1, П6), of the payment owner (П2), of the amount, and a log entry (М8).
  - Payout details change without re-login and a pause.
  - An AI tool can refund money or credit (И1).
  - Staging: a regular user calls a refund of their own and someone else's payment; 10 simultaneous refunds → the money went out once.
- **How to fix:** a role check on the server; the remaining refundable amount is calculated in a transaction with a row lock; an idempotency key (О21); a daily payout cap; changing payout details — re-login, a 24-hour pause and an email.
- **Source:** ACS: testing-for-business-logic-vulnerabilities; Р.

### О18 · A subscription lives by an end date on the server, event order does not matter · высоко · if you have a subscription
- **Must be:** access is an end date in the database, not a "paid forever" flag. A renewal moves the date, non-payment and cancellation do not move it. An old event that arrives later does not bring access back.
- **How to check:**
  - Agent: `is_pro = true` without an end date; a renewal (`invoice.paid`, Recurrent, `is_recurring`) is not handled or gives the full plan from zero each time.
  - Non-payment (`past_due`, `unpaid`, `invoice.payment_failed`) changes nothing; a subscription canceled and immediately resumed gives a second trial period (О6).
  - The status is written as "whatever came last", without comparing the event time or requesting the current status.
  - Staging: a "paid" event after "canceled" → no access.
- **How to fix:** store `paid_until`, check it on every paid route; on a subscription event, ask the provider for the current state or compare the event time with the stored one; the grace period after non-payment is an explicit number of days.
- **Source:** [Stripe: subscriptions](https://docs.stripe.com/billing/subscriptions/webhooks), [Paddle: event order](https://developer.paddle.com/webhooks/respond-to-webhooks).

### О19 · A payment failure is visible to the owner right away · высоко
- **Must be:** an alert arrives when: the signature is wrong; the amount, currency or mode did not match; the money came but crediting failed; a refund or a dispute; the webhook has been silent for a long time although there are payments. A silent "ok" on an error is the worst that can happen: a person paid, there are no goods, and nobody knows.
- **How to check:** agent: in every refusal branch of the payment handler — a notification call (М9) and a log entry (М8) with the payment ID, but without card data and keys (К10); there is no branch where the handler exits silently with a 200 response. An expected "not paid yet" (`unpaid`, `pending`) is not a failure: a log line is enough, without an alert.
- **How to fix:** one function `payment_alert(причина, id)`; merge identical alerts so a flood of forgeries does not swamp the chat; next to it — a signature check on a real sample from your provider (Cyrillic in the description, a fractional amount).
- **Source:** [OWASP: payment gateway](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html); Р.

### О20 · The payment webhook withstands garbage and floods · средне
- **Must be:** a malformed body — 400, a huge one — 413, a flood of forgeries does not take the site down and does not eat up the request limit to the provider. Especially where every notification triggers a request to its API (О11).
- **How to check:** agent: the body size is limited; JSON parsing and missing fields do not give 500; the request to the provider's API has a timeout; there is a per-IP limit, and it counts the real address, not `X-Forwarded-For` from the client. Staging: an empty body, a list instead of an object, `null`, a string instead of an amount, 1 MB.
- **How to fix:** a body limit (for example 256 KB), an input schema, a limit of about 120 requests per minute per IP, a timeout of 5–10 s. A CAPTCHA and login are not needed on this address: they would cut off the provider.
- **Source:** Р.

### О21 · A double click and a repeated request do not charge twice — in your own API too · высоко
- **Must be:** «Оплатить» was clicked twice, the connection dropped, a background charge started in two copies — the money was taken once. The same in your API for clients: the response got lost, the client repeated the request — the work and the charge happen once.
- **How to check:**
  - Agent: requests that create a payment, refund or payout have an idempotency key (`Idempotence-Key`, `Idempotency-Key`, `X-Request-ID`, `spend_id`), and it is constant for the order, not a new `uuid4()` on every attempt; an automatic charge on a saved card takes the row under a lock; a 500 error or a provider timeout is not taken as "did not go through".
  - Your own API: a paid POST does not accept an `Idempotency-Key` from the client — a repeat after a dropped connection cannot be told from a new order, ✗. Staging: one request with one key twice and 10 times at once → one charge.
- **How to fix:** key = order number + attempt number, stored until the response; after a timeout — first a status request, then a repeat with the same key; background charges — `for update skip locked` or a single copy of the job. Your own API: a unique index "account + `Idempotency-Key`", the row is written before the charge; a repeat returns the earlier response, the same key with a different body — 422, the first request is still running — 409. Describe the key in your API documentation.
- **Source:** [ЮKassa: request format](https://yookassa.ru/developers/using-api/interaction-format), [Stripe: idempotent requests](https://docs.stripe.com/api/idempotent_requests), [IETF: Idempotency-Key](https://datatracker.ietf.org/doc/html/draft-ietf-httpapi-idempotency-key-header) (draft standard).

### О22 · The server counts usage from what it actually did · высоко · if users pay by volume: minutes, tokens, files, requests
- **Must be:** the server measures how much to deduct by itself, from what it really processed. Duration, size and token count from the client's request or from the file header are foreign input. The deduction comes before the work (a reserve); the reserve is returned only for what was not done, and only once.
- **How to check:**
  - Agent: `duration`, `size`, `tokens`, `count` come from the request; the length is taken from file tags that can be forged; the first N seconds or pages are counted, but the whole file went to the provider; the expensive work first, then the balance check.
  - Cancellation and an error return everything, although the provider has already taken the money; no limit on simultaneous jobs per person.
  - Cancellation, an error or cleanup of stuck jobs returns the reserve without checking the status: canceled twice — returned twice.
  - Staging: cancel one job 10 times at once and at the moment it finishes → the reserve was returned once.
  - Staging: a file with a declared length of 3 minutes and a real one of an hour → an hour charged or a refusal.
- **How to fix:** measure after decoding; the reserve in one operation (О8), the final amount — by the provider's counter; return the reserve only to whoever changed the status: `update jobs set status = 'cancelled' where id = $1 and status = 'running' returning reserved`, empty — do not return; limits on simultaneous jobs, size and time; no operation takes the balance below zero (negative — only from a refund, О9).
- **Source:** Р.

### О23 · Card data does not pass through your server · критично
- **Must be:** the number and CVC are entered on the provider's page or in its frame. You have only its token, the last 4 digits and the expiry date. CVC is never stored, not even encrypted.
- **How to check:** agent: the fields `card_number`, `pan`, `cvc`, `cvv`, `expiry` in your own forms, routes, database, logs and AI chats. On the payment page — third-party scripts (chats, analytics, widgets): any of them can rewrite the form (З3, З10).
- **How to fix:** move to the provider's payment page or widget (Checkout, Elements and similar); delete old card numbers from the database, logs and backups; leave only the provider's scripts on the payment page.
- **Source:** [Stripe: integration security](https://docs.stripe.com/security/guide), [PCI SSC: SAQ A and scripts](https://www.pcisecuritystandards.org/faqs/1588).
