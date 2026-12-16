<!-- shared/PhoneField.vue — единый ввод телефона с маской РФ (change
     add-phone-mask, задачи 1.2/1.3; design.md «Frontend»): чип страны
     (флаг РФ — три CSS-полосы .flag — + код «+7» + шеврон «▼» ВНИЗ) +
     input с маской (shared/phoneMask.js, display «(912) 345-67-89» —
     префикс «+7» рендерит чип, в input НЕ входит) + попап стран .pm-pop,
     ОТКРЫВАЮЩИЙСЯ ВНИЗ под чипом (position absolute top:100%): единственная
     строка «Россия +7» (решение Заказчика «коды только рф»), клик
     закрывает. Идентификатор input — проп id ДОСЛОВНО (NFR-PM2: якоря
     e2e и getElementById-сабмиты поверхностей живут: reg-phone/phone/
     pf-phone/payout-phone). props: id, value/modelValue (прямая привязка
     и v-model Vue 3 — design.md «emits input — v-model-совместимо»),
     error (текст ошибки У ПОЛЯ — паттерн «Укажите все 11 цифр» для
     поверхностей без своих err-элементов), hint (подпись поля).
     Стили .tfield/.sel/.flag/.chev — СКОПИРОВАНЫ из одобренного мокапа
     design/mocks/phone-mask-b.html (канон); .pm-wrap/.pm-pop/.pm-err
     добавлены (в мокапе попап показан закрытым; overflow:hidden у
     .tfield не клипает попап — он снаружи .tfield, внутри .pm-wrap).
     <style scoped> — компонент самодостаточен на всех 4 поверхностях,
     scoped-специфичность перекрывает страничные .field input/.pf-fld
     input без правки styles.css. -->
<template>
  <div class="pm-wrap">
    <div class="tfield">
      <span class="sel" role="button" :aria-expanded="popOpen ? 'true' : 'false'" title="Код страны: только Россия (+7)" @click="togglePop"><span class="flag"><i></i><i></i><i></i></span>+7<span class="chev">▼</span></span><input :id="id" type="tel" autocomplete="tel" inputmode="numeric" maxlength="18" :value="shown" @input="onInput">
    </div>
    <!-- попап стран: ОТКРЫВАЕТСЯ ВНИЗ под чипом (top:100%); единственная
         строка «Россия +7» (коды только рф), клик закрывает -->
    <div class="pm-pop" v-if="popOpen" @click="pickCountry">Россия +7</div>
    <div class="pm-err" v-if="error">{{ error }}</div>
    <div class="hint" v-if="hint">{{ hint }}</div>
  </div>
</template>

<script>
import { ref, watch } from 'vue';
import { applyPhoneMask } from './phoneMask.js';

export default {
  name: 'PhoneField',
  props: {
    id: { type: String, default: '' },
    // value — прямая привязка (:value), modelValue — v-model Vue 3;
    // display поля ВСЕГДА нормализуется маской (в т.ч. канон хранения
    // «+7 (…)» из БД → «(912) 345-67-89» — без дубля «+7» перед чипом).
    value: { type: String, default: '' },
    modelValue: { type: String, default: undefined },
    error: { type: String, default: '' },
    hint: { type: String, default: '' },
  },
  // input — для прямой привязки @input (emit с display), update:modelValue —
  // для v-model (кабинет, профиль)
  emits: ['input', 'update:modelValue'],
  setup: function (props, ctx) {
    var shown = ref(applyPhoneMask(props.modelValue != null ? props.modelValue : props.value));
    watch(
      function () { return props.modelValue != null ? props.modelValue : props.value; },
      function (v) { shown.value = applyPhoneMask(v == null ? '' : v); }
    );
    var popOpen = ref(false);
    function togglePop() { popOpen.value = !popOpen.value; }
    function pickCountry() { popOpen.value = false; } // единственная страна — выбор закрывает
    // maxlength=18: worst-case сырого ввода «+7 (999) 123-45-67» —
    // 16 обрезало значение ДО маски (9 цифр) и ломало заполнение
    function onInput(e) {
      var el = e.target;
      var display = applyPhoneMask(el.value);
      shown.value = display;
      // BUG-090-фикс: когда display совпадает с прошлым значением, Vue НЕ
      // перерисовывает input и в поле живут сырые символы (буквы растут
      // бесконечно) — принудительно приводим DOM-значение к маске
      if (el.value !== display) el.value = display;
      ctx.emit('input', display);
      ctx.emit('update:modelValue', display);
    }
    return { shown: shown, popOpen: popOpen, togglePop: togglePop, pickCountry: pickCountry, onInput: onInput };
  },
};
</script>

<style scoped>
/* Стили поля — ДОСЛОВНО из мокапа design/mocks/phone-mask-b.html
   (canon); .pm-wrap/.pm-pop/.pm-err добавлены. */
.pm-wrap{position:relative}
.tfield{display:flex;align-items:stretch;height:50px;border:1px solid rgba(148,163,164,.16);border-radius:12px;background:#0d151d;overflow:hidden;position:relative}
.tfield:focus-within{border-color:#10b981}
.sel{flex:none;display:flex;align-items:center;gap:8px;padding:0 10px 0 12px;background:#0a1117;border-right:1px solid rgba(148,163,164,.14);cursor:pointer;color:#e9eff1;font-size:14.5px;font-weight:700}
.sel:hover{background:#0e1720}
.flag{width:21px;height:15px;border-radius:3px;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 0 0 1px rgba(255,255,255,.12)}
.flag i{flex:1}
.flag i:nth-child(1){background:#f2f2f2}.flag i:nth-child(2){background:#1c3f94}.flag i:nth-child(3){background:#d52b1e}
.chev{color:#64748b;font-size:11px}
.tfield input{flex:1;min-width:0;border:0;background:transparent;color:#e9eff1;font-size:15px;padding:0 14px;outline:none;letter-spacing:.03em}
.tfield input:focus{box-shadow:none}
/* попап стран — ВНИЗ под чипом (top:100% от .pm-wrap = низ .tfield);
   z-index поверх соседних полей */
.pm-pop{position:absolute;top:100%;left:0;margin-top:6px;min-width:200px;z-index:30;display:flex;align-items:center;gap:8px;padding:11px 14px;border:1px solid rgba(148,163,164,.16);border-radius:10px;background:#0d151d;box-shadow:0 14px 34px rgba(0,0,0,.5);color:#e9eff1;font-size:13.5px;font-weight:600;cursor:pointer}
.pm-pop:hover{background:#0e1720}
.pm-err{font-size:12.5px;color:#ff9c9c;margin-top:6px}
/* подпись поля (проп hint) — канон мокапа .hint */
.hint{font-size:11px;color:#64748b;margin-top:7px;line-height:1.45}
</style>
