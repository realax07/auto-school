# ms-foundation — Delta

## ADDED Requirements

### Requirement: PostgreSQL как основное хранилище

Сервис MUST использовать PostgreSQL (18-alpine) как единственное
персистентное хранилище доменных данных; схема MUST создаваться
миграциями Alembic; доступ из кода — через адаптер db.py с сохранением
существующего контракта запросов. named volume для pgdata.

#### Scenario: Перенос данных стенда

- **GIVEN** стенд на SQLite с действующими учётками и бронями
- **WHEN** выполняется one-shot скрипт миграции
- **THEN** все 14 таблиц перенесены (ids сохранены), приложение отвечает
  на Postgres, SQLite остаётся как резервная копия до волны отката

#### Scenario: Отсутствие SQLite-зависимостей в рантайме

- **GIVEN** приложение развёрнуто в проде
- **WHEN** проверяется конфигурация
- **THEN** DATABASE_URL указывает на Postgres; sqlite-файл не используется

### Requirement: JWT-аутентификация с отзывом через Redis

Сервис MUST выдавать JWT RS256 (sub=user_id, role, jti, exp 12ч) в
`X-Session-Token`/`X-Admin-Token`; отзыв — jti в Redis до exp; контракт
заголовков и клиентский код не меняются.

#### Scenario: Сессия переживает рестарт

- **GIVEN** ученик авторизован, получен JWT
- **WHEN** контейнер app перезапускается
- **THEN** тот же `X-Session-Token` остаётся валидным; logout инвалидирует
  jti немедленно

#### Scenario: Подделка токена

- **GIVEN** токен с изменённым payload
- **WHEN** запрос к авторизованному эндпоинту
- **THEN** 401 {ok:false} (подпись не сходится)

### Requirement: BF-лимиты в Redis

Анти-брутфорс входа (R-BF1–R-BF4: порог 5, эскалация 30с…15мин, окно
15мин) MUST хранить состояние в Redis — per-IP, переживающий рестарт.

#### Scenario: Блокировка переживает рестарт

- **GIVEN** IP заблокирован после 5 неудач
- **WHEN** app перезапускается
- **THEN** блокировка сохраняется (ключ в Redis с TTL до конца блокировки)

### Requirement: Структурные логи с correlation-id

Каждый HTTP-запрос MUST получать correlation-id (uuid, заголовок
X-Request-ID или генерация); логи — JSON в stdout (ts, level, event,
corr_id); события безопасности фиксируются; ПДн запрещены.

#### Scenario: Событие входа

- **GIVEN** ученик входит с верным паролем
- **WHEN** login обрабатывается
- **THEN** в stdout JSON {event:"login.ok", corr_id, ip} без ФИО/email

#### Scenario: Выгрузка CSV журналируется

- **GIVEN** администратор запрашивает export.csv
- **WHEN** выгрузка выполнена
- **THEN** JSON {event:"admin.export.csv", corr_id, admin:"<login-id>"}
