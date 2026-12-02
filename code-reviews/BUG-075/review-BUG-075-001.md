<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | дата: 2026-12-01 -->

# Review-BUG-075-001 — ревью мобильной скролл-модели чата

Периметр: media ≤760px блок в конце styles.css (документная скролл-
модель + sticky-композер). Десктоп и дословные строки мокапа не тронуты
(design-guard 15 passed: cabinet_page + mobile_tabbar).

Верификация: Playwright is_mobile 390x844 — документ скроллится
(scrollTo → scrollY), композер sticky bottom над таб-баром 54px +
safe-area; десктоп 1440x900 — .frame overflow-y:auto сохранен
(app-shell BUG-074 не сломан).

## Вердикт: approve
