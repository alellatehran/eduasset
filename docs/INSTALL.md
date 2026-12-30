# Installation Guide

## Supported package format

EduAsset is distributed as a Debian package (`.deb`) for compatible Debian-based Linux distributions, including Ubuntu and Linux Mint.

Download the latest packages from the [EduAsset v1.3.29 release page](https://github.com/alellatehran/eduasset/releases/tag/v1.3.29).

## English edition

1. Download `eduasset-en_1.3.29-1_all.deb` from the Releases page.
2. Open a terminal in the download directory.
3. Install the package:

   ```bash
   sudo apt install ./eduasset-en_1.3.29-1_all.deb
   ```

4. Start **EduAsset English** from the applications menu.

## Persian edition

1. Download `eduasset-fa_1.3.29-1_all.deb`.
2. Open a terminal in the download directory.
3. Install the package:

   ```bash
   sudo apt install ./eduasset-fa_1.3.29-1_all.deb
   ```

4. Start the Persian edition from the applications menu.

APT resolves package dependencies. An administrator password may be requested by the operating system.

## Verify downloads

The release includes a `SHA256SUMS` file containing SHA-256 checksums for both Debian packages and the Python source archive. After downloading all three files into the same directory structure shown in the checksum file, verify them with:

```bash
sha256sum --check SHA256SUMS
```

For the source archive, preserve its relative `source/` directory when checking the published checksum, or adjust the checksum file path to match your download layout.

## Data and backups

Application data is stored separately for each Linux user under that user's local data directory. Back up the application data directory before upgrades, migrations or major maintenance.

## Before organizational rollout

- Test installation on a clean, supported Linux computer.
- Verify the required desktop dependencies and printing/export behavior.
- Create and test a backup and restore procedure.
- Validate user roles and approval workflows with representative organizational accounts.
- Do not connect production identity services or expose APIs until the organization's TLS, access-control and operational requirements have been configured and tested.
