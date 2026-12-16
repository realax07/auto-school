<!-- shared/RegisterModal.vue — модалка регистрации #m-register (Спринт 12,
     change add-vue-s12-landing-apply, задачи 2.1/3.2): вынос общего
     контура модалок входа/регистрации каркаса (design.md «Судьба общего
     контура модалок»). Разметка — ДОСЛОВНЫЙ перенос из legacy
     frontend/index.html, включая комментарии-маркеры «Модалка:
     Вход/Регистрация»; держать синхронной со статической разметкой входа
     vue/index.html. После партии — единственный носитель согласия
     регистрации FR-78: эквивалент regSubmit.disabled=!regConsent.checked —
     :disabled кнопки #reg-submit от состояния чекбокса #reg-consent
     (@change; сабмит и consent в payload — из того же состояния checked
     чекбокса, читает App.vue; design.md «Границы правок тестов»).
     Сообщение ошибки — из пропа error (интерполяция {{ }} — эквивалент
     err.textContent=). ids (reg-surname/reg-name/reg-patronymic/reg-email/
     reg-phone/reg-password/reg-password-confirm/reg-consent/reg-submit/
     reg-error) — якоря e2e (TC-UI-002/043…045), дословно. -->
<template>
  <!-- Модалка: Регистрация (утвержденный мокап) -->
  <div class="overlay" id="m-register"><div class="modal wide" role="dialog" aria-label="Регистрация">
    <h2>Регистрация</h2><p class="sub" id="reg-sub">Создайте аккаунт ученика</p>
    <!-- Волна 21.1 (add-roles-theme-landing): шаг выбора роли по мокапу
       auth-register-choice (утвержден Заказчиком 2026-11-19): «Я ученик» —
       форма ученика ниже; «Я инструктор» — существующая анкета с
       модерацией (/instructors/apply). Видимость шагов управляет App.vue
       (wiring regShowChoice/regShowStudentForm, ids дословно). -->
    <div id="reg-choice" class="reg-choice" style="display:none">
      <div class="reg-role" id="reg-role-student" role="button" tabindex="0">
        <div class="reg-role-ic"><span class="dot"></span></div>
        <div><b>Я ученик</b><span>Запишусь на занятия в автошколе</span></div>
      </div>
      <div class="reg-role" id="reg-role-instructor" role="button" tabindex="0">
        <div class="reg-role-ic"><span class="dot solid"></span></div>
        <div><b>Я инструктор</b><span>Подам заявку — модерация</span></div>
      </div>
    </div>
    <div id="reg-student-form" style="display:none">
    <div class="row">
      <div class="field"><label>Фамилия</label><input type="text" id="reg-surname" placeholder="Иванов"></div>
      <div class="field"><label>Имя</label><input type="text" id="reg-name" placeholder="Иван"></div>
    </div>
    <div class="field"><label>Отчество</label><input type="text" id="reg-patronymic" placeholder="Иванович"></div>
    <div class="field"><label>Email</label><input type="email" id="reg-email" placeholder="you@example.com"></div>
    <!-- add-phone-mask (задача 1.3, NFR-PM2): маска РФ — PhoneField,
         id="reg-phone" ДОСЛОВНО (сабмит читает App.vue по getElementById);
         ошибка «Укажите все 11 цифр» — у поля (проп phoneError из App.vue) -->
    <div class="field"><label>Телефон</label><PhoneField id="reg-phone" :error="phoneError" hint="Используем для связи по расписанию и экзаменам"/></div>
    <div class="row">
      <div class="field"><label>Пароль</label><input type="password" id="reg-password" placeholder="••••••••"><button type="button" class="pw-eye" data-eye="reg-password" aria-label="Показать пароль" title="Показать или скрыть пароль" onclick="var t=document.getElementById(this.getAttribute('data-eye'));if(t){t.type=t.type==='password'?'text':'password';this.classList.toggle('on');}"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6Z" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="1.6"/></svg></button></div>
      <div class="field"><label>Подтверждение</label><input type="password" id="reg-password-confirm" placeholder="••••••••"><button type="button" class="pw-eye" data-eye="reg-password-confirm" aria-label="Показать пароль" title="Показать или скрыть пароль" onclick="var t=document.getElementById(this.getAttribute('data-eye'));if(t){t.type=t.type==='password'?'text':'password';this.classList.toggle('on');}"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6-10-6-10-6Z" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="1.6"/></svg></button></div>
    </div>
    <!-- Спринт 9 (change add-personal-data-policy, задача 5.2, FR-78):
       обязательный чекбокс согласия с политикой персональных данных
       со ссылкой на /policy (target="_blank"); #reg-submit недоступен
       до установки, consent — в payload сабмита. -->
    <label class="reg-check"><input type="checkbox" id="reg-consent" required @change="regConsent = $event.target.checked"><span>Я согласен(на) с <a href="/policy" target="_blank" rel="noopener">политикой персональных данных</a></span></label>
    <p class="err" id="reg-error" :style="{display: error ? 'block' : 'none'}" style="margin:14px 0 0;font-size:13px;color:#ff9c9c;">{{ error }}</p>
    <div class="actions"><button class="btn btn-primary" id="reg-submit" :disabled="!regConsent">Зарегистрироваться</button><button class="btn btn-ghost" data-close>Отмена</button></div>
    <!-- BUG-091 (вариант 1, мокап reg-back-button): возврат к выбору роли —
         ссылка ПОД формой (текстовка не сжимается в ряду кнопок); видимость
         переключает App.vue (reg-backline, id прежние) -->
    <div class="backline" id="reg-backline" style="display:none"><button id="reg-back" type="button">‹ Выбрать другую роль</button></div>
    </div><!-- /reg-student-form (волна 21.1: показ после выбора «Я ученик») -->
  </div></div>
</template>

<script>
import { ref } from 'vue';
import PhoneField from './PhoneField.vue';

export default {
  name: 'RegisterModal',
  // phoneError (add-phone-mask, 1.3): текст «Укажите все 11 цифр» У ПОЛЯ —
  // ставит App.vue на сабмите (проп error — прежний общий канал модалки)
  props: { error: { type: String, default: '' }, phoneError: { type: String, default: '' } },
  components: { PhoneField: PhoneField },
  setup: function () {
    var regConsent = ref(false);
    return { regConsent: regConsent };
  },
};
</script>
