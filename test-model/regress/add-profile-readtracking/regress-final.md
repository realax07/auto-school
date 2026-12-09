# Regress add-profile-readtracking — regress-final.md

- change: add-profile-readtracking
- date: 2026-12-09T15:02:02+00:00
- commit: 317281f581287726c93b756288073c20fb82c0f1
- worktree: /home/hermes-bot/wt-s24
- verdict: PASS
- tier: domain (эшелон 1: доменный regress)
- duration: 1034.7s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 36
- changed files: 36
  - PLAN.md
  - backend/app.py
  - backend/auth/profile.py
  - backend/core/db.py
  - backend/student/reads.py
  - code-reviews/add-profile-readtracking/review-add-profile-readtracking-001.md
  - code-reviews/add-profile-readtracking/review-add-profile-readtracking-001.md.provenance.json
  - code-reviews/add-profile-readtracking/review-mapping.json
  - frontend/vue/cabinet.html
  - frontend/vue/src/components/MobileTabBar.vue
  - frontend/vue/src/components/StudentSidebar.vue
  - frontend/vue/src/pages/cabinet/App.vue
  - frontend/vue/src/pages/cabinet/sections/PddRules.vue
  - frontend/vue/src/pages/cabinet/sections/PddSigns.vue
  - frontend/vue/src/pages/cabinet/sections/PddTickets.vue
  - frontend/vue/src/pages/cabinet/styles.css
  - openspec/changes/add-profile-readtracking/design.md
  - openspec/changes/add-profile-readtracking/impact.md
  - openspec/changes/add-profile-readtracking/proposal.md
  - openspec/changes/add-profile-readtracking/requirements.md
  - openspec/changes/add-profile-readtracking/specs/profile-readtracking/spec.md
  - openspec/changes/add-profile-readtracking/tasks.md
  - test-model/approved/add-profile-readtracking/TC-S24-001.md
  - test-model/approved/add-profile-readtracking/TC-S24-002.md
  - test-model/approved/add-profile-readtracking/TC-S24-003.md
  - test-model/approved/add-profile-readtracking/coverage.md
  - test-model/impact/add-profile-readtracking.md
  - test-model/regress/add-profile-readtracking/regress-final.md
  - test-model/reviews/add-profile-readtracking/review-001-cases.md
  - tests/api/test_qa_s24_profile.py
  - tests/api/test_qa_s24_reads_attempts.py
  - tests/web/test_mobile_tabbar.py
  - tests/web/test_pdd_sections.py
  - tests/web/test_qa_s18_mobile.py
  - tests/web/test_sidebar_unified.py
  - tests/web/test_ui_playwright.py
- suites: tests
- pytest exit code: 0

## Хвост лога (до 50 строк)

```
........................................................................ [ 10%]
........................................................................ [ 21%]
........................................................................ [ 32%]
........................................................................ [ 42%]
........................................................................ [ 53%]
........................................................................ [ 64%]
........................................................................ [ 74%]
........................................................................ [ 85%]
........................................................................ [ 96%]
.........................                                                [100%]
673 passed in 1032.03s (0:17:12)
```
