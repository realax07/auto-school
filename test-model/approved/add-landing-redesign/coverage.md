# Покрытие кейс-партии add-landing-redesign — TC-LR-001…004

Дельта: openspec/changes/add-landing-redesign/specs/landing-redesign/spec.md —
3 ADDED-требования, 4 сценария. Покрытие полное: 4/4 (по одному кейсу на
сценарий, порядок — как в спеке).

Носители: tests/web/test_landing_redesign.py — 8 тестов (3 unit + 5 e2e,
env-gate UI_TESTS=1). Номер в docstring носителя = номер кейса, к которому
носитель относится (на кейс — несколько носителей; имена функций сохранены
как уникальные идентификаторы, референс — строка «Автотест» кейса).

| Сценарий спеки | Кейс | Носители (TC-LR docstrings) | Статус последнего прогона |
|---|---|---|---|
| «Структура и тексты мокапа дословно» | TC-LR-001 | TC-LR-001 ×2: test_tc_lr_001_landing_mockup_texts_verbatim (unit), test_tc_lr_004_lg_sections_present_on_live_landing (e2e) | unit — в 18 passed; e2e — в 8/8 под UI_TESTS=1 |
| «Нет внешних ресурсов» | TC-LR-002 | TC-LR-002: test_tc_lr_003_canon_css_tokens_and_no_external_resources (unit) | в 18 passed |
| «Wiring жив после редизайна» | TC-LR-003 | TC-LR-003 ×4: test_tc_lr_002_functional_anchors_and_script_intact (unit), test_tc_lr_005_landing_wiring_modals_on_new_markup, test_tc_lr_006_ai_open_guest_opens_register, test_tc_lr_007_quick_chip_opens_register (e2e) | unit — в 18 passed; e2e — в 8/8 под UI_TESTS=1 |
| «Нет горизонтального скролла при 390px» | TC-LR-004 | TC-LR-004: test_tc_lr_008_mobile_390_no_horizontal_scroll (e2e) | в 8/8 под UI_TESTS=1 |

## Последний прогон
- `pytest tests/web/test_landing_redesign.py tests/web/test_login_modal.py
  tests/web/test_static.py -q` → 18 passed, 5 skipped (skip = e2e-гейт
  UI_TESTS+playwright) — воспроизведено при авторизации партии.
- `UI_TESTS=1 pytest tests/web/test_landing_redesign.py -q` → 8/8
  (3 unit + 5 e2e) — статус последнего прогона партии; в текущей сессии
  e2e-часть не воспроизводится: chromium не стартует (J66 — системные
  браузерные библиотеки отсутствуют, см.
  code-reviews/add-landing-redesign/review-1.1-1.2-1.3-1.4-2.1-2.2-3.1-3.2-001.md),
  носители падают на browser launch, unit-часть зелёная (3 passed).

## Сопутствующие носители (чужие партии, не тронуты)
- TC-UI-001 (change add-instructor-cabinet) в tests/web/test_ui_playwright.py —
  адаптирован под канон С26 в задаче 3.2 (коммит 9bf59cb: якорь заголовка
  h1 hero-сплита data-test=lg-hero).
- TC-UI-053 (BUG-055/BUG-056, ученический контур) там же — адаптирован в
  задаче 3.2 доп. (коммит 8a7fcce: якорь login-триггера .auth
  [data-open=login], триггеров на каноне два).
- Оба — смежное покрытие wiring «Войти» на редизайне; в кейс-партию
  TC-LR-001…004 не входят.
