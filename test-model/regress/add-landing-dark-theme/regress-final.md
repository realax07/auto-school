# Regress add-landing-dark-theme — regress-final.md

- change: add-landing-dark-theme
- date: 2027-01-01T10:39:46+00:00
- commit: b816768a1a104d4aa6d53f80decb227122239646
- worktree: /home/hermes-bot/wt-c26b
- verdict: PASS
- tier: domain (эшелон 1: доменный regress)
- duration: 757.0s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 18
- changed files: 18
  - code-reviews/add-landing-dark-theme/review-1.1-1.2-1.3-2.1-2.2-3.1-3.2-001.md
  - design/mocks/landing-redesign-b-dark.html
  - design/mocks/landing-redesign-b.html
  - frontend/vue/index.html
  - frontend/vue/src/pages/landing/App.vue
  - frontend/vue/src/pages/landing/styles.css
  - openspec/changes/add-landing-dark-theme/design.md
  - openspec/changes/add-landing-dark-theme/proposal.md
  - openspec/changes/add-landing-dark-theme/specs/landing-dark-theme/spec.md
  - openspec/changes/add-landing-dark-theme/tasks.md
  - test-model/approved/add-landing-dark-theme/TC-LD-001.md
  - test-model/approved/add-landing-dark-theme/TC-LD-002.md
  - test-model/approved/add-landing-dark-theme/TC-LD-003.md
  - test-model/approved/add-landing-dark-theme/TC-LD-004.md
  - test-model/approved/add-landing-dark-theme/coverage.md
  - test-model/reviews/add-landing-dark-theme/review-001-cases.md
  - tests/web/test_landing_redesign.py
  - tests/web/test_landing_theme.py
- suites: tests
- pytest exit code: 0

## Хвост лога (до 50 строк)

```
........................................................................ [ 10%]
........................................................................ [ 20%]
........................................................................ [ 30%]
........................................................................ [ 40%]
........................................................................ [ 51%]
........................................................................ [ 61%]
........................................................................ [ 71%]
........................................................................ [ 81%]
........................................................................ [ 91%]
.........................................................                [100%]
=============================== warnings summary ===============================
tests/api/test_s9_backend.py::test_tc_s9be_007_parallel_exchanges_exactly_one_200
  /home/hermes-bot/.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/pydantic/_internal/_generate_schema.py:2274: UnsupportedFieldAttributeWarning: The 'alias' attribute with value 'filename' was provided to the `Field()` function, which has no effect in the context it was used. 'alias' is field-specific metadata, and can only be attached to a model field using `Annotated` metadata or by assignment. This may have happened because an `Annotated` type alias using the `type` statement was used, or if the `Field()` function was attached to a single member of a union type.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
705 passed, 1 warning in 755.42s (0:12:35)
```
