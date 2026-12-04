<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | итер.4: dvh (правило 3 Gemini-разбора Заказчика) | дата: 2026-12-01 -->

# Review-BUG-075-004 — итер.4: динамические единицы на мобиле (dvh)

По Gemini-разбору Заказчика (3 правила): правила 1-2 уже соблюдены
(viewport-мета с interactive-widget; html/body overflow:visible,
скролл документа — замеры computed выше в кейсе). Правило 3: svh → dvh
в .app/.hero/#sec-home на ≤760px — секция чата живёт в динамическом
вьюпорте и реагирует на скрытие панели URL. Итер.3 (спейсер) отозван
Заказчиком — отступ под вводом убран (прод откатан на main).

Верификация: design-guard 46 passed (mobile_tabbar/cabinet_page/
pdd_sections); сборка dist OK; прод-прогон ветки — computed minHeight
контейнеров больше не привязан к статическому svh.

## Вердикт: approve
