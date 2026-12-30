# EduAsset — Software Directory Submission Details

Use this document as the source of truth when submitting EduAsset to third-party software directories. Do not claim that a directory has approved or published the listing until its editorial review is complete.

## Product identity

- **Product:** EduAsset
- **Publisher:** Independent software developer
- **Current release:** 1.3.29
- **Product type:** Proprietary Linux desktop application
- **License model:** Commercial; limited evaluation may be granted in writing
- **Supported interface languages:** English and Persian
- **Package format:** Debian package (.deb)
- **Technology:** Python 3, GTK, local SQLite database
- **Project page:** https://github.com/alellatehran/eduasset
- **Release page:** https://github.com/alellatehran/eduasset/releases/tag/v1.3.29
- **Contact / enquiries:** https://github.com/alellatehran/eduasset/issues

## Short description (under 250 characters)

Bilingual Linux desktop software for schools and colleges to manage equipment records, inventory, maintenance, procurement workflows, transfers, reports and audit activity.

## Long description

EduAsset is a bilingual (English and Persian) Linux desktop application for schools, vocational and technical colleges, universities, and other educational organizations. It brings everyday equipment and institutional asset workflows into one desktop workspace. Users can maintain equipment records, locations and assignments; conduct inventory-count sessions and reconcile recorded items; track maintenance work orders and service history; organize purchase requests, quotations, purchase orders and goods receipt; manage equipment transfer and custody workflows; and review operational reports, CSV exports and activity records.

The current release is distributed as Debian packages and uses a local SQLite database. It is intended for evaluation by a single team or site in a controlled, non-production environment. It is not a hosted multi-tenant service or a fully integrated enterprise-wide platform. PostgreSQL is not connected to the running desktop application, and production LDAP/Active Directory, organization-specific TLS/API deployment, ServiceNow integrations and mobile/offline operation are not included in this release. Organizations should validate the documented capabilities and limitations against their own requirements before operational use.

EduAsset is proprietary software. Limited internal evaluation may be authorized in writing; production use requires a separate written commercial license. Pricing, support, customization and service commitments are subject to a separate agreement.

## Feature keywords

- Equipment and asset register
- Inventory counting and reconciliation
- Maintenance work orders and service history
- Procurement and purchase workflows
- Equipment transfers and custody
- Reports, CSV export and audit records

## Suggested categories

- Business / Inventory Management
- Business / Asset Management
- Education / School Administration (if available)

## Platform and requirements

- **Operating system:** Linux
- **Distribution/package family:** Debian-based distributions
- **Installer:** .deb package
- **Database:** Local SQLite
- **Interface languages:** English, Persian
- **Architecture:** The published package is named `all.deb`; verify runtime dependencies and target distribution compatibility before entering specific CPU architecture claims.
- **Portable:** No; installation is required.

## Official downloads

- English: https://github.com/alellatehran/eduasset/releases/download/v1.3.29/eduasset-en_1.3.29-1_all.deb
- Persian: https://github.com/alellatehran/eduasset/releases/download/v1.3.29/eduasset-fa_1.3.29-1_all.deb
- SHA-256 checksums: https://github.com/alellatehran/eduasset/releases/download/v1.3.29/SHA256SUMS

## Submission accuracy checklist

- Do not label EduAsset open source, freeware, SaaS, cloud-hosted, or enterprise-certified.
- Do not claim PostgreSQL runtime support, live LDAP/AD, production API integrations, ServiceNow integration, mobile/offline support, or multi-tenant deployment.
- Do not invent a price, trial duration, support SLA, customer list, certifications, company registration, or physical business address.
- Evaluation access is by written authorization; do not promise an automatically enforced time-limited trial unless the build actually enforces it.
- Link to the official GitHub release for downloads. Do not upload installers to third-party mirrors without explicit authorization.


## Recommended directory targets

### BuildForPeople — primary target

- Submission: https://buildforpeople.dev/submit
- Paid and closed-source tools are explicitly accepted; the directory labels the licence and payment model.
- Listing is free and manually reviewed.
- Sign-in is required with GitHub or an email code.
- **Important eligibility condition:** for a paid closed-source app, the directory asks the maker to provide a free 7-day trial of the full version; it contacts the maker by email to arrange this. Do not submit until the maker explicitly approves providing this evaluation access and a workable delivery method is agreed.
- For EduAsset, describe it as **proprietary / paid**, a **Linux desktop app**, with local SQLite storage. Explain that the current release is a single-site desktop evaluation build and clearly list the enterprise limitations already stated above.
- The repository owner's GitHub avatar can be used if no icon is supplied. The listing form asks for a short tagline, Markdown description, licence, payment model, stage and tags.

### Global Software Index — do not submit unless written permission is obtained

The submission form appears to allow free anonymous software profiles, but its current Terms of Use prohibit commercial/business use and commercial advertising without a separate agreement, and specify a €5,000 contractual penalty per violation. It also grants broad, perpetual rights to submitted contributions. Do not accept those terms or submit EduAsset as a commercial listing without first obtaining written permission and reviewing the agreement.

### DR4 Checker — secondary target

- Submission: https://dr4check.com/submit
- Desktop Linux apps are accepted and listing is free.
- A square logo and real product screenshots are required. Submit only after current screenshots are prepared and checked.



### Appzlr — possible free listing, taxonomy fit to be checked

- Submission: https://appzlr.com/submit
- Linux desktop and paid software are supported; ordinary listing is free and reviewed by a person.
- The app icon is required; screenshots are optional. The official English SVG icon is now published at https://raw.githubusercontent.com/alellatehran/eduasset/main/assets/eduasset-icon.svg
- The form asks for at least three alternatives (three to five recommended). Potential comparisons include Snipe-IT, GLPI and AssetTiger, but the directory's current category list has no dedicated asset-management category. Do not submit under an inaccurate category just to get listed.
- Submission requires signing in with GitHub or Google. A $10 boost is optional and should not be purchased.

