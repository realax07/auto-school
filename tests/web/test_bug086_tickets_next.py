"""BUG-086 (пожелание Заказчика 2026-12-08 #20): кнопка «Далее» в билетах.

Трассировка: test-model/bugs/BUG-086.md; TC-BUG-086-001…TC-BUG-086-003
(кнопка появляется после фиксации ответа; на последнем вопросе —
«Завершить» = «Сдать»; стили .tk-next в конце styles.css).

Компонент: sections/PddTickets.vue (тренажер, Спринт 17). Кнопка
data-test="pdd-next" в q-card после блока пояснения; метод nextQ() —
cur+1 либо finish(). Механика ответов не меняется (фиксация
однократная, design «Решение 2»).
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TICKETS = ROOT / "frontend/vue/src/pages/cabinet/sections/PddTickets.vue"
STYLES = ROOT / "frontend/vue/src/pages/cabinet/styles.css"


def test_bug086_next_button_in_card():
    """TC-BUG-086-001: кнопка «Далее» в карточке вопроса — только после
    фиксации ответа (v-if="revealed"), data-test="pdd-next"."""
    src = TICKETS.read_text(encoding="utf-8")
    assert 'data-test="pdd-next"' in src, "нет кнопки pdd-next"
    assert 'v-if="revealed"' in src, "кнопка должна появляться после ответа"
    assert "@click=\"nextQ\"" in src, "кнопка не привязана к nextQ"
    # ярлык: «Далее» на обычных вопросах, «Завершить» на последнем
    assert "'Далее'" in src and "'Завершить'" in src


def test_bug086_next_method_moves_or_finishes():
    """TC-BUG-086-002: nextQ() — следующий вопрос; на последнем —
    завершение экзамена (finish()), эквивалент «Сдать»."""
    src = TICKETS.read_text(encoding="utf-8")
    assert "nextQ()" in src, "нет метода nextQ"
    fragment = src[src.index("nextQ()"):]
    assert "this.cur = this.cur + 1" in fragment, "нет перехода к следующему"
    assert "this.finish()" in fragment, "последний вопрос не завершает экзамен"


def test_bug086_next_styles_appended():
    """TC-BUG-086-003: стили .tk-next — в конце styles.css (design-guard),
    включая мобильную полировку ≤760px."""
    css = STYLES.read_text(encoding="utf-8")
    assert ".tk-next{display:block;width:100%" in css
    assert "@media(max-width:760px){.tk-next{" in css
    # правило в конце файла (после спринтовых блоков С17/С18)
    assert css.rindex(".tk-next{") > css.index("18.2.1")
