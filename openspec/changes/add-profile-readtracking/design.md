# Design — add-profile-readtracking

## Хранилище

- material_reads(id, user_id INT, kind TEXT, item_id TEXT, read_at TEXT,
  UNIQUE(user_id,kind,item_id)) — идемпотентные отметки
- ticket_attempts(id, user_id INT, ticket_id TEXT, category TEXT,
  correct INT, total INT, finished_at TEXT)
- Миграция: CREATE TABLE IF NOT EXISTS в init (канон С17), индексы по
  user_id

## API

- PATCH /api/auth/profile — guard сессии (guards.py); phone/email через
  валидаторы регистрации; телефон уникален (логин) — 422 «телефон
  уже занят»; email уникален среди заполненных
- POST /api/auth/password — bcrypt verify старого; новый ≥8; ответ
  {ok:true}; session НЕ инвалидируется
- POST /api/student/reads — upsert IGNORE; kind в ('sign','rule')
- GET /api/student/reads?kind=sign — {items:[ids]}
- POST /api/student/ticket-attempts — при finish() тренажёра
- GET /api/student/stats — {tickets:{attempts,avg_correct,best},
  materials:{signs_read,signs_total,rules_read,rules_total}}; totals —
  из корпуса (321/26) на бэкенде

## Фронтенд

- Раздел «Профиль»: #sec-profile в App.vue; navTo('Профиль') + хеш
  #/profile (BUG-088-механика: pushState/routeHash); StudentSidebar —
  9-й пункт; MobileTabBar: tab «Профиль» → раздел (шит сохраняет ФИО+
  «Выйти»? — НЕТ: раздел вбирает шит, «Выйти» — в разделе; mtop-ava
  открывает раздел)
- Поля пароля с глазками — canon .pw-eye (BUG-085); стили профиля —
  в конце styles.css (design-guard)
- PddSigns: GET reads при первом открытии секции; классы read/unread
  (canon мокапа pdd-read-tracking.html); POST mark при открытии детали
- PddRules: отметка главы при открытии, подсветка toc
- PddTickets: finish() → POST attempt (fire-and-forget, ошибки — silent)

## Носители и канон

- Мокапы одобрены (PR #203, «Окей» 2026-12-08): profile-student.html,
  mobile/profile-student.html, pdd-read-tracking.html — design-guard
  носители вербатим-текстов
- API-носители: test_qa_s24_profile.py (PATCH/password), 
  test_qa_s24_reads_attempts.py (reads/attempts/stats)
