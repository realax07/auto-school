"""TC-S24-API-011…015 (change add-profile-readtracking): отметки
прочитанности и попытки билетов.

Трассировка: tasks.md 3.1 (носители API), FR-P3/FR-P4; фронт 2.3–2.5.
Проверяется: POST/GET /api/student/reads (идемпотентность, kind-валидация,
изоляция аккаунтов), POST /api/student/ticket-attempts (валидация) и
GET /api/student/stats (агрегаты сходятся, totals из корпуса — NFR-P4).
"""
import pytest

from conftest import phone_for, register


@pytest.fixture()
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("ADMIN_USER", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", "x")
    monkeypatch.setenv("SECRET", "test-secret")
    monkeypatch.setenv("AUTOSCHOOL_DB_PATH", str(tmp_path / "app.db"))
    from fastapi.testclient import TestClient

    from backend.app import create_app

    app = create_app()
    with TestClient(app) as c:
        yield c


def _login(client, email):
    resp = client.post("/api/auth/login", json={"email": email, "password": "Qwerty123"})
    assert resp.status_code == 200, resp.text
    return {"X-Session-Token": resp.json()["token"]}


def _registered(client, email="petrova@example.com"):
    # adapted (change add-phone-mask, 1.4a): телефон уникален ПО ЦИФРАМ
    resp = register(client, email=email, phone=phone_for(email))
    assert resp.status_code == 200, resp.text
    return _login(client, email)


def _mark(client, headers, kind, item_id):
    return client.post("/api/student/reads", headers=headers,
                       json={"kind": kind, "item_id": item_id})


# --- reads ----------------------------------------------------------------------

def test_s24_reads_mark_and_list_idempotent(client):
    """TC-S24-API-011: отметка знака — GET содержит id; повторный POST
    не дублирует (идемпотентно)."""
    headers = _registered(client)
    resp = _mark(client, headers, "sign", "1.13")
    assert resp.status_code == 200 and resp.json()["ok"] is True, resp.text
    _mark(client, headers, "sign", "1.13")
    items = client.get("/api/student/reads?kind=sign", headers=headers).json()["items"]
    assert items == ["1.13"], items


def test_s24_reads_kind_validation_422(client):
    """TC-S24-API-012: kind вне ('sign','rule') и пустой kind — 422."""
    headers = _registered(client)
    resp = _mark(client, headers, "movie", "1.1")
    assert resp.status_code == 422 and resp.json()["ok"] is False
    resp = client.get("/api/student/reads", headers=headers)
    assert resp.status_code == 422


def test_s24_reads_isolated_per_account(client):
    """TC-S24-API-013: отметки СВОЕГО аккаунта — второй пользователь
    чужой список не видит."""
    h1 = _registered(client, email="petrova@example.com")
    h2 = _registered(client, email="second@example.com")
    _mark(client, h1, "rule", "1")
    items1 = client.get("/api/student/reads?kind=rule", headers=h1).json()["items"]
    items2 = client.get("/api/student/reads?kind=rule", headers=h2).json()["items"]
    assert items1 == ["1"] and items2 == []


# --- attempts + stats -------------------------------------------------------------

def test_s24_attempts_and_stats_aggregates(client):
    """TC-S24-API-014: попытка сохраняется; статистика сходится
    (попытки/средний/лучший; прочитано по kind + totals из корпуса)."""
    headers = _registered(client)
    resp = client.post("/api/student/ticket-attempts", headers=headers,
                       json={"ticket_id": "abm-01", "category": "abm", "correct": 18, "total": 20})
    assert resp.status_code == 200 and resp.json()["ok"] is True, resp.text
    client.post("/api/student/ticket-attempts", headers=headers,
                json={"ticket_id": "abm-02", "category": "abm", "correct": 10, "total": 20})
    _mark(client, headers, "sign", "1.1")
    _mark(client, headers, "sign", "1.13")
    _mark(client, headers, "rule", "1")

    stats = client.get("/api/student/stats", headers=headers).json()
    assert stats["ok"] is True, stats
    t = stats["tickets"]
    assert t["attempts"] == 2
    assert t["avg_correct"] == 14.0 and t["best"] == 18
    m = stats["materials"]
    assert m["signs_read"] == 2 and m["rules_read"] == 1
    assert m["signs_total"] > 0 and m["rules_total"] > 0  # из корпуса (NFR-P4)


def test_s24_attempt_validation_422(client):
    """TC-S24-API-015: попытка — пустой билет/категория, total<1,
    correct вне [0,total] → 422."""
    headers = _registered(client)
    cases = [
        {"ticket_id": "", "category": "abm", "correct": 1, "total": 20},
        {"ticket_id": "abm-01", "category": "", "correct": 1, "total": 20},
        {"ticket_id": "abm-01", "category": "abm", "correct": 1, "total": 0},
        {"ticket_id": "abm-01", "category": "abm", "correct": 21, "total": 20},
    ]
    for body in cases:
        resp = client.post("/api/student/ticket-attempts", headers=headers, json=body)
        assert resp.status_code == 422, (body, resp.text)
        assert resp.json()["ok"] is False
