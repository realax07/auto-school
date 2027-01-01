# TC-LR-003 — Wiring жив после редизайна (модалки, ГигаЧат, контур)

- Автотест: `tests/web/test_landing_redesign.py::test_tc_lr_002_functional_anchors_and_script_intact`
- Автотест: `tests/web/test_landing_redesign.py::test_tc_lr_005_landing_wiring_modals_on_new_markup`
- Автотест: `tests/web/test_landing_redesign.py::test_tc_lr_006_ai_open_guest_opens_register`
- Автотест: `tests/web/test_landing_redesign.py::test_tc_lr_007_quick_chip_opens_register`
- Приоритет: Must (Спринт 26, add-landing-redesign, задачи 1.1–1.4/3.1)
- Статус: автоматизирован (rule 6 — TC-ID в docstring теста); кейс партии change add-landing-redesign
- Трассировка:
  - Requirement: Сохранение функционального контура лендинга | Scenario: Wiring жив после редизайна

## GIVEN / WHEN / THEN
- GIVEN гость на «/» (дист, собранный npm run build): модалки
  #m-login/#m-register с consent-гейтом, блок ГигаЧата
  (#ai-input/#ai-open, чипы .quick), стрелка #to-teachers; unit-носитель
  работает по исходнику App.vue без браузера
- WHEN открывается «/» и кликаются «Войти», «Зарегистрироваться», чип
  ГигаЧата (и #ai-open), стрелка к инструкторам; unit — сверка якорей
  контура и script-блока
- THEN модалки открываются: .auth [data-open=login] → #m-login.overlay,
  Esc закрывает; hero-CTA [data-open=register] → #m-register.overlay с
  choice-шагом выбора роли, Esc закрывает; ГигаЧат: fill #ai-input +
  клик #ai-open для гостя открывает #m-register с подсказкой «Задайте
  этот вопрос ГигаЧату после входа», клик чипа .quick [data-scenario]
  открывает #m-register и пишет сценарий в sessionStorage ai_prefill;
  unit — контур дословен: id="ai-input"/id="ai-open"/id="to-teachers",
  data-open="login"/"register", .quick + [data-scenario], e2e-якоря
  data-test=lg-hero/lg-rail/lg-giga/lg-band, script-блок не тронут
  (postJSON('/api/register', setToken(res.data.token),
  location.href='/cabinet', useLoginWiring, ai_prefill) — контракт
  POST /api/register и маска/consent регистрации не изменены)

## Примечание
- Стрелка к инструкторам (#to-teachers): носитель кейса — unit-якорь
  (id, title="Лендинг для водителей-учителей", script-блок на месте —
  контракт «неизменен»); фактический обработчик в App.vue —
  легаси-заглушка alert («лендинг водителей-учителей — следующая
  страница», комментарий волны 21.3), e2e-клик стрелки партией не
  носится — за границей носителей.
- Четыре носителя на кейс (1 unit + 3 e2e); docstring всех начинается
  с TC-LR-003 — номер в docstring = номер кейса; имена функций —
  уникальные идентификаторы, референс — строки «Автотест» выше.
- e2e-носители — env-gate UI_TESTS=1 (фабричное правило), против dist.
