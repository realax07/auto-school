<!-- Reviewer-Delegation: deleg-c26-landing-external | дата: 2027-01-01 | внешняя hermes-сессия -->

# Review-1.1-1.2-1.3-1.4-2.1-2.2-3.1-3.2-001 — редизайн лендинга (add-landing-redesign), С26

- Роль: code_reviewer (независимая проверка; автор диффа — не я)
- Диапазон: origin/main..HEAD — ровно 12 коммитов (9201455 СА-пакет → 0ccdcd0/1.1, c30825a/1.2, 3257a4b/1.3, 433e808/2.1, 1cd6356/2.2, 9ba4b01/3.1, 9bf59cb/3.2, 075515d fix `</div>`, 54444e0 fix .auth ≤760, 8a7fcce/3.2-доп. TC-UI-053, dedc623/1.4); ветка feat/landing-redesign, worktree wt-c26
- Граница диффа: 10 файлов, +756/−104. backend/, compose — НЕ тронуты; openspec/specs (мастера) — diff пуст (ADDED-only подтверждён); PLAN.md +11 (журнал спринта, вне кода)
- Ограничение среды: chromium в этой сессии не стартует (`BrowserType.launch: … closed`, системные браузерные библиотеки отсутствуют — известный блокер J66, прецедент review-001). Live-прогон e2e (TC-LR-004…008, TC-UI-001/053) невозможен; вердикты по ним — статическая верификация исходника + собранного dist + зелёные unit-прогоны.

## Прогон проверок (числа)

- `npm run build` (frontend/vue) → **exit 0**, built in 2.23s; предупреждение >500 kB — PddSigns (778 kB), вне скоупа change.
- `npm run check:budgets` → **OK: бюджеты NFR-26 соблюдены (страниц: 14)**, exit 0 (задача 3.3, справочно).
- `pytest tests/web/test_landing_redesign.py tests/web/test_login_modal.py tests/web/test_static.py -q` → **18 passed, 5 skipped** (8.77s; skip = e2e-гейт UI_TESTS+playwright, как задумано). Ровно ожидание мандата.
- `openspec validate add-landing-redesign --strict` → **exit 1, НЕ valid** (см. MAJ-2). Контрольная выборка: add-ms-foundation, add-phone-mask, add-profile-readtracking — все valid. Гейт спринта не пройден.

## Вердикты по задачам

### 1.1 Шапка-пилюля + hero-сплит — **approve**

- Разметка App.vue 28–50 = канон design/mocks/landing-redesign-b.html по текстам дословно: kicker «Современная автошкола от Сбера», h1 `Права — <span class="grad">без лишнего пути.</span>`, лид, CTA-пара, pill-note «Обучение, инструкторы и экзамен — в личном кабинете» (все фрагменты мокапа зашиты носителем TC-LR-001 и зелёные).
- `data-test="lg-hero"`, brand-чек + `em` «Сбер», 3 ссылки, `.auth` с `data-open="login"/"register"` (носитель TC-UI-001) — на месте.
- NOTE: nav-ссылки в мокапе с `href="#"`, в App.vue — `<a>` без href (клик-заглушка как legacy; тексты дословны) — не дефект.

### 1.2 Карточка «Путь ученика» (lg-rail) + ГигаГАИшник (lg-giga) — **approve**

- lg-rail: 4 шага 01/02/03/✓, последний — акцентный `.rail-done` (фон var(--accent), ✓-белый) — дословно мокапу; подписи шагов дословны.
- lg-giga: kicker «Гига ГАИшник», h2 «Твой AI-помощник…», 4 чипа с видимыми текстами мокапа B дословно («Хочу выучиться на права», «Сколько это стоит?», «Готов ли я к экзамену?», «Разобрать нестандартную ситуацию»).
- Функциональный контур: `#ai-input`+`#ai-open` (ai-row) и `.quick` с легаси `data-scenario` — wiring волны 21.3 жив (носители TC-LR-006/007), значения data-scenario — дословно legacy (документировано комментарием в разметке). В мокапе B чипы — статичные span, реализация — button: вынужденная адаптация под wiring, корректная.

### 1.3 Плитки ×3 + плашка «Это — Сбер.» (lg-band) + футер — **approve**

- 3 плитки (AI-тренер / Инструкторы / Экосистема) — тексты дословно мокапу.
- lg-band: «Больше, чем автошкола. <br>Это — Сбер.» + CTA «Начать обучение» (data-open=register) — дословно; футер-строка «© 2026 СберАвтошкола · …» дословно.
- NOTE (осознанная адаптация): `#to-teachers` перенесён в `.band-arrow` «→» — в мокапе B стрелки нет вовсе, но легаси-якорь обязан существовать (wiring alert-заглушки в script-блоке, TC-LR-002). Оправдано, задокументировано в App.vue.

### 1.4 Синхронизация vue/index.html + styles.css — **RETURN** (MAJ-1, MIN-3)

Сама синхронизация копий выполнена и проверена:
- статическая копия index.html == шаблон App.vue 1:1 (53 строки, 0 расхождений, посимвольно после нормализации отступов);
- m-login дословен — diff блока «Модалка: Вход…» с origin/main и с 81f07d5 пуст (носитель LOGIN_MODAL_TEXTS цел);
- баланс тегов index.html — HTMLParser: unclosed=[], errors=[] (фикс 075515d подтверждён);
- lg-* ×4 и `id="m-login"` ×1 присутствуют в собранном dist/index.html.

НО: перезапись шапки styles.css (+104/−4) унесла вместе с легаси-темой ГЛОБАЛЬНЫЕ ЗАВИСИМОСТИ дословно сохранённого блока модалок — **[MAJ-1]**:

1. Удалены `*{box-sizing:border-box}`, `button{font:inherit;color:inherit;cursor:pointer}` и определения `--acc:#49ec9a`/`--acc2:#55ed9c` (строки 1–4 старого файла). Доказательства: numstat 104+/4−; в исходнике и в СОБРАННОМ dist/assets/index-CNfjxhso.css: `box-sizing` — 0 вхождений, `--acc:` — 0 определений, `var(--acc[2]?)` — 5 использований, `button{font:inherit}` — отсутствует; у shared/LoginModal.vue и RegisterModal.vue `<style>` нет (fallback отсутствует); единственный потребитель styles.css — лендинг (index.html).
2. Последствия по каскаду (правила с неопределённой var() без fallback — invalid at computed-value time → initial/inherit): `.reg-role-ic .dot{background:var(--acc)}` → transparent — **точки-иконки на choice-шаге «Я ученик/Я инструктор» невидимы**; `.field input:focus{border-color:var(--acc)}` → currentColor (фокус-обводка перестаёт быть зелёной); `.reg-check input{accent-color:var(--acc)}` → auto (браузерный акцент, в Chrome — синий — нарушение «единственный акцент Сбер-зелёный» из спеки); `.alt button`/`.reg-check a{color:var(--acc2)}` → серый.
3. Геометрия на content-box: `.modal{width:min(440px,…);padding:36px 34px 30px;border:1px}` → факт ~510px вместо 440; `.field input{width:100%;padding:0 18px;border:1px}` → инпуты вылезают за карточку на ~38px; на ≤760px bottom-sheet `.overlay .modal{width:100%;padding:22px 18px 28px}` → карточка шире overlay на 40px. TC-UI-001 (центрирование) и TC-LR-005 это не ловят — проверок ширины нет.
4. `button{font:inherit}` удалён → все кнопки (пилюли .pbtn, чипы, ghost, .btn/.alt кнопки модалок) рендерятся UA-дефолтом вместо шрифтового стека страницы — отступление от канона design.md (на main кнопки наследовали Inter).

Формально «блок модалок дословно» соблюдён (diff блока с origin/main и 81f07d5 пуст, 62 строки), но сохранение текста правил при потере их окружения — это деградация модалок: мандатный пункт «модальные стили не терять» нарушен по сути. Live-замер вычисленных стилей невозможен в этой сессии (блокер среды, см. шапку) — вердикт на статических доказательствах; при фиксе обязателен прогон модальных e2e (TC-UI-001, TC-UI-053, TC-LR-005/006/007).

Также по 1.4 — **[MIN-3]** протухшие комментарии, противоречащие пакету: App.vue строки 18–21 («index.html в impact этого change НЕ входит… синхронизация — отдельной волной (отмечено ПМ)») противоречат proposal.md Impact (index.html — задача 1.4), tasks.md 1.4 и факту (dedc623); index.html строки 4 и 19–20 («эквивалент legacy frontend/index.html 1:1») — теперь это канон B. Документы-vs-построенное: пакет правдив, шапки кода — нет.

### 2.1 CSS-токены канона в `<style>` App.vue — **approve** (с MIN в составе MAJ-1, NOTE-5)

- Токены design.md на месте и защищены носителем TC-LR-003 (зелёный): `--accent:#4A9B72`/`--accent-hover:#418C64`, `--radius-pill:980px`, `--radius-tile:28px`, шкала `--fs-64/56/36/24`, `.grad` (linear-gradient(92deg,#4A9B72,#8FC7A8), background-clip:text), hero-glow radial 680×340, ховеры pbtn/tile/ai-send/chip, тёмные переменные (#5FC493/#161617/#101013) в :root, шрифтовой стек без внешних подключений, запрет внешних ресурсов (TC-LR-003 ассертами).
- Правила зашифрованы под `.lgpage` — legacy-элементные селекторы (header/footer/nav, `.step`, `.quick button`) не протекают на новую разметку; `html body` поверх легаси — обосновано.
- NOTE-5: `--fs-64` объявлен, но ни одним правилом не используется (в каноне B h1=56px) — мёртвый токен шкалы; design.md фиксирует шкалу wd-scan, TC-LR-003 требует его наличие — допустимо, но осознанно (либо использовать, либо снять с носителя).
- MIN (файл styles.css, см. MAJ-1 п.4): кнопкам без явного font-family нужен `font:inherit`/стек — сейчас UA-дефолт.

### 2.2 Мобильная адаптация ≤760px — **approve** (с MIN-4)

- Код на месте: `.split{grid-template-columns:1fr}`, navlinks скрыты, `.auth{display:none}` ≤760 (фикс 54444e0, обоснование h-scroll 460px в комментарии), h1 40px, tiles 1fr, band/giga 64px, `html body{overflow-x:hidden}`; носитель TC-LR-008 (scrollWidth ≤ clientWidth @390, hero-колонка, lg-* attached) — в репо, гейт корректный; live-прогон в сессии недоступен (среда).
- **[MIN-4]** канон-девиация чипов на мобилке: сохранённые С18-правила legacy-блока `@media(max-width:760px){.quick{flex-direction:column;gap:10px}.quick button{width:100%!important;height:auto;padding:12px 16px;border-radius:16px}}` перебивают канон B (specificity: important у 0,1,1 против 0,2,1 у `.lgpage .quick .chip`) → на ≤760px чипы рендерятся колонкой на всю ширину с radius 16px вместо пилюль мокапа; на 761–1200px `.quick button{flex:0 0 auto!important}` запрещает сжатие чипов. Спека (requirement «Мобильная адаптивность») молчит о геометрии чипов, h-scroll не возникает — не блокер, но заявленный канон B на мобилке фактически не рендерится: либо погасить legacy-правила, либо зафиксировать «чипы колонкой» как решение в задаче 2.2/каноне.

### 3.1 Носители tests/web/test_landing_redesign.py — **approve**

- Ровно 8 носителей: TC-LR-001..003 unit (verbatim-тексты с двухсторонней защитой «фрагмент есть и в мокапе», контур+script, токены+нет внешних ресурсов), TC-LR-004…008 e2e (lg-* на живой странице, wiring модалок, ai-open гостя, чип+ai_prefill, геометрия 390px).
- TC-трассировка в docstring каждого теста; UI-гейт `skipif(not (UI_TESTS and _E2E_IMPORTS_OK))` с try-импортом фикстур (unit собираются без playwright — docker J66); якоря `data-test="lg-*"` — все четыре; прогон: 3 unit зелёные, 5 e2e skipped (среда).

### 3.2 Адаптация существующих носителей (TC-UI-001, TC-UI-053) — **approve**

- TC-UI-001 (test_ui_playwright.py:347): якорь `.intro h1` → `[data-test="lg-hero"] h1`, комментарий «канон С26» в том же коммите (9bf59cb); проверка центрирования модалки не ослаблена.
- TC-UI-053 / BUG-056 (test_ui_playwright.py:4526): `[data-open="login"]:visible` → `.auth [data-open="login"]` — мотивировка корректна (на новой разметке ДВА триггера входа: шапка + «Войти ›», голый селектор резолвится в 2 элемента), семантика BUG-056 (фон не закрывает #m-login, крестик/Esc закрывают) сохранена, коммит 8a7fcce с пометкой «канон С26».
- Полнота: grep по всем legacy-якорям старого лендинга (.intro/.eyebrow/.steps/.prompt/.send/.road/.hero-grid/.tagline/.login.solid/…) в tests/web — других зацепок нет (.frame/.send в test_cabinet_page/test_mobile_tabbar/PDD-тестах относятся к другим страницам). Носители TC-UI-002/043/045, TC-S9UI-003, TC-UI-005/059/060 используют сохранённые дословно id (#m-login, #login-*, #ai-open, .quick [data-scenario], .brand em) — не задеты.

## Находки (сводно)

- **[MAJ-1]** styles.css (задача 1.4): удаление легаси-строк унесло `*{box-sizing:border-box}`, `button{font:inherit;color:inherit;cursor:pointer}` и `:root{--acc/--acc2}` — зависимости дословно сохранённого блока модалок. 5 правил с var(--acc[2]) → invalid at computed-value time (точки choice-шага невидимы, фокус-обводка/чекбокс/ссылки теряют зелёный); геометрия модалок на content-box (.modal ~510px вместо 440, инпуты +38px за карточку, mobile bottom-sheet +40px шире overlay); кнопки без font:inherit → UA-шрифт. Доказательства: numstat 104+/4−, grep исходника и dist/assets/index-CNfjxhso.css (0 box-sizing / 0 `--acc:` / 5 var(--acc) / нет button-ресета), нет `<style>` в shared-модалках, единственный потребитель css — лендинг. Живой замер (playwright) в сессии заблокирован средой.
- **[MAJ-2]** пакет: `openspec validate add-landing-redesign --strict` → exit 1 (WARNING: Task "1.4" is under group 2, but its leading number points to group 1). Все прочие активные changes valid. Декларированный гейт (мандат/3.3) не пройден.
- **[MIN-3]** протухшие шапки-комментарии: App.vue 18–21 (утверждает, что index.html вне impact и синхронизация «отдельной волной» — противоречит proposal Impact, tasks.md 1.4 и коммиту dedc623); index.html 4 и 19–20 («эквивалент legacy 1:1» — теперь канон B).
- **[MIN-4]** С18-legacy media-правила (≤760: `.quick` column + `.quick button{width:100%!important;…radius:16px}`; 761–1200: `flex:0 0 auto!important`) перебивают канон чипов мокапа B на мобилке/планшете.
- **[NOTE-5]** `--fs-64` объявлен и требуется TC-LR-003, но не используется правилами (канон B h1=56px) — мёртвый токен.
- **[NOTE-6]** `.band-arrow` #to-teachers — элемент вне мокапа B, оправдан сохранением легаси-якоря; задокументирован.
- **[NOTE-7]** в styles.css остались мёртвые правила удалённой разметки (.m-cta, .intro/.prompt/.send/.road/.frame в media) — мусор, не дефект; почистить при следующем таче.

## Минимальный замкнутый список на доработку

1. styles.css: вернуть в шапку (или эквивалент) `*{box-sizing:border-box}`, `button{font:inherit;color:inherit;cursor:pointer}` и `:root{--acc:#49ec9a;--acc2:#55ed9c}` — блок модалок дословен, его зависимости должны существовать; альтернатива — переписать 5 правил на новые токены (с сохранением визуального контракта модалок). Обязателен прогон модальных e2e (TC-UI-001, TC-UI-053, TC-LR-005…007) после фикса.
2. tasks.md: устранить предупреждение strict-валидации — перенести «- [ ] 1.4» в группу «## 1.» (рекомендую: номер 1.4 уже прописан в proposal.md Impact и в имени ревью; перенос группы не меняет id), либо перенименовать в 2.x с синхронной правкой proposal.md. Гейт: `openspec validate add-landing-redesign --strict` → valid.
3. App.vue 18–21 и index.html 4/19–20: актуализировать шапки-комментарии под факт (синхронизация выполнена задачей 1.4; статическая копия = канон B).
4. MIN-4: решить судьбу С18-правил на .quick (погасить/зашифровать под .lgpage либо зафиксировать «чипы колонкой на ≤760» в каноне задачи 2.2); заодно NOTE-7 почистить мёртвые правила.

## Вердикт: return

Reviewer-Delegation: deleg-c26-landing-external
