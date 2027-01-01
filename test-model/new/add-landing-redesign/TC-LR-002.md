# TC-LR-002 — Нет внешних ресурсов (офлайн-рендер «/», мокап B)

- Автотест: `tests/web/test_landing_redesign.py::test_tc_lr_003_canon_css_tokens_and_no_external_resources`
- Приоритет: Must (Спринт 26, add-landing-redesign, задачи 2.1/3.1)
- Статус: автоматизирован (rule 6 — TC-ID в docstring теста); кейс партии change add-landing-redesign
- Трассировка:
  - Requirement: Дизайн-канон лендинга (вариант B) | Scenario: Нет внешних ресурсов

## GIVEN / WHEN / THEN
- GIVEN исходник frontend/vue/src/pages/landing/App.vue — стили в
  <style> компонента, шрифтовой стек системный
- WHEN страница загружается офлайн (file://-эквивалент, без сети)
- THEN стили применяются — внешних ресурсов нет: в App.vue не
  встречаются http://, https:// (внешний src/подключение — в том числе
  <script src> на CDN), @import, url(, <img, <link; шрифты — 'SF Pro
  Display' с системными фолбэками без внешних подключений; канон
  подтвержден токенами design.md в <style>: --accent:#4A9B72 (ховер
  #418C64), пилюли --radius-pill:980px, плитки 28px, шкала 64/56/36/24,
  .grad (background-clip:text), hero-glow, тёмные переменные
  #5FC493/#161617/#101013 в :root

## Примечание
- Носитель unit (docstring TC-LR-002): отсутствие внешних
  link/script/img-подключений проверяется строковым поиском по
  исходнику — офлайн-рендер эквивалентен отсутствию внешних URL в
  разметке/стилях; сборка e2e для кейса не требуется.
