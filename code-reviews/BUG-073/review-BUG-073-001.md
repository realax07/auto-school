<!-- Reviewer-Delegation: hermes (ПМ-сеанс 20261102_073213_809545c6) | верификация: носитель TC-UI-076 RED на origin/main → GREEN на фиксе; прод-деплой ветки | дата: 2026-11-30 -->

# Review-BUG-073-001 — ревью хотфикса клик-навигации кабинета (isWal)

Периметр: коммит фикса (App.vue: var isWal=false в navTo + dist) и баг-кейс
BUG-073.md. Минимальный диф: без правки поведенческих веток (wantHash/
loadWallet сохранены, isWal всегда false — «Кошелек» удален).

Верификация: TC-UI-076 — RED на origin/main (ReferenceError isWal,
sec-pdd-tickets не появляется), GREEN на фиксе (2 passed с
test_pdd_snav_nine_items_order); прод-прогон ветки после деплоя —
разделы открываются кликами, Билеты с картинками (задача Заказчика).

Замечание (не блок): мёртвый код loadWallet/topup (секция удалена) —
почистить в следующей волне чата/кабинета.

## Вердикт: approve
