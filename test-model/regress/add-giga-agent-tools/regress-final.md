# Regress add-giga-agent-tools — regress-final.md

- change: add-giga-agent-tools
- date: 2026-11-29T23:56:33+00:00
- commit: 02a9d74f68c20a7f6753561cbe17f73391a1c407
- worktree: /home/hermes-bot/auto-school
- verdict: FAIL
- tier: domain (эшелон 1: доменный regress)
- duration: 804.2s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 23
- changed files: 23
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
  - test-model/reviews/add-giga-agent-tools/review-001-cases.md
  - tests/api/test_s19_ai_bridge_glm.py
  - tests/api/test_s19_ai_chat.py
  - tests/api/test_s22_ai_tools.py
  - tests/unit/test_s19_ai_chat.py
- suites: tests
- pytest exit code: 1

## Хвост лога (до 50 строк)

```
            # клики до композера доходят (не перехватываются таб-баром):
            # реальная отправка с мобилки проходит до ответа ассистента
            page.fill("#ai-input", "Кто главный на круге?")
            page.locator("#ai-send").click()
>           expect(page.locator(".ai-msg-user .ai-bubble")).to_have_text(
                "Кто главный на круге?")
E               AssertionError: Locator expected to have text 'Кто главный на круге?'
E               Actual value: None
E               Error: element(s) not found 
E               Call log:
E                 - Expect "to_have_text" locator(".ai-msg-user .ai-bubble") with timeout 5000ms
E                 - waiting for locator(".ai-msg-user .ai-bubble")
E               
E               Aria snapshot:
E               - emphasis: Сбер
E               - text: Автошкола
E               - button "Профиль": СО
E               - navigation "Мобильная навигация":
E                 - button "Главная":
E                   - img
E                   - text: Главная
E                 - button "Записи":
E                   - img
E                   - text: Записи
E                 - button "Обучение":
E                   - img
E                   - text: Обучение
E                 - button "Кошелек":
E                   - img
E                   - text: Кошелек
E                 - button "Профиль":
E                   - img
E                   - text: Профиль
E               - img
E               - text: Добрый день! Спроси что угодно про обучение, экзамен или ПДД — помогу подготовиться
E               - textbox "Спроси что угодно про обучение, экзамен или ПДД...": Кто главный на круге?
E               - text: Не получилось отправить сообщение. Попробуйте еще раз чуть позже.
E               - button "Вложения — скоро" [disabled]:
E                 - img
E               - text: Скоро
E               - button "Отправить":
E                 - img
E               - contentinfo: СберАвтошкола · кабинет ученика Спринт 1 · визуал

tests/web/test_ui_playwright.py:5036: AssertionError
=========================== short test summary info ============================
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_send_message_bubbles_no_session_tail
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_history_survives_reload
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_mobile_layout_390
3 failed, 635 passed in 801.82s (0:13:21)
```
