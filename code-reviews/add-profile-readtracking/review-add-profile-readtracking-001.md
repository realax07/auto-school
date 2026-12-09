<!-- Reviewer-Delegation: deleg-20261102_073213_809545c6 (ПМ-сеанс, автор ревью) | 2026-12-09 -->

# Review-add-profile-readtracking-001

Периметр: backend/auth/profile.py (+224), backend/student/reads.py (+237),
backend/core/db.py (+41 — таблицы material_reads/ticket_attempts), backend/app.py (+12 — монтаж роутеров), frontend (App.vue раздел «Профиль»/navTo #/profile, StudentSidebar 9-й пункт, MobileTabBar таб=раздел, PddSigns/PddRules read-состояния, PddTickets POST попытки, styles.css — новые блоки в конце), носители (2 API-файла по 5, дизайн-гарды адаптированы с комментариями причин).

Проверено:
1. Гварды: все новые эндпоинты — guards.require_role (401 без токена,
   403 чужая роль) — воспроизведено носителями (401-кейсы).
2. Валидация — канон register (_email_format_error/_phone_format_error),
   уникальность телефона-логина SELECT'ом — носитель 422.
3. Смена пароля: bcrypt-verify старого ДО смены; старый недействителен
   после; сессия не инвалидируется — носитель полный флоу.
4. SQL — параметризованные ?-запросы (NFR-2); ПДн в логи не пишутся
   (grep по эндпоинтам — print/logging отсутствуют в новых модулях).
5. Идемпотентность reads — INSERT OR IGNORE + UNIQUE(user_id,kind,item_id);
   kind-валидация 422; изоляция аккаунтов — носители.
6. Статистика — агрегаты по своим попыткам; totals из корпуса
   (corpus_totals: znaki-details.json + 26 файлов pravila), НЕ хардкод —
   носитель.
7. Фронтенд: navTo('Профиль') идет через общий путь (BUG-088 pushState/
   routeHash '#/profile') — e2e back-button green на ветке; styles.css —
   новые правила ТОЛЬКО в конце (design-guard); глазки — canon .pw-eye.
8. Дубли правил префиксов: /api/auth/* (сессия своя), /api/student/*
   (правило контура ученика) — монтаж в create_app с комментариями.
9. Мокапы не правлены (git diff design/mocks пуст) — дизайн по одобренному
   канону.

Гейты на HEAD: API-носители 10 passed; дизайн-гарды 43 passed; e2e
BUG-088 1 passed; сборка npm прошла. Полный regress — regress-final
артефакт (flowctl) перед merge.

Замечания: minor 0, major 0, blocker 0.

## Вердикт: approve
