"""Apply the database migrations, once each, and record them.

    python -m app.migrate            apply what is pending (what `docker compose up` runs first)
    python -m app.migrate status     list what is applied and what is pending
    python -m app.migrate baseline   record every migration as applied, without running any

The migrations are the files in `supabase/migrations/`, in order of their timestamp. They are
recorded in `supabase_migrations.schema_migrations`, the table the Supabase CLI keeps too, so the
two agree about what is applied. The database is reached with `SUPABASE_DB_URL` (the session
pooler URI from the project's Connect dialog).

A brand-new database gets `supabase/schema.sql` (which already holds every migration) and every
migration is recorded as applied. An instance set up before this runner has every migration applied
by hand but nothing recorded, and most migrations are not safe to run twice (`add constraint`,
`create policy`). So for it the runner refuses to run anything until someone checks that and runs
`baseline` once. Each migration runs in its own transaction, under a lock: two runs at once wait.
"""

from __future__ import annotations

import os
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Protocol, Sequence

from .config import get_settings

LEDGER_SCHEMA = "supabase_migrations"
LEDGER_TABLE = "schema_migrations"
LOCK_KEY = "kolmi.migrate"
# A file's name is its timestamp, an underscore and a short name: 20261008120000_first_admin.sql.
NAME = re.compile(r"^(\d{14})_([a-z0-9_]+)\.sql$")


class NeedsBaseline(Exception):
    """An instance set up before the runner: someone must check it and run `baseline` once."""


@dataclass(frozen=True)
class Migration:
    version: str
    name: str
    path: Path

    def sql(self) -> str:
        return self.path.read_text(encoding="utf-8")


def default_supabase_dir() -> Path:
    """`supabase/` at the repo root; in the Docker image, where compose mounts it at /supabase."""
    return Path(os.environ.get("SUPABASE_DIR") or Path(__file__).resolve().parents[2] / "supabase")


def migration_files(supabase_dir: Path) -> list[Migration]:
    """Every migration in `supabase/migrations/`, oldest first. A file with another name is an error:
    it would never be applied, and the next person would not know why."""
    folder = supabase_dir / "migrations"
    if not folder.is_dir():
        raise FileNotFoundError(f"{folder} is missing")
    paths = sorted(folder.glob("*.sql"))
    if not paths:
        raise ValueError(f"{folder} has no migrations")
    found: list[Migration] = []
    for path in paths:
        match = NAME.match(path.name)
        if not match:
            raise ValueError(f"{path.name}: a migration is named <14-digit timestamp>_<name>.sql")
        found.append(Migration(match.group(1), match.group(2), path))
    versions = [m.version for m in found]
    if len(set(versions)) != len(versions):
        raise ValueError("two migrations share a timestamp")
    return found


class Database(Protocol):
    """What the runner needs from Postgres. PostgresDatabase is the real one; tests use a fake."""

    def ledger_exists(self) -> bool: ...

    def has_table(self, name: str) -> bool: ...

    def recorded(self) -> set[str]: ...

    def apply(self, sql: str | None, records: Sequence[Migration]) -> None:
        """Run `sql` (if any) and record `records` as applied, in one transaction."""
        ...

    def record(self, records: Sequence[Migration]) -> None: ...

    @contextmanager
    def locked(self) -> Iterator[None]: ...


@dataclass(frozen=True)
class Status:
    ledger: bool
    applied: list[str]
    pending: list[Migration]


def status(db: Database, files: list[Migration]) -> Status:
    if not db.ledger_exists():
        # Nothing is recorded yet: for an instance set up before the runner, nothing is known to be applied.
        return Status(False, [], list(files))
    done = db.recorded()
    return Status(True, [m.version for m in files if m.version in done], [m for m in files if m.version not in done])


def migrate(db: Database, supabase_dir: Path) -> list[Migration]:
    """Bring the database up to date. Returns the migrations applied by this run."""
    files = migration_files(supabase_dir)
    with db.locked():
        if not db.ledger_exists():
            if db.has_table("profiles"):
                raise NeedsBaseline(
                    "This database was set up before the migration runner. Check that every file in "
                    "supabase/migrations/ is applied, then run: python -m app.migrate baseline"
                )
            schema = supabase_dir / "schema.sql"
            if not schema.exists():
                raise FileNotFoundError(f"{schema} is missing: a new database starts from it")
            # schema.sql holds every migration already, so all of them are recorded, none run.
            db.apply(schema.read_text(encoding="utf-8"), files)
            return files
        current = status(db, files)
        for migration in current.pending:
            db.apply(migration.sql(), [migration])
        return current.pending


def baseline(db: Database, supabase_dir: Path) -> list[Migration]:
    """Record every migration as applied, for an instance that already has them all. Runs no SQL."""
    files = migration_files(supabase_dir)
    with db.locked():
        if db.ledger_exists():
            raise RuntimeError("The migration ledger already exists: nothing to baseline")
        db.apply(None, files)
    return files


class PostgresDatabase:
    """The real database, over `SUPABASE_DB_URL`. psycopg is imported here, so the rest of the app
    and the tests do not need it."""

    def __init__(self, url: str) -> None:
        import psycopg  # noqa: PLC0415  (only the runner and the doctor's check need it)

        self._conn = psycopg.connect(url, autocommit=True, prepare_threshold=None)

    def close(self) -> None:
        self._conn.close()

    def _scalar(self, sql: str, params: tuple = ()) -> object:
        return self._conn.execute(sql, params).fetchone()[0]

    def ledger_exists(self) -> bool:
        return self.has_table(f"{LEDGER_SCHEMA}.{LEDGER_TABLE}")

    def has_table(self, name: str) -> bool:
        return self._scalar("select to_regclass(%s) is not null", (name if "." in name else f"public.{name}",))

    def recorded(self) -> set[str]:
        rows = self._conn.execute(f"select version from {LEDGER_SCHEMA}.{LEDGER_TABLE}").fetchall()
        return {row[0] for row in rows}

    def _ensure_ledger(self, cursor) -> None:
        cursor.execute(f"create schema if not exists {LEDGER_SCHEMA}")
        cursor.execute(
            f"create table if not exists {LEDGER_SCHEMA}.{LEDGER_TABLE} "
            "(version text primary key, name text, statements text[])"
        )

    def _insert(self, cursor, records: Sequence[Migration]) -> None:
        for m in records:
            cursor.execute(
                f"insert into {LEDGER_SCHEMA}.{LEDGER_TABLE} (version, name) values (%s, %s)",
                (m.version, m.name),
            )

    def apply(self, sql: str | None, records: Sequence[Migration]) -> None:
        with self._conn.transaction():
            with self._conn.cursor() as cursor:
                self._ensure_ledger(cursor)
                if sql:
                    # No parameters, so psycopg sends the whole file: several statements at once.
                    cursor.execute(sql)
                self._insert(cursor, records)

    def record(self, records: Sequence[Migration]) -> None:
        with self._conn.transaction():
            with self._conn.cursor() as cursor:
                self._ensure_ledger(cursor)
                self._insert(cursor, records)

    @contextmanager
    def locked(self) -> Iterator[None]:
        self._scalar("select pg_advisory_lock(hashtext(%s))", (LOCK_KEY,))
        try:
            yield
        finally:
            self._scalar("select pg_advisory_unlock(hashtext(%s))", (LOCK_KEY,))


def _describe(migrations: Sequence[Migration]) -> str:
    return ", ".join(f"{m.version}_{m.name}" for m in migrations) or "none"


def main(argv: list[str]) -> int:
    command = argv[0] if argv else "up"
    # Settings, not os.environ: locally the value is in backend/.env, which only the settings read.
    url = get_settings().supabase_db_url
    if not url:
        print("SUPABASE_DB_URL is not set: the migrations need the database's session pooler URI.", file=sys.stderr)
        return 1
    supabase_dir = default_supabase_dir()
    db = PostgresDatabase(url)
    try:
        if command == "status":
            current = status(db, migration_files(supabase_dir))
            print(f"ledger: {'yes' if current.ledger else 'no (not set up with the runner)'}")
            print(f"applied: {len(current.applied)}, pending: {_describe(current.pending)}")
            return 0 if current.ledger and not current.pending else 1
        if command == "baseline":
            files = baseline(db, supabase_dir)
            print(f"recorded {len(files)} migrations as applied, none run")
            return 0
        if command == "up":
            applied = migrate(db, supabase_dir)
            for m in applied:
                print(f"applied {m.version}_{m.name}")
            print(f"{len(applied)} applied")
            return 0
        print(f"unknown command: {command} (use status, baseline or nothing)", file=sys.stderr)
        return 2
    except NeedsBaseline as error:
        print(str(error), file=sys.stderr)
        return 1
    except Exception as error:  # a migration that fails: say which error, not a traceback
        print(f"Stopped, nothing after it ran: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
