# Regress BUG-091 — regress-final.md

- change: BUG-091
- date: 2026-12-16T14:04:55+00:00
- commit: 551e5c0194d0849f4fcc26bf3ffb21706e0502ee
- worktree: /home/hermes-bot/auto-school
- verdict: PASS
- tier: domain (эшелон 1: доменный regress)
- duration: 1158.4s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 15
- changed files: 15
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
  - tests/web/test_bug090_phonefield.py
  - tests/web/test_bug091_backline_mask.py
  - tests/web/test_ui_playwright.py
- suites: tests
- pytest exit code: 0

## Хвост лога (до 50 строк)

```
........................................................................ [ 10%]
........................................................................ [ 20%]
........................................................................ [ 31%]
........................................................................ [ 41%]
........................................................................ [ 52%]
........................................................................ [ 62%]
........................................................................ [ 72%]
........................................................................ [ 83%]
........................................................................ [ 93%]
...........................................                              [100%]
=============================== warnings summary ===============================
tests/api/test_s9_backend.py::test_tc_s9be_007_parallel_exchanges_exactly_one_200
  /home/hermes-bot/.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/pydantic/_internal/_generate_schema.py:2274: UnsupportedFieldAttributeWarning: The 'alias' attribute with value 'data' was provided to the `Field()` function, which has no effect in the context it was used. 'alias' is field-specific metadata, and can only be attached to a model field using `Annotated` metadata or by assignment. This may have happened because an `Annotated` type alias using the `type` statement was used, or if the `Field()` function was attached to a single member of a union type.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
691 passed, 1 warning in 1154.52s (0:19:14)
```
