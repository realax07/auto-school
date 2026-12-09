# Regress add-profile-readtracking — regress-final.md

- change: add-profile-readtracking
- date: 2026-12-09T12:23:19+00:00
- commit: 9886daafa9814cb662f6dacce5991ab63fde9146
- worktree: /home/hermes-bot/wt-s24
- verdict: FAIL
- tier: domain (эшелон 1: доменный regress)
- duration: 1013.0s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 35
- changed files: 35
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
  - tests/web/test_sidebar_unified.py
  - tests/web/test_ui_playwright.py
- suites: tests
- pytest exit code: 1

## Хвост лога (до 50 строк)

```
>       page.click('.mtab:has-text("Кошелек")')

tests/web/test_ui_playwright.py:5795: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/sync_api/_generated.py:16300: in click
    self._sync(
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/page.py:1125: in click
    return await self._main_frame.click(
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/frame.py:587: in click
    return await self._channel.click(
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/channel_owner.py:387: in finish
    raise e from None
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/channel_owner.py:352: in finish
    result = await zone.run_async(lambda: awaitable)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <playwright._impl.utils.zones.Zone object at 0x7cc4cf753700>
func = <function ChannelOwner._wrap_api_call.<locals>.finish.<locals>.<lambda> at 0x7cc4cf89e2a0>

    async def run_async(self, func: Callable[[], Awaitable[R]]) -> R:
        # Python: run() of an async function. The coroutine runs when it is awaited,
        # so the zone must be current while it is awaited, not while it is created.
        token = _async_local_storage.set(self)
        try:
>           return await func()
                   ^^^^^^^^^^^^
E           playwright._impl._errors.TimeoutError: Page.click: Timeout 30000ms exceeded.
E           Call log:
E             - waiting for locator(".mtab:has-text(\"Кошелек\")")

../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/utils/zones.py:58: TimeoutError
=============================== warnings summary ===============================
tests/api/test_s9_backend.py::test_tc_s9be_007_parallel_exchanges_exactly_one_200
  /home/hermes-bot/.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/pydantic/_internal/_generate_schema.py:2274: UnsupportedFieldAttributeWarning: The 'alias' attribute with value 'application_id' was provided to the `Field()` function, which has no effect in the context it was used. 'alias' is field-specific metadata, and can only be attached to a model field using `Annotated` metadata or by assignment. This may have happened because an `Annotated` type alias using the `type` statement was used, or if the `Field()` function was attached to a single member of a union type.
    warnings.warn(

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ============================
FAILED tests/web/test_qa_s18_mobile.py::test_qa_s18_mobile_cards_live_390 - p...
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_send_message_bubbles_no_session_tail
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_history_survives_reload
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_mobile_layout_390
FAILED tests/web/test_ui_playwright.py::test_tc_ui_061_student_wallet_topup_updates_balance
FAILED tests/web/test_ui_playwright.py::test_tc_ui_072_pdd_rules_toc_opens_chapter_without_reload
FAILED tests/web/test_ui_playwright.py::test_tc_ui_076_pdd_tickets_fines_snav_tabs
FAILED tests/web/test_ui_playwright.py::test_s18_mobile_login_bottomsheet_tabbar_cabinet
FAILED tests/web/test_ui_playwright.py::test_s18_desktop_tabbar_hidden_and_fines_table_intact
FAILED tests/web/test_ui_playwright.py::test_s18_mobile_geometry_hit_targets
10 failed, 664 passed, 1 warning in 1010.15s (0:16:50)
```
