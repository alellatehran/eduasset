# Release Notes — 1.3.29-1

## Published packages

- English: [eduasset-en_1.3.29-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/eduasset-en_1.3.29-1_all.deb)
- Persian: [eduasset-fa_1.3.29-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/eduasset-fa_1.3.29-1_all.deb)
- Python source: [EduAsset-1.3.29-python-source.tar.gz](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/EduAsset-1.3.29-python-source.tar.gz)
- Checksums: [SHA256SUMS](https://github.com/alellatehran/eduasset/releases/download/v1.3.29/SHA256SUMS)

## Application scope

This release provides Persian and English Linux desktop editions for educational asset and equipment management. The application scope includes:

- Asset register and equipment lifecycle information.
- Inventory and reconciliation workflows.
- Maintenance records, work orders and preventive servicing.
- Procurement requests, approvals, quotations, purchase orders and goods receipts.
- Equipment transfer and custody workflows.
- Reporting, exports and local data backup.

## Platform and data

- Linux desktop
- Debian package format (`.deb`)
- Python 3 and GTK
- Local SQLite database

## Verification and deployment notes

The release assets and their published SHA-256 digests are available on the GitHub release page. A successful download checksum confirms file integrity; it does not replace independent installation and acceptance testing.

A clean installation on a separate computer and full organizational user-acceptance testing remain recommended before operational rollout.

## Known limitations

- The desktop application currently uses SQLite; PostgreSQL is not an active backend.
- LDAP/Active Directory and enterprise multi-site deployment require organization-specific configuration and validation.
- Production TLS and external service integrations require deployment work.
- The software has not been independently certified as production-ready.
