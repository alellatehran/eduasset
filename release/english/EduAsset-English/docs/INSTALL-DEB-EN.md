# Install EduAsset from a Debian package

Supported target: Debian/Ubuntu/Linux Mint on amd64 or arm64, provided the configured repositories supply the declared GTK/WebKit dependencies.

1. Download the matching `eduasset_<version>_1_<architecture>.deb` file.
2. Install it with `sudo apt install ./eduasset_<version>_1_<architecture>.deb` so APT can resolve dependencies.
3. Open **EduAsset** from the applications menu.

The Debian package installs shared application code in `/opt/eduasset` and the launcher in `/usr/bin/eduasset`. On first launch, each Linux user receives a private working copy and database in `~/.local/share/eduasset`. Different Linux accounts therefore do not share the same SQLite database. User profile and data directories are created with owner-only permissions (0700), and the SQLite database file is restricted to the owner (0600). Subsequent package upgrades refresh application code but preserve each user's database, backups, and reports.

To remove the package while preserving all user data, run `sudo apt remove eduasset`. To also delete all per-user records, first back up the data and then remove `~/.local/share/eduasset` from each affected Linux account. `apt purge` does not delete user-home data.

The package depends on GTK 3 and WebKit2GTK 4.1 packages from the operating system repositories. Use APT rather than `dpkg -i` so dependencies are installed automatically.
