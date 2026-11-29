"""TC-S22-001…005 (change add-giga-agent-tools, волна 22.2): юнит-носители
агентного цикла ai-bridge v3 — tools-схема, widgets-сборка, ошибки.

Полные E2E-сценарии (mock GLM + mock бэкенд + мост) — MAN-001 (ручная
боевая верификация на проде, 2026-11-27: ai/chat 200 13.6s, ПДД-ответ,
инструментальная ветка, 503-хотфикс thinking-disabled; см. review-…-003/004
и regress-final 632 passed). Здесь — hermetic юниты чистых функций моста.
"""

import importlib.util
import json
import os
from pathlib import Path

import pytest

MODULE_PATH = str(Path(__file__).resolve().parents[2]
                  / "services" / "ai-bridge" / "app.py")


@pytest.fixture()
def bridge(tmp_path):
    env_backup = dict(os.environ)
    config = tmp_path / "ai-bridge.json"
    config.write_text(json.dumps({
        "api_key": "fixture-key-not-a-secret",
        "model": "glm-test",
        "base_url": "http://127.0.0.1:9",  # GLM недоступен — юниты не ходят
        "backend_url": "http://127.0.0.1:9",
        "content_dir": str(tmp_path / "pdd"),
        "host": "127.0.0.1", "port": 0, "timeout_seconds": 5,
    }), encoding="utf-8")
    os.environ["AI_BRIDGE_CONFIG"] = str(config)
    spec = importlib.util.spec_from_file_location("ai_bridge_s22", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield module
    os.environ.clear()
    os.environ.update(env_backup)


def test_tc_s22_001_widgets_from_tool_instructors(bridge):
    """TC-S22-001 (спека ai-tools): tool-результат list_instructors →
    виджет instructors_list с каталогом."""
    result = {"ok": True, "instructors": [{
        "id": 7, "full_name": "Петров Пётр", "experience_years": 9,
        "rating": 4.9, "cars": ["Skoda Rapid"], "availability": []}]}
    widgets = bridge._widgets_from_tool("list_instructors", result)
    assert widgets[0]["type"] == "instructors_list"
    assert widgets[0]["instructors"][0]["full_name"] == "Петров Пётр"


def test_tc_s22_002_widgets_from_tool_booking_and_bookings(bridge):
    """TC-S22-002: create_booking → booking_created; get_my_bookings →
    bookings_list."""
    ok = bridge._widgets_from_tool(
        "create_booking", {"ok": True, "booking_id": 77})
    assert ok[0]["type"] == "booking_created"

    list_w = bridge._widgets_from_tool(
        "get_my_bookings", {"ok": True, "bookings": [{"id": 1}]})
    assert list_w[0]["type"] == "bookings_list"
    assert list_w[0]["bookings"][0]["id"] == 1


def test_tc_s22_003_widgets_from_tool_errors_empty(bridge):
    """TC-S22-003: ошибки инструментов → виджетов нет (пустой список)."""
    assert bridge._widgets_from_tool(
        "list_instructors", {"ok": False, "error": "недоступен"}) == []
    assert bridge._widgets_from_tool("get_my_bookings", {"not-ok": 1}) == []
    assert bridge._widgets_from_tool("create_booking", "не-dict") == []


def test_tc_s22_004_tools_schema_has_four_tools(bridge):
    """TC-S22-004: tools-схема агента содержит 4 инструмента
    (list_instructors / get_instructor_slots / create_booking /
    get_my_bookings) — спека ai-tools."""
    names = {t["function"]["name"] for t in bridge.TOOLS_SCHEMA}
    assert names == {"list_instructors", "get_instructor_slots",
                     "create_booking", "get_my_bookings"}


def test_tc_s22_005_glm_error_human_text(bridge):
    """TC-S22-005: недоступный GLM → честный человеческий текст
    («Сервис ассистента временно недоступен…»), не стек-трейс (NFR-3)."""
    reply, widgets = bridge._agent_generate("Покажи инструкторов",
                                            "user-session")
    assert "Сервис ассистента" in reply
    assert widgets == []
