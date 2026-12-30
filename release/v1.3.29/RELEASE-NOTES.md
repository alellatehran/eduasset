# EduAsset 1.3.29 — Linux desktop

Release date: 2026-12-31

## Downloads
- English: [eduasset-en_1.3.29-1_all.deb](./eduasset-en_1.3.29-1_all.deb)
- Persian: [eduasset-fa_1.3.29-1_all.deb](./eduasset-fa_1.3.29-1_all.deb)
- Checksums: [SHA256SUMS](./SHA256SUMS)

## Updates
- Improved English asset status and physical-condition filters.
- Corrected preventive-maintenance status transitions and overdue calculations.
- Standardized custody, reservation and inspection status handling.
- Improved asset risk-analysis calculations and labels.
- Normalized remaining sample dates in the English edition.

## Verification
- Persian automated tests: 46 passed.
- English automated tests: 72 passed.
- Both Debian packages built and extracted-launcher smoke-tested.
- Python compilation and JavaScript syntax checks passed.
- Package contents exclude local databases and backup files. Each user gets a separate local data directory.

## Installation
English: `sudo apt install ./eduasset-en_1.3.29-1_all.deb`

Persian: `sudo apt install ./eduasset-fa_1.3.29-1_all.deb`

The desktop application uses SQLite by default. PostgreSQL, LDAP/Active Directory and external integrations require separate deployment configuration and acceptance testing. Validate backup/restore, roles and workflows before production use.