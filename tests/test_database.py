"""Tests for the database layer (models, engine, repository)."""

from __future__ import annotations

from core.module_base import ModuleResult
from core.session import Session
from database.engine import get_engine, get_session_factory, init_db
from database.repository import SessionRepository


def _make_sample_session() -> Session:
    session = Session(target="example.com")
    result = ModuleResult(module_name="dns_lookup", target="example.com", success=True)
    result.data["records"] = {"A": ["93.184.216.34"]}
    result.mark_finished()
    session.add_result(result)
    return session


def _repo_for(tmp_path) -> tuple[SessionRepository, object]:
    db_path = tmp_path / "test.db"
    engine = get_engine(f"sqlite:///{db_path}")
    init_db(engine)
    db_session = get_session_factory(engine)()
    return SessionRepository(db_session), db_session


def test_save_and_reload_session(tmp_path):
    repo, db_session = _repo_for(tmp_path)
    try:
        original = _make_sample_session()
        db_id = repo.save(original)
        assert db_id is not None

        reloaded = repo.get_by_uuid(original.session_id)
        assert reloaded is not None
        assert reloaded.target == "example.com"
        assert len(reloaded.results) == 1
        assert reloaded.results[0].data["records"]["A"] == ["93.184.216.34"]
    finally:
        db_session.close()


def test_get_by_uuid_prefix(tmp_path):
    repo, db_session = _repo_for(tmp_path)
    try:
        original = _make_sample_session()
        repo.save(original)

        found = repo.get_by_uuid_prefix(original.session_id[:8])
        assert found is not None
        assert found.session_id == original.session_id
    finally:
        db_session.close()


def test_list_recent(tmp_path):
    repo, db_session = _repo_for(tmp_path)
    try:
        repo.save(_make_sample_session())
        repo.save(_make_sample_session())
        assert len(repo.list_recent(limit=10)) == 2
    finally:
        db_session.close()


def test_get_by_uuid_returns_none_for_unknown(tmp_path):
    repo, db_session = _repo_for(tmp_path)
    try:
        assert repo.get_by_uuid("nonexistent-uuid") is None
    finally:
        db_session.close()
