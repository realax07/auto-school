# Tasks — add-profile-readtracking

## 1. Бэкенд
- [ ] 1.1 Таблицы material_reads, ticket_attempts (миграция IF NOT EXISTS)
- [ ] 1.2 PATCH /api/auth/profile (валидация+уникальность, 422)
- [ ] 1.3 POST /api/auth/password (verify старого, ≥8, bcrypt)
- [ ] 1.4 reads API (POST идемпотентно, GET списком, kind-валидация)
- [ ] 1.5 ticket-attempts POST + GET /api/student/stats (агрегаты, totals из корпуса)
## 2. Фронтенд
- [ ] 2.1 Раздел «Профиль» (#sec-profile, navTo+#/profile, сайдбар 9-й, мобайл-таб, «Выйти» в разделе)
- [ ] 2.2 Формы профиля: данные (сохранение, ошибки 422), пароль (глазки canon BUG-085)
- [ ] 2.3 Подсветка «Знаков»: reads-состояния + mark при открытии детали
- [ ] 2.4 Подсветка «Правил»: главы, toc
- [ ] 2.5 Статистика в профиле (GET stats, прогресс-бары); PddTickets finish → POST attempt
## 3. Гейты
- [ ] 3.1 Носители API (профиль, пароль, reads, attempts, stats)
- [ ] 3.2 design-guard: мокап-тексты вербатим (веб+мобайл)
- [ ] 3.3 Регресс e2e: вход → профиль → смена данных; знаки → отметка → перезагрузка
