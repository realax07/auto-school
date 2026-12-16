"""BUG-090 (change add-phone-mask): маска телефона РФ — PhoneField.

Трассировка: tasks.md 2.2 (носитель web), design.md «Frontend»
(PhoneField: чип flag РФ + «+7» + шеврон «▼» ВНИЗ; попап стран
.pm-pop ОТКРЫВАЕТСЯ ВНИЗ — top:100%; строка «Россия +7»; NFR-PM2:
id прежние на всех 4 поверхностях). Канон: одобренный мокап
design/mocks/phone-mask-b.html; носитель unit — tests/unit/test_phone_mask.py
(задача 1.1, коммит 7b07333).

Стринг-фрагменты (канон test_bug089): исходники Vue-компонентов читаются
как текст, wiring контролируется без браузера.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VUE = ROOT / "frontend/vue/src"
PHONE_FIELD = VUE / "shared/PhoneField.vue"

SURFACES = {
    # (файл поверхности, id поля — NFR-PM2 «id прежние»)
    "reg-phone": VUE / "shared/RegisterModal.vue",
    "phone": VUE / "pages/instructor-apply/App.vue",
    "pf-phone": VUE / "pages/cabinet/App.vue",
    "payout-phone": VUE / "pages/instructor-dashboard/App.vue",
}


def test_bug090_phonefield_chip_chevron_down():
    """TC-BUG-090-001: чип страны — флаг РФ CSS-полосы (.flag с тремя <i>),
    «+7», шеврон «▼» ВНИЗ; поле использует маску из shared/phoneMask.js."""
    src = PHONE_FIELD.read_text(encoding="utf-8")
    # чип: флаг-полосы + код + шеврон вниз (канон мокапа phone-mask-b)
    assert '<span class="flag"><i></i><i></i><i></i></span>+7' in src
    assert '<span class="chev">▼</span>' in src
    # flag-полосы: три цвета РФ (белый/синий/красный)
    assert ".flag i:nth-child(1){background:#f2f2f2}" in src
    assert ".flag i:nth-child(2){background:#1c3f94}" in src
    assert ".flag i:nth-child(3){background:#d52b1e}" in src
    # маска на вводе — общий модуль
    assert "import { applyPhoneMask } from './phoneMask.js'" in src
    # С26 (BUG-091): маска теперь над el.value + принудительный DOM-синк
    assert "applyPhoneMask(el.value)" in src
    assert "if (el.value !== display) el.value = display;" in src


def test_bug090_phonefield_popup_opens_down():
    """TC-BUG-090-002: попап стран .pm-pop ОТКРЫВАЕТСЯ ВНИЗ под чипом
    (position:absolute; top:100%) — единственная строка «Россия +7»,
    клик закрывает (решение Заказчика «коды только рф»)."""
    src = PHONE_FIELD.read_text(encoding="utf-8")
    assert '<div class="pm-pop"' in src
    assert "Россия +7" in src
    # попап вниз: top:100% (низ .tfield), absolute от .pm-wrap
    assert ".pm-pop{position:absolute;top:100%" in src
    # клик по строке закрывает попап
    assert '@click="pickCountry"' in src
    assert "function pickCountry() { popOpen.value = false; }" in src


def test_bug090_surfaces_import_phonefield_keep_ids():
    """TC-BUG-090-003: все 4 поверхности импортируют PhoneField и
    сохраняют прежние id (NFR-PM2): reg-phone/phone/pf-phone/payout-phone."""
    for field_id, path in SURFACES.items():
        src = path.read_text(encoding="utf-8")
        assert f'id="{field_id}"' in src, (
            f"{path.name}: id «{field_id}» потерян (NFR-PM2)"
        )
        assert "<PhoneField" in src, f"{path.name}: поле не PhoneField"
        assert "import PhoneField" in src, (
            f"{path.name}: PhoneField не импортирован"
        )


def test_bug090_phonefield_unit_carrier_exists():
    """TC-BUG-090-004: unit-носитель маски существует (задача 1.1) —
    tests/unit/test_phone_mask.py + shared/phoneMask.js (format/apply)."""
    assert (ROOT / "tests/unit/test_phone_mask.py").is_file()
    mask = VUE / "shared/phoneMask.js"
    src = mask.read_text(encoding="utf-8")
    assert "export function" in src
    assert "formatRu" in src and "applyPhoneMask" in src
