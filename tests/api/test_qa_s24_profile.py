"""TC-S24-API-001…005 (change add-profile-readtracking): профиль ученика.

Трассировка: tasks.md 3.1 (носители API), FR-P1/FR-P2; фронт 2.2.
Проверяется: GET/PATCH /api/auth/profile (свой аккаунт, валидация канона
регистрации, уникальность телефона-логина → 422), POST /api/auth/password
(verify старого, ≥8, старый после смены недействителен, сессия жива).
Guard сессии — 401 {ok:false} без/с неверным токеном (механика guards).
"""
import pytest

from conftest import register


@pytest.fixture()
def client(monkeypatch, tmp_path):
    """create_app() со всеми роутерами (profile/reads смонтированы
    в backend/app.py) + чистая БД в tmp_path."""
    monkeypatch.setenv("ADMIN_USER", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", "x")
    monkeypatch.setenv("SECRET", "test-secret")
    monkeypatch.setenv("AUTOSCHOOL_DB_PATH", str(tmp_path / "app.db"))
    from fastapi.testclient import TestClient

    from backend.app import create_app

    app = create_app()
    with TestClient(app) as c:
        yield c


def _login(client, email="petrova@example.com", password="Qwerty123"):
    resp = client.post("/api/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"X-Session-Token": resp.json()["token"]}


def _registered(client, email="petrova@example.com"):
    resp = register(client, email=email)
    assert resp.status_code == 200, resp.text
    return _login(client, email=email)


def _registered_second(client):
    """Второй аккаунт с РАЗЛИЧНЫМ телефоном (adapted, change add-phone-mask
    1.4a: уникальность телефона по цифрам — FR-PM4); кейс TC-S24-API-003
    проверяет 422 через PATCH на занятый телефон, не через сабмит."""
    email = "second@example.com"
    resp = register(
        client,
        email=email,
        phone="8 (900) 111-22-44",
        password="Qwerty123",
        password_confirm="Qwerty123",
    )
    assert resp.status_code == 200, resp.text
    return _login(client, email=email)


# --- GET /api/auth/profile ----------------------------------------------------

def test_s24_profile_get_200_and_401(client):
    """TC-S24-API-001: GET профиля — данные СВОЕЙ записи; без токена 401."""
    headers = _registered(client)
    resp = client.get("/api/auth/profile", headers=headers)
    assert resp.status_code == 200, resp.text
    user = resp.json()["user"]
    assert user["surname"] == "Петрова-Водкина"
    assert user["phone"] == "+7 (912) 345-67-89"
    resp = client.get("/api/auth/profile")
    assert resp.status_code == 401 and resp.json()["ok"] is False


def test_s24_profile_patch_updates_fields(client):
    """TC-S24-API-002: PATCH меняет телефон и почту; GET видит новые."""
    headers = _registered(client)
    resp = client.patch("/api/auth/profile", headers=headers,
                        json={"phone": "+7 (921) 111-22-33", "email": "anna@example.ru"})
    assert resp.status_code == 200 and resp.json()["ok"] is True, resp.text
    user = client.get("/api/auth/profile", headers=headers).json()["user"]
    assert user["phone"] == "+7 (921) 111-22-33"
    assert user["email"] == "anna@example.ru"


def test_s24_profile_patch_unique_phone_422(client):
    """TC-S24-API-003: телефон — ЛОГИН: занят другим аккаунтом → 422.
    Adapted (change add-phone-mask, 1.4a): второй аккаунт регистрируется с
    РАЗЛИЧНЫМ телефоном (уникальность по цифрам, FR-PM4) — коллизию
    создает сам PATCH из постановки кейса."""
    _registered(client, email="petrova@example.com")
    headers2 = _registered_second(client)
    resp = client.patch("/api/auth/profile", headers=headers2,
                        json={"phone": "+7 (912) 345-67-89", "email": "second@example.com"})
    assert resp.status_code == 422
    body = resp.json()
    assert body["ok"] is False and "Телефон" in body["error"]


def test_s24_profile_patch_format_422(client):
    """TC-S24-API-004: формат — канон регистрации (email с точкой в домене,
    телефон ≥10 цифр) → 422 с текстом у поля."""
    headers = _registered(client)
    resp = client.patch("/api/auth/profile", headers=headers,
                        json={"phone": "123", "email": "anna@example.ru"})
    assert resp.status_code == 422 and "Телефон" in resp.json()["error"]
    resp = client.patch("/api/auth/profile", headers=headers,
                        json={"phone": "+7 (921) 111-22-33", "email": "anna@no-dot"})
    assert resp.status_code == 422 and "Email" in resp.json()["error"]


# --- POST /api/auth/password ---------------------------------------------------

def test_s24_password_change_flow(client):
    """TC-S24-API-005: смена пароля — неверный старый 422, короткий новый
    422; успех: старый больше не подходит (вход 401), новый — 200;
    текущая сессия сохраняется."""
    headers = _registered(client)
    resp = client.post("/api/auth/password", headers=headers,
                       json={"old_password": "WRONG-old-1", "new_password": "NewPass999"})
    assert resp.status_code == 422, resp.text
    resp = client.post("/api/auth/password", headers=headers,
                       json={"old_password": "Qwerty123", "new_password": "short"})
    assert resp.status_code == 422, resp.text

    resp = client.post("/api/auth/password", headers=headers,
                       json={"old_password": "Qwerty123", "new_password": "NewPass999"})
    assert resp.status_code == 200 and resp.json()["ok"] is True, resp.text

    # старый больше не подходит, новый работает
    resp = client.post("/api/auth/login", json={"email": "petrova@example.com", "password": "Qwerty123"})
    assert resp.status_code == 401
    resp = client.post("/api/auth/login", json={"email": "petrova@example.com", "password": "NewPass999"})
    assert resp.status_code == 200
    # текущая сессия жива после смены
    resp = client.get("/api/auth/profile", headers=headers)
    assert resp.status_code == 200
