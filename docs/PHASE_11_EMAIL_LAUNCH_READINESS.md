# Phase 11 — Email reliability and launch readiness

Date: 2026-12-01

## Local implementation completed

- Added a database email backend covering the site's existing activation, password reset, booking, moderation, contact and newsletter mail calls when selected as `EMAIL_BACKEND`.
- Requests enqueue messages instead of waiting for SMTP. Queue inserts participate in the calling database transaction.
- Added `deliver_mail --limit 100`: concurrent workers lock separate due rows; failed attempts wait 2, 4, 8 and 16 minutes before retry, stopping after five attempts. Messages older than 24 hours expire without delivery.
- Stable Message-ID and Date headers are retained across attempts. Delivery is **at least once**: a crash after SMTP accepts a message but before the database commits can cause a duplicate. SMTP acceptance does not prove inbox delivery.
- Payloads, including activation/reset links, are cleared on success, terminal failure or expiry. Pending payloads contain private content: restrict database/backup access. Admin exposes only status metadata, not recipients or message bodies. Errors store exception types, not potentially sensitive SMTP text.
- Standard text/HTML messages, recipients, reply-to, headers and ordinary Django attachments are supported. Custom MIME attachment objects are not supported by the queue backend.
- Added `launch_readiness`: read-only checks for production mode, HTTPS/cookies, hosts, durable mail, SMTP, cache and bKash settings. It prints no secret values and makes no external requests.
- Production default email backend now uses the queue. Existing explicit `EMAIL_BACKEND` environment values are respected; local console mail remains unchanged.

## Verification

- Full repository suite: **42 tests passed** (previous 36 plus six email-queue tests).
- Tests cover success/no duplicate processing, retry bounds and redacted errors, expiry, rollback, HTML/binary attachment preservation, activation and password reset integration.
- Test delivery used Django's in-memory backend. No real email was sent.
- `accounts.0003_outboundemail` applied locally.
- Readiness command correctly reports this development environment as incomplete: production HTTPS/security, SMTP credentials/sender, queue selection, shared cache and bKash activation/configuration remain unset. Queue contained zero due and zero failed messages at review.

## Deployment instructions

1. Set `EMAIL_BACKEND=accounts.mailqueue.DatabaseEmailBackend` and `MAIL_DELIVERY_BACKEND=django.core.mail.backends.smtp.EmailBackend` in the deployment environment. Set the SMTP host, port, username, password and approved sender privately. The current SMTP configuration uses STARTTLS with a 15-second timeout.
2. Apply migrations before web traffic reaches the new code.
3. Schedule `python manage.py deliver_mail --limit 100` every minute using the same virtualenv, working directory and environment. The worker is not automatically installed or launched by this phase.
4. Monitor worker exit status and the admin OutboundEmail list. Failed/expired activation or reset mail needs a fresh link requested by the user; payloads are intentionally not recoverable after terminal processing.
5. After explicit authorization, send controlled-account test emails and verify inbox arrival, links, spam handling and actual SMTP failure recovery. Never use production recipients for tests without authorization.
6. Run `python manage.py launch_readiness` and `python manage.py check --deploy`. Passing configuration checks is only a prerequisite, not deployment acceptance.

## Remaining external work

SMTP account and verified sender, public HTTPS hosting/domain, shared cache, bKash merchant sandbox acceptance, final source data/content, publication policy, backup/restore and production monitoring are still outstanding. No live deployment or payment has been performed. Phase 11's local implementation is complete; real-service acceptance is pending.
