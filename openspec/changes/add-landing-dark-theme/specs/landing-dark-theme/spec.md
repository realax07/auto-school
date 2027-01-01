# landing-dark-theme — дельта (ADDED)

## ADDED Requirements

### Requirement: Кнопка-иконка переключения темы на лендинге
Шапка лендинга SHALL содержать кнопку .tbtn (круг 34px, SVG луна на светлой теме /
солнце на тёмной, без эмодзи), расположенную соседом блока .auth — на ширине ≤760px
кнопка остаётся видимой при скрытых текстовых кнопках. Клик MUST применять
противоположную тему механикой кабинета дословно: localStorage 'theme' + data-theme
на html + перезагрузка страницы.

#### Scenario: Кнопка переключает тему
- **WHEN** на «/» нажимается .tbtn
- **THEN** localStorage 'theme' получает противоположное значение, html получает data-theme, страница перезагружается в новую тему

### Requirement: Тёмная палитра лендинга по мокапу B-dark
Под [data-theme="dark"] страница SHALL рендерить палитру канона
design/mocks/landing-redesign-b-dark.html (body #000, плитки #161617, акцент #5FC493,
nav rgba(22,22,23,.82), band/footer #101013/#0d0d0f) — каждое hardcoded светлое
значение канон-CSS имеет dark-пару. Boot-скрипт index.html MUST ставить data-theme
из localStorage 'theme' ('auto' → prefers-color-scheme) ДО загрузки CSS; при
отсутствии ключа атрибут не ставится и страница рендерит светлый канон.

#### Scenario: Тёмная тема применяется после перезагрузки
- **WHEN** localStorage 'theme' = 'dark' и страница перезагружена
- **THEN** html[data-theme=dark], body background #000, акцент #5FC493 в computed стилях кнопок

#### Scenario: Дефолт — светлый канон
- **WHEN** ключ 'theme' в localStorage отсутствует
- **THEN** атрибут data-theme не установлен, страница рендерит светлый канон С26

### Requirement: Топлайн лендинга в портрете ≤760px
На ширине 390px навбар MUST умещаться без горизонтального скролла
(scrollWidth ≤ clientWidth): ссылки-навлинки и текстовые кнопки авторизации скрыты,
бренд и кнопка .tbtn видимы (иконка справа).

#### Scenario: Топлайн 390px без переполнения
- **WHEN** страница открыта на вьюпорте 390px
- **THEN** scrollWidth ≤ clientWidth, .tbtn видима в шапке справа, бренд слева
