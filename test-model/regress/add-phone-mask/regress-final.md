# Regress add-phone-mask — regress-final.md

- change: add-phone-mask
- date: 2026-12-15T13:37:47+00:00
- commit: 43e6a04853965469ee09080b4e30f7f5feb083de
- worktree: /home/hermes-bot/wt-mask
- verdict: PASS
- tier: domain (эшелон 1: доменный regress)
- duration: 929.9s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 49
- changed files: 49
  - backend/auth/auth.py
  - backend/auth/profile.py
  - backend/auth/register.py
  - backend/instructor/instructors.py
  - code-reviews/add-phone-mask/review-add-phone-mask-001.md
  - code-reviews/add-phone-mask/review-add-phone-mask-001.md.provenance.json
  - code-reviews/add-phone-mask/review-mapping.json
  - design/mocks/phone-mask-a.html
  - design/mocks/phone-mask-b.html
  - frontend/vue/src/pages/cabinet/App.vue
  - frontend/vue/src/pages/instructor-apply/App.vue
  - frontend/vue/src/pages/instructor-dashboard/App.vue
  - frontend/vue/src/pages/landing/App.vue
  - frontend/vue/src/shared/PhoneField.vue
  - frontend/vue/src/shared/RegisterModal.vue
  - frontend/vue/src/shared/phoneMask.js
  - openspec/changes/add-phone-mask/design.md
  - openspec/changes/add-phone-mask/impact.md
  - openspec/changes/add-phone-mask/proposal.md
  - openspec/changes/add-phone-mask/requirements.md
  - openspec/changes/add-phone-mask/specs/phone-mask/spec.md
  - openspec/changes/add-phone-mask/tasks.md
  - test-model/approved/add-phone-mask/TC-S25-001.md
  - test-model/approved/add-phone-mask/TC-S25-002.md
  - test-model/approved/add-phone-mask/coverage.md
  - test-model/impact/add-phone-mask.md
  - test-model/regress/add-phone-mask/regress-final.md
  - test-model/reviews/add-phone-mask/review-001-cases.md
  - tests/api/test_admin_users.py
  - tests/api/test_policy.py
  - tests/api/test_qa_s24_profile.py
  - tests/api/test_qa_s24_reads_attempts.py
  - tests/api/test_qa_s25_phone_mask.py
  - tests/api/test_register.py
  - tests/api/test_s10_backend.py
  - tests/api/test_s16_backend.py
  - tests/api/test_s16_hold_booking.py
  - tests/api/test_s19_ai_chat.py
  - tests/api/test_s3_backend.py
  - tests/api/test_s5_backend.py
  - tests/api/test_s7_backend.py
  - tests/api/test_s8_backend.py
  - tests/conftest.py
  - tests/unit/fixtures/phone_mask_harness.mjs
  - tests/unit/test_phone_mask.py
  - tests/unit/test_s19_ai_chat.py
  - tests/web/test_bug001.py
  - tests/web/test_bug090_phonefield.py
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
........................................................................ [ 73%]
........................................................................ [ 83%]
........................................................................ [ 94%]
.......................................                                  [100%]
687 passed in 927.62s (0:15:27)
```
