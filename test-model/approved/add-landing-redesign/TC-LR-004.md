# TC-LR-004 — Нет горизонтального скролла при 390px (мобильная адаптация)

- Автотест: `tests/web/test_landing_redesign.py::test_tc_lr_008_mobile_390_no_horizontal_scroll`
- Приоритет: Must (Спринт 26, add-landing-redesign, задача 2.2)
- Статус: автоматизирован (rule 6 — TC-ID в docstring теста); кейс партии change add-landing-redesign
- Трассировка:
  - Requirement: Мобильная адаптивность лендинга ≤760px | Scenario: Нет горизонтального скролла при 390px

## GIVEN / WHEN / THEN
- GIVEN собранный dist; свежий контекст браузера 390×844 (отдельный от
  desktop-фикстуры page)
- WHEN страница открыта на вьюпорте 390px (goto «/», гидрация Vue)
- THEN горизонтального скролла нет: documentElement.scrollWidth ≤
  clientWidth И body.scrollWidth ≤ clientWidth; hero-сплит перестроен
  в одну колонку (grid-template-columns .split — одно значение); шапка
  сжата (navlinks скрыты, пилюля-бренд видна); все секции
  data-test=lg-hero/lg-rail/lg-giga/lg-band на месте (attached)

## Примечание
- e2e-носитель — env-gate UI_TESTS=1 (фабричное правило), против dist;
  измеряются и documentElement, и body (перестрахование от
  переполнения на уровне корня).
- Порог требования ≤760px: носитель закрепляет сценарий 390px; сама
  перестройка (одна колонка, скрытые navlinks) действует медиа-правилом
  ≤760 в каноне и проявляется на 390-вьюпорте этого же теста.
