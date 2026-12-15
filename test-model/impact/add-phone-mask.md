# H5 Impact — add-phone-mask

- Frontend (новые): shared/PhoneField.vue, shared/phoneMask.js; правки:
  RegisterModal.vue, instructor-apply/App.vue (+styles.css), cabinet
  App.vue + styles.css (профиль), instructor-dashboard App.vue
  (+styles.css) — id полей сохранены (NFR-PM2), сабмиты не менялись
- Backend: auth/register.py (уникальность по цифрам + канон хранения),
  auth/auth.py (login по цифрам), auth/profile.py (PATCH), instructor/
  instructors.py (анкета-канон) — контракты payload прежние (NFR-PM1)
- Мокап phone-mask-b.html — источник, без правок
- Риски: существующие записи с телефонами в иных форматах — вход
  работает (носитель), записи не мигрируются (канон при следующей
  правке профиля)
