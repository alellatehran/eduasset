# EduAsset English — User Guide

## Install and start
On Linux Mint, Ubuntu, or Debian, run ./install-english.sh and then ./launch-english.sh from the extracted folder. The installer uses the distribution package manager. It does not configure PostgreSQL or LDAP.

## First-time setup and user accounts
The release database contains no user accounts and no shared demonstration password. On first launch, create the initial System Administrator account in the setup screen. That administrator can then create named accounts and assign roles from User Management. Usernames are identifiers and are preserved exactly as entered.

The release database includes 20 sample asset records for evaluation. These are business-data examples, not login accounts; remove or replace them before production use if they do not represent the organization’s inventory.

## Main workflow
1. Add equipment with its asset tag, name, category, location, assignee, purchase date, and useful life.
2. Use Inventory for physical counts and discrepancy review.
3. Record repairs and work orders in Maintenance and Work Orders.
4. Use Procurement to submit multi-item requests, complete approval stages, record quotations, issue purchase orders, and register goods receipts.
5. Export management reports as PDF or XLSX from Reports & Backup.

## Risk indicators
Failure-risk scoring is an explainable heuristic based on recorded repair history, inspections, physical condition, and useful life. It is not machine learning, a guaranteed prediction, or a substitute for technical inspection. Results depend on recorded data quality.

## Signature and handover receipts
The loan workflow can capture a handwritten signature image and generate a PDF handover receipt. The PDF includes a SHA-256 digest of the stored signature image to help detect file changes. This is an image-based acknowledgement, not a certificate-backed or legally qualified digital signature.

## Backup and restore
Use Reports & Backup to create a full ZIP backup containing the SQLite database and supported document stores. Restore validates the archive and database, rejects unsafe archive paths, and creates a safety backup before replacing current data. Store backup files separately from the computer.

## Data, currency, and language
- The English edition uses USD natively and does not perform currency conversion.
- Known demonstration values are mapped to English. User-entered free text is preserved and is not automatically machine-translated.
- The active local database is SQLite at data/eduasset.sqlite.
- PostgreSQL migration files are design artifacts; this edition does not connect to a live PostgreSQL server.
- LDAPS support is an adapter only; it is not connected to desktop login or validated against an organization's directory.

## Production readiness
Before production use, configure unique credentials, secure the host, define backup retention and access controls, and complete organization-specific acceptance testing. This release is not a certification of tender compliance.
