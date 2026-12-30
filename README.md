# EduAsset — Educational Asset & Equipment Management

**A bilingual Linux desktop application for managing equipment and institutional assets in schools, vocational and technical colleges, universities, and other educational organizations.**

EduAsset brings asset records, inventory activities, maintenance, procurement and equipment transfers into one desktop workspace.

## Key capabilities

- **Asset register:** equipment records, identifiers, locations, assignments, warranty and lifecycle information.
- **Inventory management:** stock records, inventory-count sessions and reconciliation.
- **Maintenance:** work orders, maintenance history and preventive-service scheduling.
- **Procurement:** purchase requests, approval stages, quotations, purchase orders and goods-receipt workflows.
- **Transfers and custody:** requests and approval workflows for moving or assigning equipment.
- **Reporting and audit:** operational reports, CSV exports and activity records.
- **Persian and English:** separate localized editions.
- **Linux desktop:** Debian package (`.deb`) for compatible Debian/Ubuntu-based distributions.

## Download

Installable packages will be published on the [GitHub Releases page](../../releases). The current build prepared for publication is **1.3.28-1**.

## Installation

After downloading the English package, install it on Debian, Ubuntu or Linux Mint:

```bash
sudo apt install ./eduasset-en_1.3.28-1_all.deb
```

Launch **EduAsset English** from your applications menu.

## Technology

- Python 3 desktop application
- GTK-based user interface
- SQLite local relational database

## Deployment status and limitations

The current desktop edition uses a local SQLite database. PostgreSQL schema and migration preparation exist, but PostgreSQL is **not yet connected to the running desktop application**. LDAP/Active Directory adapters and enterprise API security components have been prepared, but a live organization-specific directory, production TLS configuration and external service integrations have not been commissioned.

A separate-computer clean-install and full user-acceptance cycle remain necessary before describing this build as production-certified. See [Deployment status](docs/DEPLOYMENT-STATUS.md).

## Documentation

- [Features and workflows](docs/FEATURES.md)
- [Installation guide](docs/INSTALL.md)
- [Deployment status and known limitations](docs/DEPLOYMENT-STATUS.md)
- [Release notes](docs/RELEASE-NOTES.md)

## Project

EduAsset is intended for educational organizations that need a practical way to keep equipment information, inventory, maintenance and procurement workflows organized on Linux.

For questions, evaluation feedback or collaboration, open a [GitHub Discussion or Issue](../../issues).
