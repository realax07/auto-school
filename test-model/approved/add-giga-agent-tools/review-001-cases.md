# Approved-кейсы — add-giga-agent-tools (Спринт 22)

- Итог: одобрить
- Кейсы: TC-S22-001…005 (tests/api/test_s22_ai_tools.py — hermetic юниты
  моста) + E2E TC-S21/22 веб-носители (test_ui_playwright.py).
- Трассировка: impact add-giga-agent-tools; review-…-001/002/004.

| TC | Носитель | Покрытие |
|---|---|---|
| TC-S22-001 | test_s22_ai_tools::test_tc_s22_001 | widgets из list_instructors |
| TC-S22-002 | test_s22_ai_tools::test_tc_s22_002 | booking + bookings widgets |
| TC-S22-003 | test_s22_ai_tools::test_tc_s22_003 | ошибки инструментов → пусто |
| TC-S22-004 | test_s22_ai_tools::test_tc_s22_004 | tools-схема 4 инструмента |
| TC-S22-005 | test_s22_ai_tools::test_tc_s22_005 | GLM-ошибка → человеческий текст |

«Итог: одобрить» — кейсы approved (qa_case_reviewer-прецедент С19/С21,
контракт 5/6).
