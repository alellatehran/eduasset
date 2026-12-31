<div align="center">

# EduAsset

### Educational Asset & Equipment Management for Linux

**A bilingual desktop application for organizing equipment, inventory, maintenance and procurement workflows in educational organizations.**

[![Latest release](https://img.shields.io/github/v/release/alellatehran/eduasset?display_name=tag)](https://github.com/alellatehran/eduasset/releases/latest)
[![License: Proprietary](https://img.shields.io/badge/license-proprietary-lightgrey)](LICENSE)
[![Platform: Linux](https://img.shields.io/badge/platform-Linux-blue)](docs/INSTALL.md)
[![Languages](https://img.shields.io/badge/languages-English%20%7C%20Persian-green)](#language-editions)

[**Download EduAsset 1.4.0**](https://github.com/alellatehran/eduasset/releases/tag/v1.4.0-python) · [Product overview](docs/SALES-OVERVIEW.md) · [Installation guide](docs/INSTALL.md)

</div>

---

## Bring equipment operations into one workspace

Schools, vocational and technical colleges, universities and training centers manage equipment across classrooms, laboratories, workshops, warehouses and administrative departments. EduAsset provides a focused desktop workspace to record assets and organize the workflows around them.

From equipment registration and stocktaking to maintenance, purchasing requests and transfers, EduAsset helps teams keep operational information together and easier to review.

## Designed for educational organizations

- **Schools and high schools** — track classroom, office and shared equipment.
- **Vocational and technical colleges** — organize workshop, laboratory and training equipment.
- **Universities and institutes** — maintain structured equipment records across departments.
- **Education support teams** — coordinate inventory, maintenance and procurement activities.

## What you can do with EduAsset

| Area | Capabilities |
| --- | --- |
| Asset register | Record equipment, identifiers, locations, assignments, warranty and lifecycle information. |
| Inventory | Manage stock records, inventory-count sessions and reconciliation. |
| Maintenance | Record work orders and maintenance history; organize preventive-service schedules. |
| Procurement | Track purchase requests, multi-stage approval workflows, supplier evaluations and receiving activities. |
| Transfers and custody | Manage equipment movement and assignment workflows. |
| Asset lifecycle | Record lifecycle costs and review warranty and equipment-shortage indicators. |
| Labels and records | Generate QR labels in batches and export operational information. |
| Oversight | Review activity records, reports and operational data. |
| Access control | Use role-aware access and account-security controls available in the desktop edition. |

The exact capabilities available depend on the installed release and local configuration. See the [release notes](docs/RELEASE-NOTES.md).

## Language editions

EduAsset is distributed as two separate desktop editions:

- **English edition** — English user interface.
- **Persian edition** — Persian user interface.

Choose the edition that best fits the people who will use the application.

## Download — version 1.4.0

**English edition**

[Download eduasset-en_1.4.0-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.4.0-python/eduasset-en_1.4.0-1_all.deb)

```bash
sudo apt install ./eduasset-en_1.4.0-1_all.deb
```

**Persian edition**

[Download eduasset-fa_1.4.0-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.4.0-python/eduasset-fa_1.4.0-1_all.deb)

```bash
sudo apt install ./eduasset-fa_1.4.0-1_all.deb
```

[Download SHA256SUMS](https://github.com/alellatehran/eduasset/releases/download/v1.4.0-python/SHA256SUMS) · [All release details](https://github.com/alellatehran/eduasset/releases/tag/v1.4.0-python)

Install the downloaded package on a compatible Debian-based Linux distribution using APT. APT can resolve package dependencies. See the [installation guide](docs/INSTALL.md) before deployment.

## Technology

- **Python 3** desktop application
- **GTK** user interface
- **SQLite** local relational database
- **Debian packages** for distribution on compatible Linux systems

## Deployment scope and transparency

The published 1.4.0 edition is a **local Linux desktop application using SQLite**. It is suitable for technical evaluation and controlled workflows on a desktop installation.

It should not be mistaken for a hosted SaaS service or a fully deployed enterprise-wide platform. PostgreSQL is not connected to the running desktop application. A live organizational LDAP/Active Directory deployment, production API/TLS environment, ServiceNow integration, mobile/offline operation and multi-tenant operation are not included as validated production services in this release.

Before operational use, an organization should test the application on its own supported Linux systems, validate role permissions and approval workflows, and establish and test its own backup and restore procedures. Independent production certification is not claimed.

Read the [deployment status and known limitations](docs/DEPLOYMENT-STATUS.md).

## Evaluation and licensing

EduAsset is **proprietary software**. Public access to this repository and its release downloads does not grant permission to modify, redistribute or use the software commercially.

Evaluation use may be authorized under a separate written evaluation grant. Ongoing production use requires a separate written commercial license. The scope, license metric, term, fees, upgrades and support arrangements must be defined in writing.

See [LICENSE](LICENSE), [EULA draft](EULA.md) and the [licensing overview](docs/LICENSING.md). The EULA is a draft framework and requires jurisdiction-specific legal review before being used as a binding agreement.

## Documentation

- [Product overview for educational organizations](docs/SALES-OVERVIEW.md)
- [Features and workflows](docs/FEATURES.md)
- [Installation guide](docs/INSTALL.md)
- [Deployment status and known limitations](docs/DEPLOYMENT-STATUS.md)
- [Release notes](docs/RELEASE-NOTES.md)
- [Licensing overview](docs/LICENSING.md)
- [Partner program](docs/PARTNER-PROGRAM.md)

## Feedback, evaluation and collaboration

For product questions, evaluation enquiries, bug reports or feature requests, please [open a GitHub issue](https://github.com/alellatehran/eduasset/issues).

Organizations interested in evaluating EduAsset are encouraged to begin with a limited, non-production assessment using sample or non-sensitive records. Please do not post passwords, personal information or confidential institutional data in public issues.

<div align="center">

**Explore the project:** [GitHub repository](https://github.com/alellatehran/eduasset) · [Latest release](https://github.com/alellatehran/eduasset/releases/latest)

</div>
