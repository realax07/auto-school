# coverage — add-phone-mask (партия QA С25)

Дельта: specs/phone-mask/spec.md — 2 требования / 2 сценария; кейсы
TC-S25-001/002 покрывают 2/2 (exact-match заголовков).

| Кейс | Требование | Сценарии | Носители |
|---|---|---|---|
| TC-S25-001 | «Единый ввод телефона с маской РФ» | «Маска при вводе и вставке» | tests/unit/test_phone_mask.py + tests/web/test_bug090_phonefield.py |
| TC-S25-002 | «Нормализация сравнения телефонов» | «Вход по телефону в старом формате» | tests/api/test_qa_s25_phone_mask.py (5 кейсов) |

## Прогоны партии (HEAD ветки feat/phone-mask)

- tests/api (полный домен) — **412 passed** (носители С25 в составе)
- unit — **58 passed**; web-гарды (login_modal/pdd_sections/sidebar_unified) — **41 passed**
- Spot-check партии: test_qa_s25_phone_mask (5) + test_phone_mask — 6 passed
- npm ci + npm run build — сборка прошла

## Ручные остатки

- Приемочная проба маски на живом стенде (ввод с клавиатуры/вставка)
