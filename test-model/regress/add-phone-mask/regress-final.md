# Regress add-phone-mask — regress-final.md

- change: add-phone-mask
- date: 2026-12-15T12:55:28+00:00
- commit: 3355b73e4a3329fca270f951fc2622e08e274662
- worktree: /home/hermes-bot/wt-mask
- verdict: FAIL
- tier: domain (эшелон 1: доменный regress)
- duration: 836.1s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 47
- changed files: 47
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
  - tests/web/test_bug090_phonefield.py
  - tests/web/test_ui_playwright.py
- suites: tests
- pytest exit code: 1

## Хвост лога (до 50 строк)

```
    
        Спринт 9 (add-personal-data-policy, 7.2, FR-78): consent стал
        обязательным полем /api/register — [test-adapted] фикстура."""
        email = unique_email("s4stu")
        status, data = api("POST", "/api/register", base=server, body={
            "surname": "Смирнова", "name": "Ольга", "patronymic": "Павловна",
            "email": email, "phone": "+7 901 222-33-44",
            "password": "S3cretPass!", "password_confirm": "S3cretPass!",
            "consent": True,
        })
>       assert status == 200 and data and data["ok"], (status, data)
E       AssertionError: (422, {'ok': False, 'error': 'Телефон: уже занят'})
E       assert (422 == 200)

tests/web/test_ui_playwright.py:1597: AssertionError
=========================== short test summary info ============================
FAILED tests/web/test_bug001.py::test_tc_auth_018_register_session_logout_invalidates
FAILED tests/web/test_ui_playwright.py::test_bug047_myrequests_route_redirects_into_cabinet
FAILED tests/web/test_ui_playwright.py::test_s4_review_submit_then_repeat_blocked_409
FAILED tests/web/test_ui_playwright.py::test_s4_my_requests_badges_deny_comment_retry_and_review_link
FAILED tests/web/test_ui_playwright.py::test_s5_car_full_kit_completeness_and_student_sees_car
FAILED tests/web/test_ui_playwright.py::test_s5_booking_flow_slots_request_confirm_and_409
FAILED tests/web/test_ui_playwright.py::test_bug049_cancel_confirmed_booking_ui_flow
FAILED tests/web/test_ui_playwright.py::test_bug049_my_bookings_empty_state_vertical_layout
FAILED tests/web/test_ui_playwright.py::test_s7_car_status_transitions_admin_validate_student_badge
FAILED tests/web/test_ui_playwright.py::test_s7_validated_car_photo_replace_returns_to_validating
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_send_message_bubbles_no_session_tail
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_history_survives_reload
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_plus_disabled_soon_label
FAILED tests/web/test_ui_playwright.py::test_s19_home_chat_mobile_layout_390
FAILED tests/web/test_ui_playwright.py::test_tc_ui_062_admin_transactions_section_and_company_balance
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
FAILED tests/web/test_ui_playwright.py::test_mobile_topbar_initials_visible
FAILED tests/web/test_ui_playwright.py::test_s18_mobile_geometry_hit_targets
FAILED tests/web/test_ui_playwright.py::test_tc_s21_007_theme_toggle_without_reload
FAILED tests/web/test_ui_playwright.py::test_bug077_cabinet_mounts_without_js_errors
FAILED tests/web/test_ui_playwright.py::test_bug087_signs_mobile_no_hscroll
FAILED tests/web/test_ui_playwright.py::test_bug088_tab_back_button_walks_history
FAILED tests/web/test_ui_playwright.py::test_s24_profile_data_and_sign_read_e2e
FAILED tests/web/test_ui_playwright.py::test_bug089_corner_card_opens_profile
33 failed, 654 passed in 833.11s (0:13:53)
```
