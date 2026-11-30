# Regress add-giga-agent-tools — regress-final.md

- change: add-giga-agent-tools
- date: 2026-11-30T00:34:01+00:00
- commit: 27129edf2a282a6f5857230dde7ca871c2685a42
- worktree: /home/hermes-bot/auto-school
- verdict: PASS
- tier: domain (эшелон 1: доменный regress)
- duration: 721.6s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 26
- changed files: 26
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
  - test-model/regress/add-roles-theme-landing/regress-final.md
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
=============================== warnings summary ===============================
tests/api/test_s9_backend.py::test_tc_s9be_007_parallel_exchanges_exactly_one_200
  /home/hermes-bot/.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/pydantic/_internal/_generate_schema.py:2274: UnsupportedFieldAttributeWarning: The 'alias' attribute with value 'target' was provided to the `Field()` function, which has no effect in the context it was used. 'alias' is field-specific metadata, and can only be attached to a model field using `Annotated` metadata or by assignment. This may have happened because an `Annotated` type alias using the `type` statement was used, or if the `Field()` function was attached to a single member of a union type.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
633 passed, 5 skipped, 1 warning in 719.24s (0:11:59)
```
