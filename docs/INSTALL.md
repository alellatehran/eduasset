# Installation Guide

## Current release

Download the latest published packages from the [EduAsset 1.4.0 release page](https://github.com/alellatehran/eduasset/releases/tag/v1.4.0-python).

EduAsset is distributed as Debian packages (.deb) for compatible Debian-based Linux distributions, including Ubuntu and Linux Mint.

## English edition

1. Download [eduasset-en_1.4.0-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.4.0-python/eduasset-en_1.4.0-1_all.deb).
2. Open a terminal in the download directory.
3. Install the package:

   ```bash
   sudo apt install ./eduasset-en_1.4.0-1_all.deb
   ```

4. Start **EduAsset English** from the applications menu.

## Persian edition

1. Download [eduasset-fa_1.4.0-1_all.deb](https://github.com/alellatehran/eduasset/releases/download/v1.4.0-python/eduasset-fa_1.4.0-1_all.deb).
2. Open a terminal in the download directory.
3. Install the package:

   ```bash
   sudo apt install ./eduasset-fa_1.4.0-1_all.deb
   ```

4. Start the Persian edition from the applications menu.

APT resolves package dependencies. Your operating system may request an administrator password.

## Verify the download

Download [SHA256SUMS](https://github.com/alellatehran/eduasset/releases/download/v1.4.0-python/SHA256SUMS) into the same directory as the two package files, then run:

```bash
sha256sum --check SHA256SUMS
```

A successful result reports OK for each file listed in the checksum file.

## Before organizational rollout

- Test installation on a clean computer running a compatible Linux distribution.
- Use sample records for initial evaluation.
- Validate the workflows and user roles required by your organization.
- Establish and test a backup and restore procedure.
- Review the [deployment status and known limitations](DEPLOYMENT-STATUS.md) before relying on EduAsset for operational records.

The current desktop edition uses a local SQLite database. Do not assume that PostgreSQL, production LDAP/Active Directory, hosted API services or external integrations are active simply because related preparation or components may exist.
