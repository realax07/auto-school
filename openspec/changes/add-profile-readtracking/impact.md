# Impact — add-profile-readtracking

## Затрагиваемое
- backend/auth/auth.py (PATCH profile, POST password), backend/student/* (reads/attempts/stats), backend/core/db.py (миграция)
- frontend/vue: pages/cabinet/App.vue (раздел, navTo, hash), components/StudentSidebar.vue (+пункт), components/MobileTabBar.vue (таб Профиль → раздел), sections/PddSigns.vue, PddRules.vue, PddTickets.vue (attempt POST), styles.css (+блок в конце)
- tests/api/**, tests/web/** (носители), design/mocks (без правок — источник)

## Не затрагивается
- Контракты существующих эндпоинтов (NFR-P3); ai-bridge; pdd-game; nginx
- Instructor-контур (профиль инструктора — отдельная волна)

## Аудит-трекер
- ПДн телефон/почта — только в ответе своей сессии; логи без ПДн (NFR-P2, политика 1.1)
