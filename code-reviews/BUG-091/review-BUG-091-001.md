<!-- Reviewer-Delegation: deleg-20261102_073213_809545c6 (ПМ-сеанс, автор ревью) | 2026-12-16 -->

# Review-BUG-091-001

Периметр: PhoneField.vue (DOM-синк/maxlength/inputmode), RegisterModal.vue
(кнопка → backline), landing App.vue (тогл обёртки), styles ×2, носители.
Проверено: (1) корень бага — Vue не перерисовывает input при неизменном
display; фикс — el.value = display при расхождении (стандартный прием
контролируемого ввода); (2) maxlength=16 ≥ полной маски «(912) 345-67-89»;
(3) id reg-back/reg-backline — wiring лендинга (regShowChoice/
regShowStudentForm) сохранен, носитель TC-BUG-091-002 фиксирует тогл;
(4) instructors/styles.css получила тот же .backline (RegisterModal общий);
(5) браузерный носитель самодостаточен (локальный http из dist с алиасом
/vue/ — ES-модули не живут под file://); (6) LOGIN_MODAL_TEXTS и e2e
TC-S21-001 green — вербатимы не задеты.

Гейты: BUG-091 носители 3 GREEN + DOM-носитель GREEN + e2e 2 GREEN +
login_modal 5 GREEN; regress-final PASS (артефакт в ветке).

## Вердикт: approve
