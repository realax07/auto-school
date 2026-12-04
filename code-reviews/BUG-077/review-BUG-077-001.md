<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | дата: 2026-12-01 -->

# Review-BUG-077-001 — ревью mount-guards кабинета

Периметр: App.vue onMounted — bind() c guard (16 привязок, DIAG-warn на
отсутствующие), носитель test_bug077_cabinet_mounts_without_js_errors,
кейс BUG-077.md. isWal-семейство (BUG-073): причина та же — «удалили UI,
привязки остались».

Верификация: носитель — RED на origin/main (TypeError topup-open →
0 секций), GREEN на фиксе (чат/заявки/брони в DOM, 0 pageerror);
прод-прогон ветки: чат с виджетами, разделы открываются.

Рекомендация (не блок): design-правило фабрики — при удалении UI-элемента
грепать getElementById по его id (добавить в чек-лист code-review).

## Вердикт: approve
