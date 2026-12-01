# Doctor profile redesign and removable demos

Delivered 2 December 2026, following the supplied profile and portrait-card screenshots while retaining purple branding.

## Delivered

Portrait summary, qualifications, accessible biography/chamber/review tabs, schedules and fees, booking entry, profile update inquiry, related specialty, dynamic Q&A and floating navigation. QR PNG download, share/copy fallback and browser print/PDF are available. Chambers open by default; keyboard arrows/Home/End and section links work. Print includes all tabs.

No fabricated BMDC verification or clinical badges were added. Demo chambers show a location placeholder; real addresses use Google Maps search links, not embedded maps. No video is shown without a supplied source. Localhost QR links work only on the development computer until a reachable host is configured.

## Removing demos

Six existing screenshot fixture profiles are marked `is_demo`. Sample chambers/schedules and bookings are labelled as demonstrations. Demo phone contact and ownership claiming are disabled. Authoritative records still need to be supplied before launch.

In Django admin, open Doctors and filter **Is demo = Yes**. Use the normal delete action for unlinked records, or the archive action to hide marked demos.

Preview without deleting:

```powershell
.venv\Scripts\python.exe manage.py manage_demo remove
```

Apply when ready:

```powershell
.venv\Scripts\python.exe manage.py manage_demo remove --apply
```

Only marked doctors are selected. Records protected by linked appointments/billing are archived, preserving protected history. Other doctors are unchanged. Launch readiness rejects active demos. `manage_demo prepare --apply` is development-only and targets known screenshot fixtures, not real doctor imports.

## Verification

- All 57 repository tests passed, including QR, unpublished-profile protection, demo deletion preview, protected-record archival and disabled demo claiming/contact.
- All 72 sitemap URLs returned without HTTP errors.
- 19 routes checked at 1440, 1024, 768, 390, 360 and 320 px: no detected page overflow, broken loaded images, clipped buttons, empty headings, broken local anchors or JavaScript exceptions.
- Desktop/mobile screenshots visually inspected; copy-button wrapping corrected.
- Browser checks passed for default chamber tab, biography selection, keyboard review selection, copy feedback and print handler. All three panels visible in print media.

These are local checks. Hosting, SMTP, merchant acceptance, final source data and live-device QR access remain launch dependencies.
