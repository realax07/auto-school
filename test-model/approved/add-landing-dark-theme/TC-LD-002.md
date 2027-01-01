# TC-LD-002 — Тёмная тема применяется после перезагрузки (палитра мокапа B-dark)

- Автотест: `tests/web/test_landing_theme.py::test_tc_ld_003_dark_palette_tokens_in_app_and_css`
- Автотест: `tests/web/test_landing_theme.py::test_tc_ld_006_toggle_dark_then_light`
- Приоритет: Must (Спринт 26, add-landing-dark-theme, задачи 2.1, 1.1)
- Статус: автоматизирован (rule 6 — TC-ID в docstring теста); кейс партии change add-landing-dark-theme
- Цель: под [data-theme="dark"] лендинг рендерит палитру канона
  design/mocks/landing-redesign-b-dark.html, и тёмная тема реально применяется
  после перезагрузки страницы.
- Трассировка:
  - Requirement: Тёмная палитра лендинга по мокапу B-dark | Scenario: Тёмная тема применяется после перезагрузки

## GIVEN / WHEN / THEN
- GIVEN unit: канон design/mocks/landing-redesign-b-dark.html; исходники
  frontend/vue/src/pages/landing/App.vue и styles.css — в каждом блок
  [data-theme="dark"]; e2e: собранный dist (npm run build); localStorage
  'theme' = 'dark' и страница перезагружена (носитель получает это кликом
  .tbtn — механикой кейса TC-LD-001, с ожиданием навигации)
- WHEN страница «/» открыта/перегружена в тёмной теме
- THEN html[data-theme=dark], body background #000, акцент #5FC493 в
  computed стилях кнопок; unit — каждый из 21 токена dark-палитры
  (body #000, --ink #f5f5f7, акцент #5FC493 / ховер #74d6a4, link #7ED0A6,
  nav rgba(22,22,23,.82) с кромкой, tile/rail #161617 с кромками,
  чипы #1d1d1f, band #101013, foot #0d0d0f, .grad #5FC493→#A4E3C3,
  hero-glow rgba(95,196,147,.14), тёмные тени) найден И в мокапе, И в
  токен-блоке каждого файла; e2e — после reload html[data-theme=dark] и
  body computed background rgb(0,0,0)

## Примечание
- Два носителя на кейс; у обоих docstring начинается с TC-LD-002 — номер в
  docstring = номер кейса партии (имена функций — уникальные идентификаторы
  носителей, референс — строки «Автотест» выше).
- e2e-носитель test_tc_ld_006 — общий с кейсом TC-LD-001 (в docstring оба
  номера): клик-механика обслуживает сценарий «Кнопка переключает тему»,
  assert'ы после reload (html[data-theme=dark], body #000) — этот сценарий;
  env-gate UI_TESTS=1 (фабричное правило), против dist.
- unit-носитель — проверка «И в мокапе, И в токен-блоке» по образцу
  TC-LR-001 (защита от опечаток носителя).
