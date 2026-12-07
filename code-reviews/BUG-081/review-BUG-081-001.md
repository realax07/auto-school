<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | 2026-12-07 -->

# Review-BUG-081-001

Периметр: services/ai-bridge/app.py (_sanitize_tool_result + точка
вставки в агентный цикле), deploy/policy/policy.md (версия 1.1, server-side
парсинг проверен), тест tests/api/test_bug081_sanitize.py (маскирование
списка инструкторов, сохранение id/дат, оригинал не искажен, скаляры).
Виджет-канал не искажен: _widgets_from_tool получает оригинальный result.

## Вердикт: approve
