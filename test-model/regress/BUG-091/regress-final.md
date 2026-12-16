# Regress BUG-091 — regress-final.md

- change: BUG-091
- date: 2026-12-16T13:37:44+00:00
- commit: 3a5bf6cbce807fdea16945d476786f9b4cb5e8b4
- worktree: /home/hermes-bot/auto-school
- verdict: FAIL
- tier: domain (эшелон 1: доменный regress)
- duration: 1198.7s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 13
- changed files: 13
  - code-reviews/BUG-091/review-BUG-091-001.md
  - code-reviews/BUG-091/review-BUG-091-001.md.provenance.json
  - design/mocks/reg-back-button.html
  - frontend/vue/src/pages/instructors/styles.css
  - frontend/vue/src/pages/landing/App.vue
  - frontend/vue/src/pages/landing/styles.css
  - frontend/vue/src/shared/PhoneField.vue
  - frontend/vue/src/shared/RegisterModal.vue
  - test-model/bugs/BUG-091.md
  - test-model/impact/BUG-091.md
  - test-model/regress/BUG-091/regress-final.md
  - tests/unit/test_phone_mask_dom.py
  - tests/web/test_bug091_backline_mask.py
- suites: tests
- pytest exit code: 1

## Хвост лога (до 50 строк)

```
>       assert "applyPhoneMask(e.target.value)" in src
E       AssertionError: assert 'applyPhoneMask(e.target.value)' in '<!-- shared/PhoneField.vue — единый ввод телефона с маской РФ (change\n     add-phone-mask, задачи 1.2/1.3; design.md...я (проп hint) — канон мокапа .hint */\n.hint{font-size:11px;color:#64748b;margin-top:7px;line-height:1.45}\n</style>\n'

tests/web/test_bug090_phonefield.py:41: AssertionError
___________________ test_s24_profile_data_and_sign_read_e2e ____________________

page = <Page url='http://127.0.0.1:38035/cabinet#/profile'>
server = 'http://127.0.0.1:38035'

    def test_s24_profile_data_and_sign_read_e2e(page, server):
        """TC-S24-E2E-001 (change add-profile-readtracking, задача 3.3): вход →
        раздел «Профиль» — правка телефона сохраняется и переживает
        перезагрузку; «Знаки» — открытие детали отмечает знак прочитанным,
        состояние переживает перезагрузку (unread/read классы)."""
        from playwright.sync_api import expect
        _seed_session(page, "session_token", _student_token(server))
        page.goto(f"{server}/cabinet#/profile")
        expect(page.locator("#sec-profile")).to_be_visible()
    
        # правка телефона: новое значение → Сохранить → без ошибки
        # (adapted, change add-phone-mask 1.3: поле #pf-phone — PhoneField,
        # input несет маску «(999) 123-45-67» — префикс «+7» рендерит чип
        # компонента; хранение/GET — канон «+7 (…)», заказано change'ом)
        new_phone_masked = "(999) 123-45-67"
        page.locator("#pf-phone").fill("+7 (999) 123-45-67")
        page.locator("#pf-save").click()
        page.wait_for_timeout(700)
>       expect(page.locator("#pf-phone-err")).to_be_hidden()
E       AssertionError: Locator expected to be hidden
E       Actual value: visible 
E       Call log:
E         - Expect "to_be_hidden" locator("#pf-phone-err") with timeout 5000ms
E         - waiting for locator("#pf-phone-err")
E           14 × locator resolved to <div class="pf-err" id="pf-phone-err">Укажите все 11 цифр</div>
E              - unexpected value "visible"
E       
E       Aria snapshot:
E       - text: Укажите все 11 цифр

tests/web/test_ui_playwright.py:6096: AssertionError
=============================== warnings summary ===============================
tests/api/test_s9_backend.py::test_tc_s9be_007_parallel_exchanges_exactly_one_200
  /home/hermes-bot/.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/pydantic/_internal/_generate_schema.py:2274: UnsupportedFieldAttributeWarning: The 'alias' attribute with value 'filename' was provided to the `Field()` function, which has no effect in the context it was used. 'alias' is field-specific metadata, and can only be attached to a model field using `Annotated` metadata or by assignment. This may have happened because an `Annotated` type alias using the `type` statement was used, or if the `Field()` function was attached to a single member of a union type.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
FAILED tests/web/test_bug090_phonefield.py::test_bug090_phonefield_chip_chevron_down
FAILED tests/web/test_ui_playwright.py::test_s24_profile_data_and_sign_read_e2e
2 failed, 689 passed, 1 warning in 1189.42s (0:19:49)
```
