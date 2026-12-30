# Release Notes — 1.3.28-1

## Package

- English: `eduasset-en_1.3.28-1_all.deb`
- Persian: `eduasset-fa_1.3.28-1_all.deb`

## Application scope

This release line focuses on educational asset and equipment management, including:

- Asset register and equipment lifecycle information.
- Inventory and reconciliation workflows.
- Maintenance records, work orders and preventive servicing.
- Procurement requests, approvals, quotations, purchase orders and goods receipts.
- Equipment transfer and custody workflows.
- Reporting, exports and local data backup.

## Verification notes

Earlier English-edition release checks documented Python unit tests, JavaScript syntax checks, SQLite integrity checks and isolated procurement workflow tests. These results are not a substitute for a fresh clean-install and user-acceptance test of the exact 1.3.28-1 package.

## Known limitations

- The desktop application currently uses SQLite; PostgreSQL is not an active backend.
- LDAP/Active Directory and enterprise multi-site deployment require organization-specific configuration and validation.
- Production TLS and external service integrations require deployment work.
- Independent clean-install and full user-acceptance testing remain pending.


## Working-tree follow-up — 2026-12-31

The English edition received additional consistency fixes after the 1.3.28-1 package notes were prepared:

- Aligned asset operational-status and physical-condition filters with the English values used by the application.
- Corrected English status handling for preventive maintenance and several equipment-operation workflows.
- Normalized remaining Jalali-formatted sample dates in the English UI-state snapshot to ISO Gregorian dates.
- Rechecked JavaScript syntax, SQLite integrity and the installed `Under Repair` asset filter.

These changes are recorded as working-tree follow-up, not as a claim that a new `.deb` package has already been built. A new package and clean-install verification are still required before issuing a new binary release.
