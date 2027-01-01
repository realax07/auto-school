# Tasks: add-landing-dark-theme

## 1. Механика
- [ ] 1.1 Boot-скрипт темы в vue/index.html (до CSS; 'auto' → matchMedia; нет ключа → светлый канон)
- [ ] 1.2 Кнопка .tbtn в App.vue (сосед .auth; SVG луна/солнце реактивно; setTheme-механика кабинета дословно)
- [ ] 1.3 Кнопка в статической копии index.html (inline onclick, guarded) + мобильные правила styles.css

## 2. Палитра и мобильный топлайн
- [ ] 2.1 [data-theme="dark"] токен-блок в App.vue <style> + styles.css — вся палитра мокапа dark
- [ ] 2.2 Мобильные правила шапки ≤760 (navlinks/auth-ссылки скрыты, .tbtn видна)

## 3. Верификация
- [ ] 3.1 Носители tests/web/test_landing_theme.py: unit (boot/tbtn/токен-блок) + e2e (390px топлайн; клик → dark → reload → bg #000; обратно light)
- [ ] 3.2 Адаптация чужих носителей при красноте якорей (пометка «канон С26b»)
- [ ] 3.3 npm run build + бюджеты + regress-final
