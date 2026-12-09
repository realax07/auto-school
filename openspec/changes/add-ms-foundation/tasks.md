# Tasks — add-ms-foundation

## 23.1 Postgres + Alembic
- [ ] 23.1.1 compose: сервис postgres + volume pgdata; DATABASE_URL env
- [ ] 23.1.2 Alembic init + базовая миграция 14 таблиц (1:1 со схемой sqlite)
- [ ] 23.1.3 Адаптер db.py: psycopg + конверсия плейсхолдеров, транзакции BEGIN IMMEDIATE → managed
- [ ] 23.1.4 Скрипт переноса scripts/migrate_sqlite_to_pg.py (+ checksums)
- [ ] 23.1.5 Переключение прод-контура: перенос данных, отсечение sqlite
## 23.2 JWT
- [ ] 23.2.1 Ключи RS256: env/файлы, генерация first-run
- [ ] 23.2.2 Выдача в login/register (sub/role/jti/exp), X-Admin-Token
- [ ] 23.2.3 Валидация в guards.py + revocation Redis
## 23.3 Redis
- [ ] 23.3.1 compose: сервис redis; REDIS_URL
- [ ] 23.3.2 Сессии/отзыв: sess:revoked
- [ ] 23.3.3 BF-лимиты в Redis (R-BF1–R-BF4)
- [ ] 23.3.4 Админ-токены в Redis
## 23.4 Логи
- [ ] 23.4.1 JSON-форматтер + corr_id middleware
- [ ] 23.4.2 События безопасности (6 событий из spec)
## 23.5 Контракты и носители
- [ ] 23.5.1 Контейнерный контракт ред. 24 (6 сервисов, 3 тома)
- [ ] 23.5.2 Носители: auth CRUD на PG, JWT-отзыв, BF после рестарта, логи
- [ ] 23.5.3 RUNBOOK: миграция/откат
