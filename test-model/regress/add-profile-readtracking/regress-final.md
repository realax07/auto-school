# Regress add-profile-readtracking — regress-final.md

- change: add-profile-readtracking
- date: 2026-12-09T11:53:04+00:00
- commit: 7d494003b856ae9784c90e465bb0b39dac9a9656
- worktree: /home/hermes-bot/wt-s24
- verdict: FAIL
- tier: domain (эшелон 1: доменный regress)
- duration: 682.1s
- diff source: git diff main...HEAD
- domain map: project map test-model/regress-domains.json задана, правил нет — применен дефолт
- changed files: 32
- changed files: 32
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
  - test-model/reviews/add-profile-readtracking/review-001-cases.md
  - tests/api/test_qa_s24_profile.py
  - tests/api/test_qa_s24_reads_attempts.py
  - tests/web/test_pdd_sections.py
  - tests/web/test_ui_playwright.py
- suites: tests
- pytest exit code: 1

## Хвост лога (до 50 строк)

```
        объекте setup (иначе клики падают TypeError в рантайме, сборка это не
        ловит)."""
        src = read(TABBAR)
        ret = src.split("return {", 1)[1].split("};", 1)[0]
        for fn in ("openTab", "openProfile", "closeSheet", "pickEdu", "logout"):
>           assert f"{fn}: {fn}" in ret, fn
E           AssertionError: logout
E           assert 'logout: logout' in '\n      visible: visible, active: active,\n      // BUG-068: openTab отсутствовал в возвращаемых bindings setup — кли...      // (App.vue) вбирает их (profileLogout)\n      uname: uname, initials: initials, openProfile: openProfile,\n    '

tests/web/test_mobile_tabbar.py:114: AssertionError
___________ test_mtabs_sheets_edu_profile_and_wiring_self_contained ____________

    def test_mtabs_sheets_edu_profile_and_wiring_self_contained():
        """TC-S18-001/004: шиты — bottom-sheet с grab-хендлом: «Обучение» — 4 раздела ПДД
        (сохранение действий desktop-сайдбара), «Профиль» — ФИО + «Выйти»;
        wiring учетки внутри компонента (GET /api/auth/me с X-Session-Token —
        FR-5, лениво при первом открытии; 401/403/!ok → toLogin — FR-7;
        «Выйти» — POST /api/auth/logout → clearSession → главная — FR-8)."""
        src = read(TABBAR)
        assert "sheet = 'edu'" in src and "'profile'" in src
        assert '.grab{width:38px;height:4px' in src
        assert ".mtab-backdrop{position:fixed;inset:0" in src
        for name in EDU_ITEMS:
            assert f"tab: '{name}'" in src, name
>       assert "/api/auth/me" in src and "/api/auth/logout" in src
E       AssertionError: assert ('/api/auth/me' in '<!-- МОБИЛЬНЫЙ ТАБ-БАР (Спринт 18, change add-mobile-adaptive, задача 18.1.1;\n     мокапы design/mocks/mobile/*.html...45deg,#2c4f3d,#132119);color:#a0f2bd;font-size:16px}\n.mi-go{color:#55ed9c;font-weight:200;font-size:18px}\n</style>\n' and '/api/auth/logout' in '<!-- МОБИЛЬНЫЙ ТАБ-БАР (Спринт 18, change add-mobile-adaptive, задача 18.1.1;\n     мокапы design/mocks/mobile/*.html...45deg,#2c4f3d,#132119);color:#a0f2bd;font-size:16px}\n.mi-go{color:#55ed9c;font-weight:200;font-size:18px}\n</style>\n')

tests/web/test_mobile_tabbar.py:129: AssertionError
_________________ test_snav_nine_items_canonical_in_component __________________

    def test_snav_nine_items_canonical_in_component():
        """Канонический список — 9 пунктов в модуле StudentSidebar.vue: порядок
        data-tab/data-goto, иконки, состав (7 кнопок + 2 data-goto; Кошелек
        удален решением Заказчика 2026-11-23; 3D-тренажёр добавлен волной 23)."""
        nav = read(SIDEBAR).split('<nav class="snav">', 1)[1].split("</nav>", 1)[0]
        attrs = re.findall(r'data-(?:tab|goto)="([^"]+)"', nav)
>       assert attrs == [value for _, _, value in ITEMS], attrs
E       AssertionError: ['Главная', 'Мои заявки', '/instructor-choice', 'Мои брони', 'Знаки', 'Правила', ...]
E       assert ['Главная', '...Правила', ...] == ['Главная', '...Правила', ...]
E         
E         At index 8 diff: 'Профиль' != '/game/'
E         Left contains one more item: '/game/'
E         Use -v to get more diff

tests/web/test_sidebar_unified.py:56: AssertionError
=========================== short test summary info ============================
FAILED tests/web/test_mobile_tabbar.py::test_mtabs_setup_bindings_exposed - A...
FAILED tests/web/test_mobile_tabbar.py::test_mtabs_sheets_edu_profile_and_wiring_self_contained
FAILED tests/web/test_sidebar_unified.py::test_snav_nine_items_canonical_in_component
3 failed, 573 passed, 6 skipped, 92 errors in 679.41s (0:11:19)
```
