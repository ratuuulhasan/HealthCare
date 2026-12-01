# Website launch handoff

Updated: 2026-12-02

The owner confirmed hosting and merchant setup are not available and will supply new authoritative records. No launch date or production completion can be established until these dependencies are supplied. Existing screenshot fixtures must not be promoted as accepted medical data.

## Prepared locally

- Directory, cards, search, booking, account and moderation workflows.
- Disabled bKash adapter with mocked acceptance tests; merchant API contract and real sandbox remain unverified.
- Durable email queue and worker; real SMTP arrival remains unverified.
- Private backup bundle and local restore rehearsal, with 41 table counts matched in Phase 12.
- `/healthz/` reports only process/database availability, using HTTP 200 or 503 and no-cache headers. It does not test SMTP, gateway, workers or full schema readiness. Existing HTTPS redirects/allowed-host rules still apply.
- `start-production.ps1 -CheckOnly` checks deployment configuration and migration status without starting a server. Without that switch it collects static files and runs Waitress on loopback, after passing checks. It does not provision hosting, a TLS proxy, scheduled mail worker or a Windows service. Runtime deployment on an actual host remains unverified.
- `NEW_DATA_GUIDE.md` specifies the new doctor, chamber, hospital and site-owner information needed.

## Go-live sequence

1. Receive and validate new records; separate degrees from designations and hospital affiliations. Resolve duplicate/branch candidates and approve publication policy.
2. Provision hosting with PostgreSQL, shared cache, persistent public/private storage, HTTPS reverse proxy and process supervision. Select a host supporting Django/WSGI; the included production launcher is for Windows. Linux hosting will need its own service/proxy configuration.
3. Configure secrets privately, final public origin/hosts and sender. Install dependencies; apply reviewed migrations and collect static files.
4. Schedule `deliver_mail` every minute and verify controlled-account email receipt and recovery after failure.
5. Configure merchant-issued bKash sandbox, confirm the API contract and exercise success/cancel/timeout/replay scenarios before live mode. Configure approved prices.
6. Run full tests, `audit_content`, `launch_readiness`, `check --deploy`, backup/restore and deployed browser acceptance. Review deployment warnings rather than ignoring them; the starter fails on check errors and separately enforces required configuration.
7. Approve final data, external-service acceptance and cutover/rollback window before switching public traffic.

Until these gates pass, the project is a tested local implementation with outstanding launch dependencies, not a live completed website.

## Latest verification

Full repository suite: **53 tests passed**; Django reported zero system-check issues. Health-probe success, redacted database failure and rejection of POST were tested. PowerShell parser accepted the production launcher with no syntax errors. The launcher was not run against a production environment; no real email, payment or deployment occurred.
