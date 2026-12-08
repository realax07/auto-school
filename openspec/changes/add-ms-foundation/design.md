# Design — add-ms-foundation

## Хранилище

- Образ: `postgres:18-alpine`, named volume `pgdata`, сеть frontend
  (единственная — как сейчас; сегментация — отдельно)
- Подключение: `DATABASE_URL` (env, .env вне git); psycopg 3
- Адаптер db.py: место единое — 14 CREATE TABLE заменяются на Alembic-миграции
  (по одной на таблицу, ids/UNIQUE/частичные индексы 1:1 с текущими);
  `?-плейсхолдеры` сохраняются конверсией на входе (метод-обёртка execute),
  чтобы не переписывать ~30 файлов запросов разом
- Перенос данных: скрипт scripts/migrate_sqlite_to_pg.py (attacher к обоим
  хранилищам, порядок с учётом FK-логики, checksums по строкам)

## Аутентификация

- Ключи RS256: приватный/публичный PEM в env/файлах (AUTH_JWT_KEY_PATH),
  вне git; при отсутствии — генерация при первом старте и WARN
- Выдача: auth.py login/register → jwt.encode(sub, role, jti=uuid4, exp)
- Валидация: guards.py — jwt.decode + проверка jti в Redis
  (SADD/EXISTS revocation list) — O(1) на запрос
- Клиентский контракт не меняется: та же строка в X-Session-Token

## Redis

- Образ `redis:7-alpine`, без пароля (внутри frontend-сети; сегментация —
  отдельная задача), REDIS_URL env
- Ключи: sess:revoked:<jti> (TTL=exp-now), bf:<ip> (hash, TTL окна),
  adm:tokens — вместо admin._tokens (TTL 12ч)

## Логи

- logging: JSON-форматтер в stdout; middleware кладёт corr_id
  (X-Request-ID inbound → echo, иначе uuid4) в contextvar
- События: login.ok/fail/blocked, admin.login.*, admin.export.csv,
  auth.me.denied — по ФСТЭК-21 РСБ (аудит 01#16)

## Контейнерный контракт

- Ред. 24: services = {app, nginx, ai-bridge, pdd-game, postgres, redis};
  volumes = {pgdata, uploads, pdd-game-data} (sqlite volume db убирается
  после отката-окна)
- Health: postgres pg_isready, redis redis-cli ping, app — уже есть

## Риски

- Объём правок запросов низкий (адаптер), но «?»-конверсия — точка регрессии:
  носители на весь auth/booking/wallet CRUD
- Redis/Postgres падение = недоступность (без HA в этой волне; осознанно)
- Откат: RUNBOOK — вернуть прежний образ app + sqlite (данные не теряются:
  экспорт-скрипт в обе стороны)
