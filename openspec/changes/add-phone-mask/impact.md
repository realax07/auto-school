# Impact — add-phone-mask

- Frontend: shared/PhoneField.vue, shared/phoneMask.js (новые);
  RegisterModal.vue, instructor-apply/App.vue (+styles.css),
  cabinet App.vue + styles.css, instructor-dashboard App.vue (+styles.css)
- Backend: auth/auth.py (login), auth/register.py (uniqueness/storage),
  auth/profile.py (patch uniqueness/storage), instructor/instructors.py
  (анкета: storage канон)
- Мокап phone-mask-b.html — источник дизайна (одобрен, без правок)
- Риски: логин по старым форматам — носитель; id-якоря сохранены (NFR-PM2)
