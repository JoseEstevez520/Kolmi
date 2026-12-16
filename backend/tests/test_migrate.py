"""The migration runner, over a fake database: what runs, what is recorded, and what refuses to run."""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Sequence

import pytest

from app import migrate
from app.migrate import Migration, NeedsBaseline


class FakeDatabase:
    """A Postgres stand-in: a set of tables, the ledger, and the SQL that ran, in order."""

    def __init__(self, tables: set[str] | None = None, ledger: set[str] | None = None, fail_on: str | None = None) -> None:
        self.tables = set(tables or ())
        self.ledger: set[str] | None = None if ledger is None else set(ledger)
        self.fail_on = fail_on
        self.ran: list[str] = []
        self.locks = 0

    def ledger_exists(self) -> bool:
        return self.ledger is not None

    def has_table(self, name: str) -> bool:
        return name in self.tables

    def recorded(self) -> set[str]:
        assert self.ledger is not None
        return set(self.ledger)

    def apply(self, sql: str | None, records: Sequence[Migration]) -> None:
        # One transaction: the SQL and the records land together or not at all.
        snapshot = None if self.ledger is None else set(self.ledger)
        try:
            if sql is not None:
                if self.fail_on and self.fail_on in sql:
                    raise RuntimeError("syntax error")
                self.ran.append(sql)
            self.ledger = (self.ledger or set()) | {m.version for m in records}
        except Exception:
            self.ledger = snapshot
            raise

    def record(self, records: Sequence[Migration]) -> None:
        self.apply(None, records)

    def close(self) -> None:
        pass

    @contextmanager
    def locked(self):
        self.locks += 1
        yield


@pytest.fixture
def supabase(tmp_path: Path) -> Path:
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "20261001120000_first.sql").write_text("create table one();\n")
    (folder / "20261002120000_second.sql").write_text("create table two();\n")
    (folder / "20261003120000_third.sql").write_text("alter table one add constraint x check (true);\n")
    (tmp_path / "schema.sql").write_text("-- the whole schema, every migration in it\ncreate table one();\n")
    return tmp_path


def test_migration_files_are_read_in_order_and_named_by_timestamp(supabase):
    files = migrate.migration_files(supabase)

    assert [(m.version, m.name) for m in files] == [
        ("20261001120000", "first"),
        ("20261002120000", "second"),
        ("20261003120000", "third"),
    ]


def test_a_file_with_another_name_is_refused(supabase):
    (supabase / "migrations" / "notes.sql").write_text("select 1;")

    with pytest.raises(ValueError, match="notes.sql"):
        migrate.migration_files(supabase)


def test_a_missing_or_empty_migrations_folder_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        migrate.migration_files(tmp_path)
    (tmp_path / "migrations").mkdir()
    with pytest.raises(ValueError, match="no migrations"):
        migrate.migration_files(tmp_path)


def test_a_new_database_starts_from_schema_and_records_every_migration(supabase):
    db = FakeDatabase()

    applied = migrate.migrate(db, supabase)

    assert db.ran == [(supabase / "schema.sql").read_text()]
    assert db.recorded() == {"20261001120000", "20261002120000", "20261003120000"}
    assert len(applied) == 3 and db.locks == 1


def test_an_instance_set_up_before_the_runner_is_refused_and_nothing_runs(supabase):
    db = FakeDatabase(tables={"profiles"})

    with pytest.raises(NeedsBaseline, match="baseline"):
        migrate.migrate(db, supabase)

    assert db.ran == [] and db.ledger is None


def test_baseline_records_everything_and_runs_no_sql(supabase):
    db = FakeDatabase(tables={"profiles"})

    migrate.baseline(db, supabase)

    assert db.ran == [] and db.recorded() == {"20261001120000", "20261002120000", "20261003120000"}


def test_baseline_refuses_when_the_ledger_already_exists(supabase):
    db = FakeDatabase(tables={"profiles"}, ledger=set())

    with pytest.raises(RuntimeError):
        migrate.baseline(db, supabase)


def test_after_baseline_only_the_new_migration_runs(supabase):
    db = FakeDatabase(tables={"profiles"})
    migrate.baseline(db, supabase)
    (supabase / "migrations" / "20261004120000_fourth.sql").write_text("create table four();")

    applied = migrate.migrate(db, supabase)

    assert [m.name for m in applied] == ["fourth"]
    assert db.ran == ["create table four();"]


def test_pending_migrations_run_in_order_and_are_recorded_one_by_one(supabase):
    db = FakeDatabase(tables={"profiles"}, ledger={"20261001120000"})

    applied = migrate.migrate(db, supabase)

    assert [m.name for m in applied] == ["second", "third"]
    assert db.ran == ["create table two();\n", "alter table one add constraint x check (true);\n"]
    assert db.recorded() == {"20261001120000", "20261002120000", "20261003120000"}


def test_a_failing_migration_stops_the_run_and_is_not_recorded(supabase):
    db = FakeDatabase(tables={"profiles"}, ledger={"20261001120000"}, fail_on="two")

    with pytest.raises(RuntimeError):
        migrate.migrate(db, supabase)

    assert db.recorded() == {"20261001120000"}


def test_status_says_what_is_applied_and_what_is_pending(supabase):
    db = FakeDatabase(tables={"profiles"}, ledger={"20261001120000"})

    current = migrate.status(db, migrate.migration_files(supabase))

    assert current.ledger is True
    assert current.applied == ["20261001120000"]
    assert [m.name for m in current.pending] == ["second", "third"]


def test_status_without_a_ledger_has_nothing_applied(supabase):
    current = migrate.status(FakeDatabase(tables={"profiles"}), migrate.migration_files(supabase))

    assert current.ledger is False and current.applied == []
    assert len(current.pending) == 3


def test_the_real_migrations_are_all_named_and_unique():
    files = migrate.migration_files(migrate.default_supabase_dir())

    assert files and len({m.version for m in files}) == len(files)
    assert "setup_token_admin" in {m.name for m in files}
