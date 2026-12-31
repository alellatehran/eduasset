## 1.4.0-python — Session security and operational workflow improvements (2026-12-31)
- Added self-service password changes with current-password verification and audit logging.
- Invalidated sessions when an account is disabled or its role changes; added automatic desktop session closure after 15 minutes of inactivity.
- Extended purchase-request approval workflows to up to three stages and cancel remaining stages after rejection.
- Added permission-controlled supplier evaluations with four scored criteria and evaluation history.
- Added expired/near-expiry warranty alerts, unit equipment-shortage indicators, and asset lifecycle-cost entry.
- Added batch QR-label generation and PDF output for selected assets.
- Expanded regression coverage for security, backup/restore, procurement approvals, supplier evaluation, and QR labels; Persian and English automated suites pass.

## 1.3.25-python — Linux installation and upgrade safety (2026-12-30)
- Added a user-level Linux installer that creates an applications-menu launcher and installs an EduAsset icon.
- Added safe upgrade behavior that preserves the existing database, backups, and reports.
- Added a non-destructive uninstall mode and an explicitly confirmed purge mode.
- Added English installation documentation and automated install/upgrade/uninstall regression coverage.

## 1.3.24-python — English risk localization and receipt integrity (2026-12-30)
- Expanded dynamic English translations for maintenance-risk indicators and empty states.
- Restricted receipt signature-image loading to the protected signature directory.
- Added SHA-256 signature-image digest to generated receipts and clarified the non-certificate nature of captured signatures.
- Added receipt security regression tests, a Linux dependency installer, and Persian/English user guides.

## 1.3.22-python — English data and document localization (2026-12-30)
- Translated known demo asset names, categories, locations, assignees, and operational states in English exports.
- Added USD currency formatting to English Excel and PDF asset registers.
- Localized borrower, asset, condition, and purpose values in English loan receipts.
- Improved English labels for file chooser and restore confirmation dialogs.
- Added regression tests for English export data and receipt localization.

## 1.3.21-python — English output localization (2026-12-30)
- Added native English XLSX asset-register and summary exports, including left-to-right layout and USD labels.
- Added a native English PDF asset-register export with English headings, columns, and page footer.
- Added English equipment handover/loan receipt output.
- Localized key desktop host notifications for the independent English edition.
- Kept stored asset/user content and internal database status values unchanged; only presentation labels are localized.

## 1.3.20-python — 2026-12-30
- Hardened the optional LDAP adapter: LDAPS only, standard port 636, certificate validation, endpoint validation, and RFC 4515 filter-value escaping.
- Added automated LDAP security tests for cleartext LDAP rejection, endpoint restrictions, and filter injection escaping.
- PostgreSQL remains a documented future migration target; no live PostgreSQL connection or production LDAP directory was available for acceptance testing.

## 1.3.19-python — English UI localization and API rate-limit hardening (2026-12-30)
- Expanded English phrase coverage across dashboard, navigation, equipment, inventory, loans, inspections, maintenance, procurement, reports, and user administration.
- Added regression checks for key English navigation and workflow translations.
- Added periodic cleanup of stale per-client API rate-limit buckets to prevent unbounded memory growth under many distinct source addresses.
- Added rate-limit behavior and stale-bucket cleanup tests.

## 1.3.18-python — Native USD currency and release validation (2026-12-30)
- Added an idempotent startup migration for legacy English installations, including cached WebView state, so the first upgraded launch does not show stale IRR amounts as USD.
- Preserved cents across the English SQLite/WebView bridge for asset prices, repair costs, and lifecycle costs; the English database now stores USD amounts directly.
- Updated release documentation to describe independent native currencies (Persian IRR, English USD) with no exchange-rate control.
- Removed the exchange-rate setting and all runtime currency conversion from the English edition.
- English financial values are stored, entered, exported, and displayed natively in USD; the Persian edition remains natively in IRR.
- Migrated the existing English database monetary columns once to USD, with a pre-migration backup and an idempotent migration marker.
- Added regression tests to ensure no exchange-rate controls remain and English amounts stay native USD.

## 1.3.17-python — English/Persian parity and USD display (2026-12-30)
- Corrected the work-order action label to “Convert to Repair” so the English action matches its actual operation.
- Added automated currency-conversion and localization regression tests for USD entry/display, procurement budgets/quotes, asset and repair costs, depreciation inputs, and dashboard/view parity.
- Expanded English coverage for procurement, spare-parts, depreciation, and maintenance labels; confirmed the four-digit budget-year validation pattern.
- Expanded English translations for the sample asset register, maintenance history, work orders, statuses, technicians, and locations.
- Fixed missing separators in role-action permission rules that could interrupt post-login page rendering.
- Fixed the post-login initialization path so the active dashboard is rendered after authentication rather than leaving its charts and data panels in their initial empty state.
- Restored dashboard category-value and physical-condition charts with offline SVG rendering; report status chart no longer depends on a remote chart library.
- Matched the English dashboard and report visualizations to the Persian edition.
- English financial displays and entry fields use USD; underlying records remain stored in IRR and entered USD values are converted back to IRR.
- Added an administrator-editable IRR-per-USD rate in Reports & Backup. Initial rate: 2,931,000 IRR/USD (Tehran open-market sell quote, 30 Dec 2026); update it when the applicable rate changes.
- Applied USD formatting to asset values, maintenance costs, procurement budgets/quotes/orders, depreciation, lifecycle costs, and financial exports.
- Kept usernames and stored database records unchanged.


## 1.3.16-python — English edition maintenance (2026-12-30)
- Hardened webhook targets: HTTPS only, public DNS/IP validation, fail-closed DNS errors, and redirects disabled.
- Added regression tests for loopback, private, link-local, mixed DNS, credentials, nonstandard ports, and DNS failure.
- Replaced database-only manual and automatic backups with verified ZIP bundles containing SQLite plus external attachment/document stores.
- Restore accepts new full ZIP backups and remains backward-compatible with legacy standalone SQLite backups.
- Restore validates archive paths against traversal and preserves pre-restore database and document-store copies.
- Added backup/restore bundle regression tests.

## 1.3.23-python — Dynamic English report localization
- Translated dynamic report summary labels and operational alert fragments that remained Persian after live GUI inspection.
- Added English phrase coverage for inventory summary and custom report count text.
- Added regression coverage for these dynamically generated report strings.
