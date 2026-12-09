# coverage — add-profile-readtracking (партия QA С24)

Дельта: specs/profile-readtracking/spec.md — 3 требования / 4 сценария.
Кейсы: TC-S24-001…003 — трассировка 4/4 сценариев (exact-match заголовков):

| Кейс | Требование | Сценарии | Носители |
|---|---|---|---|
| TC-S24-001 | «Профиль ученика — данные и пароль» | «Смена телефона и почты», «Смена пароля» | test_qa_s24_profile.py (5) + гард сайдбара |
| TC-S24-002 | «Сохранение попыток билетов и статистика» | «Попытка зафиксирована и видна в статистике» | test_qa_s24_reads_attempts.py (2 кейса) |
| TC-S24-003 | «Отметки прочитанности материалов» | «Отметка переживает перезагрузку» | test_qa_s24_reads_attempts.py (3 кейса) + гарды PddRules/PddSigns |

Дублирования и фантомных сценариев нет. Мокапы design/mocks/
(profile-student.html, mobile/profile-student.html, pdd-read-tracking.html)
— источник дизайна, БЕЗ ПРАВОК (стратегия вербатим-мокапов).

## Прогоны партии (на HEAD ветки feat/profile-readtracking)

- tests/api/test_qa_s24_profile.py + test_qa_s24_reads_attempts.py — **10 passed**
- tests/web/test_pdd_sections.py + test_cabinet_page.py + test_login_modal.py — **43 passed** (два носителя адаптированы под заказанные С24 изменения с комментарием причины)
- tests/web/test_ui_playwright.py::test_bug088_tab_back_button_walks_history — **1 passed** (механика хешей BUG-088 не задета: «Профиль» идет через тот же navTo)
- npm ci + npm run build — сборка прошла (dist обновлен)

## Ручные остатки

- Визуальная проба раздела «Профиль» на 390px по мокапу (машинного
  дизай-теста нет; вёрстка проверена рендером мокапа до одобрения)
- Приемочная проба на проде: финиш билета → статистика; отметка знака →
  перезагрузка → состояние сохранено
