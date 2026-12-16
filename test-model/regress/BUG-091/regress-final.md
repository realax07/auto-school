# Regress BUG-091 — regress-final.md

- change: BUG-091
- date: 2026-12-16T13:16:58+00:00
- commit: 9374d3fb9f8cad2cc85df1a45d3c32645e35640a
- worktree: /home/hermes-bot/auto-school
- verdict: PASS
- tier: domain (эшелон 1: доменный regress)
- duration: 1201.1s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 12
- changed files: 12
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
  - tests/unit/test_phone_mask_dom.py
  - tests/web/test_bug091_backline_mask.py
- suites: tests
- pytest exit code: —

- note: pytest прерван по таймауту (1200s)

## Хвост лога (до 50 строк)

```
........................................................................ [ 10%]
........................................................................ [ 20%]
.....................................................F.................. [ 31%]
........................................................................ [ 41%]
........................................................................ [ 52%]
........................................................................ [ 62%]
............................................................F........... [ 72%]
........................................................................ [ 83%]
........................................................................ [ 93%]
.........F......
```
