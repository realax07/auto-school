# Review-001 — ревью кейсов add-landing-dark-theme (итерация 001)

- Change: add-landing-dark-theme (МИНИ-ВОЛНА С26b: тёмная тема лендинга «/» —
  кнопка-иконка .tbtn, палитра мокапа B-dark, топлайн 390px)
- Ревьюер: qa_case_reviewer (независимая сторона, делегирование ПМ)
- Дата: 2027-01-01
- Вход: test-model/new/add-landing-dark-theme/ — 5 файлов (TC-LD-001…004 +
  coverage.md). Дельта: openspec/changes/add-landing-dark-theme/specs/
  landing-dark-theme/spec.md — 3 ADDED-требования / 4 сценария.
- Арбитры: спека (см. выше); носитель tests/web/test_landing_theme.py
  (6 тестов: 4 unit + 2 e2e, env-gate UI_TESTS=1); мокап
  design/mocks/landing-redesign-b-dark.html; исходники frontend/vue
  (index.html, App.vue, styles.css).
- HEAD: 9f7d4e1 (feat/landing-dark-theme), рабочее дерево чистое на входе.

## Проверено

1. Трейс-строки — 4/4 кейсов: заголовки спеки перенесены вербатим, одной
   строкой (Requirement:/Scenario: без markdown-решёток): TC-LD-001 →
   «Requirement: Кнопка-иконка переключения темы на лендинге | Scenario:
   Кнопка переключает тему»; TC-LD-002 → «Requirement: Тёмная палитра
   лендинга по мокапу B-dark | Scenario: Тёмная тема применяется после
   перезагрузки»; TC-LD-003 → «…Тёмная палитра… | Scenario: Дефолт —
   светлый канон»; TC-LD-004 → «Requirement: Топлайн лендинга в портрете
   ≤760px | Scenario: Топлайн 390px без переполнения». Заголовки кейсов —
   те же вербатим-сценарии спеки.
2. Полнота покрытия — 4 сценария спеки покрыты 4/4: по одному кейсу на
   сценарий, порядок как в спеке; лишних кейсов нет (4 кейса = 4 сценария,
   не больше и не меньше). coverage.md согласован: таблица
   «сценарий ↔ кейс ↔ носители» 1:1 со строками «Автотест:» кейсов;
   раскладка 6 тестов (4 unit + 2 e2e) соответствует файлу носителя;
   раскладка ссылок TC-LD-001 ×2 / TC-LD-002 ×2 / TC-LD-003 ×1 /
   TC-LD-004 ×2 = 7 ссылок на 6 уникальных тестов (test_tc_ld_006 —
   общий носитель TC-LD-001/002, в docstring оба номера) — сходится.
3. Ссылки на автоматизацию — 7 строк «Автотест:» в 4 кейсах: все имена
   существуют в tests/web/test_landing_theme.py
   (test_tc_ld_001_boot_script_in_head_before_css,
   test_tc_ld_002_tbtn_in_app_and_static_copy,
   test_tc_ld_003_dark_palette_tokens_in_app_and_css,
   test_tc_ld_004_mobile_header_rules_tbtn_stays_visible,
   test_tc_ld_005_mobile_390_tbtn_visible_no_hscroll,
   test_tc_ld_006_toggle_dark_then_light), путь/файл корректны, ссылок на
   несуществующие тесты нет, непокрытых тестов партии нет.
4. Docstrings носителей — 6/6: номер в docstring = кейсу, к которому
   носитель отнесён строкой «Автотест» (test_tc_ld_001 → TC-LD-003;
   test_tc_ld_002 → TC-LD-001; test_tc_ld_003 → TC-LD-002;
   test_tc_ld_004 и test_tc_ld_005 → TC-LD-004; test_tc_ld_006 →
   «TC-LD-001 + TC-LD-002» — оба кейса, как заявлено в Примечаниях обоих).
   Расхождение имён функций (tc_ld_001…006) с номерами кейсов
   задокументировано в coverage.md и Примечаниях кейсов (имена —
   уникальные идентификаторы, референс — строка «Автотест») — фабричная
   схема, как в С26.
5. Шаги/ожидаемое — 4/4 кейсов осмысленны и соответствуют сценариям спеки;
   счетные и фактические детали проверены по коду/истории: «21 токен»
   TC-LD-002 = фактическая длина DARK_TOKENS (ast-подсчёт: 21); каждая
   заявленная THEN-величина воспроизводится в носителе (rgb(0,0,0) после
   reload, x > 195 = 390/2, scrollWidth ≤ clientWidth, boot-скрипт до
   styles.css, if (t === 'dark' || t === 'light' || t === 'auto'));
   специфичность «0-3-0 выше скрывающих 0-2-0» подтверждена media-блоками
   styles.css/App.vue (.lgpage .nav .tbtn{display:grid} против
   .lgpage .auth{display:none}); референсные коммиты 7eb93fd (прогон
   партии) и fa96746 (адаптация TC-LR-008 под канон С26b) есть в истории
   ветки; «бренд слева» THEN TC-LD-004 не потерян — смежный носитель чужой
   партии TC-LR-004 (test_tc_lr_008) реально фиксирует видимость бренда
   (.lgpage .brand, test_landing_redesign.py:279), что кейс честно
   декларирует как смежное покрытие вне партии.
6. Контрольный прогон носителей: `pytest tests/web/test_landing_theme.py
   -q` → 4 passed, 2 skipped (unit зелёные; 2 e2e гейтятся skipif
   UI_TESTS=1 + playwright — ожидаемо, полный прогон с UI_TESTS=1 — за ПМ
   в regress).

## Замечания

- Нет. Blocker: 0. Major: 0. Minor: 0.
- Наблюдение (не замечание, самим coverage.md задокументировано): статус
  «e2e — 6/6 под UI_TESTS=1» в coverage.md взят из прогона авторизации
  партии (коммит 7eb93fd — «e2e 6 passed») и в текущей сессии не
  воспроизводится — chromium не стартует (J66: libatk-1.0.so.0, прецедент
  add-landing-redesign); coverage.md это прямо указывает, unit-часть
  зелёная. Действий не требует.

## Итог

Итог: одобрить — кейсы TC-LD-001…004 перенесены в
test-model/approved/add-landing-dark-theme/ (git mv, 5 файлов: 4 кейса +
coverage.md). Носители в контрольном прогоне зелёные (unit 4 passed,
e2e 2 skipped без UI_TESTS — ожидаемо).

## Вердикт: approve

Reviewer-Delegation: deleg-c26b-qa-external
