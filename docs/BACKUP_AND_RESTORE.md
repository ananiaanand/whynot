# Backup and Restore Procedure — The Practice Ledger

Follow this procedure before deploying schema changes or migrating environments (per `AGENT.md` §7 and `PRD.md` §11).

## 1. Portable Application Backup (JSON Fixture)

```powershell
python manage.py backup_ledger --output backups/ledger-backup-YYYY-MM-DD.json
```

Includes `auth.User`, `accounts`, `skills`, `daily_log`, `reflections`, `progress`, `notifications`, and `companion`.

## 2. Database-Native Backup (PostgreSQL / Supabase Postgres)

When `DATABASE_URL` points to PostgreSQL:

```powershell
pg_dump "$env:DATABASE_URL" --format=custom --no-owner --file=backups/ledger-pg-YYYY-MM-DD.dump
```

When running local SQLite (`db.sqlite3`), use SQLite online backup or `backup_ledger` above rather than copying a live journaled file mid-write.

## 3. Restore Verification

Restore into a clean database and verify row counts and tests:

```powershell
python manage.py migrate
python manage.py restore_ledger backups/ledger-backup-YYYY-MM-DD.json --flush
python manage.py check
```

For PostgreSQL `.dump` archives:

```powershell
pg_restore --clean --if-exists --no-owner --dbname="$env:DATABASE_URL" backups/ledger-pg-YYYY-MM-DD.dump
```

## 4. Per-User Export

Users can independently download their full portable JSON or CSV ZIP archive at any time from **Settings** (`/settings/export/json/` and `/settings/export/csv/`).
