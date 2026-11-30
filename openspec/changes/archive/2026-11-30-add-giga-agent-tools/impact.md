# Impact-карта — add-giga-agent-tools

> Обязательный артефакт СА (J58): заполняется при create_change, до dev-задач.
> Волны: 22.1 СА; 22.2 ai-bridge v3 agent loop + tools (dev готов); 22.3 backend
> прокидка session_token + widgets в ответе (dev готов); 22.4 фронтенд рендерер
> виджетов (dev готов); 22.5 QA (regress 632 passed, LD-среда — артефакт
> regress-final.md последним коммитом).

## Затронутые сервисы

- services/ai-bridge (app.py v3): агентный цикл GLM с инструментами
  (list_instructors / get_instructor_slots / create_booking /
  get_my_bookings), исполнение — HTTP к бэкенду с X-Session-Token ученика
  (действия от имени ученика с его правами; ключ GLM изолирован —
  gitignored конфиг ai-bridge-config/), ошибки инструментов → текст
  модели, ответ {reply, widgets} (волна 22.2; носители TC-S22-001…005).
- backend/ai/routes.py: session_token прокидывается в провайдер
  (generate_reply(messages, session_token)); ответ /api/ai/chat —
  {reply, widgets?} обратно-совместимо (волна 22.3; носитель — фейк
  провайдер с session_token-аргументом, tests/unit/test_s19_ai_chat.py).
- frontend чат «Главной»: рендерер виджетов (instructors_list /
  slots_list с кнопкой «Записаться» / booking_created / bookings_list) —
  волна 22.4; кабинет-чат текста не лишен (reply обязателен).
- backend остальное: НЕ затронут (RegisterRequest, booking API —
  существующие контракты, bridge вызывает их с токеном ученика).

## Контракты

openapi-дельт нет: /api/ai/chat расширяется опциональным widgets
(обратно-совместимо); /api/student/* вызываются мостом с токеном ученика
(существующие контракты, не меняются).

## Статика (static_v?)

frontend Vue-страницы (не backend/static) — static_v не трогается; сборка
dist — обязательный шаг перед pytest (наследование С12/С15).

## Deploy-матрица и RUNBOOK

Новый сервис? — нет; ai-bridge остаётся (v3: tools + agent loop). Порядок
выкатки: build --no-cache → up -d (образ ai-bridge пересобирается: tools +
agent loop; GLM_API_KEY остаётся в gitignored конфиге ai-bridge-config/ —
вне репо, pickaxe-чисто по всей истории). Откат — прежний образ.

## Миграции

Миграций нет (tools — только мост; виджеты — фронт; БД не меняется).

## Тесты

- tests/api/test_s22_ai_tools.py: TC-S22-001…005 (hermetic юниты чистых
  функций моста: widgets-сборка, tools-схема, ошибки).
- tests/web/test_ui_playwright.py: TC-S21-001…010 (роли, лендинг-блок,
  темы — волны 21.2/21.3/21.4, уже в ветке).
- regress --final полный: 632 passed, exit 0 (LD_LIBRARY_PATH-среда;
  воспроизводимость подтверждена ревьюером-004 собственным прогоном —
  review-…-004 approve).
