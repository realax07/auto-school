"""BUG-081 (аудит безопасности 2026-12-07): обезличивание tool-ответов
для контекста модели ai-bridge.

Трассировка: test-model/bugs/BUG-081.md; TC-SEC-081-001…TC-SEC-081-003.
Проверяется _sanitize_tool_result: ФИО/имена инструкторов → псевдоним
«Инструктор <id>», phone/email удаляются, служебные поля (id, слоты,
брони) сохраняются; оригинал не искажается (виджеты клиента получают
настоящие данные); рекурсия по спискам/вложенным dict.
"""

import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = str(Path(__file__).resolve().parents[2]
                  / "services" / "ai-bridge" / "app.py")

pytest.importorskip(
    "fastapi", reason="ai-bridge app не входит в app-образ (docker-run)")


def _load_app():
    spec = importlib.util.spec_from_file_location("ai_bridge_app", MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def app_mod():
    return _load_app()


def test_instructor_list_masked(app_mod):
    data = {"instructors": [
        {"id": 3, "full_name": "Иванов Иван Иванович",
         "phone": "+79001234567", "email": "ivanov@example.com",
         "car": {"model": "Камри", "plate": "А123ВС777"}},
        {"id": 4, "full_name": "Петров Пётр Петрович",
         "phone": "+79007654321", "email": "petrov@example.com"},
    ]}
    out = app_mod._sanitize_tool_result(data)
    inst = out["instructors"]
    assert inst[0]["full_name"] == "Инструктор 3"
    assert inst[1]["full_name"] == "Инструктор 4"
    assert "phone" not in inst[0] and "email" not in inst[0]
    assert inst[0]["car"]["model"] == "Камри"  # не ПДн — сохраняется
    # оригинал не искажен (виджеты клиента получают настоящие данные)
    assert data["instructors"][0]["full_name"] == "Иванов Иван Иванович"
    assert data["instructors"][0]["phone"] == "+79001234567"


def test_bookings_keep_ids_drop_contacts(app_mod):
    data = {"bookings": [{"id": 11, "instructor_id": 3, "date": "2026-12-10",
                          "status": "подтверждена",
                          "instructor_phone": "+79001112233"}]}
    out = app_mod._sanitize_tool_result(data)
    b = out["bookings"][0]
    assert b["id"] == 11 and b["date"] == "2026-12-10"
    assert "instructor_phone" not in b


def test_scalars_pass_through(app_mod):
    assert app_mod._sanitize_tool_result("текст") == "текст"
    assert app_mod._sanitize_tool_result(42) == 42
    assert app_mod._sanitize_tool_result(None) is None
