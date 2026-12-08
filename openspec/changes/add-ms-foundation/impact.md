# Impact — add-ms-foundation

## Затрагиваемое
- backend/core/db.py — драйвер/адаптер (ядро волны)
- backend/auth/** — выдача/валидация JWT, BF в Redis
- backend/core/guards.py — валидация токенов
- backend/instructor/admin-контур — admin tokens из Redis
- docker-compose.yml — +postgres, +redis, env; Dockerfile — deps
- tests/test_container_contract.py — ред. 24; tests/api/** — носители
- deploy/RUNBOOK.md — миграция/откат; .env.example — новые ключи

## Не затрагивается
- frontend/vue/** (NFR-MS2 — контракт заголовков сохранён)
- services/ai-bridge/**, services/pdd-game/** (свои хранилища)
- deploy/container/nginx.conf (маршрутизация не меняется)

## Аудит-трекер (связь с 99-SUMMARY)
- 01#16/02#9/03#9 (РСБ) — закрывается 23.4
- 01#20/02#17 (in-memory) — закрывается 23.2/23.3
- 03#13 (plaintext) — НЕ закрывается полностью: шифрование at rest —
  отдельная задача (Postgres encryption-at-rest/luks) в следующей волне

## Риски
- Регрессия CRUD на конверсии плейсхолдеров → носители на ключевых потоках
- Переезд данных стенда → окно простоя ~минуты, RUNBOOK-процедура
- +2 контейнера к эксплуатации (CPU/RAM: postgres ~200МБ, redis ~50МБ —
  запас железа подтверждён ранее)
