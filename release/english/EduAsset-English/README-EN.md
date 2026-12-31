# EduAsset — English Edition

A separate English-language Linux desktop build of EduAsset. It has an independent SQLite database at `data/eduasset.sqlite`; it does not share the Persian edition's database.

## Launch

From this directory:

```bash
./launch-english.sh
```

## System requirements

- Linux desktop session with GTK 3 and WebKit2GTK 4.1
- Python 3.10 or newer
- PyGObject / GTK bindings for the system Python
- Python packages listed in `python-app/requirements-desktop.txt`

On Debian/Ubuntu-based distributions, install the system GTK/WebKit packages using the distribution's package manager, then install the Python requirements in an isolated environment compatible with the system PyGObject installation. Do not use `sudo pip`.

## Demo account

- Username: `admin`
- Password: `EduAsset@2026`

This is a demonstration credential only. Change it before entering real organizational data or exposing the workstation to other users. Other demo accounts are included in the sample database.

## Data and backups

- SQLite database: `data/eduasset.sqlite`
- Purchase attachments: `data/purchase_documents/`
- Back up the database and the complete `data/` directory together. Purchase attachments are stored outside SQLite.
- The database is independent from the Persian installation. Keep a separate backup before upgrading or replacing this folder.

## Current scope and limitations

- The English interface has phrase-based translation coverage for the main workflows, including the maintenance-risk panel and reviewed desktop notifications. Continue reviewing new dynamic messages as features are added.
- Existing sample names and user-entered content are intentionally preserved and may remain in Persian.
- The English UI includes a phrase-based localization layer. The sample account usernames remain unchanged (`admin`, `modir`, `anbar01`, `kharid01`, `fanavari`); the four sample display names have English display translations. Newly entered Persian content and some uncommon backend validation/audit messages may still appear in Persian.
- PostgreSQL migration scripts are included as design artifacts; this edition currently runs on local SQLite and does not connect to PostgreSQL.
- The optional LDAP/Active Directory adapter now rejects cleartext LDAP and requires certificate-validated LDAPS on port 636. It is not yet wired into the desktop login flow, mapped to local roles, or validated against an organization's directory.
- Handover receipts can embed a captured signature image and its SHA-256 digest. Certificate-based/qualified digital signatures, signed procurement documents, encrypted organizational document storage, and production deployment certification are not included.
- This package is a software release candidate, not a declaration of tender compliance or formal acceptance.

## Verification

Version 1.3.25-python passed 68 automated Python tests, Python compilation, and syntax validation of all six inline JavaScript blocks. English XLSX/PDF report exports and loan-receipt PDFs are localized, including English headings, LTR layout, USD formatting, and translations for known demonstration values. The English API returns English loan status labels and generates English receipts.

Known demonstration values have English mappings. User-entered free text is preserved and is not automatically translated; uncommon dynamic backend messages or audit values may still need language review. Automated tests cover role and backend permission enforcement, procurement workflows, backup/restore, report exports, receipt generation, and signature-path validation. A complete multi-role GUI acceptance test and separate-workstation installation still require organization-side validation.

- Demo login accounts are retained with their original usernames; user display names are rendered in English in the English edition.

### Demo user accounts

| Login username | Display name | Role |
|---|---|---|
| `admin` | System Administrator | System Administrator |
| `modir` | Ali Rezaei | Site Manager |
| `anbar01` | Hossein Karimi | Storekeeper |
| `kharid01` | Mehdi Ahmadi | Procurement Officer |
| `fanavari` | Reza Mohammadi | Maintenance Officer |

The original login usernames are unchanged. Display names are translated/transliterated only in the English interface; the source database retains the original Persian names. Change all demo passwords before production use.

## Desktop installation

- Run `./install-english.sh` to install Linux system dependencies.
- Run `./install.sh` to install EduAsset into `~/.local/share/eduasset` and create an applications-menu shortcut.
- Re-run `install.sh` for upgrades; the existing database, backups, and reports are preserved.
- Run `./uninstall.sh` to remove the shortcut while keeping all data. `./uninstall.sh --purge` permanently deletes the installation and local data after explicit confirmation.
- Full instructions: `docs/INSTALL-EN.md`.

## Installation and user guides

- Run ./install-english.sh on Linux Mint/Ubuntu/Debian to install desktop dependencies.
- English guide: docs/USER-GUIDE-EN.md.
- Persian guide: docs/USER-GUIDE-FA.md.
- Acceptance checklist: docs/ACCEPTANCE-TESTS-EN.md.

## Backup and webhook safety (1.3.16)
- Manual and automatic backups are self-contained ZIP archives containing the SQLite database and available external stores (`attachments`, `purchase_documents`, `signatures`, `receipts`).
- Restore accepts these full archives and legacy standalone SQLite files. Existing database and document stores are preserved before restore.
- Webhook targets must use HTTPS and resolve exclusively to globally routable addresses. Local/private destinations are rejected, DNS failures fail closed, and HTTP redirects are not followed.

## English interface localization
The English interface translates the main navigation, dashboard, equipment, inventory, loans, inspections, maintenance, procurement, reports, and user-management labels. User-entered content is preserved; usernames are never translated.

## Currency model
The Persian edition stores and displays monetary values in IRR. The English edition has an independent USD-native database: amounts are entered, stored, calculated, exported, and displayed directly in USD. No exchange-rate setting or runtime currency conversion is provided. Existing English demo monetary records were migrated once to USD in migration `english_native_usd_v1`; a pre-migration SQLite backup was retained. The English database bridge preserves cents when reading and saving monetary values.

## Debian package (.deb)

- Build the package with `./build-deb.sh` (requires `dpkg-deb` and `rsync`).
- Install with `sudo apt install ./eduasset_1.3.25-1_all.deb` so APT resolves dependencies.
- The package adds an EduAsset applications-menu entry. Shared code is stored under `/opt/eduasset`; each Linux user gets an independent database and document directory under `~/.local/share/eduasset`, with private directory/database permissions.
- Upgrade with the next `.deb` using APT. Remove with `sudo apt remove eduasset`; per-user data is retained.
- See `docs/INSTALL-DEB-EN.md`.
