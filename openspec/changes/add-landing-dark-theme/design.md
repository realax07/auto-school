# Design: add-landing-dark-theme

## Токены тёмной темы (канон landing-redesign-b-dark.html)
| Токен/правило | Dark |
|---|---|
| body background | #000 |
| --ink | #f5f5f7 |
| --accent / hover | #5FC493 / #74d6a4 |
| --link | #7ED0A6 |
| nav | rgba(22,22,23,.82), кромка rgba(255,255,255,.14) |
| .tile | #161617, кромка rgba(255,255,255,.1), тень rgba(0,0,0,.4) |
| .chip | #1d1d1f, кромка rgba(255,255,255,.16) |
| band / footer | #101013 / #0d0d0f, кромки rgba(255,255,255,.12) |
| .grad | linear-gradient(92deg,#5FC493,#A4E3C3) |
| hero-glow | rgba(95,196,147,.14) |

Каждое hardcoded светлое значение канон-CSS получает dark-пару под [data-theme="dark"].

## Механика (дословно из cabinet/App.vue setTheme, BUG-078/089)
Клик .tbtn: противоположная тема → localStorage.setItem('theme', t) → html data-theme=t →
location.reload() через 60мс. Boot-скрипт лендинга: 'dark'/'light' → атрибут; 'auto' →
matchMedia('(prefers-color-scheme: light)'); НЕТ ключа → атрибут не ставится (лендинг
рендерит светлый канон). Кабинет сохраняет свой dark-default — семантика unset расходится
намеренно (лендинг light-first, кабинет dark-first), при явном выборе темы в «Оформлении»
обе страницы согласованы (общий ключ).

## Кнопка
.tbtn: круг 34px, SVG 18px stroke 1.7 (луна на светлой / солнце на тёмной), бордер
rgba(0,0,0,.14)/rgba(255,255,255,.2), ховер — кольцо var(--accent). Позиция: шапка, ПЕРЕД
span.auth (сосед — выживает при скрытии .auth ≤760). Иконка реактивна по текущей теме.
Статическая копия index.html: та же кнопка с inline onclick (guarded try/catch) — работает
до гидрации.

## e2e-якоря носителей
.tbtn (кнопка), html[data-theme] (механика), data-test=lg-* (секции С26 без изменений).
