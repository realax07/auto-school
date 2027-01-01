# TC-LD-003 — Дефолт — светлый канон (ключ 'theme' отсутствует)

- Автотест: `tests/web/test_landing_theme.py::test_tc_ld_001_boot_script_in_head_before_css`
- Приоритет: Must (Спринт 26, add-landing-dark-theme, задача 1.1)
- Статус: автоматизирован (rule 6 — TC-ID в docstring теста); кейс партии change add-landing-dark-theme
- Цель: при отсутствии ключа 'theme' в localStorage boot-скрипт index.html не
  ставит data-theme на html и страница рендерит светлый канон С26 (boot-скрипт —
  ДО styles.css, без вспышки тёмной темы).
- Трассировка:
  - Requirement: Тёмная палитра лендинга по мокапу B-dark | Scenario: Дефолт — светлый канон

## GIVEN / WHEN / THEN
- GIVEN исходник frontend/vue/index.html с boot-скриптом темы в <head> — ДО
  линка styles.css; профиль браузера со свежим (пустым) localStorage
- WHEN страница «/» открывается без ключа 'theme' в localStorage
- THEN атрибут data-theme не установлен, страница рендерит светлый канон С26:
  unit — boot-скрипт ставит data-theme только при
  t === 'dark' || 'light' || 'auto' (читает localStorage 'theme',
  'auto' → prefers-color-scheme, ДО styles.css); разметка и m-login не
  тронуты; отсутствие атрибута на живой странице (getAttribute
  ('data-theme') is None, фон rgb(255,255,255)) дополнительно фиксирует
  начальная фаза e2e test_tc_ld_006 — общий носитель кейсов TC-LD-001/002

## Примечание
- Один носитель на кейс (unit boot-скрипта/атрибут-отсутствие); docstring
  начинается с TC-LD-003 — номер в docstring = номер кейса партии (имя
  функции — уникальный идентификатор носителя, референс — строка «Автотест»
  выше).
- e2e-наблюдение атрибут-отсутствия — не формальный носитель кейса, а
  начальная фаза общего носителя test_tc_ld_006 (см. Примечание кейса
  TC-LD-002); e2e — env-gate UI_TESTS=1, против dist.
