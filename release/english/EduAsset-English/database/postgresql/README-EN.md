# PostgreSQL migration artifacts

The SQL files in this directory describe a prospective PostgreSQL schema for a future multi-user or multi-site deployment. They are not wired into the current English desktop edition.

The current application uses the independent SQLite database at `data/eduasset.sqlite`. Do not point the running desktop edition at PostgreSQL or treat these SQL files as a completed migration. A production migration requires a tested migration runner, data conversion and reconciliation, transaction/rollback strategy, access-control review, backup/restore validation, and deployment testing.
