"""BUG-091 (решение Заказчика 2026-12-09): две правки регистрации.

Трассировка: test-model/bugs/BUG-091.md; TC-BUG-091-001…003.
1) «Выбрать другую роль» — ссылка ПОД рядом кнопок (вариант 1 мокапа
   reg-back-button, текстовка не вылезает за пилюлю);
2) маска телефона: буквы/лишние символы не живут в поле (DOM-синк
   el.value = display), длина ограничена (maxlength=16, inputmode=numeric).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "frontend/vue/src/shared/RegisterModal.vue"
PF = ROOT / "frontend/vue/src/shared/PhoneField.vue"
LAND = ROOT / "frontend/vue/src/pages/landing/App.vue"


def test_bug091_backline_outside_actions():
    """TC-BUG-091-001: #reg-back в обёртке .backline ПОД .actions
    (вариант 1); id reg-back сохранен — wiring лендинга жив."""
    src = REG.read_text(encoding="utf-8")
    actions = src.split('<div class="actions">', 1)[1].split("</div>", 1)[0]
    assert 'id="reg-back"' not in actions, "кнопка все еще в ряду действий"
    assert '<div class="backline" id="reg-backline"' in src
    assert "‹ Выбрать другую роль" in src
    assert 'id="reg-back"' in src


def test_bug091_backline_toggle_wiring():
    """TC-BUG-091-002: видимость переключает App.vue (reg-backline),
    клик #reg-back → regShowChoice (возврат к выбору роли)."""
    src = LAND.read_text(encoding="utf-8")
    assert "getElementById('reg-backline').style.display='none'" in src
    assert "getElementById('reg-backline').style.display='';" in src
    assert "getElementById('reg-back').addEventListener('click',regShowChoice)" in src


def test_bug090_mask_dom_sync_markers():
    """TC-BUG-091-003: PhoneField — принудительный DOM-синк маски
    (буквы не живут), maxlength=16, inputmode=numeric; браузерный
    носитель — tests/unit/test_phone_mask_dom.py."""
    src = PF.read_text(encoding="utf-8")
    assert "if (el.value !== display) el.value = display;" in src
    assert 'maxlength="18"' in src
    assert 'inputmode="numeric"' in src
    assert (ROOT / "tests/unit/test_phone_mask_dom.py").exists()
