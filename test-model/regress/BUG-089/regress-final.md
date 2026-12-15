# Regress BUG-089 — regress-final.md

- change: BUG-089
- date: 2026-12-15T08:50:04+00:00
- commit: d1542329e04d229404447045bec15a992c4be43f
- worktree: /home/hermes-bot/auto-school
- verdict: PASS
- tier: domain (эшелон 1: доменный regress)
- duration: 937.3s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 12
- changed files: 12
  - code-reviews/BUG-089/review-BUG-089-001.md
  - code-reviews/BUG-089/review-BUG-089-001.md.provenance.json
  - frontend/vue/src/components/StudentSidebar.vue
  - frontend/vue/src/pages/cabinet/App.vue
  - test-model/bugs/BUG-089.md
  - test-model/impact/BUG-089.md
  - test-model/regress/BUG-089/regress-final.md
  - tests/web/test_bug089_corner_theme.py
  - tests/web/test_cabinet_page.py
  - tests/web/test_pdd_sections.py
  - tests/web/test_sidebar_unified.py
  - tests/web/test_ui_playwright.py
- suites: tests
- pytest exit code: 0

## Хвост лога (до 50 строк)

```
........................................................................ [ 10%]
........................................................................ [ 21%]
........................................................................ [ 31%]
........................................................................ [ 42%]
........................................................................ [ 53%]
........................................................................ [ 63%]
........................................................................ [ 74%]
........................................................................ [ 85%]
........................................................................ [ 95%]
.............................                                            [100%]
677 passed in 934.73s (0:15:34)
```
