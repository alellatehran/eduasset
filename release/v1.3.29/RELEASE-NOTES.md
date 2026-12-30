# EduAsset 1.3.29 — Linux desktop

Release date: 2026-12-31

## Downloads
- [English Debian package](https://raw.githubusercontent.com/alellatehran/eduasset/main/release/v1.3.29/eduasset-en_1.3.29-1_all.deb)
- [Persian Debian package](https://raw.githubusercontent.com/alellatehran/eduasset/main/release/v1.3.29/eduasset-fa_1.3.29-1_all.deb)
- [Python source bundle (Persian + English)](https://raw.githubusercontent.com/alellatehran/eduasset/main/release/v1.3.29/EduAsset-1.3.29-python-source.tar.gz)
- [DEB SHA-256 checksums](https://raw.githubusercontent.com/alellatehran/eduasset/main/release/v1.3.29/SHA256SUMS)
- [Source bundle SHA-256](https://raw.githubusercontent.com/alellatehran/eduasset/main/release/v1.3.29/SOURCE-SHA256SUMS)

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
- The source bundle contains Persian and English Python desktop application code, UI, documentation and packaging files; local databases, backups, caches and mobile project files are excluded.

## Installation
Download the required package and install it with:

```bash
sudo apt install ./PACKAGE_NAME.deb
```

The desktop application uses SQLite by default. PostgreSQL, LDAP/Active Directory and external integrations require separate deployment configuration and acceptance testing. Validate backup/restore, roles and workflows before production use.
