"""Носители тёмной темы и кнопки-иконки переключения на лендинге
(МИНИ-ВОЛНА С26b, change add-landing-dark-theme).

Трассировка (3.1) — номер в docstring = номер кейса партии
test-model/new/add-landing-dark-theme/TC-LD-00N.md (кейс-партия — по
сценарию спеки; имена функций сохранены как уникальные идентификаторы
носителей, референс — строка «Автотест» кейса):
- TC-LD-001 «Кнопка переключает тему»: unit .tbtn — в App.vue (реактивная
  иконка луна/солнце, setTheme — дословно кабинет: localStorage +
  data-theme + reload 60мс; тема — реальный data-theme, fallback light)
  И в статической копии index.html (inline onclick guarded try/catch),
  оба — СОСЕД перед span.auth (test_tc_ld_002_tbtn_in_app_and_static_copy)
  + e2e переключения test_tc_ld_006_toggle_dark_then_light — общий
  носитель с TC-LD-002;
- TC-LD-002 «Тёмная тема применяется после перезагрузки»: unit блок
  [data-theme="dark"] в <style> App.vue И styles.css — каждое ключевое
  значение мокапа design/mocks/landing-redesign-b-dark.html («И в мокапе,
  И в токен-блоке» — по образцу TC-LR-001;
  test_tc_ld_003_dark_palette_tokens_in_app_and_css) + e2e
  test_tc_ld_006_toggle_dark_then_light: после reload body computed
  background #000 и html[data-theme=dark] (общий носитель с TC-LD-001);
- TC-LD-003 «Дефолт — светлый канон»: unit boot-скрипта — в <head>
  vue/index.html ДО styles.css — localStorage 'theme'
  ('dark'|'light'|'auto'; auto → prefers-color-scheme) → data-theme на
  html; ключ отсутствует → атрибут НЕ ставится (лендинг = светлый
  канон); разметка/m-login не тронуты
  (test_tc_ld_001_boot_script_in_head_before_css);
- TC-LD-004 «Топлайн 390px без переполнения»: unit мобильные правила
  шапки ≤760 — канон мокапа B (.nav .navlinks{display:none}.nav .auth
  a{display:none}) + .tbtn остается видимой (гарантия display:grid,
  специфичность 0-3-0) — в App.vue <style> И styles.css
  (test_tc_ld_004_mobile_header_rules_tbtn_stays_visible) + e2e
  геометрии 390px: .tbtn видима справа, без h-scroll
  (test_tc_ld_005_mobile_390_tbtn_visible_no_hscroll).

e2e-носители — env-gate UI_TESTS=1 (фабричное правило), идут против
собранного dist (перед прогоном — npm ci && npm run build; прецедент —
test_landing_redesign.py).
"""
# pyright: reportOptionalCall=false, reportPossiblyUnboundVariable=false
# (импорты e2e-фикстур — под try: unit-носители собираются без playwright;
# e2e-носители скипаются при его отсутствии — см. _ui_skip ниже.)
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
VUE = ROOT / "frontend" / "vue"
INDEX = VUE / "index.html"
APP = VUE / "src" / "pages" / "landing" / "App.vue"
CSS = VUE / "src" / "pages" / "landing" / "styles.css"
MOCKUP_DARK = ROOT / "design" / "mocks" / "landing-redesign-b-dark.html"

# Фикстуры page/server — из носителя test_ui_playwright (прецедент С26:
# общие фикстуры уровня файла; test_landing_redesign). playwright недоступен
# в docker-образе (J66): unit-носители (001–004) собираются ВСЕГДА, поэтому
# импорт e2e-фикстур — под try (collection в образе не падает).
try:
    pytest.importorskip("playwright", reason="e2e: playwright+chromium")
    from test_ui_playwright import browser, page, server  # noqa: F401,E402
    from playwright.sync_api import expect  # noqa: F401,E402

    _E2E_IMPORTS_OK = True
except Exception:  # pragma: no cover — docker/stand без playwright
    _E2E_IMPORTS_OK = False
    browser = page = server = expect = None  # e2e скипаются (_ui_skip)


_ui_skip = pytest.mark.skipif(
    not (os.environ.get("UI_TESTS") and _E2E_IMPORTS_OK),
    reason="e2e-носители темы лендинга — UI_TESTS=1 + playwright",
)


# ------------------------------------------------- unit: boot-скрипт темы
def test_tc_ld_001_boot_script_in_head_before_css():
    """TC-LD-003 (change add-landing-dark-theme): boot-скрипт темы присутствует
    в vue/index.html В <head> ДО линка styles.css — читает localStorage
    'theme' (dark|light|auto; auto → matchMedia prefers-color-scheme) и
    ставит data-theme на html; ключ отсутствует/невалиден → атрибут НЕ
    ставится (светлый канон); разметка и m-login не тронуты."""
    html = INDEX.read_text(encoding="utf-8")
    link = '<link rel="stylesheet" href="/src/pages/landing/styles.css">'
    assert link in html
    script_pos = html.index("<script>")
    boot = html[script_pos : html.index("</script>")]
    # ДО styles.css — нет вспышки светлой темы в dark
    assert script_pos < html.index(link), "boot-скрипт должен идти до styles.css"
    # механика: localStorage 'theme' → data-theme; auto → prefers-color-scheme
    assert "localStorage.getItem('theme')" in boot
    assert "(prefers-color-scheme: light)" in boot
    assert "document.documentElement.setAttribute('data-theme', t)" in boot
    # ключ отсутствует/невалиден → атрибут не ставится
    assert "if (t === 'dark' || t === 'light' || t === 'auto') {" in boot
    # разметка не тронута: m-login на месте (носитель LOGIN_MODAL_TEXTS)
    for marker in ('id="m-login"', 'id="login-email"', 'id="login-submit"'):
        assert marker in html, marker


# ------------------------------------------------- unit: кнопка .tbtn
def test_tc_ld_002_tbtn_in_app_and_static_copy():
    """TC-LD-001 (change add-landing-dark-theme): кнопка .tbtn — в App.vue
    (СОСЕД перед span.auth; реактивная иконка луна/солнце 18px в круге
    34px; setTheme — дословно кабинет: localStorage 'theme' + data-theme +
    reload 60мс; текущая тема — реальный data-theme, fallback light) И в
    статической копии index.html (та же кнопка, inline onclick guarded
    try/catch — работает до гидрации)."""
    src = APP.read_text(encoding="utf-8")
    html = INDEX.read_text(encoding="utf-8")

    # --- App.vue: сосед перед .auth (не внутри — .auth скрыта ≤760) ---
    assert src.index('<button class="tbtn"') < src.index('<span class="auth">')
    assert 'data-test="lg-tbtn"' in src
    assert 'aria-label="Переключить тему"' in src
    assert "theme==='dark' ? 'Светлая тема' : 'Тёмная тема'" in src
    # иконки мокапа B дословно: солнце (тёмная) / луна (светлая), 18px
    assert '<circle cx="12" cy="12" r="4.2"/>' in src
    assert "M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" in src
    assert 'width="18" height="18"' in src
    assert "width:34px;height:34px" in src
    # текущая тема — РЕАЛЬНЫЙ data-theme, fallback light (лендинг
    # light-default; кабинет dark-default)
    assert "return t === 'dark' ? 'dark' : 'light';" in src
    # setTheme — механика кабинета ДОСЛОВНО (cabinet/App.vue, С25/BUG-089)
    assert "localStorage.setItem('theme', mode)" in src
    assert "localStorage.removeItem('theme')" in src  # ветка «auto»
    assert "document.documentElement.setAttribute('data-theme', mode)" in src
    assert "setTimeout(function () { location.reload(); }, 60);" in src
    # клик — противоположная тема; тема доступна шаблону (реактивная иконка)
    assert "setTheme(theme.value === 'dark' ? 'light' : 'dark');" in src
    assert "toggleTheme: toggleTheme" in src

    # --- статическая копия: та же кнопка, inline onclick guarded ---
    assert html.index('<button class="tbtn"') < html.index('<span class="auth">')
    assert 'data-test="lg-tbtn"' in html
    assert 'aria-label="Переключить тему"' in html
    assert "M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" in html
    onclick_pos = html.index('onclick="try{')
    onclick = html[onclick_pos : onclick_pos + 620]
    assert 'catch(e){}"' in onclick, "onclick без try/catch-guard"
    assert "var d=document.documentElement" in onclick
    assert "localStorage.setItem('theme',mode)" in onclick
    assert "d.setAttribute('data-theme',mode)" in onclick
    assert "setTimeout(function(){location.reload();},60)" in onclick


# ------------------------------------------------- unit: тёмная палитра
# Ключевые значения мокапа dark (проверка «И в мокапе, И в токен-блоке» —
# по образцу TC-LR-001: защита от опечаток носителя).
DARK_TOKENS = [
    "background:#000",  # body
    "#f5f5f7",  # --ink
    "#5FC493",  # --accent (ховер #74d6a4)
    "#74d6a4",
    "#7ED0A6",  # --link
    "rgba(22,22,23,.82)",  # nav
    "rgba(255,255,255,.14)",  # кромка nav
    "rgba(255,255,255,.2)",  # кромка .tbtn
    "#161617",  # tile/rail-панель
    "rgba(255,255,255,.1)",  # кромки tile/rail
    "#1d1d1f",  # rail-step/чипы/поле ввода
    "rgba(255,255,255,.16)",  # кромки чипов
    "#101013",  # band/giga
    "#0d0d0f",  # foot
    "#a1a1a6",  # navlinks
    "linear-gradient(92deg,#5FC493,#A4E3C3)",  # .grad
    "rgba(95,196,147,.14)",  # hero-glow
    "#04120a",  # текст кнопок на акценте
    "rgba(0,0,0,.4)",  # тень tile
    "rgba(0,0,0,.5)",  # тень rail
    "rgba(0,0,0,.35)",  # тень rail-step
]


def _dark_block(text: str, end_marker: str) -> str:
    return text.split('[data-theme="dark"]{', 1)[1].split(end_marker, 1)[0]


def test_tc_ld_003_dark_palette_tokens_in_app_and_css():
    """TC-LD-002 (change add-landing-dark-theme): блок [data-theme="dark"]
    присутствует в <style> App.vue И в styles.css; каждое ключевое значение
    тёмного мокапа (body #000, --ink #f5f5f7, акцент #5FC493, nav
    rgba(22,22,23,.82), tile/rail #161617, чипы #1d1d1f, band #101013,
    foot #0d0d0f, .grad #5FC493→#A4E3C3, hero-glow rgba(95,196,147,.14),
    тени тёмные) найдено И в design/mocks/landing-redesign-b-dark.html,
    И в токен-блоке каждого файла."""
    mockup = MOCKUP_DARK.read_text(encoding="utf-8")
    src = APP.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    dark_app = _dark_block(src, "</style>")
    dark_css = _dark_block(css, "/* модалки")
    for token in DARK_TOKENS:
        assert token in mockup, f"значение не из мокапа dark: {token}"
        assert token in dark_app, f"App.vue [data-theme=dark]: нет {token}"
        assert token in dark_css, f"styles.css [data-theme=dark]: нет {token}"


# ------------------------------------- unit: мобильные правила шапки ≤760
def _mobile_block(text: str) -> str:
    # первый @media(max-width:760px) — блок шапки/секций (до dark-блока 2.1)
    return text.split("@media(max-width:760px){", 1)[1].split(
        '[data-theme="dark"]{', 1
    )[0]


def test_tc_ld_004_mobile_header_rules_tbtn_stays_visible():
    """TC-LD-004 (change add-landing-dark-theme): мобильные правила шапки
    ≤760px — канон мокапа B (.nav .navlinks{display:none}.nav .auth
    a{display:none}) в App.vue <style> И styles.css; .tbtn остается
    видимой (гарантия .lgpage .nav .tbtn{display:grid} внутри media-блока,
    специфичность 0-3-0 выше скрывающих 0-2-0)."""
    src = APP.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    for name, text in (("App.vue", src), ("styles.css", css)):
        mobile = _mobile_block(text)
        assert ".lgpage .nav .navlinks{display:none}" in mobile, name
        assert ".lgpage .nav .auth a{display:none}" in mobile, name
        assert ".lgpage .nav .tbtn{display:grid}" in mobile, name


# ------------------------------------------------- e2e (UI_TESTS=1)
@_ui_skip
def test_tc_ld_005_mobile_390_tbtn_visible_no_hscroll(browser, server):
    """TC-LD-004 (change add-landing-dark-theme, e2e): на 390px кнопка темы
    .tbtn видима справа (в границах вьюпорта) при скрытых navlinks/.auth и
    горизонтального скролла нет (scrollWidth ≤ clientWidth)."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    try:
        pg.goto(f"{server}/")
        tbtn = pg.locator(".lgpage .nav .tbtn")
        expect(tbtn).to_be_visible()
        box = tbtn.bounding_box()
        assert box["x"] > 390 / 2, box  # справа
        assert box["x"] + box["width"] <= 390, box  # в границах вьюпорта
        de = pg.evaluate(
            "({sw: document.documentElement.scrollWidth,"
            " cw: document.documentElement.clientWidth})"
        )
        assert de["sw"] <= de["cw"], de
    finally:
        ctx.close()


@_ui_skip
def test_tc_ld_006_toggle_dark_then_light(page, server):
    """TC-LD-001 + TC-LD-002 (change add-landing-dark-theme, e2e): общий
    носитель кейсов TC-LD-001 (механика клика) и TC-LD-002 (тема после
    reload). Клик .tbtn на светлой
    теме → localStorage theme=dark → после reload html[data-theme=dark] и
    body computed background rgb(0,0,0) (мокап dark); повторный клик →
    theme=light → после reload html[data-theme=light] и фон rgb(255,255,255)
    (светлый канон поставки; начальная фаза до первого клика фиксирует и
    атрибут-отсутствие кейса TC-LD-003)."""
    page.goto(f"{server}/")
    page.evaluate("localStorage.removeItem('theme')")
    tbtn = page.locator(".lgpage .nav .tbtn")
    expect(tbtn).to_be_visible()

    # светлый канон до переключения: атрибута нет (ключ отсутствовал),
    # фон белый
    assert page.evaluate(
        "document.documentElement.getAttribute('data-theme')"
    ) is None
    assert page.evaluate(
        "getComputedStyle(document.body).backgroundColor"
    ) == "rgb(255, 255, 255)"

    # клик → dark: localStorage + reload (механика кабинета, 60мс)
    with page.expect_navigation():
        tbtn.click()
    assert page.evaluate("localStorage.getItem('theme')") == "dark"
    assert page.evaluate(
        "document.documentElement.getAttribute('data-theme')"
    ) == "dark"
    assert page.evaluate(
        "getComputedStyle(document.body).backgroundColor"
    ) == "rgb(0, 0, 0)"

    # повторный клик → light
    with page.expect_navigation():
        tbtn.click()
    assert page.evaluate("localStorage.getItem('theme')") == "light"
    assert page.evaluate(
        "document.documentElement.getAttribute('data-theme')"
    ) == "light"
    assert page.evaluate(
        "getComputedStyle(document.body).backgroundColor"
    ) == "rgb(255, 255, 255)"
