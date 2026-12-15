# Design — add-phone-mask

## Frontend

- shared/PhoneField.vue: чип (flag РФ CSS-полосы + +7 + ▼) + input +
  попап стран ВНИЗ (одна строка «Россия +7», клик закрывает);
  props: id/value/error; emits input — v-model-совместимо
- shared/phoneMask.js: digits(raw) → 10-11 цифр; format(digits) →
  «(XXX) XXX-XX-XX»; apply(input) — маска на вводе (вставка 8/7 → +7-канон)
- Поверхности: RegisterModal (#reg-phone), instructor-apply App.vue
  (#phone), cabinet App.vue #pf-phone, instructor-dashboard #payout-phone
  — поля заменяются на PhoneField с прежними id (NFR-PM2)
- Стили поля — в styles.css каждой поверхности (canon мокапа phone-mask-b)

## Backend

- Нормализация: normalizePhoneDigits(value) → last 10 digits;
  login (auth.py): если ввод без '@' и ≥10 цифр — match по цифрам
  (перебор записей с phone != '' — школьный масштаб);
  register/patch uniqueness — сравнение по цифрам
- Хранение: register/PATCH пишут «+7 (XXX) XXX-XX-XX» (канон маски);
  существующие записи не трогаются

## Носители

- API: test_qa_s25_phone_mask.py (логин по цифрам в разных форматах,
  уникальность по цифрам, канон хранения)
- Unit: test_phone_mask.py (format/apply/вставка 8-чистка/обрезка)
- Web: test_bug090_phonefield.py (PhoneField: чип/попап-вниз/шевроны
  вниз; поверхности несут id)
