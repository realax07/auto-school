"""TC-S25-PM-001 (change add-phone-mask): маска телефона РФ — phoneMask.js.

Единый маскирующий слой всех полей PhoneField.vue — frontend/vue/src/
shared/phoneMask.js (экспорты digitsOf/formatRu/applyPhoneMask, задача
1.1). Кейсы постановки:
- формат — 10 цифр → «(912) 345-67-89», прогрессивная маска при вводе;
- вставка 8-чистка — «89121234567»/«+7 912 345-67-89» → срез ведущей 8/7;
- обрезка >11 цифр — digitsOf/applyPhoneMask ограничивают до 11/10;
- пусто — пустое значение → пустой display.
Префикс «+7» в display НЕ входит — его рендерит чип PhoneField (задача
1.2; proposal «префикс +7 рендерит чип, в input НЕ входит»).

Загрузка носителя по пути: модуль .js — НЕ Python (importlib-прецедент
test_bug081 к .js неприменим), файл грузится node-ом по ПЕРЕДАННОМУ
пути — прецедент test_pdd_tickets_logic (harness
tests/unit/fixtures/phone_mask_harness.mjs, Node stdlib, без новых
зависимостей); assert-провал harness → ненулевой exit → падение теста.
node недоступен → skip (прецедент той же пары).
"""
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MASK = ROOT / "frontend" / "vue" / "src" / "shared" / "phoneMask.js"
HARNESS = ROOT / "tests" / "unit" / "fixtures" / "phone_mask_harness.mjs"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(
    NODE is None or not MASK.is_file(), reason="node недоступен"
)


def test_tc_s25_pm_001_phone_mask_rules_harness():
    """TC-S25-PM-001 (change add-phone-mask): формат / вставка 8-чистка /
    обрезка >11 / пусто — все правила маски phoneMask.js через
    node-harness (проверки перечислены в phone_mask_harness.mjs)."""
    proc = subprocess.run(
        [str(NODE), str(HARNESS), str(MASK)],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=str(ROOT),
    )
    assert proc.returncode == 0, f"harness упал:\n{proc.stdout}\n{proc.stderr}"
    assert "все проверки пройдены" in proc.stdout, proc.stdout
