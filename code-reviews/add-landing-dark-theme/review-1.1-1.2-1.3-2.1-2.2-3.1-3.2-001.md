<!-- Reviewer-Delegation: deleg-c26b-dark-external | внешний независимый код-ревьюер (не автор диффа) | дифф: origin/main..8817c06 (9 коммитов: 6 код-коммитов 1.1–3.2 + СА-пакет) | ветка: feat/landing-dark-theme | дата: 2027-01-01 -->

# Code review: С26b add-landing-dark-theme — задачи 1.1–1.3, 2.1–2.2, 3.1–3.2 (тёмная тема лендинга + кнопка-иконка)

Периметр: dev-дифф origin/main..HEAD (11 файлов, +604/−12) — 6 код-коммитов
(de9b8eb → 1.1, 3a6a413 → 1.2, 85afae5 → 1.3, 877be60 → 2.1, 21c477f → 2.2,
fa96746 → 3.1+3.2), СА-пакет 8817c06 (openspec/changes/add-landing-dark-theme/),
плюс два docs-коммита мокапов (f8cf10a, af11202 — кнопка/мобильные правила в
design/mocks/landing-redesign-b.html и -b-dark.html, +4 строки каждый).
Контекст: proposal/design/spec-дельта пакета, мокапы B и B-dark,
cabinet/App.vue setTheme (эталон дословной механики), task-first вердикты ниже.

## Задача 1.1 — Boot-скрипт темы в vue/index.html — approve

- Скрипт в `<head>` ДО линка styles.css: в исходнике `script_pos < html.index(link)`
  (носитель TC-LD-001 фиксирует); в собранном dist/index.html boot-инлайн на
  позиции 1557, ссылка на бандл-CSS на 2123 — порядок сохранён и после сборки,
  вспышки светлой темы в dark нет.
- Механика дословно по design.md: whitelist `t==='dark'||'light'||'auto'`;
  `auto` → `matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark'`;
  ключ отсутствует/невалиден → атрибут НЕ ставится (светлый канон поставки).
  Формула auto-ветки совпадает с cabinet.html:42 (та же matchMedia-пара).
- Семантика unset расходится с кабинетом намеренно (кабинет при отсутствии
  ключа ставит dark-default, лендинг не ставит атрибут) — расхождение
  зафиксировано в design.md и не является дефектом; cabinet.html в диффе
  отсутствует.
- m-login/разметка не тронуты: дифф index.html — только добавления (+29, 0
  удалений); TC-LD-001 якорит `id="m-login"`, `id="login-email"`,
  `id="login-submit"`.

## Задача 1.2 — Кнопка .tbtn в App.vue — approve

- Позиция: СОСЕД перед `span.auth` (не внутри) в App.vue — носитель
  TC-LD-002 фиксирует `src.index('<button class="tbtn"') < src.index('<span
  class="auth">')` для обоих файлов.
- Иконка реактивна: `v-if theme==='dark'` → солнце (`circle r=4.2` + 8
  лучей-штрихов), `v-else` → луна (`M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8
  9.8Z`); 18px в круге 34px, stroke-width 1.7, без эмодзи — SVG-пути дословно
  мокапов (light B → луна, dark B-dark → солнце). `:title` зеркалит клик.
- setTheme — дословно кабинет: построчное сравнение с cabinet/App.vue:1387–1404
  — идентично (auto-ветка removeItem+matchMedia; setItem('theme', mode);
  data-theme на html; reload через 60мс при `cur!==mode`; try/catch).
  BUG-078-обоснование (инверсия фильтров на живой странице) перенесено в
  комментарий.
- Тема читается из РЕАЛЬНОГО `document.documentElement.getAttribute('data-theme')`
  (ставится boot-скриптом 1.1), fallback light — лендинг light-default.

## Задача 1.3 — Кнопка в статической копии + мобильные правила styles.css — approve

- Кнопка в static vue/index.html: тот же класс/data-test/aria-label, inline
  `onclick="try{...}catch(e){}"` — guarded, работает до гидрации. Механика в
  onclick та же: cur из data-theme → противоположный mode → localStorage +
  data-theme + reload 60мс. Носитель TC-LD-002 якорит все четыре фрагмента
  onclick и `catch(e){}"`.
- Правило двух копий соблюдено: кнопка есть и в App.vue (1.2), и в static
  (единственный `lg-tbtn` в собранном dist — гидратация заменяет, дублей нет).
- Базовые стили .tbtn в styles.css синхронны с App.vue `<style>` (34px круг,
  rgba(0,0,0,.14) бордер, ховер var(--accent)) — сверено диффом, литералы
  совпадают.

## Задача 2.1 — [data-theme="dark"] токен-блок в App.vue <style> И styles.css — approve

- Блок присутствует в ОБОИХ файлах, идентичен: токен-блок 6 переменных
  (--ink #f5f5f7, --bg-soft #101013, --accent #5FC493, --accent-hover #74d6a4,
  --link #7ED0A6, --tile #161617) + 15 явных правил; селекторные списки обоих
  файлов совпали 1:1 (автоматическая сверка).
- Покрытие hardcoded светлых значений — по-селекторный аудит обоих файлов:
  каждое правило канона с цветовым литералом имеет dark-пару (явное правило
  или var()-токен): html body #fff→#000; .nav rgba(255,255,255,.8)→rgba(22,22,23,.82)
  + кромка rgba(255,255,255,.14); .navlinks a #424245→#a1a1a6; .tbtn
  rgba(0,0,0,.14)→rgba(255,255,255,.2); .pbtn/.ai-send #fff→#04120a;
  .hero-glow rgba(74,155,114,.10)→rgba(95,196,147,.14); .grad #4A9B72→#8FC7A8
  → #5FC493→#A4E3C3 (с background-clip:text); .rail→#161617 + rgba(255,255,255,.1)
  + тень rgba(0,0,0,.5); .rail-step→#1d1d1f + rgba(0,0,0,.35); .ai-row
  input→#1d1d1f + rgba(255,255,255,.16); .quick .chip→#1d1d1f +
  rgba(255,255,255,.16), ховер rgba(255,255,255,.28); .tile→кромка
  rgba(255,255,255,.1) + тень rgba(0,0,0,.4) (фон через --tile); .foot→#0d0d0f
  + rgba(255,255,255,.12).
- rail-num #e8f1fd / rail-done #fff в dark НЕ переопределены — дословно по
  тёмному мокапу: #e8f1fd в landing-redesign-b-dark.html присутствует
  (проверено), светлые чипы на тёмном — канон мокапа. НЕ дефект.
- Пограничные токены — корректно без пар: --muted #86868b одинаков в :root
  обоих мокапов; #30d158 (--blue мокапа dark) продом не используется —
  .pbtn рендерится var(--accent) → #5FC493, что совпадает с мокапным
  --green:#5FC493 у .btn; --acc/--acc2 (#49ec9a/#55ed9c) относятся к канону
  тёмных модалей С18 (m-login/register), к светлому канону лендинга не
  относятся и не тронуты.
- Специфичность/каскад: [data-theme="dark"] (0-1-0) идёт в файле позже :root
  и переопределяет токены при равной специфичности — var()-правила выше
  меняются сами. e2e TC-LD-006 подтверждает computed body background
  rgb(0,0,0) в dark и rgb(255,255,255) после возврата в light.

## Задача 2.2 — Мобильные правила шапки ≤760 — approve

- Канон мокапа B `.nav .navlinks{display:none}.nav .auth a{display:none}`
  воспроизведён в ОБОИХ файлах с префиксом .lgpage: `.lgpage .nav .navlinks`
  (0-3-0) и `.lgpage .nav .auth a` (0-4-0) — мокапные 0-2-0/0-3-0 плюс один
  класс изоляции; литералы совпадают с мокапом.
- Гарантия видимости `.lgpage .nav .tbtn{display:grid}` (0-3-0) в обоих
  файлах внутри media-блока. Оборонительная: ни одно правило (ни светлое,
  ни dark) .tbtn не скрывает — скрытие `.lgpage .auth` (С18) на кнопку не
  влияет (сосед, не потомок); e2e это подтверждает фактически.
- e2e TC-LD-005 (390×844): .tbtn видима, x>195 (правая половина), x+width≤390
  (в границах вьюпорта), scrollWidth≤clientWidth — passed. Адаптированный
  TC-LR-008 (тот же вьюпорт) — expect .tbtn visible — passed.

## Задача 3.1 — Носители tests/web/test_landing_theme.py — approve

- 279 строк, TC-LD-001…006, трассировка в docstrings (номер кейса =
  docstring-префикс), уникальное имя файла (конфликтов сбора нет).
- Unit 001–004 собираются без playwright: импорт e2e-фикстур под try с
  importorskip + `_ui_skip = skipif(not (UI_TESTS and _E2E_IMPORTS_OK))` —
  в docker-образе коллекция не падает (паттерн J66 соблюдён); без UI_TESTS
  файл даёт 4 passed + 2 skipped.
- TC-LD-003 защищён от опечаток носителя «по образцу TC-LR-001»: 21 значение
  DARK_TOKENS проверяется «И в мокапе dark, И в токен-блоке App.vue, И в
  токен-блоке styles.css» (парсер блока режет по '[data-theme="dark"]{' до
  end-маркера каждого файла).
- e2e-якоря по design.md: .tbtn / html[data-theme] / 390px-геометрия / computed
  background после reload — всё заявленное в сценариях spec-дельты покрыто
  (клик → localStorage=dark → data-theme=dark → bg rgb(0,0,0); повторный
  клик → light → rgb(255,255,255); unset-старт → атрибут отсутствует).

## Задача 3.2 — Адаптация чужого носителя TC-LR-008 — approve

- tests/web/test_landing_redesign.py: docstring дополнен пометкой «Канон С26b
  (change add-landing-dark-theme): кнопка темы .tbtn — сосед .auth — остается
  видимой при 390px»; в тело добавлен `expect(pg.locator(".lgpage .nav
  .tbtn")).to_be_visible()` (3 строки). Сценарные якоря TC-LR-008 (navlinks
  скрыты, бренд виден, lg-* секции, sw≤cw) не тронуты.
- Правило «тот же коммит, пометка канона» соблюдено (адаптация в fa96746
  вместе с 3.1), красноты якорей адаптация не маскирует — усиление носителя.

## Пакет openspec (документы vs построенное)

- proposal Impact ↔ файлы: frontend/vue/index.html, App.vue, styles.css,
  tests/web/test_landing_theme.py (новый, уникальный) — все построены.
  Бэкенд/API — без изменений (в диффе backend-файлов нет). Мастер-спеки не
  модифицируются (дифф открывает только openspec/changes/*), дельта
  ADDED-only: только «## ADDED Requirements», мастера landing-dark-theme не
  существует — новая capability, конфликтов нет.
- tasks 1.1–3.2 ↔ коммиты: соответствие 1:1 (см. периметр); 3.3 (build +
  бюджеты + regress-final) — вне периметра этого ревью по соглашению партии.
  Чекбоксы оставлены `[ ]` — конвенция репо (соседний
  add-landing-redesign/tasks.md так же).
- spec-дельта ↔ код: три Requirements (кнопка/палитра/топлайн 390) имеют
  реализацию и e2e-якоря; сценарий «Дефолт — светлый канон» покрыт и юнитом
  (001: whitelist → атрибут не ставится), и e2e (006: unset → атрибут None).
- design.md механика ↔ код: setTheme дословно кабинет (сверено с
  cabinet/App.vue:1387–1404), boot-формула auto совпадает, токен-таблица
  design.md (10 строк) — подмножество DARK_TOKENS носителя.
- `openspec validate add-landing-dark-theme --strict` — valid (exit 0).

## Замечания

| Серьезность | Файл:строка | Замечание | Рекомендация |
|---|---|---|---|
| minor | openspec/changes/add-landing-dark-theme/proposal.md (Impact) | Impact перечисляет не все затронутые файлы: отсутствуют design/mocks/landing-redesign-b.html и landing-redesign-b-dark.html (+4 строки каждый — docs-коммиты f8cf10a/af11202, кнопка и мобильные правила в мокапах) и tests/web/test_landing_redesign.py (адаптация TC-LR-008). Суть не теряется: адаптация заявлена задачей 3.2 tasks.md, мокапы — одобренные («Норм», PR #214) артефакты док-волны. | В следующей правке пакета дополнить Impact двумя мокапами и адаптированным носителем; в этом пакете не блокирует. |

Blocker/Major: нет.

## Наблюдения (не замечания)

- **Статическая кнопка — иконка всегда луна**: в static-копии SVG фиксирован
  (луна, title «Тёмная тема») — при boot в dark до гидрации глиф на мгновение
  не совпадает с темой; после гидрации Vue рендерит солнце. Первый экран до
  гидрации — светлый канон по умолчанию, dark-boot — редкий путь; не блокер.
- **DOM мокапа vs прод**: в мокапах кнопка лежит ВНУТРИ span.auth (мокап ≤760
  скрывает только `.auth a` — анкеры), в проде кнопка вынесена СОСЕДОМ, т.к.
  С18 скрывает весь .auth (там кнопки модалок). CSS-канон сохранён дословно,
  расхождение DOM задокументировано в комментариях App.vue/index.html и
  соответствует требованию «сосед ПЕРЕД .auth».
- **Chunk-ворнинг сборки** (chunk > 500 kB) — ранее существовавший,
  informational, на выход сборки не влияет.

## Прогоны (HEAD 8817c06, рабочее дерево чистое)

- `cd frontend/vue && npm run build` — **exit 0** (built in 3.13s).
- `pytest tests/web/test_landing_theme.py tests/web/test_landing_redesign.py
  tests/web/test_login_modal.py tests/web/test_static.py -q` —
  **22 passed, 7 skipped** (11.08s).
- `UI_TESTS=1 LD_LIBRARY_PATH=…/pw-libs/root/usr/lib/x86_64-linux-gnu pytest
  tests/web/test_landing_theme.py -q` — **6 passed** (8.57s).
- `openspec validate add-landing-dark-theme --strict` — **valid**.
- Доп. сверка ревьюера: dist/index.html — boot-инлайн (1557) раньше CSS-линка
  (2123), `lg-tbtn` ×1; setTheme лендинга идентичен кабинету построчно.

## Вердикт: approve

Reviewer-Delegation: deleg-c26b-dark-external
