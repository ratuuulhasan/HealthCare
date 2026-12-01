# Phase 06 — Appointment and authentication UI

## Implemented

- Responsive login page with account guidance and signup/reset/reactivation links.
- Explicit hidden next field preserves the destination requested before login.
- Keyboard-accessible password visibility buttons with pressed state.
- Shared error summary with field anchors and focus after invalid submission.
- Shared field rendering avoids repeated non-field errors while retaining field errors/help.
- Signup activation guidance and appointment-request confirmation guidance.
- Doctor application error summary.
- Dashboard appointment status treatment and explanation of Pending/Confirmed.
- Error summaries also cover reset/change password forms.

## Validation

Initial full Django run passed 24 tests. Existing tests cover activation, registration, appointment requests, duplicate booking prevention, patient/doctor ownership and status changes. They use Django's test client.

Browser checks exercised real invalid-login submissions, retained next destination and password visibility at 1440, 768 and 390px. The standard 16-route suite also passed with search and menu interactions. Mobile screenshot review identified duplicate non-field messages; shared field rendering corrected that issue.

## Acceptance boundary

Successful booking and approval have automated Django-client evidence. This phase does not establish a complete live-browser signup-to-email-to-booking journey. Real SMTP delivery, expired-token UX and production integration remain acceptance tasks. Default field labels and validation messages still include English. These limitations remain tracked rather than being represented as tested production behavior.

Phase 07 — Remaining Pages awaits owner approval after this phase's final validation.

## Final validation

After shared-field correction, the browser checks passed again at all three widths. Three targeted Django tests for public routes, appointment ownership and activation passed. Phase 06 UI implementation is complete within the acceptance boundary above.
