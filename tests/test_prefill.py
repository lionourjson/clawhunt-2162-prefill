import hashlib
import uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from app.db import Base, SessionLocal, engine, get_db
from app.main import app
from app.models import PrefillLog
from app.ratelimit import limiter

USER = str(uuid.UUID("00000000-0000-4000-8000-000000000101"))
HEADERS = {"x-mini-user-id": USER}
TEXT = "寻找新能源行业的渠道合作伙伴"

@pytest.fixture(autouse=True)
def database():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.execute(delete(PrefillLog))
        db.commit()
    limiter._events.clear()
    yield
    with SessionLocal() as db:
        db.execute(delete(PrefillLog))
        db.commit()

@pytest.fixture
def client():
    def override_db():
        with SessionLocal() as session:
            yield session
    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

def test_success_prefills_and_logs_only_hash_without_creating_resource(client):
    before = set(Base.metadata.tables)
    response = client.post("/api/mini/resources/prefill", json={"text": TEXT}, headers=HEADERS)
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {"draft", "confidence", "missing_fields", "degraded", "prefill_log_id"}
    assert payload["draft"]["title"] == TEXT
    with SessionLocal() as db:
        row = db.scalar(select(PrefillLog))
        assert row.input_text_sha256 == hashlib.sha256(TEXT.encode()).hexdigest()
        assert all(TEXT not in str(value) for value in row.__dict__.values())
        assert row.adopted is None
    assert set(Base.metadata.tables) == before == {"prefill_logs"}

def test_contact_information_returns_422(client):
    response = client.post("/api/mini/resources/prefill", json={"text": "请联系 13800138000 寻找渠道伙伴"}, headers=HEADERS)
    assert response.status_code == 422
    assert response.json()["detail"] == "CONTACT_NOT_ALLOWED"

def test_msg_sec_check_risky_content_returns_422(client):
    response = client.post("/api/mini/resources/prefill", json={"text": "这是一段违法内容测试样本文字"}, headers=HEADERS)
    assert response.status_code == 422
    assert response.json()["detail"] == "CONTENT_RISKY"

def test_gateway_timeout_returns_200_degraded_true(client, monkeypatch):
    from app import main
    class TimeoutGateway:
        def prefill(self, text, timeout_seconds=8):
            raise TimeoutError()
    monkeypatch.setattr(main, "gateway", TimeoutGateway())
    response = client.post("/api/mini/resources/prefill", json={"text": TEXT}, headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["degraded"] is True

def test_gateway_error_returns_200_degraded_true(client):
    response = client.post("/api/mini/resources/prefill", json={"text": "模拟 [gateway-error] 后备方案"}, headers=HEADERS)
    assert response.status_code == 200
    assert response.json()["degraded"] is True

def test_fourth_request_in_same_minute_returns_429(client):
    for _ in range(3):
        assert client.post("/api/mini/resources/prefill", json={"text": TEXT}, headers=HEADERS).status_code == 200
    response = client.post("/api/mini/resources/prefill", json={"text": TEXT}, headers=HEADERS)
    assert response.status_code == 429

def test_invalid_member_role_is_forbidden(client):
    response = client.post("/api/mini/resources/prefill", json={"text": TEXT}, headers={**HEADERS, "x-mini-user-role": "guest"})
    assert response.status_code == 403

def test_daily_limit_and_next_day_recovery():
    from app.ratelimit import InMemoryRateLimiter
    counter = InMemoryRateLimiter()
    assert all(counter.allow("member-a", now=index * 60) for index in range(20))
    assert not counter.allow("member-a", now=1200)
    assert counter.allow("member-a", now=86400)

def test_minute_limiter_is_isolated_per_member():
    from app.ratelimit import InMemoryRateLimiter
    counter = InMemoryRateLimiter()
    assert all(counter.allow("member-a", now=10) for _ in range(3))
    assert not counter.allow("member-a", now=10)
    assert counter.allow("member-b", now=10)
