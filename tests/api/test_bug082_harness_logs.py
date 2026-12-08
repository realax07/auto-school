"""BUG-082 (аудит безопасности 2026-12-07, P2): ПДн в stderr логах
ai-bridge — HARNESS-принты печатали тела tool-ответов (ФИО инструкторов,
брони ученика), противореча NFR-3.

Трассировка: test-model/bugs/BUG-082.md; TC-SEC-082-001…TC-SEC-082-002
(в stderr после вызова инструмента — только статус; ФИО/телефоны в лог
не попадают; статусная строка сохраняется для диагностики).
"""

import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = str(Path(__file__).resolve().parents[2]
                  / "services" / "ai-bridge" / "app.py")

pytest.importorskip(
    "fastapi", reason="ai-bridge app не входит в app-образ (docker-run)")


def _load_app():
    spec = importlib.util.spec_from_file_location("ai_bridge_app82",
                                                  MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def app_mod(monkeypatch):
    mod = _load_app()

    fake = {
        "instructors": [
            {"id": 3, "full_name": "Иванов Иван Иванович",
             "phone": "+79001234567", "email": "ivanov@example.com"},
        ]
    }
    monkeypatch.setattr(
        mod, "_backend_call",
        lambda method, path, token, payload=None: (200, fake))
    return mod


def test_tool_log_status_only_no_pii(app_mod, capsys):
    result = app_mod._execute_tool("list_instructors", {}, "tok")
    assert result["instructors"][0]["full_name"] == "Иванов Иван Иванович"
    err = capsys.readouterr().err
    assert "HARNESS tool result: 200" in err  # статус сохранён для диагностики
    assert "Иванов" not in err                # ПДн не логируются (BUG-082)
    assert "79001234567" not in err
    assert "ivanov@example" not in err
    assert "full_name" not in err


def test_booking_log_status_only_no_pii(app_mod, monkeypatch, capsys):
    monkeypatch.setattr(
        app_mod, "_backend_call",
        lambda method, path, token, payload=None: (
            200, {"bookings": [{"id": 9, "date": "2026-12-10",
                                "instructor_name": "Петров Пётр"}]}))
    app_mod._execute_tool("get_my_bookings", {}, "tok")
    err = capsys.readouterr().err
    assert "HARNESS tool result: 200" in err
    assert "Петров" not in err and "2026-12-10" not in err
