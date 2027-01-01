"""Носители редизайна лендинга учеников (Спринт 26, change
add-landing-redesign; канон — design/mocks/landing-redesign-b.html).

Трассировка (tasks.md 3.1) — номер в docstring = номер кейса партии
test-model/new/add-landing-redesign/TC-LR-00N.md; на кейс может быть
несколько носителей:
- TC-LR-001 «Структура и тексты мокапа дословно»: verbatim-тексты
  мокапа B в исходнике App.vue (string-fragment asserts, образец —
  test_instructor_pages.test_instructors_landing_texts_verbatim, unit)
  + lg-* секции на живой странице (e2e);
- TC-LR-002 «Нет внешних ресурсов»: внешних ресурсов нет (CDN, внешние
  шрифты, изображения; шрифтовой стек системный), CSS-токены design.md
  в <style> App.vue (unit);
- TC-LR-003 «Wiring жив после редизайна»: функциональный контур
  дословно (id/data-open/.quick/data-test) + script-блок не тронут
  (postJSON/setToken-фрагменты, unit) + wiring модалок/ai-open/чипов
  (e2e);
- TC-LR-004 «Нет горизонтального скролла при 390px»: геометрия 390px
  (scrollWidth ≤ clientWidth, e2e).

e2e-носители — env-gate UI_TESTS=1 (фабричное правило), идут против
собранного dist (как все носители лендинга: перед прогоном —
npm ci && npm run build; см. test_login_modal.
test_tc_auth_landing_page_served_with_wiring).
"""
# pyright: reportOptionalCall=false, reportPossiblyUnboundVariable=false
# (импорты e2e-фикстур — под try: unit-носители собираются без playwright;
# e2e-носители скипаются при его отсутствии — см. _ui_skip ниже.)
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
VUE = ROOT / "frontend" / "vue"
APP = VUE / "src" / "pages" / "landing" / "App.vue"
MOCKUP = ROOT / "design" / "mocks" / "landing-redesign-b.html"

# Фикстуры page/server — из носителя test_ui_playwright (прецедент С18:
# общие фикстуры уровня файла; test_instructor_tabbar/test_qa_s18_mobile).
# playwright недоступен в docker-образе (J66): unit-носители (001–003)
# должны собираться ВСЕГДА, поэтому импорт e2e-фикстур — под try
# (collection в образе не падает); e2e-носители гейтятся skipif
# (UI_TESTS + playwright).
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
    reason="e2e-носители редизайна лендинга — UI_TESTS=1 + playwright",
)


# ------------------------------------------------- unit: verbatim мокапа B
MOCKUP_TEXT_FRAGMENTS = [
    # шапка-пилюля
    "Сбер</em>Автошкола",
    "О программе", "Тарифы", "Вопросы",
    "Войти", "Зарегистрироваться",
    # hero-сплит
    "Современная автошкола от Сбера",
    'Права — <span class="grad">без лишнего пути.</span>',
    "Весь путь — от первого занятия до экзамена — в одном месте.",
    "Войти ›",
    "Обучение, инструкторы и экзамен — в личном кабинете",
    # карточка «Путь ученика»
    "Путь ученика",
    "Правила и билеты — с тренажёром",
    "Инструктор и расписание в кабинете",
    "Готовность — по статистике билетов",
    "Осталось только забрать",
    # Гига ГАИшник + чипы
    "Гига ГАИшник",
    "Твой AI-помощник в обучении и на дороге",
    "Хочу выучиться на права",
    "Сколько это стоит?",
    "Готов ли я к экзамену?",
    "Разобрать нестандартную ситуацию",
    # плитки ×3
    "Разбор ситуаций и тренировка",
    "Персональные советы по каждому билету.",
    "Проверенные инструкторы",
    "Рейтинги, отзывы и прозрачное расписание.",
    "Всё — в одном месте",
    "Медсправка, страхование, авто и сервисы Сбера.",
    # плашка + футер-строка
    "Больше, чем автошкола. <br>Это — Сбер.",
    "Начать обучение",
    "© 2026 СберАвтошкола · Обучение, инструкторы и экзамен — в личном кабинете",
]


def test_tc_lr_001_landing_mockup_texts_verbatim():
    """TC-LR-001 (change add-landing-redesign): verbatim-тексты мокапа B
    (design/mocks/landing-redesign-b.html) присутствуют в исходнике
    frontend/vue/src/pages/landing/App.vue — каждый фрагмент найден И в
    мокапе (защита от опечаток носителя), И в App.vue."""
    src = APP.read_text(encoding="utf-8")
    mockup = MOCKUP.read_text(encoding="utf-8")
    for fragment in MOCKUP_TEXT_FRAGMENTS:
        assert fragment in mockup, f"фрагмент не из мокапа B: {fragment}"
        assert fragment in src, fragment


def test_tc_lr_002_functional_anchors_and_script_intact():
    """TC-LR-003 (change add-landing-redesign, unit): функциональный контур
    сохранен дословно — id="ai-input"/id="ai-open"/id="to-teachers",
    data-open="register"/"login", контейнер .quick + [data-scenario]
    (quick-кнопки — чипы секции ГигаГАИшника), e2e-якоря data-test
    lg-hero/lg-rail/lg-giga/lg-band; script-блок (doRegister, wiring
    ГигаЧата через postJSON/setToken) не тронут."""
    src = APP.read_text(encoding="utf-8")
    for anchor in (
        'id="ai-input"',
        'id="ai-open"',
        'id="to-teachers"',
        'data-open="register"',
        'data-open="login"',
        'class="quick"',
        "data-scenario=",
        'data-test="lg-hero"',
        'data-test="lg-rail"',
        'data-test="lg-giga"',
        'data-test="lg-band"',
        'title="Лендинг для водителей-учителей"',
        'aria-label="Вопрос ГигаЧату"',
        "Спроси что угодно про обучение, экзамен или ПДД...",
    ):
        assert anchor in src, anchor
    # script-блок жив: контракты doRegister/wiring на месте
    for wiring in (
        "postJSON('/api/register'",
        "setToken(res.data.token)",
        "location.href='/cabinet'",
        "useLoginWiring()",
        "ai_prefill",
        ".quick [data-scenario]",
        "instructor_rejected_reason",
    ):
        assert wiring in src, wiring


def test_tc_lr_003_canon_css_tokens_and_no_external_resources():
    """TC-LR-002 (change add-landing-redesign, unit): CSS-токены design.md в
    <style> App.vue — --accent #4A9B72 (ховер #418C64), пилюли 980px,
    плитки 28px, шкала 64/56/36/24, .grad, hero-glow; тёмные переменные
    (#5FC493/#161617/#101013) объявлены в :root; внешних ресурсов нет
    (CDN/шрифты/картинки — шрифтовой стек системный)."""
    src = APP.read_text(encoding="utf-8")
    for token in (
        "--accent:#4A9B72",
        "--accent-hover:#418C64",
        "--radius-pill:980px",
        "--radius-tile:28px",
        "--fs-64:64px",
        "--fs-56:56px",
        "--fs-36:36px",
        "--fs-24:24px",
        "--accent-dark:#5FC493",
        "--tile-dark:#161617",
        "--bg-soft-dark:#101013",
        "linear-gradient(92deg,#4A9B72,#8FC7A8)",
        "background-clip:text",
        "radial-gradient(680px 340px at 50% -80px,rgba(74,155,114,.10),transparent 70%)",
        "font-size:var(--fs-56)",
        "font-size:var(--fs-36)",
        "border-radius:var(--radius-pill)",
        "'SF Pro Display'",
    ):
        assert token in src, token
    # никаких внешних ресурсов
    for bad in ("http://", "https://", "@import", "url(", "<img", "<link"):
        assert bad not in src, bad


# ------------------------------------------------- e2e (UI_TESTS=1)
@_ui_skip
def test_tc_lr_004_lg_sections_present_on_live_landing(page, server):
    """TC-LR-001 (change add-landing-redesign, e2e): на живой странице «/»
    (dist, после гидрации Vue) присутствуют секции data-test=lg-hero/
    lg-rail/lg-giga/lg-band с текстами мокапа B; футер-строка на месте."""
    page.goto(f"{server}/")
    expect(page.locator('[data-test="lg-hero"]')).to_be_visible()
    expect(page.locator('[data-test="lg-hero"] h1')).to_contain_text("Права")
    expect(page.locator('[data-test="lg-hero"] .grad')).to_have_text(
        "без лишнего пути."
    )
    expect(page.locator('[data-test="lg-rail"]')).to_contain_text("Путь ученика")
    expect(page.locator('[data-test="lg-rail"] .rail-step')).to_have_count(4)
    expect(page.locator('[data-test="lg-giga"]')).to_contain_text(
        "Твой AI-помощник в обучении и на дороге"
    )
    expect(page.locator('[data-test="lg-giga"] .quick .chip')).to_have_count(4)
    expect(page.locator('[data-test="lg-band"]')).to_contain_text("Это — Сбер.")
    expect(page.locator(".lgpage .foot")).to_contain_text("© 2026 СберАвтошкола")


@_ui_skip
def test_tc_lr_005_landing_wiring_modals_on_new_markup(page, server):
    """TC-LR-003 (change add-landing-redesign, e2e): wiring модалок на новой
    разметке жив — .auth [data-open=login] открывает #m-login; CTA hero
    (data-open=register) открывает #m-register с choice-шагом выбора
    роли; Esc закрывает (как legacy js/landing.js)."""
    page.goto(f"{server}/")
    expect(page.locator('[data-test="lg-hero"]')).to_be_visible()

    page.locator('.auth [data-open="login"]').click()
    expect(page.locator("#m-login.overlay")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#m-login.overlay")).not_to_be_visible()

    page.locator('.hero-cta [data-open="register"]').click()
    expect(page.locator("#m-register.overlay")).to_be_visible()
    expect(page.locator("#reg-choice")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.locator("#m-register.overlay")).not_to_be_visible()


@_ui_skip
def test_tc_lr_006_ai_open_guest_opens_register(page, server):
    """TC-LR-003 (change add-landing-redesign, e2e): чат-якоря новой секции
    ГигаГАИшника живы (wiring волны 21.3 сохранен) — fill #ai-input +
    клик #ai-open для гостя открывает #m-register с подсказкой
    «Задайте этот вопрос ГигаЧату после входа»."""
    page.goto(f"{server}/")
    expect(page.locator('[data-test="lg-giga"]')).to_be_visible()
    page.fill("#ai-input", "Разбор ситуации")
    page.locator("#ai-open").click()
    expect(page.locator("#m-register.overlay")).to_be_visible()
    expect(page.locator("#reg-sub")).to_have_text(
        "Задайте этот вопрос ГигаЧату после входа"
    )


@_ui_skip
def test_tc_lr_007_quick_chip_opens_register(page, server):
    """TC-LR-003 (change add-landing-redesign, e2e): чипы .quick [data-scenario]
    новой секции сохранили wiring существовавших quick-кнопок — клик чипа
    (гость) открывает #m-register, сценарий пишется в ai_prefill
    (спека landing-assistant)."""
    page.goto(f"{server}/")
    expect(page.locator('[data-test="lg-giga"]')).to_be_visible()
    page.locator(".quick [data-scenario]").first.click()
    expect(page.locator("#m-register.overlay")).to_be_visible()
    prefill = page.evaluate("sessionStorage.getItem('ai_prefill')")
    assert prefill == "Хочу выучиться на права", prefill


@_ui_skip
def test_tc_lr_008_mobile_390_no_horizontal_scroll(browser, server):
    """TC-LR-004 (change add-landing-redesign, e2e): на 390px hero-сплит в одну
    колонку, шапка сжата (navlinks скрыты), все lg-* секции на месте и
    горизонтального скролла нет (scrollWidth ≤ clientWidth).
    Канон С26b (change add-landing-dark-theme): кнопка темы .tbtn — сосед
    .auth — остается видимой при 390px."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    pg = ctx.new_page()
    try:
        pg.goto(f"{server}/")
        expect(pg.locator('[data-test="lg-hero"]')).to_be_visible()

        # hero-сплит в одну колонку (grid-template-columns — одно значение)
        cols = pg.evaluate(
            "getComputedStyle(document.querySelector("
            "'[data-test=\"lg-hero\"] .split')).gridTemplateColumns"
        )
        assert cols.strip().split(" ") == [cols.strip()], cols

        # шапка сжимается: ссылки скрыты, пилюля-бренд на месте
        assert not pg.locator(".lgpage .navlinks").is_visible()
        expect(pg.locator(".lgpage .brand")).to_be_visible()
        # канон С26b (add-landing-dark-theme): .tbtn — сосед .auth (скрытие
        # не наследует) — кнопка темы остается видимой при 390px
        expect(pg.locator(".lgpage .nav .tbtn")).to_be_visible()

        for dt in ("lg-hero", "lg-rail", "lg-giga", "lg-band"):
            expect(pg.locator(f'[data-test="{dt}"]')).to_be_attached()

        de = pg.evaluate(
            "({sw: document.documentElement.scrollWidth,"
            " cw: document.documentElement.clientWidth})"
        )
        body = pg.evaluate(
            "({sw: document.body.scrollWidth, cw: document.body.clientWidth})"
        )
        assert de["sw"] <= de["cw"], de
        assert body["sw"] <= body["cw"], body
    finally:
        ctx.close()
