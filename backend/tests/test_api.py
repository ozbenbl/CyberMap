from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.main import app
from app.models import SyncLog
from app.services.sync import run_sync
from tests.helpers import SOURCES, FakeSources, feed, record


def client(engine):
    def test_session():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = test_session
    return TestClient(app)


def test_never_synced(engine):
    body = client(engine).get("/api/sources/status").json()
    assert body["last_success_at"] is None and body["stale"] and body["record_count"] == 0


def test_failure_keeps_last_success(engine):
    run_sync(engine, SOURCES, fetch=FakeSources(github=feed([record(1)])))
    run_sync(engine, SOURCES, fetch=FakeSources())
    response = client(engine).get("/api/sources/status")
    body = response.json()
    assert body["source"] == "github" and body["last_attempt_ok"] is False
    assert body["record_count"] == 1 and not body["stale"]
    assert "erişilemiyor" not in response.text  # hata ayrıntısı dışarı sızmaz


def test_old_success_is_stale(engine):
    run_sync(engine, SOURCES, fetch=FakeSources(cisa=feed([record(1)])))
    with Session(engine) as session, session.begin():
        session.execute(update(SyncLog).values(completed_at=SyncLog.completed_at - timedelta(days=1)))
    assert client(engine).get("/api/sources/status").json()["stale"]


def test_health(engine):
    assert client(engine).get("/health").json() == {"status": "ok"}
