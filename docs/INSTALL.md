# Installation Guide

## Supported package format

EduAsset is distributed as a Debian package (`.deb`) for compatible Debian-based Linux distributions, including Ubuntu and Linux Mint.

## English edition

1. Download `eduasset-en_1.3.28-1_all.deb` from the project's Releases page.
2. Open a terminal in the download directory.
3. Install the package:

   ```bash
   sudo apt install ./eduasset-en_1.3.28-1_all.deb
   ```

4. Start **EduAsset English** from the applications menu.

APT resolves package dependencies. An administrator password may be requested by the operating system.

## Persian edition

The Persian package is named `eduasset-fa_1.3.28-1_all.deb`. Install it with:

```bash
sudo apt install ./eduasset-fa_1.3.28-1_all.deb
```

## Data and backups

Application data is stored separately for each Linux user under that user's local data directory. Back up the application data directory before upgrades, migrations or major maintenance.

## Before organizational rollout

- Test installation on a clean, supported Linux computer.
- Verify the required desktop dependencies and printing/export behavior.
- Create and test a backup and restore procedure.
- Validate user roles and approval workflows with representative organizational accounts.
- Do not connect production identity services or expose APIs until the organization's TLS, access-control and operational requirements have been configured and tested.
