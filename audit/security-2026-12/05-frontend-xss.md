# 05-FE (frontend Vue) — аудит безопасности (sec_auditor, 2026-12-07)

## Скоуп
`frontend/vue/src/**` (14 страниц-входов MPA: landing, cabinet + PDD-секции,
instructor-dashboard/apply/pending/rejected/choice, documents, review-form,
registered, admin-login/dashboard, shared/api.js, LoginModal/RegisterModal,
components), HTML-входы `frontend/vue/*.html`, `vite.config.mjs`,
`package.json`/`package-lock.json`, `scripts/generate-pdd-json.mjs`;
заголовки — точечно сверены с `deploy/nginx-autoschool.conf` (детально —
скоуп 04-INFRA).

## Проверки

| # | Проверка (требование) | Статус | Доказательство (файл:строка) | Рекомендация | Приоритет | Риск |
|---|---|---|---|---|---|---|
| 1 | XSS: mdHtml-рендерер чата — экранирование ДО markdown (таблицы/жирный/списки), v-html на выходе только из экранированного | ✓ | `src/pages/cabinet/App.vue:613-639` — `escHtml` (`&<>"'`) → `mdInline` (bold на экранированном тексте, `$1` уже escaped) → `<table>/<ul>/<p>`; единственный v-html чата — `App.vue:78` | — | — | — |
| 2 | XSS: v-html только на доверенном/экранированном контенте | ✓ | `PddRules.vue:23` — v-html только для build-time JSON, генератор экранирует (`scripts/generate-pdd-json.mjs:152-158`); `PddSigns.vue:106-117` — `esc()` до regex-обертки сумм; `review-form/App.vue:23-24` — «v-html ЗАПРЕЩЕН», пользовательские строки только `{{ }}` | — | — | — |
| 3 | XSS: innerHTML — ПДн не попадает в innerHTML без экранирования | ⚠ | ПДн (ФИО/email/телефон учеников) — через `textContent`/DOM-узлы: `admin-dashboard/App.vue:389-393`, календарь инструктора — DOM-узлы после чистого innerHTML (`instructor-dashboard/App.vue:777-782`). НО бэкенд-значения в innerHTML без экранирования: `instructor-dashboard/App.vue:2158-2159` (`res.commission_percent`, `res.balance_kop`), статические конкатенации `admin-dashboard/App.vue:725,728` (только локальные строки/числа — безопасно) | Заменить на `textContent`/`createElement` (паттерн уже есть рядом); запретить innerHTML с полями ответа API линтером | P3 | При слабой серверной валидации полей — stored XSS в кабинете инструктора |
| 4 | DOM-XSS через URL (location.search/hash/postMessage/window.name) | ✓ | `instructor-dashboard/App.vue:2296-2300` — hash сравнивается со строками, не рендерится; `URLSearchParams`/`postMessage` не используются; `:href` только с константным префиксом (`cabinet/App.vue:193`) | — | — | — |
| 5 | Сессия ученика/инструктора: хранение токена | ✓/⚠ | `shared/api.js:1-13` — `session_token` в **sessionStorage** (не localStorage, не cookie); очистка на 401/403 → `clearSession()` (`api.js:19-24`), logout — `sessionStorage.clear()` (`documents/App.vue:432`, `instructor-dashboard/App.vue:2305`) | Токен читаем любым JS → при XSS кража сессии; рассмотреть HttpOnly+Secure cookie как долгосрочную меру | P3 | XSS на домене = полный захват сессии (усугубляется отсутствием CSP, см. #9) |
| 6 | Сессия админа: хранение токена | ✓ | `admin-login/App.vue:46` — `admin_token` в sessionStorage; гвард и очистка — `admin-dashboard/App.vue:356-375,369` | — | — | — |
| 7 | Токены заявки инструктора в localStorage: retention/очистка | ⚠ | Запись: `instructor-apply/App.vue:155-156` (`application_poll_token`, `application_exchange_token`); удаляются на обмене и 404 (`instructor-pending/App.vue:141-146,153-157`), НО ветка «rejected» (терминальная) НЕ удаляет токены (`instructor-pending/App.vue:113-119`) и при не-возврате кандидата токены живут в localStorage бессрочно | Удалить оба токена на rejected-ветке; серверный TTL/одноразовость (сервер — скоуп 02) | P3 | Артефакт доступа к статусу заявки хранится дольше цели (ст. 5.7 152-ФЗ); кража при локальном доступе/XSS |
| 8 | ПДн/секреты в консоли и в бандле | ✓ | console — 4 вызова, без ПДн: `admin-dashboard/App.vue:471,545,628` (Error-объекты), `cabinet/App.vue:1446` (id элемента); хардкод ключей/токенов/ПДн в `src/**` не найден (grep password/secret/api_key/token=); localStorage — только токены заявки и `theme` (`StudentSidebar.vue:103-108`) | — | — | — |
| 9 | CSP и security-заголовки на HTML-входах | ✗ | Ни один из 14 HTML-входов не содержит `Content-Security-Policy`/meta-referrer (grep по `frontend/vue/*.html` — 0 совпадений); nginx отдаёт только `X-Content-Type-Options` и `X-Frame-Options` (`deploy/nginx-autoschool.conf:18-19`), CSP/HSTS/Referrer-Policy отсутствуют | Добавить CSP-заголовок на nginx (или meta на входах; учтён инлайн-скрипт темы `cabinet.html:39-43` → нужен nonce/`'unsafe-inline'` только для него); + `Referrer-Policy: strict-origin-when-cross-origin`; HSTS при переходе на доверенный сертификат | P2 | Любая успешная инъекция выполняется без ограничений и может увести sessionStorage-токены (#5) и фото ВУ/СТС; CSP — ключевая защита в глубину при JS-читаемых токенах |
| 10 | Клик-джекинг / nosniff (фреймы, MIME) | ✓ | `X-Frame-Options SAMEORIGIN`, `nosniff always` — `deploy/nginx-autoschool.conf:18-19` (детально — 04-INFRA) | — | — | — |
| 11 | Пин версий зависимостей (A08) | ✓ | `package.json` — точные версии без `^`/`~`: vue 3.5.44, vite 8.3.5, @vitejs/plugin-vue 6.0.10; lockfile есть (`package-lock.json`, 60 resolved) | Ввести регулярный `npm audit`/Dependabot — сейчас процесса обновлений подknown-уязвимости нет | P3 | Эксплойт через уязвимую зависимость, если версии устареют |
| 12 | Внешние скрипты/шрифты (целостность подключений) | ✓ | Внешних CDN-подключений в HTML/бандле нет; все ассеты локальные с хэш-именами (`vite.config.mjs:76-79`) | — | — | — |
| 13 | `target="_blank"` без `rel="noopener"` | ✓ | `instructor-apply/App.vue:38`, `shared/RegisterModal.vue:51` — везде `rel="noopener"` | — | — | — |
| 14 | Загрузка фото ВУ/СТС: клиентская валидация (JPEG/PNG, 5 МБ) | ⚠ | `documents/App.vue:87,163` — accept + type-check; `instructor-apply/App.vue:75-76` — type+ext; клиентская проверка обходится — реальная гарантия только на бэкенде (скоуп 02-API) | Не полагаться на клиентскую валидацию в выводах; серверная магия-чисел/ре-энкод обязательны | P3 | Обход клиента → на сервер уйдёт произвольный файл (если сервер не проверяет) |
| 15 | Согласие на ПДн фиксируется в отправляемых данных (ст. 6, 10.1) | ✓ | `instructor-apply/App.vue:140` — `fd.append('consent', ...)` из обязательного чекбокса; регистрация — consent в payload (`shared/RegisterModal.vue:50-51`) | Фиксация/хранение факта согласия — на бэкенде (скоуп 01/03) | — | — |

## Вывод (3-5 строк)
Фронтенд по XSS-гигиене выдержан: mdHtml экранирует до markdown-преобразований,
v-html только на экранированном/build-time контенте, ПДн рендерится через
textContent, DOM-XSS через URL отсутствует. Токены сессий — в sessionStorage с
очисткой на 401/403 и logout; ПДн и секреты в консоли/бандле/localStorage не
встречаются. Главные пробелы: полное отсутствие CSP/Referrer-Policy на всех 14
входах и в nginx (P2 — критично как защита в глубину при JS-читаемых токенах),
мелкие утечки бэкенд-данных в innerHTML и retention localStorage-токенов заявки
после отказа (P3). Зависимости запинены точно + lockfile, но процесс
vuln-сканирования не настроен.
