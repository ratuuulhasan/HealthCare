# Phase 01 — Project analysis and feature audit

Date: 1 December 2026
Scope: original master specification, current repository, previous UI evidence and current database inventory. This phase is analysis and documentation. Phase 02 requires owner approval.

## Executive assessment

The application has a working Django/PostgreSQL foundation and implementations across all five domain applications. It is not yet a fully accepted production replacement. Existing test evidence supports several core workflows, but many requirements have only implementation evidence or partial UI coverage. No defensible completion percentage can be assigned without weighting requirements and completing acceptance tests.

### Evidence levels

- Implemented/tested means the named workflow has existing automated or browser evidence, with limits stated.
- Partial means a requirement has some implementation but known gaps.
- Configuration pending means an external service or deployment rehearsal is still required.
- Unverified means no adequate acceptance evidence was found.

## Architecture and dependencies

Applications are accounts, directory, care, publishing and billing, with shared config/dashboard, config/operations and config/api modules. Django templates, local Bootstrap CSS and Bootstrap Icons are present. No React frontend is used. PostgreSQL is the default database. A custom User model and session/token API authentication are configured.

Dependencies are version ranges in requirements.txt. On this audit run pip check reported no broken requirements. This checks installed package compatibility, not security advisories or reproducible installation. There is no pinned lockfile in the inspected inventory.

## Requirement matrix

| Requirement | Status and evidence | Remaining acceptance or work |
| --- | --- | --- |
| Modular Django/PostgreSQL project | Implemented. config/settings.py, app migrations, README | Production environment rehearsal |
| Bengali and English content | Partial. name/name_bn fields and Bengali templates | Consistent UI labels, language preference and translation coverage |
| Homepage/header/footer | Partial. templates/directory/home.html, base.html | Final reference comparison, content completeness, remove conflicting CSS history |
| Doctor listing/search | Implemented/tested. directory/search.py; test_search_and_filters | Larger data performance and broader filter combinations |
| Doctor filters | Specialty, geography, hospital, fees, experience, consultation and availability exist | Clarify fee-range semantics; search by chamber hospital name is not included in keyword fields |
| Doctor profiles | Implemented. detail template, structured data, reviews, contacts, booking | Complete production data and profile acceptance |
| Qualifications/experience | Partial. text fields qualifications/career | Structured multi-entry records from master data design are absent |
| Sub-specialties | Partial. additional_specialties M2M | No distinct sub-specialty hierarchy; owner form omits additional_specialties |
| Hospitals | Listing/detail/search/location/specialty filters exist | Count consistency, larger-result pagination and data reconciliation |
| Location hierarchy | Division/District/Upazila/Area models exist | Complete Bangladesh data; Area is not connected to doctor location selection |
| Chambers/schedules | Implemented/tested. directory/chambers.py, Schedule, Closure | Browser submissions, schedule change conflicts and lifecycle policy |
| Doctor application | Implemented/tested. ApplicationForm, pending submissions, optional signup | Confirm required evidence/terms policy, duplicate normalization and complete real-user browser flow |
| Doctor approval/verification | Partial. approval and verified are separate flags | Master asks unpublished unverified profiles; public() requires approved/active, not verified. Resolve explicit publication rule |
| Registration documents | Private storage and PDF signature/size validation exist | Verify production storage/download boundaries and broader malicious-file handling |
| Authentication | Signup/activation/login/reset/change/profile implemented | Real SMTP delivery, browser reset flow and session/security acceptance |
| Roles/permissions | Django permissions and ownership checks implemented/tested | Full least-privilege matrix; role label alone does not grant privileges |
| Patient functions | Favorites, bookings, reviews and notifications exist | Full browser workflow acceptance |
| Doctor dashboard | Profile proposals, chambers, subscription requests and statistics exist | Additional-specialty editing, complete browser mutations, analytics expectations |
| Custom operations | Model-permission-based lists/forms and change logs exist | Full admin parity is partial; generic operations lacks delete workflow and complete doctor editing |
| Activity history | Django admin LogEntry and operations edits recorded | Comprehensive audit of moderation, booking and all sensitive changes is absent |
| Appointments | Pending/confirmed/cancelled/completed, half-hour validation, unique slot constraint | Concurrent booking/schedule edit tests; confirm full-slot duration and same-doctor cross-chamber policy |
| Reviews | Moderation, one-per-patient/doctor, reports, average and completed-visit indication exist | Abuse handling acceptance and role-based browser review flows |
| Blog | Article/category/string tags, published state, search and pagination exist | No published blog data; tag/category browsing UI is limited |
| Medical services | Shared Article model and related specialty/doctor support | Final editorial content and service-category experience |
| Contact/newsletter | Storage, honeypot/rate limits, opt-in/unsubscribe implemented/tested | Real inbox and SMTP, failure/retry handling |
| Subscription plans | Plans, date-limited settled entitlements, chamber limits and requests exist | Agree visibility rules, renewal/upgrade timing, downgrade and expired over-limit behavior |
| Payments | Manual receipt reconciliation with unique references and amount checking | Gateway adapter, merchant configuration, callbacks and retry/failure handling are absent |
| API resources | All main requested resource families registered in config/api.py | Mostly read-only resources; structured filtering is strongest for doctors. Document each resource's supported writes and filters |
| API auth/schema | Session/token auth and generated schema validation pass | Production token management and contract/integration tests |
| WordPress migration | Snapshot, CSV/WXR imports, media tools; repeatable import test | Staging reconciliation, duplicate resolution, private export and comprehensive URL redirects |
| SEO | Canonical, sitemap, robots, basic OG and Physician/Hospital JSON-LD | Richer page-specific metadata, About sitemap inclusion, query pagination canonical policy and validation |
| Upload/security | CSRF, ORM, password validation, private files, throttling configuration | Uniform upload rules across operations/admin, proxy/shared cache deployment and security tests |
| Performance | Optimized hero WebP, some select/prefetch queries | Query budgets, caching policy, image handling for all uploads and load testing |
| Deployment | Runbook, environment example, waitress dependency exist | Actual staging/production setup, backup restore, monitoring and rollback rehearsal |
| Accessibility/responsiveness | Prior Chromium checks at three widths | Keyboard/form errors, contrast, screen reader and additional browsers |

## Concrete findings to carry forward

1. Publication and verification semantics need an explicit decision. Doctor.public() includes approved active profiles even when verified=False. Current six published development records have zero verified flags. Approval can represent editorial acceptance but the master specifically requests verified publication.
2. Homepage hospital counts use the primary Doctor.hospital relation. Hospital detail also includes Chamber.hospital. The same hospital can therefore show a count inconsistent with its detail list.
3. Owner EditForm omits additional_specialties even though the model and public search support them.
4. Appointment validation verifies the start timestamp and same-chamber uniqueness. It does not establish that an entire half-hour visit fits before closing or prevent a doctor being booked in separate chambers simultaneously. These require explicit booking semantics and tests.
5. Subscription reconciliation schedules new terms after the latest existing expiry. Immediate upgrade behavior is not implemented. Expired subscriptions fall back to Basic for new chamber creation, while existing over-limit chamber handling requires a business rule.
6. Homepage and /doctors/ share the same hero template. Search tabs are navigation links; All and Doctor both lead to the doctor directory, while Hospital navigates away. A unified tabbed search is not implemented.
7. CSS contains multiple historical palettes and repeated breakpoint overrides. This increases inconsistency and is Phase 02's first cleanup target.
8. Blog and many migrated pages have no published production content. Empty UI is not evidence of missing template implementation, but content acceptance remains incomplete.
9. Custom operations offers only selected doctor fields. Full doctor administration currently relies on Django Admin.
10. API locations is division-level, with separate district/upazila resources. Area API and relational parent query filtering need specification/implementation if required.
11. Email is sent synchronously and some failures are suppressed. Persistent delivery/retry tracking is not implemented.
12. No configured live payment gateway or callback handler was found. Credentials alone will not finish that integration.

## Current data inventory

Read-only aggregate database queries during this audit returned:

- 6 approved doctors and 9 pending doctors.
- 0 verified public doctors.
- 26 hospitals and 23 specialties.
- 9 division records, 22 districts and 1 upazila. These counts require source reconciliation and do not establish national coverage.
- 2 published services, 2 published general pages and 3 published FAQs.
- 16 draft general pages and no blog articles.

Development reference listings and pending imported records require reconciliation before production. No clinical credentials were inferred from the data.

## Validation performed in Phase 01

- Django check passed with zero issues.
- makemigrations --check --dry-run reported no changes.
- showmigrations --plan showed every listed migration applied.
- pip check found no broken requirements.
- spectacular --validate completed successfully, with schema written to a temporary file.
- check --deploy in the current development environment produced five expected warnings: DEBUG, SSL redirect, HSTS, secure session cookie and secure CSRF cookie. Production branches enable these settings, but deployed TLS behavior remains unverified.

The last implementation run passed 22 automated tests, including directory search, permissions, applications, booking, moderation, newsletter, billing reconciliation and repeatable import. They were inspected for this audit. This documentation-only phase did not rerun that unchanged suite.

Previous browser evidence covers 16 public routes at 1440/768/390 pixels. Nine authenticated page responses were also rendered and their snapshots checked at those widths. Those snapshots do not establish live authenticated browser submissions. Neither the test count nor layout checks establish complete feature coverage.

## Prioritized continuation

1. Phase 02 — consolidate design tokens and CSS; agree typography, component states, spacing and responsive behavior. Preserve the approved purple direction and owner-supplied hero.
2. Homepage/header — resolve search-tab semantics and final section/content treatment.
3. Doctor/hospital modules — count consistency, extra specialty editing and profile completeness.
4. Accounts/dashboard/booking — complete live browser workflows and booking semantics.
5. Editorial/migration — reconcile real records and publish approved content.
6. Subscription/payment — agree business rules and implement gateway integration.
7. Security/API/performance — broaden integration tests and production configuration.
8. Staging/cutover — rehearsal, owner acceptance and deployment approval.

## Phase gate

Phase 01 analysis is complete. Findings are documented; application behavior was not changed during this phase. Phase 02 has not started and awaits owner approval.
