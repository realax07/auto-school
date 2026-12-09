"""BUG-085 (пожелание Заказчика 2026-12-08 #19): функция «показать пароль».

Трассировка: test-model/bugs/BUG-085.md; TC-BUG-085-001…TC-BUG-085-004
(глазок во всех полях пароля ученического контура; переключение типа
поля password↔text по data-eye; согласованность статических входов и
Vue-компонентов; стили .pw-eye в stylesheet каждой поверхности).

Поверхности (все поля пароля, где вводит ученик/инструктор-кандидат):
- static входы: frontend/vue/index.html (login), instructors.html (login);
- shared-компоненты: LoginModal.vue (оба варианта), RegisterModal.vue
  (reg-password + reg-password-confirm);
- анкета инструктора: instructor-apply/App.vue (password + confirm);
- CSS: .pw-eye в landing/instructors/instructor-apply styles.css.

Механизм: инлайн onclick (работает и в pre-mount статике, и в
смонтированном Vue-компоненте; CSP-заголовков в nginx нет — проверено).
Глазок без текста (SVG-иконка) — текстовые носители LOGIN_MODAL_TEXTS
не затронуты (test_login_modal.py).
"""
from conftest import ROOT

EYE_MARK = 'class="pw-eye"'
TOGGLE = "t.type=t.type==='password'?'text':'password'"


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_bug085_static_entries_have_eye():
    """TC-BUG-085-001: статические входы — глазок у login-password."""
    index = _read("frontend/vue/index.html")
    instructors = _read("frontend/vue/instructors.html")
    assert EYE_MARK in index, "index.html: нет глазка"
    assert EYE_MARK in instructors, "instructors.html: нет глазка"
    assert 'data-eye="login-password"' in index
    assert 'data-eye="login-password"' in instructors
    assert TOGGLE in index and TOGGLE in instructors


def test_bug085_shared_components_have_eye():
    """TC-BUG-085-002: LoginModal (оба варианта) и RegisterModal
    (пароль + подтверждение) — глазки с корректными data-eye."""
    login = _read("frontend/vue/src/shared/LoginModal.vue")
    reg = _read("frontend/vue/src/shared/RegisterModal.vue")
    assert login.count(EYE_MARK) == 2, "LoginModal: ожидался глазок в обоих вариантах"
    assert reg.count(EYE_MARK) == 2, "RegisterModal: ожидались 2 глазка"
    assert 'data-eye="reg-password"' in reg
    assert 'data-eye="reg-password-confirm"' in reg
    assert TOGGLE in login and TOGGLE in reg


def test_bug085_instructor_apply_has_eye():
    """TC-BUG-085-003: анкета инструктора — глазки у password и
    password-confirm."""
    apply_src = _read("frontend/vue/src/pages/instructor-apply/App.vue")
    assert apply_src.count(EYE_MARK) == 2, "анкета: ожидались 2 глазка"
    assert 'data-eye="password"' in apply_src
    assert 'data-eye="password-confirm"' in apply_src
    assert TOGGLE in apply_src


def test_bug085_pw_eye_styles_in_all_surfaces():
    """TC-BUG-085-004: .pw-eye стилизован в stylesheet каждой поверхности
    (landing/instructors/instructor-apply); поле пароля получает
    padding-right, чтобы текст не уходил под иконку."""
    for page in ("landing", "instructors", "instructor-apply"):
        css = _read(f"frontend/vue/src/pages/{page}/styles.css")
        assert ".pw-eye{" in css, f"{page}/styles.css: нет стилей .pw-eye"
        assert 'input[type="password"]{padding-right' in css, (
            f"{page}/styles.css: поле пароля без padding-right под глазок")
        assert ".pw-eye.on::after" in css, (
            f"{page}/styles.css: нет состояния «пароль показан» (.on — черта)")
