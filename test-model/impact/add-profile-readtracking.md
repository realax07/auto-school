# H5 Impact-анализ — add-profile-readtracking (С24-фича)

Change: add-profile-readtracking (дельта — NEW-кейпабилити
profile-readtracking: 3 требования, MODIFIED/REMOVED дельт нет).

## Затрагиваемые поверхности (все — ADDITIVE)

- backend/auth/profile.py (новый модуль: GET/PATCH /api/auth/profile,
  POST /api/auth/password) — существующие /api/auth/* контракты НЕ меняются
  (diff auth.py пуст: git diff origin/main..HEAD -- backend/auth/auth.py = 0)
- backend/student/reads.py (новый: reads/attempts/stats /api/student/*) —
  существующие /api/student/* не задеты (новые пути)
- backend/core/db.py — CREATE TABLE IF NOT EXISTS (2 новые таблицы);
  существующие таблицы/миграции не меняются
- backend/app.py — монтаж 2 новых роутеров (additive)
- frontend: App.vue (новая секция + ветка navTo — механика BUG-088
  расширена новым slug #/profile, существующие слаги не менялись),
  StudentSidebar (9-й пункт), MobileTabBar (таб Профиль → раздел вместо
  шита; шит ФИО+Выйти перенесен в раздел), PddSigns/PddRules (read/unread
  классы ДОБАВЛЕНЫ к канону мокапа — вербатим-фрагменты расширены,
  носители адаптированы с комментариями причины), PddTickets (POST в
  finish(), UI-контракт не менялся — носители BUG-086 green)
- tests: 2 новых API-файла (10 кейсов); 2 дизайн-гарда адаптированы
  (комментарии причины в файлах)

## Риски и снятие

- Контракты клиентов: X-Session-Token/заголовки прежние (NFR-P3) —
  носители login/modal green
- Перенос «Выйти» из шита в раздел: logout-носители (TC-UI-010) green в
  прогоне партии
- BF/сессии не затронуты (admin.py/auth.py не менялись) — conftest
  _reset_admin_bf совместим

## Совместимость с волной С23 (Postgres/JWT)

Новые таблицы — обычные SQLite-таблицы с created-паттерном С17; миграция
С23 (one-shot перенос) включит их в схему автоматически (Alembic-миграция
по актуальной схеме). Отметки/попытки — per-user_id, JWT jti-отзыв
совместим (сессии не менялись).
