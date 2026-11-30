# Regress add-giga-agent-tools — regress-final.md

- change: add-giga-agent-tools
<<<<<<< HEAD
- date: 2026-11-30T15:06:17+00:00
- commit: b117853398748448cbc46f7ede3a5249d5df5244
=======
- date: 2026-11-30T15:47:40+00:00
- commit: a9f824fd0c5a2502049041957af0d4d026984721
>>>>>>> chore/s22-carriers
- worktree: /home/hermes-bot/auto-school
- verdict: FAIL
- tier: domain (эшелон 1: доменный regress)
- duration: 985.6s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 3
- changed files: 3
  - test-model/regress/add-giga-agent-tools/regress-final.md
  - tests/web/test_pdd_sections.py
  - tests/web/test_sidebar_unified.py
- suites: tests
- pytest exit code: 1

## Хвост лога (до 50 строк)

```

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

self = <playwright._impl.utils.zones.Zone object at 0x7961f8805900>
func = <function ChannelOwner._wrap_api_call.<locals>.finish.<locals>.<lambda> at 0x7961fbdb3d70>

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
=========================== short test summary info ============================
FAILED tests/api/test_qa_sprint1.py::test_nfr001_login_latency_under_500ms - ...
FAILED tests/test_container_contract.py::test_compose_yaml_valid_and_services_exactly_app_nginx_ai_bridge
FAILED tests/web/test_qa_s18_mobile.py::test_qa_s18_mobile_cards_live_390 - p...
FAILED tests/web/test_ui_playwright.py::test_s4_my_requests_badges_deny_comment_retry_and_review_link
FAILED tests/web/test_ui_playwright.py::test_s5_booking_flow_slots_request_confirm_and_409
FAILED tests/web/test_ui_playwright.py::test_tc_ui_061_student_wallet_topup_updates_balance
FAILED tests/web/test_ui_playwright.py::test_tc_ui_070_pdd_sidebar_nav_hashes_and_reload
FAILED tests/web/test_ui_playwright.py::test_tc_ui_070a_pdd_hash_opens_section_directly
FAILED tests/web/test_ui_playwright.py::test_tc_ui_071_pdd_signs_group_grid_detail_back
FAILED tests/web/test_ui_playwright.py::test_tc_ui_072_pdd_rules_toc_opens_chapter_without_reload
FAILED tests/web/test_ui_playwright.py::test_tc_ui_074_pdd_tickets_trainer_flow
FAILED tests/web/test_ui_playwright.py::test_tc_ui_075_pdd_fines_table_and_search
FAILED tests/web/test_ui_playwright.py::test_tc_ui_076_pdd_tickets_fines_snav_tabs
FAILED tests/web/test_ui_playwright.py::test_s18_mobile_login_bottomsheet_tabbar_cabinet
FAILED tests/web/test_ui_playwright.py::test_s18_mobile_tickets_trainer_grid_390
FAILED tests/web/test_ui_playwright.py::test_s18_desktop_tabbar_hidden_and_fines_table_intact
FAILED tests/web/test_ui_playwright.py::test_s18_mobile_geometry_hit_targets
17 failed, 616 passed, 5 skipped in 982.40s (0:16:22)
```
