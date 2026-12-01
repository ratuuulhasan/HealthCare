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

## Frontend approval checkpoint · 1 December 2026

Reviewed the live Best Doctor homepage and RadiusTheme CLDoctor Home Two HTML. Home Two places doctor search and a portrait ahead of listings, specialty categories and discovery sections. The revised Django homepage uses this order with the Best Doctor logo, Bengali copy, local directory data and its registration banner. The hero uses an illustrative Unsplash stock photograph (photo-1559839734-2b71ea197ec2). Profile cards continue to use directory photographs.

The core frontend review covers the shared header and footer, homepage, search, advanced filters and reusable listing cards. On 1 December the PostgreSQL-backed Django suite passed all 22 tests and Django system checks passed. A separate Chrome pass visited the homepage, doctor list, a doctor profile, hospitals, specialties, registration, services, blog, FAQ, contact and sign-in at 1440, 768 and 390 pixels. Checks covered page headings, horizontal overflow, loaded images, grid/list switching, mobile navigation and combined search submission. Screenshots are in preview-1440.png and preview-390.png.

The public preview uses six development listings. The wider project has implementation for directory, accounts, care, publishing, billing, operations, APIs and imports. This pass does not establish full production parity. Staff and doctor dashboards still need role-specific visual acceptance, and the migration review, payment and production configuration work listed above remains open. Await owner feedback on the frontend before starting the next phase.

## Screenshot reference revision · 1 December 2026

Updated the shared palette to violet and deep purple using the owner's attached Home Two screenshot. The hero now keeps its doctor portrait on mobile, with search navigation and a purple search panel. Listing cards use circular portraits and pale violet action strips. Added the doctor-team introduction section and responsive two-column discovery tiles. Best Doctor branding and database-backed directory content remain in use.

The hero and introduction images were downloaded from the supplied RadiusTheme demo for this local visual review. Confirm asset licensing before production publication. Demo partner endorsements, testimonials and invented statistics were not added. This is a reference-based adaptation with Bengali content, rather than a pixel-identical reproduction.

Browser verification passed 11 public routes at 1440, 768 and 390 pixels, including image loading, horizontal overflow, menu operation, list mode and search submission. Updated screenshots are preview-1440.png and preview-390.png. Owner design approval remains pending.

## Nine-phase review checkpoint

See UI_UX_REPORT.md for the 1 December review. Added About, inline FAQs, hospital call links, responsive hero flow and compressed hero images. Public browser coverage expanded to 16 routes per viewport. Nine patient/doctor/staff pages were rendered through authenticated Django clients and inspected at three widths using temporary snapshots. Temporary database changes were rolled back.

## Phase 01 feature audit completed

The current baseline and requirement gaps are recorded in PHASE_01_PROJECT_ANALYSIS.md. Current Django, migrations, installed dependency compatibility and generated API schema checks passed. Development deployment checks produced five configuration warnings documented in that report. No application changes were made in this phase. Phase 02 awaits owner approval.

## Phase 02 complete

Consolidated static/site.css into one design-token palette and component groups. Added consistent action/form states, spacing, typography, card and responsive rules. Browser layout/interaction checks passed at three widths. See PHASE_02_DESIGN_SYSTEM.md. Phase 03 awaits owner approval.

## Phase 03 complete

Header and homepage refined, with separate functional Doctor/Hospital searches, popular terms, service/blog cards and a responsive registration call to action. Three-width browser checks and the 22-test Django suite passed. See PHASE_03_HEADER_HOMEPAGE.md. Phase 04 awaits owner approval.

## Phase 03 resumed verification

Confirmed saved changes and previous test results. Restarted the stopped local preview and passed additional 1024px/320px browser checks. Reviewed the 320px screenshot. Phase 03 is complete; Phase 04 has not started.

## Phase 04 complete

Refined doctor directory search, results feedback, location cards and profile section navigation with Bengali headings and actions. Three-width browser checks and all 22 Django tests passed. See PHASE_04_DOCTOR_UI.md. Phase 05 awaits owner approval.

## Phase 05 complete

Hospital listing/detail UI, filtering, pagination and affiliation-based distinct doctor counts implemented. Added two regression tests; all 24 tests passed. Three-width browser review passed. See PHASE_05_HOSPITAL_UI.md. Phase 06 awaits approval.

## Phase 06 UI complete

Login layout, password visibility, reusable form errors/fields and booking/status guidance implemented. Full 24-test run passed before the final duplicate-error correction; three targeted tests and the browser suite passed after correction. Live invalid-login/password controls were tested. Full live-browser email/booking acceptance remains open. See PHASE_06_ACCOUNTS_BOOKING.md. Phase 07 awaits owner approval.

## Phase 07 complete

Blog/services, About, Contact, FAQ and footer presentation completed. Three-width browser checks including FAQ/contact validation/blog empty states passed. All 24 Django tests passed. See PHASE_07_REMAINING_PAGES.md. Phase 08 awaits owner approval.

## Phase 08 complete

Reduced typography scale and vertical spacing; refined button sizing, wrapping, card actions and intermediate navigation. Six-width Chromium checks passed, followed by a 320px recheck after final alignment correction. See PHASE_08_RESPONSIVE_REVIEW.md for evidence and test boundaries. Phase 09 awaits owner approval.

## Phase 09 complete

Final local review passed 24 repository tests plus one temporary live-browser workflow test, 51 internal destination checks, schema/dependency/migration checks and a three-width browser smoke pass. About was added to sitemap and location dropdown failure handling fixed. Production-mode check retains one HSTS-preload warning. See PHASE_09_FINAL_REVIEW.md for launch backlog and precise evidence boundaries. No production deployment performed.

## Phase 10 local implementation and verification

Completed shared full-duration booking validation with doctor-level locking, cross-chamber conflict prevention, protection against schedule edits invalidating booked visits, moderated additional-specialty editing and immediate upgrades carrying remaining terms. Added disabled-by-default bKash Checkout URL integration, owner-only verification, receipt validation, idempotent settlement, read-only tracking and a database migration. Owner selected bKash and immediate upgrades with remaining days carried forward.

36 repository tests passed, including concurrent bookings; the temporary live-browser booking/confirmation/cancellation flow also passed. Django and migration checks are clean. See PHASE_10_FEATURE_COMPLETION.md. Merchant sandbox credentials/API-contract acceptance, SMTP, final content/data and deployment work remain outstanding. Phase 10's local delivery is verified; payment acceptance and whole-site production readiness are not complete. No next phase or deployment has started.

## Phase 11 local implementation complete

Added durable transactional email queue, bounded retries, metadata-only admin, token/payload cleanup, delivery command and read-only launch configuration audit. Updated deployment instructions. All 42 tests passed using in-memory email; migration applied locally. Development readiness audit correctly lists missing production settings. See PHASE_11_EMAIL_LAUNCH_READINESS.md. Real SMTP, bKash merchant acceptance and hosting remain external dependencies. Owner authorized periodic GitHub milestone pushes; no production deployment was requested or performed.

## Phase 12 local backup/staging preparation complete

Added private PostgreSQL/upload backup bundles, snapshot row-count manifests, checksums, local-only restore rehearsal and aggregate source-content audit. 46 tests passed; actual backup restored into a fresh temporary database with all 41 public table counts matching, and upload archives verified. Scratch database removed; source data unchanged. Audit found substantial missing source data, documented in PHASE_12_BACKUP_STAGING.md. Merchant/SMTP/hosting acceptance and final data reconciliation remain pending.

Owner now requests GitHub push immediately after saved code/document changes. The initial Phase 12 checkpoint was committed and pushed before its verification run; final verification results are saved in a follow-up checkpoint. Private backup artifacts are excluded from Git.

## Full review and card correction — 2 December 2026

Reviewed public routes, links, six viewport sizes, interactions and isolated real-browser booking flow. Fixed saved appointment API response, chamber-hospital keyword search, card fee ranges and empty qualification markup. After owner screenshot feedback, compacted doctor cards and made both profile/booking-state positions consistent across every card. Booking requires an approved active profile with consultation types and at least one scheduled chamber. All 50 repository tests passed; final six-width card pass found no action clipping. See FULL_WEBSITE_REVIEW_2026-12-02.md for remaining data, reference-design and production gaps. Changes pushed immediately in checkpoints as requested.

## Launch handoff preparation — 2 December 2026

Owner confirmed hosting/merchant setup is not ready and will provide new authoritative data. Added minimal database health endpoint, guarded Windows production launcher, data intake guide and explicit launch acceptance sequence. All 53 tests passed; production launcher syntax validated. Changes pushed to GitHub. Actual production runtime, SMTP delivery, bKash acceptance and final records remain blocked on external setup/input; no live completion claimed. See LAUNCH_HANDOFF.md and NEW_DATA_GUIDE.md.
