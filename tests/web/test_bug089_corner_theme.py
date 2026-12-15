"""BUG-089 (решение Заказчика 2026-12-09): угол сайдбара — карточка ФИО,
вход в профиль без пункта в навигации; выбор темы — в разделе «Профиль».

Трассировка: test-model/bugs/BUG-089.md; TC-BUG-089-001…TC-BUG-089-003
(карточка ФИО → раздел «Профиль»; пункт «Профиль» из сайдбара убран;
сегмент тем переехал из сайдбара в карточку «Оформление» профиля —
механика 21.4 сохранена: data-theme + localStorage 'theme' + reload).

Канон: мокап design/mocks/side-corner-b.html (вариант B, одобрен
Заказчиком 2026-12-09 «Давай делать»). Мобильная навигация не менялась
(таб «Профиль» — раздел, С24). «Выйти» — только в разделе (pf-logout).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SIDEBAR = ROOT / "frontend/vue/src/components/StudentSidebar.vue"
APP = ROOT / "frontend/vue/src/pages/cabinet/App.vue"


def test_bug089_corner_card_replaces_side_user():
    """TC-BUG-089-001: угол сайдбара — карточка ФИО (pf-corner: аватар,
    ФИО, «Мой профиль», шеврон) → go('Профиль'); кнопки «Выйти» в
    сайдбаре больше нет."""
    src = SIDEBAR.read_text(encoding="utf-8")
    assert 'data-test="pf-corner"' in src, "нет карточки угла"
    assert "Мой профиль" in src
    assert "pf-ava" in src and "pf-go" in src
    nav = src.split('<nav class="snav">', 1)[1].split("</nav>", 1)[0]
    assert 'data-tab="Профиль"' not in nav, "пункт «Профиль» должен быть убран"
    assert "@click=\"logout\"" not in src and "logout" not in src.split("import")[1].split("</template>")[0]


def test_bug089_theme_segment_in_profile():
    """TC-BUG-089-002: сегмент тем (Тёмная/Светлая/Авто) — в карточке
    «Оформление» раздела «Профиль» (App.vue), механика 21.4 на месте
    (data-theme + localStorage 'theme' + reload)."""
    app = APP.read_text(encoding="utf-8")
    assert 'aria-label="Тема интерфейса"' in app
    assert "setTheme('light')" in app and "setTheme('auto')" in app
    assert "localStorage.setItem('theme', mode)" in app
    assert "localStorage.removeItem('theme')" in app  # «Авто»
    # тема в return setup (шаблон карточки её использует)
    assert "theme: theme, setTheme: setTheme" in app


def test_bug089_no_theme_in_sidebar_component():
    """TC-BUG-089-003: в сайдбаре сегмента тем больше нет (переехал в
    профиль) — дублирования нет."""
    src = SIDEBAR.read_text(encoding="utf-8")
    assert "theme-seg" not in src
    assert "setTheme" not in src
