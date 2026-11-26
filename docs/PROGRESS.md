# Migration checkpoint

## Running application

The workspace contains a Django 5.2 application with PostgreSQL, Django templates, Bootstrap, DRF, migrations, local assets and a populated development directory. The public website is still served by WordPress. Production deployment is a separate operation.

The initial local directory contains six clearly labelled reference profiles from the supplied screenshots. Source imports use the original WordPress slugs. Newly imported doctors enter the moderation queue. A published reference fixture and a pending source record may therefore describe the same doctor in this development database. Production should start with an empty database and the reviewed source import.

## Source inventory

The public WordPress REST snapshot contains nine doctors, sixteen pages, eighteen specialty terms, twenty hospital terms, twenty-nine location terms, four designation terms and fourteen tags. The public posts endpoint returned zero posts. The migration/source directory contains the UTF-8 snapshot and ten media files. Available public metadata does not establish clinical verification, paid entitlements, authenticated account ownership, appointments or private documents.

## Implemented workflows

- Bengali and English search, compound filters, grid/list results, doctor detail, specialty/hospital pages and dependent locations.
- Approval-based applications, private verification documents, ownership claims, pending profile edits and chamber schedules.
- Email activation, sign-in, password reset/change, patient favorites, appointment requests and moderation. Appointment transitions enforce owner or patient access and active slots have a database uniqueness constraint.
- Doctor and staff dashboards, editorial and directory administration, review moderation, contact and newsletter forms.
- Time-limited plan records, chamber limits and renewal requests. Live payment acceptance requires merchant configuration.
- Versioned APIs, schema, sitemaps, structured data and import commands for WXR, CSV, local media and public WordPress snapshots.

## Before production cutover

The local PostgreSQL import has been checked by database query. It contains nine pending source doctors with nine portraits, ten chambers, forty-seven schedule rows and sixteen draft pages. The six published development fixtures remain separately identifiable. The local workflow suite now covers fourteen tests, including paid entitlement expiry, optional signup within registration, moderated profile edits, ownership permissions and reserved-slot removal.

Staff can now edit header and footer navigation in Operations. Bengali FAQ entries cover directory search, booking status and profile corrections. Doctors can propose changes to their portrait, specialty, consultation types, experience and fees. Accepted changes merge with the current profile. The booking form loads available half-hour start times for the selected date and chamber.

1. Reconcile imported doctor details, chamber schedules and source URLs in staging. Review the demo medical text and placeholder telephone numbers on original editorial pages before publication.
2. Obtain any private plugin export needed to migrate accounts, verified evidence, billing history and appointments. Agree on account activation and consent for historical records.
3. Complete feature parity for plan entitlements, payment reconciliation, profile editing and any remaining differences identified in browser QA and the website audit.
4. Configure SMTP, shared-cache rate limiting, media storage, domain, HTTPS and backups. Test the real email and merchant systems separately. Perform a migration rehearsal and authorize cutover.
