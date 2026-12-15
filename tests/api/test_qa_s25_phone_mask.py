"""TC-S25-API-001…005 (change add-phone-mask): маска телефона — API.

Трассировка: tasks.md 2.1 (носитель API), design.md «Backend»
(normalizePhoneDigits, канон хранения), FR-PM4 (уникальность по цифрам).
Проверяется: вход по телефону в РАЗНЫХ форматах (регистрация в старом
«89121234567» → логин по канону «+7 (912) 123-45-67» и наоборот),
уникальность регистрации ПО ЦИФРАМ (совпадение в другом формате → 422),
канон хранения «+7 (XXX) XXX-XX-XX» при регистрации и PATCH /api/auth/profile
(GET возвращает канон).
"""
import pytest

from conftest import fetch_user, register


@pytest.fixture()
def client(monkeypatch, tmp_path):
    """create_app() со всеми роутерами (канон test_qa_s24_profile) +
    чистая БД в tmp_path."""
    monkeypatch.setenv("ADMIN_USER", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD_HASH", "x")
    monkeypatch.setenv("SECRET", "test-secret")
    monkeypatch.setenv("AUTOSCHOOL_DB_PATH", str(tmp_path / "app.db"))
    from fastapi.testclient import TestClient

    from backend.app import create_app

    app = create_app()
    with TestClient(app) as c:
        yield c


def _login(client, email_or_phone, password="Qwerty123"):
    """POST /api/auth/login с произвольной строкой в поле входа
    (email ИЛИ телефон — поле одно, add-phone-mask 1.4b)."""
    resp = client.post(
        "/api/auth/login",
        json={"email": email_or_phone, "password": password},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["ok"] is True
    return {"X-Session-Token": body["token"]}


def _registered_old_format(client, email="petrova@example.com"):
    """Аккаунт, зарегистрированный в СТАРОМ формате «89121234567»
    (до change'а телефоны хранились как введены)."""
    resp = register(client, email=email, phone="89121234567")
    assert resp.status_code == 200, resp.text
    return resp


# --- вход по телефону в разных форматах ---------------------------------------

def test_s25_login_by_canon_after_old_format_register(client):
    """TC-S25-API-001: регистрация в СТАРОМ формате «89121234567»,
    вход по канону «+7 (912) 123-45-67» → 200 {ok:true, token}.

    Сравнение ПО ЦИФРАМ (design.md «Backend»): хранение канон («+7 (…)»),
    а ввод старого формата матчится по 10 последним цифрам."""
    _registered_old_format(client)
    # канон из маски: введенные цифры 89121234567 → +7 (912) 123-45-67
    headers = _login(client, "+7 (912) 123-45-67")
    resp = client.get("/api/auth/profile", headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["user"]["email"] == "petrova@example.com"


def test_s25_login_by_old_format_digits(client):
    """TC-S25-API-002: вход по «89121234567» (старый формат) того же
    аккаунта → 200. Хранение канон, ввод старого формата — тоже
    матчится (обе стороны сравнения нормализуются к 10 цифрам)."""
    _registered_old_format(client)
    headers = _login(client, "89121234567")
    resp = client.get("/api/auth/profile", headers=headers)
    assert resp.status_code == 200, resp.text
    assert resp.json()["user"]["email"] == "petrova@example.com"


# --- уникальность по цифрам ---------------------------------------------------

def test_s25_register_same_digits_other_format_422(client):
    """TC-S25-API-003: регистрация ВТОРОГО аккаунта с телефоном,
    совпадающим ПО ЦИФРАМ (другой формат «+79121234567») → 422
    «Телефон: уже занят» (FR-PM4: телефон — логин, уникальность
    сравнивает 10 последних цифр, а не строку)."""
    _registered_old_format(client, email="first@example.com")
    resp = register(
        client,
        email="second@example.com",
        phone="+79121234567",
        surname="Сидоров",
        password="Parol9999",
        password_confirm="Parol9999",
    )
    assert resp.status_code == 422, resp.text
    body = resp.json()
    assert body["ok"] is False
    assert body["error"] == "Телефон: уже занят"


# --- канон хранения -----------------------------------------------------------

def test_s25_register_stores_canon(client):
    """TC-S25-API-004: регистрация хранит канон «+7 (912) 123-45-67»
    (design.md «Backend»: register пишет «+7 (XXX) XXX-XX-XX») — прямой
    SELECT в БД (введен старый формат «89121234567»)."""
    _registered_old_format(client)
    row = fetch_user("petrova@example.com")
    assert row["phone"] == "+7 (912) 123-45-67"


def test_s25_profile_patch_stores_canon(client):
    """TC-S25-API-005: PATCH /api/auth/profile хранит канон «+7 (…)» —
    GET profile возвращает канон; введен НЕ-канонный формат
    «8 (921) 111-22-33» → «+7 (921) 111-22-33»."""
    resp = register(client)
    assert resp.status_code == 200, resp.text
    headers = _login(client, "petrova@example.com")
    resp = client.patch(
        "/api/auth/profile",
        headers=headers,
        json={"phone": "8 (921) 111-22-33", "email": "petrova@example.com"},
    )
    assert resp.status_code == 200 and resp.json()["ok"] is True, resp.text
    user = client.get("/api/auth/profile", headers=headers).json()["user"]
    assert user["phone"] == "+7 (921) 111-22-33"
