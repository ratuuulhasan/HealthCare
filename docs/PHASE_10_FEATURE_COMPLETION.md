# Phase 10 — Feature completion and payment integration

Date: 2026-12-01

## Owner decisions

- Use bKash for online payments.
- Upgrades take effect immediately after verified payment.
- Carry the existing remaining term into the upgraded plan.
- Renewals and downgrades retain the existing end-of-term behavior.

## Implemented

- HTML and API bookings share a transaction-protected creation service. Locking the doctor serializes simultaneous requests across chambers; validation is repeated after obtaining the lock.
- A complete 30-minute visit must fit the schedule, including overnight hours, gaps and closed dates. The slot endpoint excludes overlapping appointments across all of the doctor's chambers.
- Owner schedule/closure edits that invalidate pending or confirmed future visits roll back with an actionable error.
- Owners can submit additional specialties for moderation. Specialty IDs are stored in the proposed change; publication waits for moderator acceptance.
- Verified upgrades activate immediately and carry the prior granted term forward. Existing queued terms are superseded, with their remaining horizon included in the new expiry. Receipt reuse still rolls back the whole decision.
- bKash Checkout URL adapter, environment settings, tracking migration, owner-only payment page, server-side amount/invoice/currency/payment-ID validation and idempotent settlement are implemented.
- Callback GET parameters cannot activate a plan. The owner confirms through a CSRF-protected POST; the server queries bKash, executes an initiated payment and queries again after an ambiguous execute timeout.
- Dashboard exposes bKash checkout only when configured. Checkout records are available read-only in Django Admin.

## bKash configuration and acceptance gate

The adapter is disabled by default. `.env.example` lists:

`BKASH_ENABLED`, `BKASH_LIVE`, `BKASH_APP_KEY`, `BKASH_APP_SECRET`, `BKASH_USERNAME`, `BKASH_PASSWORD`, `BKASH_CALLBACK_ORIGIN`.

Use merchant-issued sandbox credentials in the local/deployment environment, not in chat or source control. The callback origin must be a publicly reachable HTTPS origin with no path. Configure final BDT plan prices before accepting payment. Keep `BKASH_LIVE=0` until sandbox acceptance.

Implementation references are the provider's [Checkout URL example](https://github.com/bKash-HSL/Checkout-URL-PHP) and [sandbox demonstration](https://merchantdemo.sandbox.bka.sh/tokenized-checkout/version/v1.2.0-beta). The developer reference site was inaccessible during this session. Confirm the merchant-issued API version and query/execute response contract against the adapter before enabling it; the implementation targets v1.2.0-beta Checkout URL.

Required acceptance cases: successful payment, cancellation, insufficient balance, expired checkout, duplicate return, timeout after debit, query recovery, incorrect amount/identity and loss of browser session followed by login. No real or sandbox payment has been made in this phase. Local gateway tests use mocked responses.

If a checkout expires or is cancelled, do not erase its tracking record or blindly repeat a charge. Support must query/verify the payment, decline the old pending plan request when no payment settled, then let the owner submit a fresh request. If money settled but activation failed (for example the plan price changed), reconcile the actual receipt through the existing operations review. Automated refunds and background recovery are not implemented.

## Remaining production dependencies

- Merchant credentials, public HTTPS callback and bKash sandbox acceptance.
- SMTP delivery and failure/retry handling remain a separate unfinished integration task.
- Real doctor/hospital/location records, editorial content and image rights need owner/source reconciliation.
- Approved-but-unverified publication policy and treatment of existing over-limit chambers after expiry still need a business decision; existing behavior is preserved.
- Production hosting, backup/restore rehearsal, monitoring, domain/TLS and deployment acceptance remain outstanding.

This phase does not establish that the whole website is ready for production. It delivers the local booking/profile/subscription fixes and a disabled payment integration pending merchant acceptance.

## Final verification

- `manage.py test tests --noinput`: 36 tests passed, including simultaneous requests on separate PostgreSQL connections. Exactly one appointment was accepted across two chambers.
- Temporary real-browser regression passed: login, favorite toggle, available-slot selection, booking, doctor confirmation, patient cancellation and logout. This used an isolated test database and in-memory email backend.
- `manage.py check`: zero issues.
- `manage.py makemigrations --check --dry-run`: no model drift.
- `billing.0005_bkashcheckout` applied to the local development database.
- `git diff --check`: no whitespace errors; Git reported normal LF/CRLF conversion notices.
- PostgreSQL had stopped during the resumed session. The existing project start script restarted it and normal PostgreSQL recovery completed; the final tests ran afterward.

No production deployment, real payment, real email delivery or new comprehensive visual/device audit was performed. The earlier Phase 08/09 responsive evidence remains the UI baseline.
