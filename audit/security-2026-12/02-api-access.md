# 02-API/доступ — аудит безопасности (sec_auditor, 2026-12-07)

## Скоуп
`backend/student/**` (booking.py, student_requests.py, student_marketplace.py, reviews.py),
`backend/instructor/**` (instructor_cars.py, instructor_documents.py, instructor_availability.py,
instructors.py, dashboard.py, instructor_summary.py). Каталог `backend/admin/**` в репозитории
ОТСУТСТВУЕТ — админ-контур разобран по фактическим местам: `backend/auth/admin.py`,
`backend/auth/instructor_admin.py`, `backend/auth/application_status.py`, `backend/wallet/admin_transactions.py`,
админ-секции instructor_cars.py/instructor_documents.py. Сопутствующие (механика доступа):
`backend/core/{guards,uploads,config,db}.py`, `backend/auth/auth.py`, `backend/auth/register.py`,
`backend/wallet/wallets.py`, `backend/app.py`, Dockerfile (строка запуска uvicorn).

## Проверки
| # | Проверка (требование) | Статус | Доказательство (файл:строка) | Рекомендация | Приоритет | Риск |
|---|---|---|---|---|---|---|
| 1 | IDOR: ученические заявки/брони/спор — владелец из сессии, чужой объект → 404-неразличение | ✓ | student_requests.py:102,151; booking.py:335,491,714,1041; guards.py:33-63 | — | — | — |
| 2 | IDOR: решения инструктора (confirm/reject/cancel/complete/accept/deny) — проверка `instructor_id`/`status` + guard-WHERE | ✓ | booking.py:832,875,925,986,839,884,938,995; student_requests.py:244,251-255,310,322-331 | — | — | — |
| 3 | IDOR: фото/файлы документов ВУ/СТС — владелец вычисляется серверно (license по email сессии, sts по instructor_id); чужой → 404; СТС ученику не выдается | ✓ | instructor_documents.py:344-367; instructor_cars.py:706-756,759-774 | — | — | — |
| 4 | IDOR: кошелек — user_id ТОЛЬКО из сессии, параметров владельца в API нет | ✓ | wallets.py:88-95,114-123 | — | — | — |
| 5 | IDOR: админ-эндпоинты (users, applications, cars, documents, transactions, payouts, disputes) — все за `require_admin` (X-Admin-Token) | ✓ | auth/admin.py:60-67; instructor_admin.py:66-72,203-212; admin_transactions.py:81-88 и др. | — | — | — |
| 6 | SQL-инъекции: параметризованные `?`-плейсхолдеры во всех запросах; конкатенации — только статические фрагменты фильтров и PRAGMA с hardcode-именами таблиц | ✓ | admin_transactions.py:110-137; db.py:324-336,625; grep по f"-SQL — валидных попаданий нет | — | — | — |
| 7 | Валидация входных данных: хендлерные 422 по полю; даты regex+fromisoformat; rating 1-5; суммы-копейки с лимитами; фильтры каталога с white-list | ✓ | instructors.py:139-192; register.py:60-95; booking.py:112-122,391-398; student_marketplace.py:96-146; admin_transactions.py:42-48 | — | — | — |
| 8 | A04: анти-брутфорс на входе ученика/инструктора (по IP, нарастающая блокировка, тайминг-выравнивание) | ✓ | auth/auth.py:36-44,126-160,190-223 | — | — | — |
| 9 | A04: анти-брутфорс на `/api/admin/login` — ОТСУТСТВУЕТ (у пользовательского логина есть, у оператора нет); сравнение логина не constant-time | ✗ | auth/admin.py:43-55 (нет _bf/_record_failure; `login_ok = data.login == ...`:44); контраст: auth/auth.py:131-160 | Добавить тот же IP-учет/блокировку и `secrets.compare_digest` для логина; учесть прокси (X-Forwarded-For только после проверки доверия) | P2 | Подбор пароля оператора → полный доступ к ПДн всех субъектов (users, ВУ/СТС, кошельки) — ст.18.1/19, Приказ ФСТЭК 21 (ИАФ) |
| 10 | Загрузка файлов: тип по содержимому (magic bytes JPEG/PNG), Content-Type клиента не доверяется, лимит 5 МБ до записи | ✓ | uploads.py:40-50; instructor_documents.py:391-398; instructors.py:245-249 | — | — | — |
| 11 | Загрузка файлов: путь хранения — `<uuid-hex>.<ext>`, kind из white-list, каталог data/uploads вне frontend/, статикой не раздается; файл-сирота при сбое INSERT удаляется | ✓ | uploads.py:57-67; app.py:150-176 (статика только VUE_DIST/CONTENT с white-list суффиксов); instructor_cars.py:357-360,520-526 | — | — | — |
| 12 | Загрузка файлов: полный `await value.read()` в память/спул ДО проверки 5 МБ; ограничение размера тела запроса отсутствует | ⚠ | instructor_cars.py:342,559; instructor_documents.py:395; instructors.py:253; sniff-лимит ПОСЛЕ чтения — uploads.py:43 | Валидировать Content-Length/лимит тела до разбора формы (middleware/реверс-прокси), читать потоково с ранним отсечением | P3 | DoS: загрузка крупного файла исчерпывает память/диск; автоматизация ботов |
| 13 | Утечка стектрейсов: debug/reload выключены; глобальный exception handler не переопределен → дефолт Starlette 500 `{"detail":"Internal Server Error"}`; `str(exc)` в ответах не фигурирует | ✓ | Dockerfile:105; grep exception_handler/debug=True — нет; instructors.py:390 (str(exc) только для классификации ветки) | — | — | Низкий: детали стека не покидают сервер |
| 14 | Минимизация ПДн в ответах: password_hash не выдается списком/карточкой заявки (MIN-5); admin-токен и ФИО/токены в логи не пишутся | ✓ | instructor_admin.py:20-39; instructors.py:414-417 (докстринг NFR); auth/auth.py:8 | — | — | — |
| 15 | 404-неразличение существования чужих объектов (заявки, документы, авто, токены обмена) | ✓ | instructor_documents.py:369-372; instructor_cars.py:741-744; application_status.py:25-28,131-141 | — | — | — |
| 16 | Токены: sessions/admin — secrets.token_urlsafe(32); exchange_token одноразовый (условный UPDATE + rowcount) | ✓ | auth/auth.py:219-221; instructors.py:69-73; application_status.py:132-141 | — | — | — |
| 17 | A07: сессии/админ-токены — in-memory реестры, TTL 12 ч; logout/аннулирование работают, но рестарт процесса инвалидирует все сессии; отзыв «других» сессий пользователя не предусмотрен | ⚠ | auth/auth.py:44-47; auth/admin.py:31-32 | При переносе состояния в БД/redis обеспечить и отзыв всех сессий при смене пароля; зафиксировать ограничение в эксплуатации | P3 | Доступность (массовый relogin после рестарта); неполный контроль активных сессий при инциденте |
| 18 | Кэширование чувствительных выдач: фото ВУ/СТС (владелец/админ) отдаются без `Cache-Control: no-store/private` | ⚠ | instructor_documents.py:304-315; instructor_cars.py:233-244; instructor_admin.py:257-267 | Добавить `Cache-Control: private, no-store` на все image-эндпоинты документов | P3 | ПДн (фото ВУ/СТС) оседают в кэшах браузера/прокси (компьютеры операторов) — ст.5 (минимизация), Приказ 21 (защита хранилищ) |
| 19 | A08/целостность CSV-экспорта: санитизация формул (=+-@ → префикс '), BOM, UTF-8 | ✓ | auth/admin.py:96-100,132-152 | — | — | — |
| 20 | Секреты: админ-логин/хэш только из env без дефолтов; в коде скоупа захардкоженных секретов нет | ✓ | core/config.py:9-23; admin.py:44-49 | — | — | — |
| 21 | Гонки записи (побочный доступ-критерий): BEGIN IMMEDIATE + guard-WHERE + частичные UNIQUE в брони/холдах/переходах статусов | ✓ | booking.py:399-412,438-453; instructor_availability.py:249-262; student_requests.py:100-108 | — | — | — |

## Вывод (3-5 строк)
Скоуп в целом зрелый: IDOR-паттернов не найдено — владелец везде вычисляется из сессии, чужие объекты
отдаются 404-неразличением; SQL — параметризованный (конкатенации только статические); загрузка фото
ВУ/СТС валидируется по содержимому с uuid-именами вне раздаваемой статики; стектрейсы не покидают сервер.
Главная ✗-находка — `/api/admin/login` без анти-брутфорса и constant-time сравнения логина (P2): вход
оператора — ключ ко всем ПДн, защита должна быть не слабее пользовательского логина. Дополнительно
рекомендованы no-store на выдачу документов, лимит тела multipart и миграция сессий из in-memory (P3).
Для вердиктов по 12/17/18 не хватило данных о проде (реверс-прокси/пути шифрования БД) — это вне скоупа.
