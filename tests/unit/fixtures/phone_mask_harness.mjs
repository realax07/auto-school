// Unit-носитель маски телефона РФ (change add-phone-mask, задача 1.1):
// запускается pytest-ом (tests/unit/test_phone_mask.py) как
// `node phone_mask_harness.mjs <путь-к-phoneMask.js>` — Node stdlib,
// новые зависимости НЕ вводятся (бюджетное правило репозитория;
// прецедент pdd_logic_harness.mjs). Любая упавшая проверка — ненулевой
// exit + сообщение в stdout; в конце — маркер «все проверки пройдены».
import assert from 'node:assert/strict';

const mask = await import(process.argv[2]);
const { digitsOf, formatRu, applyPhoneMask } = mask;

// --- формат: 10 цифр → «(XXX) XXX-XX-XX» ------------------------------------
assert.equal(formatRu('9123456789'), '(912) 345-67-89', 'формат полного номера');
assert.equal(formatRu('79123456789'), '(791) 234-56-78', 'formatRu — первые 10 цифр (чистку 7/8 делает applyPhoneMask)');
assert.equal(formatRu(''), '', 'пустые цифры — пустой display');
// прогрессия по мере ввода: скобки/дефисы появляются на своих позициях
assert.equal(applyPhoneMask('9'), '(9', 'первая цифра — открывается скобка');
assert.equal(applyPhoneMask('912'), '(912', 'три цифры — только скобка');
assert.equal(applyPhoneMask('9123'), '(912) 3', 'четвертая цифра — закрывается скобка');

// --- digitsOf: только цифры, обрезка до 11 ----------------------------------
assert.equal(digitsOf('+7 (912) 345-67-89'), '79123456789', 'цифры с разделителями');
assert.equal(digitsOf('9123456789012345'), '91234567890', 'обрезка >11 цифр');
assert.equal(digitsOf('abc'), '', 'без цифр — пусто');
assert.equal(digitsOf(''), '', 'пустая строка — пусто');

// --- вставка: чистка ведущей 8/7 (11 цифр) ----------------------------------
assert.equal(applyPhoneMask('89121234567'), '(912) 123-45-67', 'вставка «8 …» → срез первой цифры');
assert.equal(applyPhoneMask('+79123456789'), '(912) 345-67-89', 'вставка «+7 …» → срез кода страны');
assert.equal(applyPhoneMask('+7 912 345-67-89'), '(912) 345-67-89', 'вставка «+7 …» с разделителями');
// 10 цифр без префикса — без чистки (правило: срез только у 11-значной вставки)
assert.equal(applyPhoneMask('9123456789'), '(912) 345-67-89', 'ввод 10 цифр — без чистки');

// --- обрезка >11 на входе маски ----------------------------------------------
assert.equal(applyPhoneMask('9123456789012345'), '(912) 345-67-89', 'обрезка: display первых 10 цифр');
assert.equal(applyPhoneMask('89123456789123'), '(912) 345-67-89', 'обрезка до 11 + чистка 8-префикса');

// --- пусто -------------------------------------------------------------------
assert.equal(applyPhoneMask(''), '', 'пустое значение — пустой display');
assert.equal(applyPhoneMask(null), '', 'null — пустой display');
assert.equal(applyPhoneMask('abc'), '', 'без цифр — пустой display');

console.log('все проверки пройдены');
