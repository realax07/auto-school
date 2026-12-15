"""BUG-001: регистрация → сессия → кабинет (rev-002 #1, #5).

Трассировка: test-model/bugs/BUG-001-register-redirect-cabinet.md;
TC-AUTH-017…019 (добавлены к семейству AUTH по rev-002).
"""
from fastapi.testclient import TestClient

import backend.core.db as db
from backend.app import create_app
from backend.core.db import init_db


def _client(tmp_path, monkeypatch):
    dbfile = tmp_path / "bug001.db"
    monkeypatch.setenv("AUTOSCHOOL_DB_PATH", str(dbfile))
    init_db()
    return TestClient(create_app())


VALID = {
    "email": "bug001@example.com",
    "password": "Pass123!",
    "password_confirm": "Pass123!",
    "surname": "Иванов",
    "name": "Иван",
    "patronymic": "Иванович",
    "phone": "+79990001122",
    # Спринт 9 (4.1): consent обязателен (FR-78) — [test-adapted]
    "consent": True,
}


def test_tc_auth_017_register_issues_working_session(tmp_path, monkeypatch):
    """TC-AUTH-017: register 200 {ok, token} → /me по токену 200 {ok, user}.

    Регресс-защита фикса BUG-001 (rev-002 #1): без токена/с невалидным
    токеном тест падает."""
    client = _client(tmp_path, monkeypatch)
    resp = client.post("/api/register", json=VALID)
    assert resp.status_code == 200
    body = resp.json()
    assert body.get("ok") is True
    token = body.get("token")
    assert isinstance(token, str) and len(token) == 43  # token_urlsafe(32)

    me = client.get("/api/auth/me", headers={"X-Session-Token": token})
    assert me.status_code == 200
    assert me.json()["ok"] is True
    assert me.json()["user"]["email"] == VALID["email"]


def test_tc_auth_018_register_session_logout_invalidates(tmp_path, monkeypatch):
    """TC-AUTH-018: logout аннулирует сессию, выданную регистрацией."""
    client = _client(tmp_path, monkeypatch)
    # С25 (уникальность телефонов по цифрам): у 017/018 общий кэш-коннект
    # db-модуля — номер должен отличаться от 017-й регистрации
    client.post("/api/register", json={**VALID, "phone": "+7 (913) 222-33-44"})
    token = client.post("/api/register", json={**VALID, "email": "b18@example.com"}).json()["token"]
    lo = client.post("/api/auth/logout", headers={"X-Session-Token": token})
    assert lo.status_code == 200
    me = client.get("/api/auth/me", headers={"X-Session-Token": token})
    assert me.status_code == 401


def test_tc_auth_019_register_wiring_fragments():
    """TC-AUTH-019: wiring регистрационной ветки лендинга (rev-002 #5):
    fetch /api/register, sessionStorage 'session_token', редирект /cabinet.
    Спринт 6 Партия B: wiring в ES-модуле js/landing.js — общий клиент
    postJSON (js/api.js), токен — setToken (тот же ключ session_token).
    Спринт 12 (change add-vue-s12-landing-apply, задача 4.1): носитель —
    каркас Vue (legacy index.html + js/landing.js удалены, перенос
    источника чтения): вход vue/index.html + App.vue + shared/api.js;
    фрагменты контракта сохранены дословно."""
    from conftest import ROOT

    base = ROOT / "frontend" / "vue"
    src = "\n".join([
        (base / "index.html").read_text(encoding="utf-8"),
        (base / "src" / "pages" / "landing" / "App.vue").read_text(encoding="utf-8"),
        (base / "src" / "shared" / "api.js").read_text(encoding="utf-8"),
    ])
    assert "postJSON('/api/register'" in src
    assert "setToken(res.data.token)" in src
    assert "location.href='/cabinet'" in src
