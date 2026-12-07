"""BUG-080 (аудит безопасности 2026-12-07): анти-брутфорс /api/admin/login.

Трассировка: test-model/bugs/BUG-080.md; TC-SEC-080-001…TC-SEC-080-004
(блокировка после порога; сброс при успехе; 401-неразличение логина;
изолированность корзины админ-контура).

Проверяется: 5 неверных входов подряд → блокировка IP (верный пароль тоже
отклоняется до истечения блокировки); успешный вход сбрасывает счётчик;
неверный логин — тот же 401 (неразличение), bcrypt выполняется всегда
(timing — функционально не проверяем, проверяем контракт 401/200).
BF-реестр админ-контура — свой (не делится с /api/auth/login).
"""

import bcrypt
import pytest
from fastapi.testclient import TestClient

import backend.core.config as config
import backend.core.db as db
from backend.app import app


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("ADMIN_USER", "admin")
    monkeypatch.setenv(
        "ADMIN_PASSWORD_HASH",
        bcrypt.hashpw(b"Correct-Pass-1", bcrypt.gensalt(rounds=4)).decode(),
    )
    db.init_db()
    # сброс ТОЛЬКО BF-корзины админ-контур (изолированность тестов).
    # _tokens намеренно НЕ чистим: инвалидация выданных админ-токенов
    # ломает фикстуры других тестов (approve инструктора).
    import backend.auth.admin as admin_mod
    admin_mod._bf.clear()
    yield TestClient(app)
    admin_mod._bf.clear()  # teardown: не оставлять блокировку «testclient»


def _login(client, login="admin", password="Correct-Pass-1"):
    return client.post("/api/admin/login",
                       json={"login": login, "password": password})


def test_wrong_logins_block_even_correct_password(client):
    for _ in range(5):
        r = _login(client, password="wrong-pass")
        assert r.status_code == 401
    # 6-я попытка — даже с ВЕРНЫМ паролем — блокировка (BUG-080)
    r = _login(client, password="Correct-Pass-1")
    assert r.status_code == 401


def test_success_resets_failures(client):
    for _ in range(4):
        assert _login(client, password="wrong").status_code == 401
    r = _login(client)  # успех до порога — сброс счётчика
    assert r.status_code == 200 and r.json()["ok"] is True
    # после сброса снова доступны 5 попыток: 4 неудачи не блокируют
    for _ in range(4):
        assert _login(client, password="wrong").status_code == 401
    assert _login(client).status_code == 200


def test_wrong_login_same_401(client):
    assert _login(client, login="nobody", password="x").status_code == 401
    # и это не должно блокировать корректный вход
    assert _login(client).status_code == 200


def test_admin_bf_independent_from_user_login(client):
    # 5 неудач админ-логина не блокируют пользовательский вход
    for _ in range(5):
        _login(client, password="wrong")
    r = client.post("/api/auth/login",
                    json={"email": "nobody@example.com",
                          "password": "whatever"})
    assert r.status_code in (401, 422)  # не «блокировка»-специфика: 401 обычный
