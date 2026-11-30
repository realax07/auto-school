# Tasks: add-giga-agent-tools

## 22.1 СА-пакет (приемка — ПМ)
- [x] 22.1.1 Пакет add-giga-agent-tools (proposal/design/tasks/impact; specs: ai-tools ADDED, chat-widgets ADDED) — strict valid
- [ ] 22.1.2 Ревью архитектора/внешнего code_reviewer волн (итеративно — файлы в code-reviews/add-giga-agent-tools/)

## 22.2 Волна: ai-bridge v3 — агентный цикл + инструменты
- [ ] 22.2.1 [code] services/ai-bridge/app.py: agent loop (max 3 model↔tools итерации), tools JSON-схема (list_instructors / get_instructor_slots / create_booking / get_my_bookings), исполнение — HTTP к бэкенду с X-Session-Token ученика (прокидка из запроса чата), ошибки инструментов — в модель текстом; ответ {reply, widgets}
- [ ] 22.2.2 [code] Widgets-сборка: instructors_list / slots_list / booking_created / bookings_list — детерминированно из tool-результатов
- [ ] 22.2.3 [tests] tests/api/test_s22_ai_tools.py: fake GLM с tool_calls (цикл), fake бэкенд-маршруты, ошибки инструментов → текст, виджеты-сборка

## 22.3 Волна: backend — прокидка токена и widgets в ответе
- [ ] 22.3.1 [code] backend/ai/routes.py: session_token ученика передаётся в провайдер (generate(messages, session_token)); ответ /api/ai/chat {reply, widgets?} — обратно-совместимо (reply обязателен)
- [ ] 22.3.2 [tests] Носитель widgets в ответе API (fake провайдер с widgets)

## 22.4 Волна: frontend — рендерер виджетов в чате
- [ ] 22.4.1 [code] Чат «Главной»: assistant-сообщение с widgets рендерит карточки (instructors_list: ФИО/стаж/рейтинг/авто; slots_list: слоты с кнопкой «Записаться»; booking_created); кнопка «Записаться» → POST /api/student/bookings токеном ученика → подтверждение/ошибка
- [ ] 22.4.2 [tests] e2e носители: виджеты инструкторов в чате; «Записаться» на свободном слоте → подтверждение

## 22.5 QA
- [ ] 22.5.1 [tests] regress --final полный PASS (артефакт последним коммитом)
- [ ] 22.5.2 [review] code_reviewer внешние итерации (файлы в code-reviews/add-giga-agent-tools/)
