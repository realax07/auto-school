// shared/phoneMask.js — маска телефона РФ «(XXX) XXX-XX-XX» (change
// add-phone-mask, задача 1.1; design.md «Frontend»): чистые функции без
// Vue — единый слой всех полей PhoneField.vue (задача 1.2).
//
// Правила (мокап design/mocks/phone-mask-b.html, proposal): 11 цифр,
// автоскобки/дефисы, вставка чистит ведущую 8/7, обрезка >11 цифр.
// Префикс «+7» в input НЕ входит — его рендерит чип компонента.

export function digitsOf(value) {
  // Только цифры исходного значения, обрезка до 11 (полный номер
  // с кодом страны — 7/8 + 10 цифр).
  return String(value == null ? '' : value).replace(/\D/g, '').slice(0, 11);
}

export function formatRu(digits) {
  // Прогрессивный формат ПЕРВЫХ 10 цифр: (912) 345-67-89 — скобка после
  // третьей цифры, дефисы групп 3-2-2; пусто → пустой display (маска
  // рисуется по мере ввода, «(9», «(912) …»).
  var d = String(digits == null ? '' : digits).replace(/\D/g, '').slice(0, 10);
  if (!d.length) return '';
  var out = '(' + d.slice(0, 3);
  if (d.length > 3) out += ') ' + d.slice(3, 6);
  if (d.length > 6) out += '-' + d.slice(6, 8);
  if (d.length > 8) out += '-' + d.slice(8, 10);
  return out;
}

export function applyPhoneMask(rawValue) {
  // Значение для @input: цифры → если 11 и начинается с 7/8 — срезать
  // первую (вставка «+7 …» / «8 …» → 10 цифр номера) → полный display
  // «(912) 345-67-89» без префикса (его рендерит чип).
  var d = digitsOf(rawValue);
  if (d.length === 11 && (d[0] === '7' || d[0] === '8')) d = d.slice(1);
  return formatRu(d);
}
