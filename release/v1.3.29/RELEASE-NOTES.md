# EduAsset 1.3.29 — Linux desktop

Release date: 2026-12-31

## Downloads
- Package binaries were built and tested locally. Upload of the `.deb` files and checksum manifest to this repository is pending reconnection to the build computer.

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
After the `.deb` assets are attached to this release, download the required package and install it with `sudo apt install ./PACKAGE_NAME.deb`.

The desktop application uses SQLite by default. PostgreSQL, LDAP/Active Directory and external integrations require separate deployment configuration and acceptance testing. Validate backup/restore, roles and workflows before production use.