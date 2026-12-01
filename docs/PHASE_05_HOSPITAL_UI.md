# Phase 05 — Hospital module UI

Completed on 1 December 2026.

## Delivered

- Bengali hospital directory heading, keyword/location/specialty filters, reset action and result count.
- Hospital cards with available logo, address, location, verification flag and accurate doctor count.
- Twelve hospitals per page with query-preserving pagination.
- Detail page with overview, available cover/logo, facilities, departments, contact links and doctor section.
- Nine related doctors per page. Primary hospital and chamber affiliation both contribute; duplicate affiliations count once.
- Explicit empty states for missing description, contacts, matching hospitals and published doctors.
- Responsive filter, overview/contact and hospital-card layouts.

The shared specialty template also receives pagination and consistent overview styling.

## Count correction

directory.views.hospital_directory uses one correlated distinct count over approved active doctors with either primary-hospital or chamber affiliation. The same relationship is used by hospital detail. Homepage and hospital listing consume this count, including zero for empty hospitals.

## Verification

All 24 Django tests passed. Two new regression tests cover duplicate chamber affiliations, pending-profile exclusion, count/detail agreement and query-preserving hospital pagination. The pre-existing suite includes specialty and public routes.

Chromium checks passed the 16-route public suite at 1440, 768 and 390px, with additional hospital-detail navigation and section-anchor verification. Mobile hospital detail screenshot was visually inspected. git diff --check passed.

## Data limitations and handoff

Several imported hospital records currently contain only a name. Their descriptions, contact fields, logos and published doctor associations require reviewed source data. These are shown as explicit empty states. No business contact details were invented.

Phase 05 is complete. Phase 06 — Appointment & Authentication is next and awaits owner approval.
