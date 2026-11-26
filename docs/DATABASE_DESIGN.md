# Database design

```mermaid
erDiagram
    Division ||--o{ District : contains
    District ||--o{ Upazila : contains
    Upazila ||--o{ Area : contains
    Specialty ||--o{ Doctor : classifies
    User ||--o| Doctor : owns
    Hospital ||--o{ Chamber : hosts
    Doctor ||--o{ Chamber : operates
    Chamber ||--o{ Schedule : opens
    Chamber ||--o{ Appointment : receives
    User ||--o{ Appointment : requests
    Doctor ||--o{ Review : receives
    User ||--o{ Review : writes
    Doctor ||--o{ Subscription : holds
    Plan ||--o{ Subscription : sets
    Subscription ||--o{ Payment : bills
```

Unicode slugs identify directory entries. Unique patient/doctor pairs constrain favorites and reviews. A partial unique constraint protects active bookings per chamber and start time. Calendar rules use weekday and local opening/closing times. User contact details for moderation and supporting files stay outside public serializers. Historical appointments and billing records protect their parents from deletion.

