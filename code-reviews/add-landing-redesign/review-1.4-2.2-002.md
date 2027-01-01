# С26 RE-REVIEW (add-landing-redesign) — 002

Ревьюер: внешний code-reviewer (deleg-c26-landing-external).
База: feat/landing-redesign @ ac7b2c6 (фикс-коммит ac7b2c6 «С26 fix (review): глобальные правила и --acc/--acc2 для модалок в styles.css, удалены старые медиа-блоки…»).
Исходное ревью: review-1.1-1.2-1.3-1.4-2.1-2.2-3.1-3.2-001.md (вердикт: return; MAJ-2 + MIN-замечания).
Дерево чистое; код вне ревью-файла не менялся.

## 1. [MAJ-2] Задача 1.4 в группе 2 (tasks.md) → FIX-CONFIRMED

- tasks.md: задача «- [ ] 1.4 Синхронизация статической копии vue/index.html … правило двух копий» теперь строка 8 внутри группы «## 1. Разметка (App.vue, мокап B)» (заголовок группы — строка 3); «## 2. Стили» начинается со строки 10.
- Гейт: `openspec validate add-landing-redesign --strict` → «Change 'add-landing-redesign' is valid», exit 0.

## 2. [MIN] Глобальные правила для модалок (styles.css шапка) → FIX-CONFIRMED

- frontend/vue/src/pages/landing/styles.css, строка 2 (сразу после шапки-комментария): `:root{--acc:#49ec9a;--acc2:#55ed9c}*{box-sizing:border-box}button{font:inherit;color:inherit;cursor:pointer}` — дословно как в замечании.
- Переменные реально потребляются модальными правилами того же файла: `.field input:focus{border-color:var(--acc)…}`, `.reg-check input{accent-color:var(--acc)}`, `.alt button{color:var(--acc2)}`, `.reg-role-ic .dot{background:var(--acc)}` — до фикса переменные были неопределены в styles.css.
- Модальный e2e-прогон: `UI_TESTS=1 LD_LIBRARY_PATH=…/pw-libs/root/usr/lib/x86_64-linux-gnu .venv/bin/python -m pytest tests/web/test_ui_playwright.py tests/web/test_landing_redesign.py -q -k "TC_UI_001 or TC_UI_053 or LR_005 or LR_006 or LR_007 or login"` → **10 passed, 106 deselected in 20.37s** (совпадает с ожиданием).

## 3. [MIN] Протухшие шапки-комментарии → FIX-CONFIRMED

- App.vue (строки 18–20): «ПРАВИЛО ДВУХ КОПИЙ: статическая разметка vue/index.html и styles.css синхронизированы с каноном B задачей 1.4 (первый экран до гидрации; модалка m-login — дословно, носитель LOGIN_MODAL_TEXTS)» — актуализировано под факт задачи 1.4.
- index.html — оба комментария:
  1) строки 4–5: «Статическая разметка страницы — канон С26 (change add-landing-redesign, задача 1.4): синхронна с шаблоном App.vue 1:1, мокап design/mocks/landing-redesign-b.html; модалка m-login — дословно, носитель LOGIN_MODAL_TEXTS…»;
  2) строки 18–19: «Вход лендинга (С26, задача 1.4): статическая разметка экрана = канон мокапа B (тексты дословно, бренд «Сбер») + модуль-скрипт…».
- Противоречий с фактическим содержимым файлов нет.

## 4. [MIN-4] С18-правила на .quick (+ NOTE-7) → FIX-CONFIRMED

Удалено из styles.css (дифф ac7b2c6, −20 строк):
- однострочный блок `@media(max-width:1500px){.frame…}…@media(max-width:600px){.steps…}` с мёртвыми селекторами старого дизайна (.road/.frame/.intro/.steps/.step/.assistant/.prompt/.send/.ai-head/.feature/.tagline) и unscoped `nav{display:none}`/`.auth`/`.login` на ≤1200/900;
- С18-лендинг блок ≤760 (header/.auth/.m-cta/.quick{flex-direction:column}/.quick button{width:100%!important}/.intro/.eyebrow/.prompt/.send) и парные `.m-cta{display:none}` + `@media(max-width:760px){.m-cta{display:flex}}`.

Проверка последствий:
- @media-блоков в styles.css осталось ровно два: строка 83 — новая адаптация ≤760 канона (scoped `.lgpage …`, задача 2.2) и строка 118 — С18 bottom-sheet модалок. Канон чипов (flex-wrap) больше не перекрывается; unscoped nav в файле отсутствует (grep `nav{` вне `.lgpage` — 0 совпадений).
- NOTE-7: мёртвых правил старого дизайна не осталось — grep .road/.frame/.intro/.steps/.step/.assistant/.prompt/.send/.ai-head/.feature/.tagline/.eyebrow/.m-cta/hero-grid/side/arrow/check/tagline даёт единственное совпадение — текст в шапке-комментарии (строка 11), не правило. `.m-cta` в новой разметке (App.vue/index.html) отсутствует — удаление корректно.
- Живые блоки не тронуты (счётчик совпадений в styles.css): .login-close 1, .modal 5, .field 4, .btn 7, .reg-check 1, .reg-role 7, .pw-eye 4, .backline 3, .overlay 6; bottom-sheet `@media(max-width:760px)` для .overlay/.modal (строки 118–124) на месте дословно.

## Общие гейты

- `cd frontend/vue && npm run build` → exit 0 («✓ built in 2.21s»; предупреждение о чанках >500 kB — не блокер, существовало ранее).
- `pytest tests/web/test_landing_redesign.py tests/web/test_login_modal.py tests/web/test_static.py -q` → **18 passed, 5 skipped in 8.36s** (совпадает с ожиданием).

## Вердикт: approve

Reviewer-Delegation: deleg-c26-landing-external
