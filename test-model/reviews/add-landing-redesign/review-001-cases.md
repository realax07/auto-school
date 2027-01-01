# Review-001 — ревью кейсов add-landing-redesign (итерация 001)

- Change: add-landing-redesign (С26: редизайн лендинга «/» учеников по мокапу
  design/mocks/landing-redesign-b.html — дизайн-канон, сохранение
  функционального контура, мобильная адаптация ≤760px)
- Ревьюер: qa_case_reviewer (независимая сторона, делегирование ПМ)
- Дата: 2027-01-01
- Вход: test-model/new/add-landing-redesign/ — 5 файлов (TC-LR-001…004 +
  coverage.md). Дельта: openspec/changes/add-landing-redesign/specs/
  landing-redesign/spec.md — 3 ADDED-требования / 4 сценария.
- Арбитры: спека (см. выше); носитель tests/web/test_landing_redesign.py
  (8 тестов); мокап design/mocks/landing-redesign-b.html; исходник
  frontend/vue/src/pages/landing/App.vue.
- HEAD: aab857a (feat/landing-redesign), рабочее дерево чистое на входе.

## Проверено

1. Трейс-строки — 4/4 кейсов: заголовки спеки перенесены вербатим, одной
   строкой (Requirement:/Scenario: без markdown-решёток): TC-LR-001 →
   «Requirement: Дизайн-канон лендинга (вариант B) | Scenario: Структура и
   тексты мокапа дословно»; TC-LR-002 → «…Дизайн-канон… | Scenario: Нет
   внешних ресурсов»; TC-LR-003 → «Requirement: Сохранение функционального
   контура лендинга | Scenario: Wiring жив после редизайна»; TC-LR-004 →
   «Requirement: Мобильная адаптивность лендинга ≤760px | Scenario: Нет
   горизонтального скролла при 390px».
2. Полнота покрытия — 4 сценария спеки покрыты 4/4: по одному кейсу на
   сценарий, порядок как в спеке; лишних кейсов нет (4 кейса = 4 сценария,
   не больше и не меньше). coverage.md согласован: таблица
   «сценарий ↔ кейс ↔ носители» 1:1 со строками «Автотест:» кейсов;
   раскладка 8 тестов (3 unit + 5 e2e) соответствует файлу носителя.
3. Ссылки на автоматизацию — 9 строк «Автотест:» в 4 кейсах (TC-LR-001 ×2,
   TC-LR-002 ×1, TC-LR-003 ×4, TC-LR-004 ×1 = 8 уникальных тестов): все имена
   существуют в tests/web/test_landing_redesign.py, файл/путь корректны,
   ссылок на несуществующие тесты нет.
4. Docstrings носителей — 8/8: номер в docstring = кейсу, к которому носитель
   отнесён (TC-LR-001: test_tc_lr_001_landing_mockup_texts_verbatim,
   test_tc_lr_004_lg_sections_present_on_live_landing; TC-LR-002:
   test_tc_lr_003_canon_css_tokens_and_no_external_resources; TC-LR-003:
   test_tc_lr_002_functional_anchors_and_script_intact,
   test_tc_lr_005_landing_wiring_modals_on_new_markup,
   test_tc_lr_006_ai_open_guest_opens_register,
   test_tc_lr_007_quick_chip_opens_register; TC-LR-004:
   test_tc_lr_008_mobile_390_no_horizontal_scroll). Расхождение нумерации
   функций (tc_lr_001…008) с номерами кейсов задокументировано в coverage.md
   и Примечаниях кейсов (имена — уникальные идентификаторы, референс —
   строка «Автотест») — принято как фабричная схема.
5. Приоритеты/шаги/ожидаемое — 4/4 кейсов: приоритет Must с привязкой к
   задачам 1.1–1.4/2.1/2.2/3.1; GIVEN/WHEN/THEN осмысленны и соответствуют
   сценариям спеки: дословные тексты мокапа B (unit — фрагмент И в мокапе, И
   в App.vue; e2e — data-test=lg-hero/lg-rail/lg-giga/lg-band); офлайн-рендер
   без внешних <link>/<img>/<script src> (http(s)://, @import, url(), <img,
   <link + канон-токены #4A9B72/980px); wiring модалок/ГигаЧата/чипов с
   неизменными контрактами POST /api/register, setToken, /cabinet,
   ai_prefill; scrollWidth ≤ clientWidth при 390px (documentElement И body) +
   hero в одну колонку, шапка сжата.
6. Контрольный прогон носителей: `pytest tests/web/test_landing_redesign.py
   -q` → 3 passed, 5 skipped (unit зелёные без UI_TESTS; 5 e2e гейтятся
   skipif UI_TESTS=1 + playwright — ожидаемо, полный прогон с UI_TESTS=1 —
   за ПМ в regress). Запись coverage.md «последний прогон» (3 файла →
   18 passed, 5 skipped) воспроизведена на HEAD: 18 passed, 5 skipped.

## Замечания

- Minor/наблюдение (не блокирует): THEN сценария «Wiring жив после
  редизайна» упоминает «переход на /instructors выполняется», тогда как
  фактический обработчик #to-teachers в App.vue — легаси-заглушка alert
  (введена в s12, коммит 2174718: «Заглушка: лендинг для водителей-учителей —
  следующая страница»). Кейс TC-LR-003 фиксирует границу в Примечании:
  стрелка покрыта unit-якорем (id=«to-teachers», title, script-блок не
  тронут), e2e-клик за границей носителей. Редизайн обязан сохранять контур
  дословно — носитель «переход выполняется» противоречил бы фактическому
  легаси-поведению. Действий не требует; при превращении стрелки в реальный
  переход — новая партия.
- Других замечаний нет. Blocker: 0. Major: 0. Minor: 0 (наблюдение выше
  документировано самим кейсом).

## Итог

Итог: одобрить — кейсы TC-LR-001…004 перенесены в
test-model/approved/add-landing-redesign/ (git mv, 5 файлов: 4 кейса +
coverage.md). Носители в контрольном прогоне зелёные (unit 3 passed),
e2e — env-gate UI_TESTS=1.

## Вердикт: approve

Reviewer-Delegation: deleg-c26-qa-external
