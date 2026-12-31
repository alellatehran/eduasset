# EduAsset — Product Overview for Educational Organizations

**Bilingual Linux desktop software for equipment and institutional asset management**

EduAsset is designed for schools, vocational and technical colleges, universities, training centers and other educational organizations that need a structured way to manage equipment records and day-to-day asset workflows.

## The operational challenge

Educational organizations often manage equipment across classrooms, laboratories, workshops, offices and storage areas. When records and activities are fragmented, it becomes harder to track assignments, reconcile inventory, follow maintenance work and review purchasing requests.

EduAsset brings these related activities into one desktop application.

## Core capabilities

- **Equipment register:** equipment records, identifiers, locations, assignments, warranty details and lifecycle information.
- **Inventory management:** stock records, inventory-count sessions and reconciliation.
- **Maintenance management:** work orders, service history and preventive-maintenance scheduling.
- **Procurement workflows:** purchase requests, staged approvals, supplier evaluations and receiving activities.
- **Transfers and custody:** workflows for equipment movement and assignment.
- **Lifecycle information:** lifecycle-cost records, warranty indicators and equipment-shortage indicators.
- **Operational records:** QR label generation, exports and activity/audit records.
- **Access controls:** role-aware access and account-security functions in the desktop edition.

## Language and platform

- Separate English and Persian desktop editions.
- Python 3 application with a GTK-based user interface.
- Local SQLite relational database.
- Debian package distribution for compatible Debian-based Linux systems.

**Current release:** [EduAsset 1.4.0](https://github.com/alellatehran/eduasset/releases/tag/v1.4.0-python)

## Deployment fit

The current product is a local Linux desktop application using SQLite. It can be evaluated by a department, school or team in a controlled, non-production environment.

It is not currently offered as a hosted SaaS platform or a validated multi-site enterprise deployment. PostgreSQL is not connected to the running desktop application. Production LDAP/Active Directory, production API/TLS hosting, ServiceNow or other live external integrations, mobile/offline operation and multi-tenant services are not validated features of this release.

Organizations should test installation, role permissions, approval workflows, exports, backup and restore in their own environment before operational rollout. Independent production certification is not claimed.

## Evaluation approach

1. Select one department, site or equipment category for a limited assessment.
2. Prepare representative sample records without confidential personal or institutional data.
3. Install the appropriate language edition on a compatible Debian-based Linux computer.
4. Test the equipment, inventory, maintenance, procurement and transfer workflows relevant to the organization.
5. Validate user roles, reporting, export, backup and restore.
6. Document gaps and required integrations before considering operational deployment.

## Licensing and commercial enquiries

EduAsset is proprietary software. Downloading the application does not grant a right to modify, redistribute or use it commercially.

Evaluation access may be provided under a separate written evaluation grant. Ongoing production use requires a separate written commercial license defining the licensed organization, license metric, term, fees, upgrades and any support entitlement.

The published EULA is a draft framework and must be reviewed and completed for the relevant jurisdiction before it is used as a binding agreement. No specific price, service-level commitment, customization or support package is implied by the downloadable installer.

## Contact

For evaluation enquiries, product questions, bug reports or feature requests, use the [EduAsset GitHub repository](https://github.com/alellatehran/eduasset) or [open an issue](https://github.com/alellatehran/eduasset/issues).

Please do not include credentials, personal information or confidential institutional records in public issues.
