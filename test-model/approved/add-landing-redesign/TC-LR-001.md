# TC-LR-001 — Структура и тексты мокапа дословно (лендинг «/», мокап B)

- Автотест: `tests/web/test_landing_redesign.py::test_tc_lr_001_landing_mockup_texts_verbatim`
- Автотест: `tests/web/test_landing_redesign.py::test_tc_lr_004_lg_sections_present_on_live_landing`
- Приоритет: Must (Спринт 26, add-landing-redesign, задача 3.1)
- Статус: автоматизирован (rule 6 — TC-ID в docstring теста); кейс партии change add-landing-redesign
- Трассировка:
  - Requirement: Дизайн-канон лендинга (вариант B) | Scenario: Структура и тексты мокапа дословно

## GIVEN / WHEN / THEN
- GIVEN канон — design/mocks/landing-redesign-b.html; исходник
  frontend/vue/src/pages/landing/App.vue; для e2e — собранный dist
  (npm run build), desktop-вьюпорт
- WHEN открывается страница «/» (unit: сверка исходника с мокапом;
  e2e: goto «/», ожидание гидрации Vue)
- THEN присутствуют секции мокапа B с его текстами: шапка-пилюля
  («Сбер</em>Автошкола», «О программе»/«Тарифы»/«Вопросы»,
  «Войти»/«Зарегистрироваться»), hero-сплит (kicker «Современная
  автошкола от Сбера», «Права — без лишнего пути.» в .grad, «Войти ›»),
  карточка «Путь ученика» (4 шага rail), ГигаГАИшник («Твой AI-помощник
  в обучении и на дороге», 4 чипа), плитки ×3, тёмная плашка
  «Больше, чем автошкола. Это — Сбер.», футер «© 2026 СберАвтошкола…»;
  unit — каждый из 30+ фрагментов найден И в мокапе (защита от опечаток
  носителя), И в App.vue; e2e — data-test=lg-hero/lg-rail/lg-giga/
  lg-band видимы, h1 содержит «Права», .grad = «без лишнего пути.»,
  .rail-step ×4, .quick .chip ×4, футер-строка на месте

## Примечание
- Два носителя на кейс; у обоих docstring начинается с TC-LR-001 —
  номер в docstring = номер кейса партии (имена функций — уникальные
  идентификаторы носителей, референс — строки «Автотест» выше).
- Unit-носитель — string-fragment asserts (образец:
  test_instructor_pages.test_instructors_landing_texts_verbatim);
  e2e-носитель — env-gate UI_TESTS=1 (фабричное правило), против dist.
