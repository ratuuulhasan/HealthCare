# Phase 09 — Testing and final review

Date: 1 December 2026

## Outcome

The local UI implementation has passed the verification described below. This is completion of the nine-phase UI review and the scoped local functional review. Production launch still depends on configuration, content and unresolved business rules listed below.

## Fixes in this phase

1. Added /about/ to the sitemap.
2. Dependent location dropdowns now show recoverable failure feedback when the request fails.
3. A stale location response is checked after JSON parsing before populating the dropdown.

## Automated results

- 24 repository Django tests passed.
- One additional temporary StaticLiveServerTestCase passed using an actual headless Chromium browser against an isolated test database.
- Total runner result: 25 tests passed.
- Django system check passed.
- Migration drift check reported no changes.
- Installed dependency compatibility check passed.
- OpenAPI generation and validation passed.
- Whitespace/diff check passed.

The temporary live-server test used fixture accounts and in-memory email delivery. It logged a patient in through the actual login form, saved a doctor, selected an available date/time using browser controls, submitted a booking, logged in as the doctor to confirm it, then logged in as the patient to cancel it and logged out. Database assertions confirmed cancelled status and one saved favorite. The test database was destroyed after completion. No production email was sent.

This test was an audit harness in the temporary directory, not a new permanent repository test dependency.

## Browser review

The final 1440/768/390px run passed the 16-route public suite and its menu/list/search interactions. An intentionally blocked location endpoint verified the new failure message. The runner's old output label says 11 routes; its route array contains 16.

Phase 08 additionally verified 1024/360/320px layouts and visible button text clipping. These earlier responsive results remain relevant because this phase did not alter layout CSS.

## Internal links and query observations

A read-only Django-client crawl collected 51 internal destinations from 14 primary public pages. No destination returned HTTP 400 or greater. Authentication redirects are expected and were not treated as failures.

Observed database query counts on the current small development data set:

| Page | Queries |
| --- | --- |
| Homepage | 16 |
| Doctor directory | 14 |
| Hospitals | 6 |
| Specialties | 4 |
| Services | 4 |
| Blog | 3 |
| FAQ | 4 |
| About / Contact / Login / Signup | 2 each |
| Doctor registration | 7 |
| Plans / Appointment directory | 3 each |

These measurements are a baseline, not a load-test result or production performance guarantee.

## Deployment checks

Current development settings reported five expected warnings concerning DEBUG, HTTPS redirect, HSTS and secure cookies.

A process-only production-mode check reported one warning, security.W021, because HSTS preload is not enabled. No persistent environment file was changed. HSTS preload should be decided with the final domain/TLS configuration. An actual deployed HTTPS endpoint, reverse proxy, shared cache, media host and restore procedure remain unverified.

## Remaining launch work

- Review imported doctor/hospital/chamber records, duplicates, incomplete contact information and location hierarchy. Publish approved editorial/blog content.
- Confirm whether approved-but-unverified profiles may be public. The current public query uses approved + active.
- Configure and test SMTP delivery, activation/reset email arrival and mail failure handling.
- Implement/configure payment gateway integration; current paid-plan settlement uses manual reconciliation.
- Agree full-slot duration, overlapping doctor appointments across chambers, schedule-change handling and subscription upgrade/downgrade rules.
- Finish additional-specialty owner editing and other Phase 01 feature-parity items.
- Validate external image usage rights and final business copy.
- Rehearse deployment, backups/restores, monitoring, migration cutover and rollback.
- Run physical-device/Safari/accessibility and larger-data/load tests as required for launch.

## Evidence boundaries

Successful real-browser login and appointment transitions are now verified locally. Full real-email signup/reset journeys, payment processing, every privileged admin action and every external link are not established by these checks.

## Handoff

Phase 09 is complete. The next activity is the owner's acceptance review and prioritization/approval of the launch backlog. No deployment or production cutover was performed.
