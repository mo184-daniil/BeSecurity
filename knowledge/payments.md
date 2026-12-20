# Payment providers: what to check for each

> Reference for group 04 ([04-payments.md](checklist/04-payments.md)) and the skills `besecurity-payments`, `besecurity-payments-attack`. Read only the section of your provider. Checked against the documentation on 14.12.2026; **[не проверено]** — the documentation page did not open, check it yourself before changing anything. The provider's own rules matter more than this file: they change.

## What all providers have in common

| Question | Right answer |
|---|---|
| What to trust | Only a signed webhook (a notification from the provider's server) or your own request to its API. The "success" page, address parameters, a browser event are not proof |
| When to grant | The money is **charged**, not "held" (frozen on the card) and not "expected" |
| What to check | Status, amount, currency, shop, live or test mode, order number (О10, О12, О14) |
| Key against repeats | The payment or event ID **from verified data**, with a unique index (О5, О11) |
| What to answer | Processed, or already processed earlier — success. Signature wrong — 400 or 401. Failure on your side — 5xx, so the provider sends it again (О13) |
| Event order | Not guaranteed: "refund" can arrive before "paid" (О18) |

## ЮKassa

- **Notifications have no signature.** Anyone can send "paid" to your address. The documentation offers two ways: request the object through the API (`GET /v3/payments/{id}`) and check the IP. The first one is reliable; the IP is an addition: behind a proxy or Cloudflare the server sees a foreign address.
- **The ID from the body is foreign input until ЮKassa confirms it** (О11). It goes into the request address, so `<id>#1`, `<id>?x=1`, `../payments/<id>` can open the same paid payment, while for your journal these are "new" numbers. Three things are needed: a strict format (letters, digits, hyphen), comparing the `id` in the response with the requested one, and the journal key — the `id` **from the response**.
- Statuses: `pending` → `waiting_for_capture` (paid, waits for the shop's confirmation — do not grant the goods) → `succeeded` (the money is yours) or `canceled`. The `test` field marks a test operation (О12).
- The amount is a string `"100.00"`: compare it as a decimal number, not as a float.
- Events are enabled one by one: you need `payment.succeeded`, `payment.canceled`, **`refund.succeeded`** (without it you will not learn about a refund, О9).
- Notifications are repeated for 24 hours until it gets HTTP 200. The response body is not read.
- The `Idempotence-Key` header is required for POST and DELETE: up to 64 characters, valid for 24 hours (О21). HTTP 500 from ЮKassa **does not mean** the payment failed: check the status first, then repeat.
- Notification IPs: `185.71.76.0/27`, `185.71.77.0/27`, `77.75.153.0/25`, `77.75.154.128/25`, `77.75.156.11`, `77.75.156.35`, `2a02:5180::/32`.
- Documentation: [notifications](https://yookassa.ru/developers/using-api/webhooks), [request format](https://yookassa.ru/developers/using-api/interaction-format); statuses and `test` — from the [official SDK](https://github.com/yoomoney/yookassa-sdk-php).

## CloudPayments

- The signature is in the `Content-HMAC` and `X-Content-HMAC` headers: HMAC-SHA256, the key is the API Secret, the result is base64. For POST the body is signed, for GET — the parameter string. By default the method is **GET**: look in the dashboard which one is enabled, otherwise you will sign the wrong thing.
- `X-Content-HMAC` is computed over the decoded parameters, `Content-HMAC` — over the encoded ones (URL encoded).
- **Check comes before the charge** — the best place to refuse: `10` wrong order number, `11` wrong `AccountId`, `12` wrong amount, `13` the payment cannot be accepted, `20` expired. `0` — you can proceed.
- The goods are granted by **Pay** (for two-stage payment — **Confirm**); **Refund** and **Cancel** take them back; a subscription — **Recurrent**.
- The response is `{"code":0}`. Otherwise up to 100 attempts with pauses from 1 to 30 minutes; 30 seconds to respond.
- `TestMode` = 1 — a test payment (О12). Refund, Cancel and Recurrent do not have this field: check against your own payment.
- Repeating requests to the API — the `X-Request-ID` header, the result is stored for about an hour **[не проверено]**.
- Documentation: [developers.cloudpayments.ru](https://developers.cloudpayments.ru/).

## Robokassa

- Proof of payment is **ResultURL**, signature with **Password №2**: `OutSum:InvId:Пароль#2[:Shp_…]`. SuccessURL is signed with Password №1 and serves only to show the page.
- The `Shp_*` parameters go after the password, in alphabetical order, as `Shp_name=value`; case matters. If you did not include them in the signature, they can be forged.
- By default the algorithm is MD5. In the shop's technical settings choose SHA-256 or stronger and set the same in the code.
- Compute the signature over `OutSum` **exactly as it came** (`100.000000`), and compare it with the order as a decimal number.
- The response is `OK<InvId>`, for example `OK5`. How many times it is repeated without an answer, the documentation does not say: reconciliation with the dashboard (О7) is required.
- Test — `IsTest=1` and a **separate** pair of passwords. Test passwords in the live build = free goods (О12).
- IPs: `185.59.216.65`, `185.59.217.65`.
- Documentation: [notifications](https://docs.robokassa.ru/ru/notifications-and-redirects), [payment interface](https://docs.robokassa.ru/ru/pay-interface).

## Т-Банк (Т-Касса) **[не проверено]**

- The notification is signed with the `Token` field: SHA-256 of the concatenated values of the top-level fields (without `Token`, `Receipt`, `DATA`) together with `Password`, in alphabetical order of keys.
- `AUTHORIZED` — the money is frozen, `CONFIRMED` — charged. Grant on `CONFIRMED`; take back on `REFUNDED`, `PARTIAL_REFUNDED`, `REVERSED`.
- `Amount` is in kopecks. The response is `OK`. If in doubt — the `GetState` request.
- A test terminal has a separate key and password (О12).

## Prodamus **[не проверено]**

- The signature is in the `Sign` header: HMAC-SHA256 of the sorted data in JSON. Use their ready function, do not write your own: people make mistakes in the sorting of nested fields and in Cyrillic.

## Stripe

- The `Stripe-Signature` header, only the raw body, the official function `constructEvent` (`construct_event`). The time tolerance is 5 minutes; `0` turns it off — do not set it.
- `checkout.session.completed` also arrives without money: grant when `payment_status` is not `unpaid`; delayed methods — `checkout.session.async_payment_succeeded` (can come after 2–14 days).
- Repeats — up to 3 days, order is not guaranteed, the same thing can arrive as **two different events**: besides `event.id`, remember the pair "object ID + type". For granting, a key by the session or invoice ID is more reliable.
- `livemode: false` — a test event (О12). A test and a live webhook have different secrets.
- Payment Links: `client_reference_id` is set right in the address — the buyer changes it (О14). If you allowed changing the quantity — check the order items.
- Take access back on: `charge.refunded`, `charge.dispute.created`, `customer.subscription.deleted`, `customer.subscription.updated` (`unpaid`, `canceled`). Renewal — `invoice.paid`.
- `Idempotency-Key` — up to 255 characters, stored for at least 24 hours (О21).
- Documentation: [webhooks](https://docs.stripe.com/webhooks), [order fulfillment](https://docs.stripe.com/checkout/fulfillment), [subscriptions](https://docs.stripe.com/billing/subscriptions/webhooks), [idempotent requests](https://docs.stripe.com/api/idempotent_requests).

## Paddle

- The `Paddle-Signature: ts=…;h1=…` header: HMAC-SHA256 of the string `ts:raw body`. The tolerance in their SDK is 5 seconds: you need exact server time. When the secret is rotated there can be several `h1` — any one fits.
- **Products, quantity and `customData` are set by the browser** in `Paddle.Checkout.open()`. Take what was bought from the event's `items` (`price.id` and `quantity`), not from `customData` (О14).
- The quantity of a price is from 1 to 100 by default. If you sell one at a time, set `minimum: 1, maximum: 1` on the price, otherwise a person will pay for two and get one.
- Refund and dispute — `adjustment.created` and `adjustment.updated`: act when the status is `approved`; `chargeback_reverse` returns the money to you. A partial refund — the `type` field. An amount of `0` (only the tax was refunded) and "no amount" are different things.
- Respond within 5 seconds; in production up to 60 attempts over 2 days; order is not guaranteed — look at `occurred_at`; repeats — by `event_id`.
- Documentation: [signature](https://developer.paddle.com/webhooks/signature-verification), [responses and repeats](https://developer.paddle.com/webhooks/respond-to-webhooks), [prices](https://developer.paddle.com/api-reference/prices/create-price).

## Lemon Squeezy

- **Shuts down on 31.03.2027, takes no new sellers** (announcement on their site). Do not start a new project on it; from an old one — move away: together with the payment journal (О16) and subscriptions.
- The signature is `X-Signature`: HMAC-SHA256 of the raw body, hex.
- There are only two repeats (after 5 and 25 seconds). If the server was down for a minute — the event is lost: you need reconciliation through the API (О7).
- `checkout[custom][user_id]` sits in the address — the buyer changes it (О14).
- Refund and dispute — `order_refunded`, `subscription_payment_refunded`, `dispute_created`.
- Documentation: [signature](https://docs.lemonsqueezy.com/help/webhooks/signing-requests), [requests](https://docs.lemonsqueezy.com/help/webhooks/webhook-requests).

## Telegram Stars

- Grant only on `successful_payment` on the server. Answering `pre_checkout_query` does **not** guarantee payment. If you did not answer within 10 seconds — the payment is cancelled.
- In `pre_checkout_query` check: the order exists and is not paid, `total_amount` and `currency` (`XTR`) match the price, the buyer is the right one. This is the last moment to refuse.
- One invoice link can be paid several times and by different people. `invoice_payload` is your own order number, and you grant to the one who paid, or refuse in `pre_checkout_query`.
- Store `telegram_payment_charge_id`: protection against repeats and the refund (`refundStarPayment`) use it. A refund is reported by `refunded_payment`.
- Subscription: `is_recurring`, `is_first_recurring`, `subscription_expiration_date` — take the access period from there.
- Updates are stored for no more than 24 hours: if the bot was down for a day — payments are lost, catch up through `getStarTransactions`.
- The bot's webhook — with `secret_token` (ТГ5), otherwise anyone can send `successful_payment`. The bot must respond to `/paysupport`.
- Documentation: [Stars](https://core.telegram.org/bots/payments-stars), [Bot API](https://core.telegram.org/bots/api#payments).

## Crypto Pay (@CryptoBot)

- The signature is the `crypto-pay-api-signature` header: HMAC-SHA256 of the body, the key is SHA-256 of the application token (from the code of open SDKs; the documentation page did not open — check it).
- A notification can arrive more than once. The test network is a separate bot and the address `testnet-pay.crypt.bot`: a test network token in production = free goods (О12).
- Payouts (`transfer`) — with `spend_id` up to 64 characters: a repeat with the same number will not pay a second time (О21).

## NOWPayments

- The signature is `x-nowpayments-sig`: HMAC-SHA512 of JSON with keys in alphabetical order, **in JavaScript notation** (`JSON.stringify`), nested objects are sorted too. Outside JavaScript the signature breaks on Cyrillic and small numbers (`0.00005` versus `5e-05`). Keep the order description in Latin letters and test the signature on such an example.
- `partially_paid` — underpayment, do not grant the goods. Done — `finished`.
- **A repeated transfer to the same address** arrives as a separate payment with `parent_payment_id` and can also be `finished`. NOWPayments itself advises against granting on it automatically. The same with a "foreign coin" (wrong asset).
- Compare `price_amount` and `price_currency` with your order, `actually_paid` — with `pay_amount` (О15).
- The number of repeats is set in the dashboard. The minimum amount depends on the coin: check it before showing the payment method.
- Documentation: [NOWPayments API](https://documenter.getpostman.com/view/7907941/2s93JusNJt).

## TON, USDT and other transfers to your own wallet

- **A fake jetton.** Anyone can issue a coin named "USDT". Compare the address of the main contract (jetton master) with your own list, and the wallet address — through `get_wallet_address` of that contract. Do not trust the name or the picture.
- A payment is recognized by the comment. The order number in it is foreign input: check the amount, mark the invoice as used after the first credit; transfers without a number — to manual review.
- Protection against repeats — the transaction hash and `lt`. Count it when the transaction is included in a masterchain block. In other networks — as many confirmations as is accepted for that network.
- The wallet's private key and seed phrase do not belong on the site's server. A public address is enough for receiving; the address is stored on the server and does not come from the browser.
- Documentation: [payments in TON](https://docs.ton.org/applications/payments/overview), [jettons](https://docs.ton.org/applications/payments/jettons).

## Another provider

Find in its documentation the answers to seven questions and compare them with the code: how the notification is signed; over the raw body or over fields; which status means "charged"; how to tell a test; how many times and for how long it repeats; which events come on refund and dispute; what the buyer can change in the address or in the browser. If there is no signature — the rule is one: check the ID by format and ask the status through the API with your own key.

## Sources

The links are in the sections. General: OWASP — [third-party payment gateway integration](https://cheatsheetseries.owasp.org/cheatsheets/Third_Party_Payment_Gateway_Integration_Cheat_Sheet.html), [payment verification](https://wstg.owasp.org/latest/14-Business_Logic/10-Payment_Functionality); PCI DSS — [when the SAQ A questionnaire is enough](https://www.pcisecuritystandards.org/faqs/1588).
