# TC-LD-001 — Кнопка переключает тему (кнопка-иконка .tbtn на лендинге «/»)

- Автотест: `tests/web/test_landing_theme.py::test_tc_ld_002_tbtn_in_app_and_static_copy`
- Автотест: `tests/web/test_landing_theme.py::test_tc_ld_006_toggle_dark_then_light`
- Приоритет: Must (Спринт 26, add-landing-dark-theme, задачи 1.2–1.3)
- Статус: автоматизирован (rule 6 — TC-ID в docstring теста); кейс партии change add-landing-dark-theme
- Цель: клик по кнопке-иконке .tbtn в шапке лендинга применяет противоположную тему
  дословной механикой кабинета (localStorage 'theme' + data-theme на html +
  перезагрузка страницы).
- Трассировка:
  - Requirement: Кнопка-иконка переключения темы на лендинге | Scenario: Кнопка переключает тему

## GIVEN / WHEN / THEN
- GIVEN лендинг «/» в светлой теме (ключ 'theme' в localStorage отсутствует —
  атрибут data-theme не установлен, фон белый); кнопка .tbtn — круг 34px с
  SVG-иконкой луна/солнце (без эмодзи), СОСЕД перед span.auth — в App.vue
  (реактивная иконка, setTheme — дословно кабинет: localStorage 'theme' +
  data-theme + reload 60мс; тема — реальный data-theme html, fallback light)
  И в статической копии index.html (inline onclick guarded try/catch —
  работает до гидрации); для e2e — собранный dist (npm run build)
- WHEN нажимается .tbtn на «/» (unit: сверка исходников — разметка и механика
  setTheme в обоих файлах; e2e: клик по .lgpage .nav .tbtn с ожиданием
  навигации, затем повторный клик)
- THEN localStorage 'theme' получает противоположное значение (dark после
  первого клика, light после повторного), html получает data-theme той же
  темы, страница перезагружается в новую тему; e2e: после reload
  html[data-theme=dark] и body computed background rgb(0,0,0), после
  повторного клика html[data-theme=light] и фон rgb(255,255,255)

## Примечание
- Два носителя на кейс; у обоих docstring начинается с TC-LD-001 — номер в
  docstring = номер кейса партии (имена функций — уникальные идентификаторы
  носителей, референс — строки «Автотест» выше).
- e2e-носитель test_tc_ld_006 — общий с кейсом TC-LD-002 (его половина
  «после reload body computed background #000»); env-gate UI_TESTS=1
  (фабричное правило), против dist.
