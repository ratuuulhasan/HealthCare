# Project architecture

The Django project runs from manage.py. The config package mounts routes, settings and versioned APIs. accounts owns users, directory owns locations, specialties, hospitals, doctors, approval requests and schedules, care owns bookings, reviews and favorites, billing owns commercial records, and publishing owns editorial content and inbound messages. Django templates inherit a shared header, banner and footer. Static assets are separate from uploaded media and private verification documents.

Use Django sessions for forms, DRF authentication for private API records and Django permissions for operational work. Run migrations against PostgreSQL before serving requests. Use Asia/Dhaka for scheduling and UTC-aware persisted timestamps.

