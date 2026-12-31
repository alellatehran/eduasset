# Install, upgrade, and uninstall EduAsset (Linux)

## Requirements
Supported desktop target: Linux Mint / Ubuntu / Debian with GTK 3 and WebKit2GTK 4.1. Install system dependencies first with `./install-english.sh`. The installation helper uses the OS package manager and may ask for administrator approval.

## Install
Extract the release archive, open a terminal in the extracted `EduAsset-English` folder, and run:

```bash
./install-english.sh
./install.sh
```

The application is installed to `~/.local/share/eduasset` by default and a launcher is added to the desktop applications menu. You can override the destination with `EDUASSET_INSTALL_DIR=/custom/path ./install.sh`.

## Upgrade
Run the new release's `install.sh` again. The installer replaces application files but preserves the existing `data`, `backups`, and `reports` directories. Always make an external backup before upgrading a production database.

## Uninstall
Run `./uninstall.sh` to remove the applications-menu shortcut while retaining the program files and all user data. To permanently erase the installed application and its local database/backups, run `./uninstall.sh --purge` and type `DELETE` at the confirmation prompt. This deletion cannot be undone.

## Data location
The default local database is stored under `~/.local/share/eduasset/data`. Keep the full installation directory when retaining records. Store independent backups on another disk or managed backup destination.
