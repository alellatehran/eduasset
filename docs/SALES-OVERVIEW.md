# EduAsset — Product Overview for Educational Organizations

**Bilingual Linux desktop software for equipment and institutional asset management**

EduAsset is designed for schools, vocational and technical colleges, universities, and other educational organizations that need a practical way to organize equipment records and day-to-day asset workflows.

## What it helps organize

- **Equipment register:** equipment identifiers, descriptions, locations, assignments and lifecycle information.
- **Inventory activities:** stock records, inventory-count sessions and reconciliation of recorded and counted items.
- **Maintenance records:** work orders, service history and preventive-maintenance scheduling.
- **Procurement workflow:** purchase requests, approval stages, quotations, purchase orders and goods receipt.
- **Transfers and custody:** requests and approval steps for equipment movement and assignment.
- **Operational visibility:** reports, CSV exports and activity/audit records.

## Editions and platform

- English and Persian user-interface editions.
- Linux desktop application distributed as Debian packages.
- Python 3, GTK user interface and local SQLite database.

**Current release:** 1.3.29  
**Project and downloads:** https://github.com/alellatehran/eduasset

## Deployment fit and important limitations

The current release is a desktop application using a local SQLite database. It is best evaluated first by a single team or site in a controlled, non-production environment.

The current release is **not** presented as a fully hosted, multi-tenant or enterprise-wide platform. PostgreSQL is not yet connected to the running desktop application. Production LDAP/Active Directory, organization-specific TLS/API deployment, and live integrations with ServiceNow or other external platforms are not currently commissioned. Mobile/offline operation and certified enterprise deployment are not included in this release.

Organizations should review the installation and deployment documentation, test backup and restore procedures, and validate the application against their own workflows before operational use.

## Evaluation and commercial licensing

EduAsset is proprietary software. Evaluation access may be granted in writing for a defined internal assessment. Production use requires a separate written commercial license.

A commercial offer should define the licensed organization, edition, license metric, term, fees, upgrades and any support entitlement. No price, service-level commitment, customization, migration or support package is implied by the downloadable installer.

The published EULA is a draft framework and must be completed and reviewed for the relevant jurisdiction before it is used as a binding agreement.

## Suggested evaluation process

1. Identify one department or equipment category for a limited evaluation.
2. Prepare a small set of non-sensitive sample records.
3. Install the appropriate language edition on a compatible Debian-based Linux system.
4. Test equipment registration, inventory, maintenance, procurement and transfer workflows that matter to your organization.
5. Record gaps and operational requirements before considering a commercial deployment.

Do not upload confidential student, staff, financial or institutional records to public issue trackers.

## Contact and next step

For product questions, evaluation enquiries or feature requests, open an issue on the project repository:

https://github.com/alellatehran/eduasset/issues

Please describe your organization type, Linux distribution, approximate equipment-record volume and the workflows you want to evaluate. Do not include personal data, credentials or confidential records in a public issue.
