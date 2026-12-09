# Requirements — add-ms-foundation

## Функциональные

- FR-MS1: Хранилище — PostgreSQL; схема создаётся миграциями Alembic;
  one-shot перенос данных из SQLite-стенда (users, instructor_applications,
  instructor_cars, availability, reviews, student_requests, booking,
  document_versions, transactions, acquiring_topups, payouts, instructors,
  booking_disputes, ai_messages)
- FR-MS2: Аутентификация — JWT RS256 в `X-Session-Token` / `X-Admin-Token`;
  claims: sub (user_id), role, jti, exp; TTL 12 ч (как сейчас)
- FR-MS3: Отзыв сессий — jti в Redis до exp; logout/блокировка инвалидирует
  немедленно; сессии переживают рестарт app
- FR-MS4: BF-лимиты входа — Redis (по IP, механика R-BF1–R-BF4)
- FR-MS5: Логи — JSON-строки в stdout: ts, level, event, corr_id, ip,
  user_id; ПДн (ФИО/телефон/email/токены) запрещены (NFR-3 + аудит 03#10)
- FR-MS6: События безопасности логируются: login.ok, login.fail,
  login.blocked, admin.login.*, admin.export.csv, auth.me.denied

## Нефункциональные

- NFR-MS1: Контейнеры: postgres (named volume pgdata), redis, app —
  non-root; секреты только env/файлы вне git
- NFR-MS2: Контракт заголовков и всех клиентских вызовов не меняется;
  Vue-SPA без правок
- NFR-MS3: Время ответа авторизованных эндпоинтов не хуже текущего p95
  (без переезда в регионы)
- NFR-MS4: Откат: скрипт-экспорт из Postgres в SQLite-формат для
  аварийного возврата на текущую схему (RUNBOOK)
