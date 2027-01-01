# Change: add-landing-dark-theme — тёмная тема и кнопка-иконка на лендинге

## Why
Заказчик 2026-12-23 (после раскатки С26): «А как тёмную тему сделать на лендинге?… Да норм,
но нужна кнопка иконка, переключения». Мокапы С26b (кнопка-иконка луна/солнце в шапке +
мобильные правила топлайна) одобрены («Норм») — PR #214. Тёмная палитра — канон
design/mocks/landing-redesign-b-dark.html (одобрен в PR #212).

## What Changes
- Кнопка .tbtn (SVG луна/солнце по текущей теме) в шапке лендинга, СОСЕД блока .auth
  (видна ≤760, когда текстовые кнопки скрыты). Механика — setTheme кабинета дословно:
  localStorage 'theme' + data-theme на html + перезагрузка (BUG-078).
- Boot-скрипт в vue/index.html до CSS: data-theme из localStorage ('auto' → prefers-color-scheme);
  ключ отсутствует → светлый канон лендинга (кабинет сохраняет свой dark-default).
- Токен-блок [data-theme="dark"] в App.vue <style> + styles.css — вся палитра мокапа dark
  (каждое hardcoded светлое значение получает dark-пару).
- Мобильные правила шапки ≤760: navlinks/текстовые кнопки скрыты, .tbtn видна — топлайн
  390px без h-scroll (проверено на мокапах и проде).

## Impact
Файлы: frontend/vue/index.html (boot-скрипт + кнопка в статической копии — правило двух
копий, m-login дословно), frontend/vue/src/pages/landing/App.vue (кнопка + wiring + токен-блок),
frontend/vue/src/pages/landing/styles.css (dark-блок + мобильные правила). Носители:
tests/web/test_landing_theme.py (новый, уникальное имя). Бэкенд/API — без изменений.
Мокап-канон: design/mocks/landing-redesign-b.html и landing-redesign-b-dark.html
(docs-коммиты f8cf10a/af11202, PR #214 — кнопка .tbtn + мобильные правила топлайна).
Адаптированный чужой носитель: TC-LR-008 (tests/web/test_ui_playwright.py, пометка
«канон С26b» — .tbtn видима при 390px). Мастера-спеки не модифицируются — дельта ADDED-only. Согласование с кабинетом: общий ключ
localStorage 'theme'; semantics unset: лендинг light, кабинет dark (зафиксировано в design.md).
