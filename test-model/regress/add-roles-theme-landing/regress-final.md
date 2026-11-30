# Regress add-roles-theme-landing — regress-final.md

- change: add-roles-theme-landing
- date: 2026-11-30T00:14:59+00:00
- commit: b62d3f1bb11494cc50a7a7bdb8e6f1e6c420ff53
- worktree: /home/hermes-bot/auto-school
- verdict: PASS
- tier: domain (эшелон 1: доменный regress)
- duration: 761.0s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 25
- changed files: 25
  - Dockerfile
  - PLAN.md
  - backend/ai/provider.py
  - backend/ai/routes.py
  - code-reviews/add-giga-agent-tools/review-22.1.1-001.md
  - frontend/vue/src/pages/cabinet/App.vue
  - frontend/vue/src/pages/cabinet/styles.css
  - openspec/changes/add-giga-agent-tools/design.md
  - openspec/changes/add-giga-agent-tools/impact.md
  - openspec/changes/add-giga-agent-tools/proposal.md
  - openspec/changes/add-giga-agent-tools/specs/ai-tools/spec.md
  - openspec/changes/add-giga-agent-tools/specs/chat-widgets/spec.md
  - openspec/changes/add-giga-agent-tools/tasks.md
  - services/ai-bridge/ai-bridge.json
  - services/ai-bridge/app.py
  - services/ai-bridge/s22_harness.py
  - test-model/approved/add-giga-agent-tools/review-001-cases.md
  - test-model/impact/add-giga-agent-tools.md
  - test-model/regress/add-giga-agent-tools/regress-final.md
  - test-model/reviews/add-giga-agent-tools/review-001-cases.md
  - tests/api/test_s19_ai_bridge_glm.py
  - tests/api/test_s19_ai_chat.py
  - tests/api/test_s22_ai_tools.py
  - tests/unit/test_s19_ai_chat.py
  - tests/web/test_ui_playwright.py
- suites: tests
- pytest exit code: 0

## Хвост лога (до 50 строк)

```
........................................................................ [ 11%]
........................................................................ [ 22%]
........................................................................ [ 33%]
........................................................................ [ 45%]
........................................................................ [ 56%]
........................................................................ [ 67%]
........................................................................ [ 78%]
........................................................................ [ 90%]
...............................sssss..........................           [100%]
633 passed, 5 skipped in 758.50s (0:12:38)
```
