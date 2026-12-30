# Deployment Status and Known Limitations

This document distinguishes implemented desktop workflows from infrastructure that still requires deployment work.

## Current desktop build

- Version: **1.3.28-1**
- Platform: Linux desktop
- UI/runtime: Python 3 and GTK
- Local database: SQLite
- Languages: Persian and English
- Package format: Debian `.deb`

## Prepared or implemented capabilities

- Asset register and equipment records.
- Inventory counting and reconciliation.
- Maintenance history, work orders and preventive-maintenance scheduling.
- Procurement and approval workflows.
- Transfer and custody request workflows.
- Reporting, CSV export and local backup facilities.
- Security-related API components including scoped tokens, rate limiting and request validation are present in the project.

## Important deployment limitations

### PostgreSQL

The PostgreSQL schema and setup/migration preparation are available in the project, but the running desktop application still uses SQLite. A live PostgreSQL deployment, data migration and integration acceptance tests have not been completed.

### LDAP / Active Directory

An LDAP adapter and configuration guidance are available. A real organizational directory connection has not been validated because deployment-specific server details, CA trust and service credentials must be supplied and tested by the organization.

### API and external integrations

Security controls have been added to the API components, but production deployment still requires a configured TLS certificate, deployment topology, secret rotation, monitoring and operational testing. ServiceNow and other third-party integrations should not be considered active unless separately configured and verified.

### Production readiness

A clean installation on an independent computer and full user-acceptance testing remain outstanding. This repository therefore describes the software as an evaluation/release candidate, not as independently certified or production-approved software.

## Recommended evaluation

Use a test installation with representative equipment records and roles. Validate asset creation, inventory reconciliation, maintenance, procurement approvals, transfer approvals, exports, backup and restore before relying on the application for operational records.
