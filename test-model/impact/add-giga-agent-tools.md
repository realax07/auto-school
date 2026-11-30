# Impact: add-giga-agent-tools (Спринт 22)

- Роль: qa_impact_analyst (H5); составлено ПМ по дельтам
- Дата: 2026-11-23
- Вход: дельты specs/ (ai-tools ADDED, chat-widgets ADDED); тестовый набор tests/.

## 1. ADDED

### ADDED ai-tools — агентный цикл с инструментами в ai-bridge

- services/ai-bridge/app.py: tools JSON-схема + agent loop (max 3) +
  HTTP-исполнение к API бэкенда с X-Session-Token ученика (прокидка из
  /api/ai/chat; действия от имени ученика, ключ GLM изолирован).
- Воздействие: провайдер-контракт HTTPBridgeProvider.generate(messages)
  расширяется session_token-аргументом (обратно-совместимо; v1/v2 мосты
  игнорируют). Носитель: tests/api/test_s22_ai_tools.py (fake GLM
  tool_calls + fake бэкенд).

### ADDED chat-widgets — виджеты в ответе чата

- /api/ai/chat: ответ {reply, widgets?} (widgets ≤20, белый список типов).
- Воздействие: фронт чата рендерит карточки; e2e носители виджетов;
  история БД хранит только текст (MVP упрощение — задокументировано).

## 2. Тестовый набор

- Новые: tests/api/test_s22_ai_tools.py (цикл/tools/ошибки/виджеты),
  e2e виджеты чата (test_ui_playwright.py).
- Без изменений: TC-S19 чат-носители текста (reply-контракт сохранён).

## 3. Риски

- ГЛМ-галлюцинация параметров → 404-инструмент → объяснение модели.
- 2 vCPU: agent loop ×3 итерации — латентность до ~40s worst-case
  (документировано; NFR ≤30s на ТИПОВОЙ одно-инструментный сценарий).
