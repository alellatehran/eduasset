# EduAsset — Educational Asset & Equipment Management

**EduAsset is a bilingual Linux desktop application for organizing equipment and institutional assets in schools, vocational and technical colleges, universities, and other educational organizations.**

It brings equipment records, inventory activities, maintenance, procurement and equipment transfers into one desktop workspace.

[![Latest release](https://img.shields.io/github/v/release/alellatehran/eduasset?display_name=tag)](https://github.com/alellatehran/eduasset/releases/latest)

## Download EduAsset 1.3.29

The latest published release provides separate Persian and English Debian packages. EduAsset is proprietary software; downloading a package does not grant permission to modify or redistribute the software. See [LICENSE](LICENSE), [EULA](EULA.md) and the [licensing overview](docs/LICENSING.md).

| Edition | Download |
| --- | --- |
| English | [eduasset-en_1.3.29-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/eduasset-en_1.3.29-1_all.deb) |
| فارسی | [eduasset-fa_1.3.29-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/eduasset-fa_1.3.29-1_all.deb) |
| Checksums | [SHA256SUMS](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/SHA256SUMS) |

See the [full release page](https://github.com/alellatehran/eduasset/releases/tag/v1.3.29) for release details and all downloads.

## Key capabilities

- **Asset register:** equipment records, identifiers, locations, assignments, warranty and lifecycle information.
- **Inventory management:** stock records, inventory-count sessions and reconciliation.
- **Maintenance:** work orders, maintenance history and preventive-service scheduling.
- **Procurement:** purchase requests, approval stages, quotations, purchase orders and goods-receipt workflows.
- **Transfers and custody:** requests and approval workflows for moving or assigning equipment.
- **Reporting and audit:** operational reports, CSV exports and activity records.
- **Persian and English:** separate localized editions.
- **Linux desktop:** Debian packages for compatible Debian-based distributions.

## Installation

On Debian, Ubuntu or Linux Mint, download the package for your language, open a terminal in the download directory, and run the matching command:

**English**
```bash
sudo apt install ./eduasset-en_1.3.29-1_all.deb
```

**Persian**
```bash
sudo apt install ./eduasset-fa_1.3.29-1_all.deb
```

Launch the corresponding EduAsset edition from your applications menu. See the [installation guide](docs/INSTALL.md) for additional notes.

## Technology

- Python 3 desktop application
- GTK-based user interface
- SQLite local relational database

## Deployment status and limitations

The current desktop edition uses a local SQLite database. PostgreSQL schema and migration preparation exist, but PostgreSQL is **not yet connected to the running desktop application**. LDAP/Active Directory adapters and enterprise API security components have been prepared, but a live organization-specific directory, production TLS configuration and external service integrations have not been commissioned.

A separate-computer clean-install and full user-acceptance cycle remain necessary before describing this build as production-certified. EduAsset should be evaluated in a test environment before operational rollout. See [Deployment status](docs/DEPLOYMENT-STATUS.md).

## Documentation

- [Product overview for educational organizations](docs/SALES-OVERVIEW.md)
- [Partner program (English)](docs/PARTNER-PROGRAM.md)
- [برنامه همکاری (فارسی)](docs/PARTNER-PROGRAM-fa.md)
- [Launch announcement and outreach materials](docs/LAUNCH-ANNOUNCEMENT.md)
- [Software directory submission profile](docs/DIRECTORY-LISTING.md)
- [Features and workflows](docs/FEATURES.md)
- [Installation guide](docs/INSTALL.md)
- [Deployment status and known limitations](docs/DEPLOYMENT-STATUS.md)
- [Release notes](docs/RELEASE-NOTES.md)

## Licensing

EduAsset follows a **proprietary licensing model** with two intended paths:

- **Evaluation:** limited internal testing under a written evaluation grant. The grant defines the evaluation period, scope and limits; do not assume every published build enforces a countdown automatically.
- **Commercial:** ongoing production use requires a separate written commercial license defining the organization, license metric, term, fees, upgrades and support.

All rights are reserved except those expressly granted in writing. The source archive has been removed from the public v1.3.29 release downloads. This does not guarantee that previously published Git objects, forks, or cached copies have been erased. The repository history has not been rewritten.

## Feedback and collaboration

For evaluation enquiries, bug reports or feature requests, please [open an issue](https://github.com/alellatehran/eduasset/issues). Do not include passwords, private records or sensitive institutional data in public issues.

If EduAsset may be useful to your educational organization, start with a non-production evaluation and review the documented limitations before making a purchasing decision. You can share the [project page](https://github.com/alellatehran/eduasset) or the [latest release](https://github.com/alellatehran/eduasset/releases/latest).
