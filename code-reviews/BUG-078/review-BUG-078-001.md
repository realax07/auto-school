<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | v3-финал: html-фильтр + body translateZ (композит-форс) | дата: 2026-12-01 -->

# Review-BUG-078-001 — ревью фикса переключателя темы на мобиле

Итерации: v1 .hero-дубль (двойная инверсия — отозван), v2 translateZ без
html-фильтра (тема пропадала), v3 — пара «html-фильтр + body translateZ(0)».
Минимальный диф: только мобильный media-блок styles.css.

Верификация: мобайл light — htmlFilter invert, bodyFilter none,
bodyTransform matrix (композит форсирован), 7 секций, 0 JS-ошибок;
десктоп-регресс: body-фильтр без изменений; design-guard 46 passed.
Скрин-контроль Заказчика на реальном Android Chrome — после деплоя
(рендер-баг слоёв headless не воспроизводит).

## Вердикт: approve
