"""BUG-088 (пожелание Заказчика 2026-12-08 #16): кнопка «назад» браузера
на вкладках кабинета.

Трассировка: test-model/bugs/BUG-088.md; TC-BUG-088-001…TC-BUG-088-003
(движение по вкладкам создает записи истории; «назад» возвращает к
предыдущей вкладке и на стартовую «Главную»; «вперед» восстанавливает;
хеш-бутстрап BUG-047 и прямые ссылки #/pdd-* не сломаны).

Компонент: pages/cabinet/App.vue. navTo — history.pushState вместо
replaceState (записи истории на каждое движение по вкладкам; обход
фрагментных записей fireEvent'ит hashchange — роутит routeHash);
routeHash — пустой фрагмент (стартовая запись /cabinet) возвращает
«Главную» (guard от повторного navTo на загрузке). Слаги разделов уже
были (#/my-requests, #/my-bookings, #/pdd-* — BUG-047/С16/17); «Выбрать
инструктора» — полностраничный переход /instructor-choice (назад работает
штатно, хеш не нужен). Мобильный таб-бар эмитит те же имена (@tab=navTo) —
механика едина для мобайла и десктопа.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "frontend/vue/src/pages/cabinet/App.vue"


def test_bug088_pushstate_creates_history_entries():
    """TC-BUG-088-001: navTo кладет запись истории (pushState), а не
    подменяет текущую (replaceState); guard от дублей сохранен."""
    src = APP.read_text(encoding="utf-8")
    fragment = src[src.index("function navTo"):]
    assert "history.pushState(null, '', location.pathname" in fragment
    assert "history.replaceState(null, '', location.pathname" not in fragment
    assert "location.hash !== wantHash" in fragment


def test_bug088_route_hash_maps_home():
    """TC-BUG-088-002: «назад» на стартовую запись (/cabinet без фрагмента)
    возвращает «Главную»; на загрузке повторный navTo не выполняется."""
    src = APP.read_text(encoding="utf-8")
    fragment = src[src.index("function routeHash"):]
    assert "if (!location.hash || location.hash === '#/')" in fragment
    assert "if (curTab.value !== 'Главная') navTo('Главная')" in fragment


def test_bug088_back_button_e2e_carrier_exists():
    """TC-BUG-088-003: браузерный носитель «назад/вперед» — в эталоне
    test_ui_playwright (живой history traversal)."""
    etalon = (ROOT / "tests/web/test_ui_playwright.py").read_text(encoding="utf-8")
    assert "test_bug088_tab_back_button_walks_history" in etalon
    assert "page.go_back()" in etalon and "page.go_forward()" in etalon
