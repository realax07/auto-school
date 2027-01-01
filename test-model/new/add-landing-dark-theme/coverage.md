# Покрытие кейс-партии add-landing-dark-theme — TC-LD-001…004

Дельта: openspec/changes/add-landing-dark-theme/specs/landing-dark-theme/spec.md —
3 ADDED-требования, 4 сценария. Покрытие полное: 4/4 (по одному кейсу на
сценарий, порядок — как в спеке).

Носители: tests/web/test_landing_theme.py — 6 тестов (4 unit + 2 e2e,
env-gate UI_TESTS=1). Номер в docstring носителя = номер кейса, к которому
носитель относится (на кейс — несколько носителей; имена функций сохранены
как уникальные идентификаторы, референс — строка «Автотест» кейса).
test_tc_ld_006 — общий e2e-носитель кейсов TC-LD-001 и TC-LD-002 (в его
docstring оба номера: клик-механика — сценарий кнопки, assert'ы после
reload — сценарий тёмной темы).

| Сценарий спеки | Кейс | Носители (TC-LD docstrings) | Статус последнего прогона |
|---|---|---|---|
| «Кнопка переключает тему» | TC-LD-001 | TC-LD-001 ×2: test_tc_ld_002_tbtn_in_app_and_static_copy (unit), test_tc_ld_006_toggle_dark_then_light (e2e, общий с TC-LD-002) | unit — в 22 passed; e2e — в 6/6 под UI_TESTS=1 |
| «Тёмная тема применяется после перезагрузки» | TC-LD-002 | TC-LD-002 ×2: test_tc_ld_003_dark_palette_tokens_in_app_and_css (unit), test_tc_ld_006_toggle_dark_then_light (e2e, общий с TC-LD-001) | unit — в 22 passed; e2e — в 6/6 под UI_TESTS=1 |
| «Дефолт — светлый канон» | TC-LD-003 | TC-LD-003 ×1: test_tc_ld_001_boot_script_in_head_before_css (unit, boot-скрипт/атрибут-отсутствие) | в 22 passed |
| «Топлайн 390px без переполнения» | TC-LD-004 | TC-LD-004 ×2: test_tc_ld_004_mobile_header_rules_tbtn_stays_visible (unit), test_tc_ld_005_mobile_390_tbtn_visible_no_hscroll (e2e) | unit — в 22 passed; e2e — в 6/6 под UI_TESTS=1 |

## Последний прогон
- `pytest tests/web/test_landing_theme.py tests/web/test_landing_redesign.py
  tests/web/test_login_modal.py tests/web/test_static.py -q` → 22 passed,
  7 skipped (skip = e2e-гейт UI_TESTS+playwright) — воспроизведено при
  авторизации партии (эта сессия), в том числе после синхронизации
  docstrings носителя.
- `UI_TESTS=1 pytest tests/web/test_landing_theme.py -q` → 6/6
  (4 unit + 2 e2e) — статус последнего прогона партии (коммит 7eb93fd);
  в текущей сессии e2e-часть не воспроизводится: chromium не стартует —
  chrome-headless-shell: error while loading shared libraries:
  libatk-1.0.so.0 (J66 — системные браузерные библиотеки отсутствуют, см.
  incidents.md и прецедент add-landing-redesign), e2e-носители падают на
  browser launch, unit-часть зелёная (4 passed).

## Сопутствующие носители (чужие партии, не тронуты)
- TC-LR-004 (change add-landing-redesign) в tests/web/test_landing_redesign.py
  (test_tc_lr_008_mobile_390_no_horizontal_scroll) — адаптирован под канон
  С26b в задаче 3.2 (коммит fa96746: .tbtn видима при 390px при скрытых
  navlinks/.auth, бренд на месте) — смежное покрытие топлайна 390px;
  в кейс-партию TC-LD-001…004 не входит.
