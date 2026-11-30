# Design: add-giga-agent-tools (Спринт 22)

## Агентный цикл (ai-bridge v3)

services/ai-bridge/app.py — POST /chat принимает {query, session_token}
(session_token ученика — прокидывает бэкенд-роут /api/ai/chat после
авторизации; в docker-сети frontend, наружу не торчит). Цикл:
GLM chat-completions с tools JSON-схемой → response.tool_calls? →
исполнение инструмента (HTTP к http://app:8390/api/student/* с
X-Session-Token ученика) → role:"tool" результаты в messages → снова GLM
(max 3 итерации; лимит исчерпан → текст «не удалось завершить действие»).
Финал: content + widgets (собранные из tool-результатов) → {reply, widgets}.

## Инструменты (JSON-схема)

- list_instructors(transmission?, min_rating?, free_weekday?, free_from?,
  free_to?) → GET /api/student/instructors
- get_instructor_slots(instructor_id, date?) → GET
  /api/student/instructors/{id}/slots?date=
- create_booking(availability_id, date?) → POST /api/student/bookings
  {availability_id, date}
- get_my_bookings() → GET /api/student/bookings

Ошибки HTTP (404/403/409/422) — tool-результат {"error": human_text}
(человеческий текст из resp.text; не сырой JSON), модель объясняет.

## Widgets-протокол

widgets: [{type, ...}] — type: instructors_list (instructors[]),
slots_list (instructor_id, instances[]), booking_created (availability_id,
date), bookings_list (bookings[]). Сборка детерминированная из
tool-результатов (имя инструмента → тип виджета); ошибки → виджета нет.
Бэкенд /api/ai/chat: {reply, widgets?} — widgets валидируется lite
(список ≤20, строки-типы из белого списка) и проходит сквозь.

## Frontend

Чат «Главной»: assistant-пузырь с widgets → рендерер по type:
instructors_list — карточки (ФИО, стаж, рейтинг, авто); slots_list —
слоты (дата/время, state) с кнопкой «Записаться» на state=free →
POST /api/student/bookings токеном ученика → кнопка «✓ Записан(а)» или
ошибка; booking_created — зелёная карточка. История БД хранит только
текст (упрощение MVP — задокументировано в proposal).

## Риски

- ГЛМ может «галлюцинировать» параметры (availability_id из воздуха) —
  инструменты вернут 404, модель объяснит; системный промпт требует
  использовать только значения из tool-результатов.
- Цикл 3 итерации ограничивает расход токенов (max_tokens 3000).
- Токен ученика проходит по внутренней docker-сети (frontend, изолирована).
