# TC-LD-004 — Топлайн 390px без переполнения (портрет ≤760px)

- Автотест: `tests/web/test_landing_theme.py::test_tc_ld_004_mobile_header_rules_tbtn_stays_visible`
- Автотест: `tests/web/test_landing_theme.py::test_tc_ld_005_mobile_390_tbtn_visible_no_hscroll`
- Приоритет: Must (Спринт 26, add-landing-dark-theme, задача 2.2)
- Статус: автоматизирован (rule 6 — TC-ID в docstring теста); кейс партии change add-landing-dark-theme
- Цель: на ширине 390px навбар лендинга умещается без горизонтального скролла —
  ссылки-навлинки и текстовые кнопки авторизации скрыты, бренд и кнопка .tbtn
  видимы (иконка справа).
- Трассировка:
  - Requirement: Топлайн лендинга в портрете ≤760px | Scenario: Топлайн 390px без переполнения

## GIVEN / WHEN / THEN
- GIVEN unit: исходники App.vue и styles.css — media-блок
  @media(max-width:760px) с каноном мокапа B и гарантией видимости .tbtn;
  e2e: собранный dist (npm run build); свежий контекст браузера 390×844
  (отдельный от desktop-фикстуры page)
- WHEN страница «/» открыта на вьюпорте 390px
- THEN горизонтального скролла нет (documentElement.scrollWidth ≤
  clientWidth); .tbtn видима в шапке справа (x > 195, в границах вьюпорта),
  бренд слева; navlinks и текстовые кнопки .auth скрыты; unit — канон
  мокапа B (.lgpage .nav .navlinks{display:none},
  .lgpage .nav .auth a{display:none}) + гарантия
  .lgpage .nav .tbtn{display:grid} внутри media-блока (специфичность 0-3-0
  выше скрывающих 0-2-0) — в App.vue <style> И styles.css

## Примечание
- Два носителя на кейс; у обоих docstring начинается с TC-LD-004 — номер в
  docstring = номер кейса партии (имена функций — уникальные идентификаторы
  носителей, референс — строки «Автотест» выше); e2e-носитель — env-gate
  UI_TESTS=1 (фабричное правило), против dist.
- Порог требования ≤760px: сценарий закрепляет 390px; media-правила канона
  действуют на весь диапазон ≤760.
- Сопутствующий носитель чужой партии — TC-LR-004 (test_tc_lr_008,
  change add-landing-redesign): адаптирован под канон С26b в задаче 3.2
  (коммит fa96746 — .tbtn видима при 390px, бренд на месте) — смежное
  покрытие топлайна, в кейс-партию TC-LD-001…004 не входит.
