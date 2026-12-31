# EduAsset 1.3.29 — English Edition

Release date: 2026-12-31

## Updates
- Improved consistency of English asset status and physical-condition filters.
- Aligned preventive-maintenance status transitions and dashboard overdue calculations.
- Standardized English labels and values for custody, reservations and inspections.
- Corrected asset risk-analysis status and completed-repair calculations.
- Normalized remaining Jalali-formatted sample dates in the English edition's UI-state snapshot to ISO Gregorian dates.

## Verification
- Persian automated tests: 46 passed.
- English automated tests: 72 passed.
- SQLite integrity check passed for the English user database.
- JavaScript syntax checks and package-content checks are performed during the release build.

## Deployment notes
- The desktop application uses SQLite by default. PostgreSQL, LDAP/Active Directory and third-party integrations still require separate deployment configuration and acceptance testing.
- This package is intended for evaluation on compatible Debian-based Linux distributions. Validate installation, backup and restore, roles and operational workflows before production use.
