# EduAsset 1.4.0 — English Edition

Release candidate date: 2026-12-31

## Updates
- Self-service password changes with current-password verification and audit logging.
- Automatic desktop session closure after 15 minutes of inactivity, plus server-side session invalidation after account deactivation or role changes.
- Up to three purchase approval stages; later pending stages are cancelled when a request is rejected.
- Supplier evaluation records with four scored criteria and role-based authorization.
- Warranty expiry alerts, unit equipment-shortage indicators, and lifecycle-cost recording.
- Batch QR-label PDF generation for selected assets.

## Verification
- Persian automated test suite: 52 tests passed.
- English automated test suite: 73 tests passed.
- Python compilation and embedded JavaScript syntax checks passed.
- GTK/WebKit and QR/PDF dependencies imported successfully in the build environment.

## Deployment limitations
- The desktop edition uses local SQLite. PostgreSQL, production LDAP/Active Directory, cloud hosting, mobile clients, and third-party service integrations are not included as production-ready features.
- The inactivity timeout closes the desktop session; users must sign in again. Validate the timeout behavior in the target desktop environment before operational rollout.
- Evaluate installation, backup/restore, role permissions, and workflows in a test environment before production use.
