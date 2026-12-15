# Regress BUG-089 — regress-final.md

- change: BUG-089
- date: 2026-12-15T08:22:19+00:00
- commit: d1542329e04d229404447045bec15a992c4be43f
- worktree: /home/hermes-bot/auto-school
- verdict: FAIL
- tier: domain (эшелон 1: доменный regress)
- duration: 1013.8s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 10
- changed files: 10
  - code-reviews/BUG-089/review-BUG-089-001.md
  - code-reviews/BUG-089/review-BUG-089-001.md.provenance.json
  - frontend/vue/src/components/StudentSidebar.vue
  - frontend/vue/src/pages/cabinet/App.vue
  - test-model/bugs/BUG-089.md
  - test-model/impact/BUG-089.md
  - tests/web/test_bug089_corner_theme.py
  - tests/web/test_pdd_sections.py
  - tests/web/test_sidebar_unified.py
  - tests/web/test_ui_playwright.py
- suites: tests
- pytest exit code: 1

## Хвост лога (до 50 строк)

```
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/locator.py:222: in click
    return await self._frame.click(
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/frame.py:587: in click
    return await self._channel.click(
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/channel_owner.py:387: in finish
    raise e from None
../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/channel_owner.py:352: in finish
    result = await zone.run_async(lambda: awaitable)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

self = <playwright._impl.utils.zones.Zone object at 0x79a8e4aba940>
func = <function ChannelOwner._wrap_api_call.<locals>.finish.<locals>.<lambda> at 0x79a8e511d6f0>

    async def run_async(self, func: Callable[[], Awaitable[R]]) -> R:
        # Python: run() of an async function. The coroutine runs when it is awaited,
        # so the zone must be current while it is awaited, not while it is created.
        token = _async_local_storage.set(self)
        try:
>           return await func()
                   ^^^^^^^^^^^^
E           playwright._impl._errors.TimeoutError: Locator.click: Timeout 30000ms exceeded.
E           Call log:
E             - waiting for locator(".theme-seg button").filter(has_text="Авто")
E               - locator resolved to <button class="" type="button">Авто</button>
E             - attempting click action
E               2 × waiting for element to be visible, enabled and stable
E                 - element is not visible
E               - retrying click action
E               - waiting 20ms
E               2 × waiting for element to be visible, enabled and stable
E                 - element is not visible
E               - retrying click action
E                 - waiting 100ms
E               58 × waiting for element to be visible, enabled and stable
E                  - element is not visible
E                - retrying click action
E                  - waiting 500ms

../.hermes/installs/bc3c7f3f7c048e26/environments/4b83f5f31e1241558bbf5d735879fde0/venv/lib/python3.14/site-packages/playwright/_impl/utils/zones.py:58: TimeoutError
=========================== short test summary info ============================
FAILED tests/web/test_cabinet_page.py::test_cab_page_structure_matches_mockup_verbatim
FAILED tests/web/test_ui_playwright.py::test_student_register_redirects_to_cabinet
FAILED tests/web/test_ui_playwright.py::test_student_choice_filters_narrow_and_apply_request
FAILED tests/web/test_ui_playwright.py::test_s4_my_requests_badges_deny_comment_retry_and_review_link
FAILED tests/web/test_ui_playwright.py::test_tc_ui_059_student_cabinet_single_logo_no_crumbs
FAILED tests/web/test_ui_playwright.py::test_tc_ui_076_pdd_tickets_fines_snav_tabs
FAILED tests/web/test_ui_playwright.py::test_s18_desktop_tabbar_hidden_and_fines_table_intact
FAILED tests/web/test_ui_playwright.py::test_tc_s21_009_theme_auto_removes_stored_choice
8 failed, 669 passed in 1010.32s (0:16:50)
```
