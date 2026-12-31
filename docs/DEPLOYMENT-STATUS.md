# Deployment Status and Known Limitations

This document distinguishes the capabilities included in the published desktop release from infrastructure that still requires deployment and validation.

## Current published desktop release

- Version: **1.4.0-1**
- Platform: Linux desktop
- Application: Python 3 with GTK-based user interface
- Local database: SQLite
- Languages: Persian and English
- Package format: Debian .deb

## Included desktop capabilities

- Equipment register and asset records.
- Inventory counting and reconciliation.
- Maintenance work orders, history and preventive-service scheduling.
- Procurement requests and staged approval workflows.
- Supplier evaluation records.
- Equipment transfer and custody workflows.
- Lifecycle-cost records and warranty indicators.
- Equipment-shortage indicators based on equipment-name matching.
- Batch QR label generation and PDF output.
- Role-aware account access, personal password change and automatic inactivity locking.
- Operational reports, exports and audit/activity records.

Feature availability should be confirmed against the installed edition and its documentation.

## Important deployment limitations

### Database architecture

The running desktop application uses a local SQLite database. PostgreSQL schema and migration preparation do not mean that PostgreSQL is connected to the running application. A live PostgreSQL deployment, migration and integration acceptance tests have not been completed.

### LDAP / Active Directory

LDAP/Active Directory integration is not a commissioned, organization-tested production connection. A real deployment would require organization-specific directory details, secure credentials, certificate trust and end-to-end validation.

### API, TLS and external integrations

The presence of API-related components does not constitute a production API service. A production deployment would require configured TLS, secret management and rotation, access-control review, monitoring, rate-limit validation and operational testing. ServiceNow and other third-party integrations are not active unless separately configured and verified.

### Multi-site, mobile and hosted services

The published release is a local desktop application. Hosted SaaS, multi-tenant or multi-site enterprise operation, mobile applications and offline synchronization are not validated capabilities of this release.

### Production readiness

The release has been built and tested in its development environment, but independent clean installation and full user-acceptance testing by a separate organization remain necessary. EduAsset is not represented as independently certified or production-approved.

## Recommended evaluation

Use a controlled test installation with representative, non-sensitive records. Validate equipment registration, inventory reconciliation, maintenance, procurement approvals, transfers, exports, user roles, backup and restore before relying on the application for operational records.
