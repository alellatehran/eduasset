# EduAsset English — Release Acceptance Checklist

Build under review: **1.3.25-python / Debian package 1.3.25-1**. Automated checks are not a substitute for an onsite pilot. Record tester, date, operating system, evidence, and result for each manual test.

## Automated release gates

| Gate | Check | Result |
|---|---|---|
| AG-01 | Python unit/integration suite | 68 tests pass (including installer, Debian launcher, and role-matrix regression tests) |
| AG-02 | Python compilation | Pass |
| AG-03 | Six inline JavaScript blocks | `node --check` pass |
| AG-04 | Installer/uninstaller shell syntax | `bash -n` pass |
| AG-05 | Debian package metadata and extraction | Pass; package architecture `all` |
| AG-06 | Debian launcher first-run profile | Pass in isolated temporary HOME |
| AG-07 | Debian launcher upgrade data preservation | Pass in isolated temporary HOME |
| AG-08 | SQLite integrity in packaged demo profile | Pass; 0 user accounts and 20 sample assets |
| AG-09 | Debian desktop launcher metadata | Pass with `desktop-file-validate` |
| AG-10 | Package checksum | SHA-256 generated and verified |

## Manual acceptance — still required

| ID | Test | Acceptance criterion | Status |
|---|---|---|---|
| AT-01 | Clean installation on another Mint/Ubuntu workstation | Install via APT, launch from menu, no blocking error | Pending |
| AT-02 | First sign-in and password change | Create the first System Administrator; then create and verify role-specific accounts | Pending |
| AT-03 | Admin workflow | Create/edit/archive an asset; duplicate code rejected | Pending |
| AT-04 | Manager workflow | Approve/reject another user's purchase request; cannot approve own request | Pending |
| AT-05 | Storekeeper workflow | Inventory and parts work; asset master edits and procurement actions blocked | Pending |
| AT-06 | Procurement workflow | Create request, quotes, order, and goods receipt | Pending |
| AT-07 | Maintenance workflow | Work orders, preventive schedule, costs and parts work; master asset edit blocked | Pending |
| AT-08 | Audit attribution | Username and timestamp recorded for sign-in and sensitive operations | Automated event tests pass; manual review pending |
| AT-09 | Backup/restore | Restore database and external documents to a clean test profile | Isolated bundle/restore tests pass; GUI restore pending |
| AT-10 | Attachments | Allowed files reopen; disallowed files and oversized files rejected | Automated validation exists; manual GUI test pending |
| AT-11 | Exports | CSV/XLSX/PDF open and contain correct English labels/USD | Automated export tests pass; manual review pending |
| AT-12 | Upgrade | Upgrade package preserves each user's records and documents | Isolated launcher upgrade test passes; real package upgrade pending |
| AT-13 | Multi-user Linux host | Separate Linux accounts have separate databases and documents | Code path supports per-user profiles; manual test pending |
| AT-14 | Restore after interrupted update | Backup remains recoverable and app starts after recovery | Pending |

## Security and operational caveats

- The application uses SQLite in each Linux user's profile. PostgreSQL is not connected; multi-center central administration is not included in this release.
- LDAP/Active Directory adapter code is not connected to desktop sign-in.
- Captured signature images are not certificate-backed digital signatures.
- The release database contains no pre-created user accounts or shared demonstration credentials. The initial System Administrator is created by the organization during first-run setup.
- A separate workstation, a real school pilot, and manual role-by-role UI acceptance have not yet been completed.
- No independent third-party penetration test or software supply-chain audit has been completed.
- User-entered free text is not automatically machine-translated.
- This checklist is not a statement of formal tender acceptance or certification.
