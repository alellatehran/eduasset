# EduAsset — Educational Asset & Equipment Management

**EduAsset is a bilingual Linux desktop application for organizing equipment and institutional assets in schools, vocational and technical colleges, universities, and other educational organizations.**

It brings equipment records, inventory activities, maintenance, procurement and equipment transfers into one desktop workspace.

[![Latest release](https://img.shields.io/github/v/release/alellatehran/eduasset?display_name=tag)](https://github.com/alellatehran/eduasset/releases/latest)

## Download EduAsset 1.3.29

The latest published release includes separate Persian and English Debian packages, plus a Python source archive. EduAsset is proprietary software; downloading a public file does not grant permission to use, modify or redistribute the software. See [LICENSE](LICENSE), [EULA](EULA.md) and the [licensing overview](docs/LICENSING.md).

| Edition | Download |
| --- | --- |
| English | [eduasset-en_1.3.29-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/eduasset-en_1.3.29-1_all.deb) |
| فارسی | [eduasset-fa_1.3.29-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/eduasset-fa_1.3.29-1_all.deb) |
| Python source | [EduAsset-1.3.29-python-source.tar.gz](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/EduAsset-1.3.29-python-source.tar.gz) |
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

- [Features and workflows](docs/FEATURES.md)
- [Installation guide](docs/INSTALL.md)
- [Deployment status and known limitations](docs/DEPLOYMENT-STATUS.md)
- [Release notes](docs/RELEASE-NOTES.md)

## Licensing

EduAsset follows a **proprietary licensing model** with two intended paths:

- **Evaluation:** limited internal testing under a written evaluation grant. The grant defines the evaluation period, scope and limits; do not assume every published build enforces a countdown automatically.
- **Commercial:** ongoing production use requires a separate written commercial license defining the organization, license metric, term, fees, upgrades and support.

All rights are reserved except those expressly granted in writing. The current public repository and v1.3.29 release still contain a downloadable Python source archive; the licensing notice does not technically prevent access to files already published. Removal of public source and any Git-history rewrite are separate decisions and have not been performed.

## Feedback and collaboration

For evaluation feedback, bug reports or feature requests, please [open an issue](https://github.com/alellatehran/eduasset/issues).

If EduAsset may be useful to your educational organization, you can share the [project page](https://github.com/alellatehran/eduasset) or the [latest release](https://github.com/alellatehran/eduasset/releases/latest).
