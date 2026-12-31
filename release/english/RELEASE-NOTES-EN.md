# EduAsset English Edition — Release Notes

**Build:** 1.3.15-python (English edition)

## Included
- Asset register, locations, assignments, warranties, and lifecycle fields
- Inventory counting and reconciliation
- Transfer requests and approval workflow
- Maintenance history, work orders, and preventive maintenance
- Procurement requests, staged approvals, budget limits, quotations, purchase orders, and goods receipts
- Purchase document attachments (PDF, JPG, PNG, WEBP, DOCX, XLSX; maximum 12 MB per file)
- Role-based access control, audit trail, reports, and local SQLite storage

## Verification performed
- Automated Python unit tests: 31 passed
- Inline JavaScript syntax validation: passed
- SQLite integrity check: passed
- Demo database content: 5 users and 20 assets
- Archive SHA-256 verification: passed
- Attachment security regression tests: size limit, invalid Base64, extension/signature mismatch, role authorization, sanitized filename, and filesystem permissions passed
- Isolated end-to-end procurement integration: real demo credentials, budget rejection, creator self-approval block, manager/admin approval sequence, quotation, purchase order, PDF attachment, filename sanitization, and private file permissions passed against a temporary database copy; production/demo database unchanged

## Known limitations
- A complete human language review of every screen and generated message is still pending.
- Existing demo names and entered content are not translated.
- PostgreSQL, LDAP/Active Directory, and enterprise multi-site deployment are not active integrations in this package.
- Clean installation on a separate Linux computer and full user-acceptance testing are still pending.
