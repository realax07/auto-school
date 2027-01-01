<!-- Лендинг «/» — РЕДИЗАЙН (Спринт 26, change add-landing-redesign).
     Канон — design/mocks/landing-redesign-b.html (вариант B «Editorial
     Split», утв. Заказчиком 2026-12-23): шапка-пилюля, hero-сплит
     (копия слева / карточка «Путь ученика» справа), секция ГигаГАИшника
     с чипами, три плитки фич, плашка «Это — Сбер.», футер-строка.
     Тексты мокапа — дословно; e2e-якоря data-test: lg-hero/lg-rail/
     lg-giga/lg-band (носители tests/web/test_landing_redesign.py).
     ФУНКЦИОНАЛЬНЫЙ КОНТУР СОХРАНЕН ДОСЛОВНО (скрипт не менялся):
     id="ai-input", id="ai-open", id="to-teachers",
     data-open="register"/"login", контейнер .quick + [data-scenario]
     (quick-кнопки ГигаЧата стали чипами новой секции — wiring жив),
     класс .auth в шапке (носитель .auth [data-open] в e2e). Модалки —
     shared/LoginModal.vue и shared/RegisterModal.vue; script-блок
     (doRegister, wiring ГигаЧата, postJSON/setToken, маршрут §15.5) —
     без изменений. Волна 21.3 (add-roles-theme-landing): блок ГигаЧата
     интерактивен (ai-open/quick → регистрация с подсказкой либо чат
     «Главной» для залогиненного). С26b (add-landing-dark-theme): кнопка
     .tbtn переключения темы в шапке — СОСЕД перед span.auth (НЕ внутри:
     .auth скрыта ≤760, кнопка остается; после гидрации — реактивная
     иконка луна/солнце), setTheme — дословно кабинет (cabinet/App.vue);
     тёмная палитра — [data-theme="dark"] (мокап
     design/mocks/landing-redesign-b-dark.html).
     ПРАВИЛО ДВУХ КОПИЙ: статическая разметка vue/index.html и styles.css
    синхронизированы с каноном B задачей 1.4 (первый экран до гидрации;
    модалка m-login — дословно, носитель LOGIN_MODAL_TEXTS).
     Стили — <style> внизу файла: токены design.md (--accent #4A9B72,
     ховер #418C64, пилюли 980px, плитки 28px, шкала 64/56/36/24, .grad,
     hero-glow), тёмные переменные — в :root для будущих тем; внешних
     ресурсов (CDN/шрифты/картинки) нет. -->
<template>
<div class="lgpage">
<nav class="nav"><div class="wrap">
  <span class="brand"><span class="logo">✓</span><span><em>Сбер</em>Автошкола</span></span>
  <span class="navlinks"><a>О программе</a><a>Тарифы</a><a>Вопросы</a></span>
  <!-- С26b (add-landing-dark-theme, 1.2): кнопка темы — СОСЕД перед .auth
       (не внутри — .auth скрыта ≤760, кнопка остается). Иконка — reactive
       по текущей теме: луна на светлой / солнце на тёмной (мокап B,
       svg/размеры дословно — 18px в круге 34px); title зеркалит клик. -->
  <button class="tbtn" data-test="lg-tbtn" :title="theme==='dark' ? 'Светлая тема' : 'Тёмная тема'" aria-label="Переключить тему" @click="toggleTheme"><svg v-if="theme==='dark'" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M4.9 4.9l1.6 1.6M17.5 17.5l1.6 1.6M19.1 4.9l-1.6 1.6M6.5 17.5l-1.6 1.6"/></svg><svg v-else viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/></svg></button>
  <span class="auth"><button class="ghost" data-open="login">Войти</button><button class="pbtn pbtn-sm" data-open="register">Зарегистрироваться</button></span>
</div></nav>
<header class="section hero-glow" data-test="lg-hero"><div class="wrap split">
<div class="hero-copy">
  <p class="kicker">Современная автошкола от Сбера</p>
  <h1 class="hero-h1">Права — <span class="grad">без лишнего пути.</span></h1>
  <p class="hero-lead">Весь путь — от первого занятия до экзамена — в одном месте.</p>
  <div class="hero-cta"><button class="pbtn pbtn-lg" data-open="register">Зарегистрироваться</button><button class="ghost" data-open="login">Войти ›</button></div>
  <p class="pill-note">Обучение, инструкторы и экзамен — в личном кабинете</p>
</div>
<div class="rail" data-test="lg-rail">
  <p class="rail-kicker">Путь ученика</p>
  <div class="rail-steps">
  <div class="rail-step"><span class="rail-num">01</span><span class="rail-txt"><b>Теория</b><br><small>Правила и билеты — с тренажёром</small></span></div>
  <div class="rail-step"><span class="rail-num">02</span><span class="rail-txt"><b>Практика</b><br><small>Инструктор и расписание в кабинете</small></span></div>
  <div class="rail-step"><span class="rail-num">03</span><span class="rail-txt"><b>Экзамен</b><br><small>Готовность — по статистике билетов</small></span></div>
  <div class="rail-step rail-done"><span class="rail-num">✓</span><span class="rail-txt"><b>Права</b><br><small>Осталось только забрать</small></span></div>
  </div>
</div>
</div></header>
<section class="giga" data-test="lg-giga"><div class="wrap">
  <div class="giga-head">
    <p class="kicker">Гига ГАИшник</p>
    <h2 class="giga-h2">Твой AI-помощник в обучении и на дороге</h2>
  </div>
  <!-- Волна 21.3 (add-roles-theme-landing): блок ГигаЧата интерактивен —
       #ai-open/#ai-input/.quick [data-scenario] (С26: существующие
       quick-кнопки — чипы новой секции, wiring сохранен; канон мокапа B —
       4 чипа, сценарии data-scenario — дословно legacy). -->
  <div class="ai-row"><input type="text" id="ai-input" placeholder="Спроси что угодно про обучение, экзамен или ПДД..." aria-label="Вопрос ГигаЧату"><button class="ai-send" id="ai-open" title="Отправить вопрос">↑</button></div>
  <div class="quick">
    <button class="chip" data-scenario="Хочу выучиться на права">Хочу выучиться на права</button>
    <button class="chip" data-scenario="Сколько стоит обучение в автошколе">Сколько это стоит?</button>
    <button class="chip" data-scenario="Готов ли я к экзамену в ГИБДД">Готов ли я к экзамену?</button>
    <button class="chip" data-scenario="Разбор нестандартной дорожной ситуации">Разобрать нестандартную ситуацию</button>
  </div>
</div></section>
<section class="section tiles-sec"><div class="wrap tiles">
  <div class="tile"><p class="kicker">AI-тренер</p><h3 class="tile-h3">Разбор ситуаций и тренировка</h3><p class="tile-p">Персональные советы по каждому билету.</p></div>
  <div class="tile"><p class="kicker">Инструкторы</p><h3 class="tile-h3">Проверенные инструкторы</h3><p class="tile-p">Рейтинги, отзывы и прозрачное расписание.</p></div>
  <div class="tile"><p class="kicker">Экосистема</p><h3 class="tile-h3">Всё — в одном месте</h3><p class="tile-p">Медсправка, страхование, авто и сервисы Сбера.</p></div>
</div></section>
<section class="band" data-test="lg-band"><div class="wrap">
  <h2 class="band-h2">Больше, чем автошкола. <br>Это — Сбер.</h2>
  <div><button class="pbtn pbtn-lg" data-open="register">Начать обучение</button></div>
  <button class="band-arrow" id="to-teachers" title="Лендинг для водителей-учителей">→</button>
</div></section>
<footer class="foot"><div class="wrap">© 2026 СберАвтошкола · Обучение, инструкторы и экзамен — в личном кабинете</div></footer>
</div>
<LoginModal :error="loginError" />
<RegisterModal :error="regError" :phone-error="regPhoneError" />
</template>

<script>
// Контракты вызовов — через общий клиент shared/api.js (postJSON/setToken,
// перенос js/api.js дословен). Wiring — плоский JS как в legacy
// js/landing.js (дословные фрагменты контракта: postJSON('/api/auth/login',
// postJSON('/api/register', setToken(res.data.token),
// location.href='/cabinet', route-маппинг §15.5, instructor_rejected_reason).
// Сообщения ошибок — эквивалент err.textContent=: текст сервера из
// реактивного состояния рендерится в #login-error/#reg-error (проп error
// shared-компонентов, интерполяция {{ }}).
import { onMounted, ref } from 'vue';
import { postJSON, setToken } from '../../shared/api.js';
import { applyPhoneMask } from '../../shared/phoneMask.js';
import { useLoginWiring } from '../../shared/loginWiring.js';
import LoginModal from '../../shared/LoginModal.vue';
import RegisterModal from '../../shared/RegisterModal.vue';

export default {
  name: 'LandingApp',
  components: { LoginModal: LoginModal, RegisterModal: RegisterModal },
  setup: function () {
    // Спринт 14 (change add-vue-s14-instructor-loop, задача 3.1):
    // консолидация wiring входа — doLogin вынесен в композабл
    // shared/loginWiring.js ДОСЛОВНО (postJSON('/api/auth/login',
    // setToken, route-маппинг §15.5, instructor_rejected_reason ДО
    // редиректа — комментарии переехали с ним); второй живой потребитель —
    // лендинг инструкторов /instructors. Регистрация (doRegister) —
    // остается на лендинге (register-wiring не консолидируется).
    var loginWiring = useLoginWiring();
    var loginError = loginWiring.loginError;
    var regError = ref('');
    // add-phone-mask (задача 1.3): ошибка неполного телефона У ПОЛЯ
    var regPhoneError = ref('');

    // --- С26b (add-landing-dark-theme, задача 1.2): кнопка .tbtn —
    // переключение темы лендинга. Текущая тема — РЕАЛЬНЫЙ data-theme html
    // (ставит boot-скрипт vue/index.html, 1.1); fallback light — лендинг
    // light-default (кабинет dark-default). setTheme — механика кабинета
    // ДОСЛОВНО (cabinet/App.vue, С25/BUG-089): localStorage 'theme' +
    // data-theme + location.reload через 60мс (BUG-078: инверсия фильтров
    // на живой странице рендерится выборочно). Клик .tbtn —
    // противоположная тема (toggleTheme). ---
    var theme = ref(function () {
      try {
        var t = document.documentElement.getAttribute('data-theme');
        return t === 'dark' ? 'dark' : 'light';
      } catch (e) { return 'light'; }
    }());

    function setTheme(mode) {
      theme.value = mode;
      try {
        if (mode === 'auto') {
          localStorage.removeItem('theme');
          mode = window.matchMedia
            && window.matchMedia('(prefers-color-scheme: light)').matches
            ? 'light' : 'dark';
        } else {
          localStorage.setItem('theme', mode);
        }
        var cur = document.documentElement.getAttribute('data-theme');
        document.documentElement.setAttribute('data-theme', mode);
        if (cur !== mode) {
          setTimeout(function () { location.reload(); }, 60);
        }
      } catch (e) {}
    }

    function toggleTheme() {
      setTheme(theme.value === 'dark' ? 'light' : 'dark');
    }

    // --- Регистрация: POST /api/register (дизайн 2026-10-08). Кнопка
    // «Зарегистрироваться» (#reg-submit) недоступна (disabled) до
    // установки чекбокса согласия #reg-consent (FR-78 — гейт в
    // RegisterModal); required чекбокса — второй рубеж; consent — в
    // payload сабмита из состояния checked чекбокса. ---
    function doRegister(){
      regError.value='';
      // add-phone-mask (задача 1.3): неполный номер блокирует сабмит —
      // текст «Укажите все 11 цифр» У ПОЛЯ (PhoneField error через проп
      // phoneError RegisterModal). Полный номер = 11 цифр (код «+7» чипа
      // + 10 в поле) — маска display всегда ≤ 10 цифр, поэтому нормализуем
      // через applyPhoneMask (в т.ч. канон «+7 (…)» → 10) и требуем 10.
      regPhoneError.value='';
      var phoneDisplay=applyPhoneMask(document.getElementById('reg-phone').value.trim());
      if((phoneDisplay.match(/\d/g)||[]).length!==10){
        regPhoneError.value='Укажите все 11 цифр';
        return;
      }
      var payload={
        surname:document.getElementById('reg-surname').value.trim(),
        name:document.getElementById('reg-name').value.trim(),
        patronymic:document.getElementById('reg-patronymic').value.trim(),
        email:document.getElementById('reg-email').value.trim(),
        phone:document.getElementById('reg-phone').value.trim(),
        password:document.getElementById('reg-password').value,
        password_confirm:document.getElementById('reg-password-confirm').value,
        consent:document.getElementById('reg-consent').checked
      };
      postJSON('/api/register',payload)
        .then(function(res){
          if(res.status===200&&res.data.ok&&res.data.token){
            try{setToken(res.data.token);}
            catch(e){regError.value='Не удалось сохранить сессию';return;}
            location.href='/cabinet';
          }
          else{regError.value=(res.data&&res.data.error)||'Ошибка регистрации';}
        })
        .catch(function(){regError.value='Ошибка сети';});
    }

    // --- Вход (§15.5): сабмит — консолидированный композабл
    // shared/loginWiring.js (route-маппинг §15.5 дословно: cabinet →
    // /instructor/dashboard, pending → /instructors/pending, rejected →
    // sessionStorage «instructor_rejected_reason» ДО редиректа
    // /instructors/rejected — контракт polling/rejected — экран С11 читает
    // причину из него, прочее → /cabinet). ---

    onMounted(function(){
      // --- открытие/закрытие модалок (как legacy js/landing.js) ---
      var open=function(id){document.getElementById(id).classList.add('open')};
      var closeAll=function(){document.querySelectorAll('.overlay').forEach(function(o){o.classList.remove('open')})};
      document.querySelectorAll('[data-open="login"]').forEach(function(b){b.addEventListener('click',function(){closeAll();open('m-login')})});
      document.querySelectorAll('[data-open="register"]').forEach(function(b){b.addEventListener('click',function(){closeAll();open('m-register');regShowChoice()})});
      document.getElementById('to-register').addEventListener('click',function(){closeAll();open('m-register');regShowChoice()});
      // Волна 21.1 (add-roles-theme-landing): двухшаговая регистрация по
      // мокапу auth-register-choice — выбор роли → форма ученика / анкета
      // инструктора (/instructors/apply, модерация существующим контуром).
      function regShowChoice(){
        document.getElementById('reg-choice').style.display='flex';
        document.getElementById('reg-student-form').style.display='none';
        document.getElementById('reg-backline').style.display='none';
        document.getElementById('reg-sub').textContent='Кем вы хотите зарегистрироваться?';
      }
      function regShowStudentForm(){
        document.getElementById('reg-choice').style.display='none';
        document.getElementById('reg-student-form').style.display='block';
        document.getElementById('reg-backline').style.display='';
        document.getElementById('reg-sub').textContent='Создайте аккаунт ученика';
      }
      document.getElementById('reg-role-student').addEventListener('click',regShowStudentForm);
      document.getElementById('reg-back').addEventListener('click',regShowChoice);
      document.getElementById('reg-role-instructor').addEventListener('click',function(){
        // инструкторская регистрация — существующая анкета с модерацией
        window.location.href='/instructors/apply';
      });
      // Волна 21.3 (add-roles-theme-landing): лендинг-блок ГигаЧата
      // интерактивен — send незалогиненному открывает регистрацию с
      // подсказкой (введённый вопрос сохраняется в ai_prefill — чат
      // «Главной» подхватит после входа); залогиненному — редирект в
      // чат «Главной» с предзаполнением. quick-сценарии — то же с
      // контекстом сценария (спека landing-assistant).
      function aiPrefillAndRegister(question){
        try { sessionStorage.setItem('ai_prefill', question); } catch (e) {}
        open('m-register'); regShowChoice();
        document.getElementById('reg-sub').textContent =
          'Задайте этот вопрос ГигаЧату после входа';
      }
      document.getElementById('ai-open').addEventListener('click',function(){
        var q = '';
        try { q = document.getElementById('ai-input').value.trim(); } catch (e) {}
        try { sessionStorage.setItem('ai_prefill', q); } catch (e) {}
        var logged = null;
        try { logged = sessionStorage.getItem('session_token'); } catch (e) {}
        if (logged) { window.location.href = '/cabinet'; return; }
        open('m-register'); regShowChoice();
        document.getElementById('reg-sub').textContent =
          'Задайте этот вопрос ГигаЧату после входа';
      });
      document.getElementById('ai-input').addEventListener('keydown',function(e){
        if (e.key === 'Enter') document.getElementById('ai-open').click();
      });
      document.querySelectorAll('.quick [data-scenario]').forEach(function(b){
        b.addEventListener('click',function(){
          // MAJ-4 (review-…-001): quick для залогиненного — в чат «Главной»,
          // как и #ai-open; незалогиненному — регистрация с подсказкой.
          var logged = null;
          try { logged = sessionStorage.getItem('session_token'); } catch (e) {}
          if (logged) {
            try { sessionStorage.setItem('ai_prefill', b.getAttribute('data-scenario')); } catch (e) {}
            window.location.href = '/cabinet';
            return;
          }
          aiPrefillAndRegister(b.getAttribute('data-scenario'));
        });
      });
      document.querySelectorAll('[data-close]').forEach(function(b){b.addEventListener('click',function(){
        closeAll();
        // BUG-056: закрытие (крестик #login-close / «Отмена») оставляет на
        // ТЕКУЩЕЙ странице; флаги старого редиректа-логина убираем (если
        // модалка открылась через них — просто остаёмся здесь)
        sessionStorage.removeItem('open_login');
        sessionStorage.removeItem('open_login_from');
      })});
      // BUG-056: клик по фону (вне карточки) НЕ закрывает модалку входа
      // (#m-login; закрытие — крестик/«Отмена»/Esc). Остальным модалкам клик
      // по фону оставлен как был.
      document.querySelectorAll('.overlay').forEach(function(o){o.addEventListener('click',function(e){if(e.target===o&&o.id!=='m-login')closeAll()})});
      document.addEventListener('keydown',function(e){if(e.key==='Escape')closeAll()});
      // --- сабмиты модалок ---
      document.getElementById('reg-submit').addEventListener('click',doRegister);
      document.getElementById('login-submit').addEventListener('click',loginWiring.doLogin);
      // Волна 21.3: лендинг-блок ГигаЧата интерактивен — живые листенеры
      // #ai-open/#ai-input/.quick [data-scenario] выше (заглушки спринта-0
      // удалены: дублировали обработчики — alert на каждый клик).
      // to-teachers — легаси-заглушка вне скоупа волны (лендинг водителей).
      var stubTeachers=function(msg){return function(){alert(msg)}};
      document.getElementById('to-teachers').addEventListener('click',stubTeachers('Заглушка: лендинг для водителей-учителей — следующая страница'));
    });

    return {
      loginError: loginError,
      regError: regError,
      theme: theme,
      toggleTheme: toggleTheme,
    };
  },
};
</script>

<style>
/* С26 (add-landing-redesign, задачи 2.1–2.2): стили канона мокапа B
   (design/mocks/landing-redesign-b.html). Токены — design.md пакета:
   пилюли 980px, плитки 28px, шкала 64/56/36/24, .grad (акцент h1),
   hero-glow, единственный акцент — Сбер-зелёный #4A9B72 (ховер
   #418C64). С26b (add-landing-dark-theme): тёмная тема включается
   атрибутом data-theme="dark" на html (boot-скрипт vue/index.html 1.1 /
   setTheme кнопки .tbtn 1.2) — палитра мокапа
   landing-redesign-b-dark.html в блоке [data-theme="dark"] в конце
   <style>; рендер без атрибута — светлая, канон поставки. Внешних
   ресурсов нет (шрифтовой стек
   системный). Правила зашифрованы под корень .lgpage — чтобы старые
   глобальные правила styles.css лендинга (тёмная тема legacy, элементные
   селекторы header/footer/nav, .step/.quick button) не протекали на
   новую разметку; модалки (.overlay/.modal/.btn/.field/…) живут на
   styles.css и не затронуты. html body — поверх legacy html,body
   (светлая тема канона + overflow-x:hidden мокапа). */
:root{
  --ink:#1d1d1f;--muted:#86868b;--bg-soft:#f5f5f7;--accent:#4A9B72;--accent-hover:#418C64;--link:#3E8C63;--tile:#ffffff;
  --fs-64:64px;--fs-56:56px;--fs-36:36px;--fs-24:24px;--radius-pill:980px;--radius-tile:28px;
  --ink-dark:#f5f5f7;--bg-soft-dark:#101013;--accent-dark:#5FC493;--accent-hover-dark:#74d6a4;--link-dark:#7ED0A6;--tile-dark:#161617;
}
html body{margin:0;min-width:320px;background:#fff;color:var(--ink);overflow-x:hidden;font-family:'SF Pro Display','SF Pro Text',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;-webkit-font-smoothing:antialiased}
.lgpage a{color:var(--link);text-decoration:none}
.lgpage .wrap{max-width:1080px;margin:0 auto;padding:0 24px}
.lgpage .nav{display:block;position:sticky;top:0;z-index:50;background:rgba(255,255,255,.8);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);border-bottom:1px solid rgba(0,0,0,.08)}
.lgpage .nav .wrap{display:flex;align-items:center;justify-content:space-between;height:48px}
.lgpage .brand{display:flex;align-items:center;gap:9px;font-size:17px;font-weight:600;letter-spacing:-.2px;color:var(--ink)}
.lgpage .brand em{font-style:normal;color:var(--accent)}
.lgpage .logo{width:26px;height:26px;flex:none;border:3px solid var(--accent);border-radius:50%;display:grid;place-items:center;color:var(--accent);font-size:15px;font-weight:700;transform:rotate(-8deg)}
.lgpage .navlinks{display:flex;gap:26px;font-size:13px;margin-left:auto}
.lgpage .navlinks a{color:#424245;cursor:pointer}
.lgpage .auth{display:flex;gap:12px;align-items:center;margin-left:12px}
/* С26b (add-landing-dark-theme, 1.2): кнопка-иконка темы — дословно мокапа
   B: круг 34px, иконка 18px, ховер — акцент. margin-left:auto у .tbtn и
   .navlinks — раскладка шапки как space-between мокапа при 3 детях wrap
   (brand | navlinks | auth): свободное место делится между двумя auto-
   полями, navlinks центрируется, пара «tbtn + 12px + .auth» прижата вправо. */
.lgpage .tbtn{width:34px;height:34px;flex:none;display:grid;place-items:center;border:1px solid rgba(0,0,0,.14);border-radius:50%;background:transparent;color:var(--ink);cursor:pointer;padding:0;margin-left:auto;transition:border-color .15s}
.lgpage .tbtn:hover{border-color:var(--accent)}
.lgpage .pbtn{display:inline-block;background:var(--accent);color:#fff;font-size:16px;padding:11px 24px;border-radius:var(--radius-pill);cursor:pointer;border:0;transition:background .2s ease,transform .2s ease}
.lgpage .pbtn:hover{background:var(--accent-hover);transform:translateY(-1px)}
.lgpage .pbtn-sm{font-size:14px;padding:8px 18px}
.lgpage .pbtn-lg{font-size:17px;padding:14px 32px}
.lgpage .ghost{background:none;border:0;padding:0;font-size:14px;color:var(--ink);cursor:pointer}
.lgpage .hero-cta .ghost{font-size:17px}
.lgpage .section{display:block;height:auto;padding:100px 0}
.lgpage .hero-glow{background:radial-gradient(680px 340px at 50% -80px,rgba(74,155,114,.10),transparent 70%)}
.lgpage .split{display:grid;grid-template-columns:1.05fr .95fr;gap:56px;align-items:center}
.lgpage .kicker{font-size:13px;font-weight:600;color:var(--accent);letter-spacing:.12em;text-transform:uppercase;margin:0}
.lgpage .hero-h1{font-size:var(--fs-56);line-height:1.07;font-weight:600;letter-spacing:-.8px;margin:16px 0 18px;color:var(--ink)}
.lgpage .hero-lead{font-size:21px;line-height:1.45;margin:0 0 32px;color:var(--ink)}
.lgpage .hero-cta{display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.lgpage .pill-note{font-size:13px;color:var(--muted);margin:24px 0 0}
.lgpage .grad{background:linear-gradient(92deg,#4A9B72,#8FC7A8);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.lgpage .rail{background:var(--bg-soft);border-radius:var(--radius-tile);padding:28px 28px 24px;box-shadow:0 20px 50px rgba(0,0,0,.08)}
.lgpage .rail-kicker{margin:0 0 18px;font-size:13px;font-weight:600;color:var(--muted);letter-spacing:.1em;text-transform:uppercase}
.lgpage .rail-steps{display:grid;gap:12px}
.lgpage .rail-step{display:flex;gap:14px;align-items:center;border-radius:16px;padding:14px 16px;background:#fff;box-shadow:0 4px 14px rgba(0,0,0,.06)}
.lgpage .rail-num{width:36px;height:36px;flex:none;border-radius:10px;background:#e8f1fd;color:var(--link);display:grid;place-items:center;font-size:12px;font-weight:700}
.lgpage .rail-txt b{font-size:16px}
.lgpage .rail-txt small{color:var(--muted);font-size:13px}
.lgpage .rail-done{background:var(--accent);color:#fff}
.lgpage .rail-done .rail-num{background:#fff;color:var(--accent)}
.lgpage .rail-done .rail-txt small{color:#fff;opacity:.85}
.lgpage .giga{background:var(--bg-soft);padding:88px 0}
.lgpage .giga-head{max-width:640px;margin:0 0 40px}
.lgpage .giga-h2{font-size:var(--fs-36);font-weight:600;line-height:1.15;letter-spacing:-.4px;margin:12px 0 10px;color:var(--ink)}
.lgpage .ai-row{display:flex;align-items:center;gap:10px;max-width:640px}
.lgpage .ai-row input{flex:1;min-width:0;height:52px;padding:0 22px;border:1px solid rgba(0,0,0,.1);border-radius:var(--radius-pill);background:#fff;color:var(--ink);font-size:15px;outline:none}
.lgpage .ai-row input:focus{border-color:var(--accent)}
.lgpage .ai-send{width:52px;height:52px;flex:none;border:0;border-radius:50%;background:var(--accent);color:#fff;font-size:22px;cursor:pointer;transition:background .2s ease}
.lgpage .ai-send:hover{background:var(--accent-hover)}
.lgpage .quick{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}
.lgpage .quick .chip{width:auto;height:auto;flex:0 1 auto;background:#fff;border:1px solid rgba(0,0,0,.1);border-radius:var(--radius-pill);padding:11px 18px;font-size:14px;line-height:1.25;color:var(--ink);text-align:center;cursor:pointer;transition:border-color .15s}
.lgpage .quick .chip:hover{border-color:rgba(0,0,0,.18)}
.lgpage .tiles-sec{padding-top:0}
.lgpage .tiles{display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px}
.lgpage .tile{border-radius:var(--radius-tile);padding:36px 30px;background:var(--tile);box-shadow:0 10px 30px rgba(0,0,0,.06);transition:transform .25s ease,box-shadow .25s ease}
.lgpage .tile:hover{transform:translateY(-3px)}
.lgpage .tile-h3{font-size:22px;font-weight:600;margin:12px 0 8px;color:var(--ink)}
.lgpage .tile-p{color:var(--muted);font-size:15px;margin:0}
.lgpage .band{background:var(--bg-soft);padding:88px 0;text-align:center}
.lgpage .band-h2{font-size:44px;line-height:1.1;font-weight:600;letter-spacing:-.5px;margin:0 0 26px;color:var(--ink)}
.lgpage .band .pbtn-lg{padding:14px 30px}
.lgpage .band-arrow{display:block;margin:18px auto 0;background:none;border:0;padding:0;color:var(--accent);font-size:26px;line-height:1;cursor:pointer}
.lgpage .foot{display:block;background:#f5f5f7;border-top:1px solid rgba(0,0,0,.08);padding:26px 0;font-size:12px;color:var(--muted)}

/* С26 2.2: мобильная адаптация ≤760px (мокап B: hero-сплит в одну
   колонку, h1 40px, плитки одной колонкой; шапка сжимается — ссылки
   скрываются, пилюля остается; без горизонтального скролла при 390px —
   html body overflow-x:hidden выше + контент в границах .wrap). */
@media(max-width:760px){
  .lgpage .nav .wrap{height:44px}
  .lgpage .navlinks{display:none}
  /* канон С18 (мокап mobile-landing.html): шапка без .auth — CTA остаются
     в контенте (hero-пара data-open=register/login + band CTA). Явно
     повторяем скрытие: правило .lgpage .auth выше перебивает легаси
     .auth{display:none} styles.css, а brand+.auth при 390px дают h-scroll
     (460px — поймано носителем TC-LR-008). */
  .lgpage .auth{display:none}
  /* канон С26b (add-landing-dark-theme, 2.2; мокап B ≤760:
     .nav .navlinks{display:none}.nav .auth a{display:none}): в нашей
     разметке .auth — кнопки и скрыта строкой выше (С18); ссылки-якоря
     .auth a — дословно мокапа. .tbtn — СОСЕД .auth (скрытие не
     наследует) — гарантия видимости display:grid, специфичность 0-3-0
     выше скрывающих (0-2-0); скрывающих правил ниже по файлу не ставить. */
  .lgpage .nav .navlinks{display:none}
  .lgpage .nav .auth a{display:none}
  .lgpage .nav .tbtn{display:grid}
  .lgpage .section{padding:64px 0}
  .lgpage .split{grid-template-columns:1fr;gap:36px}
  .lgpage .hero-h1{font-size:40px;letter-spacing:-.6px}
  .lgpage .hero-lead{font-size:17px}
  .lgpage .giga{padding:64px 0}
  .lgpage .giga-head{margin:0 0 28px}
  .lgpage .giga-h2{font-size:var(--fs-24)}
  .lgpage .ai-row{max-width:none}
  .lgpage .tiles{grid-template-columns:1fr}
  .lgpage .tile{padding:28px 24px}
  .lgpage .band{padding:64px 0}
  .lgpage .band-h2{font-size:32px}
  .lgpage .rail{padding:20px 18px 16px}
}

/* С26b 2.1 (add-landing-dark-theme): тёмная палитра — канон
   design/mocks/landing-redesign-b-dark.html. data-theme="dark" на html
   ставит boot-скрипт (vue/index.html, 1.1) и setTheme (.tbtn, 1.2).
   [data-theme="dark"] (специфичность 0-1-0, в файле позже :root —
   выигрывает при равной специфичности) переопределяет токены :root —
   все var()-правила выше меняются сами; ниже — dark-пары для КАЖДОГО
   hardcoded светлого значения канон-CSS (body #000, nav rgba(22,22,23,.82)
   + кромка rgba(255,255,255,.14), .tbtn rgba(255,255,255,.2), navlinks
   #a1a1a6, .grad #5FC493→#A4E3C3, hero-glow rgba(95,196,147,.14), rail/
   tile #161617 + кромки rgba(255,255,255,.1), rail-step/chips/поле ввода
   #1d1d1f + rgba(255,255,255,.16), band/giga #101013, foot #0d0d0f,
   тени тёмные rgba(0,0,0,.35/.4/.5), текст кнопок на акценте #04120a).
   rail-num #e8f1fd и rail-done #fff мокап dark сохраняет дословно
   (светлые чипы на тёмном). */
[data-theme="dark"]{
  --ink:#f5f5f7;--bg-soft:#101013;--accent:#5FC493;--accent-hover:#74d6a4;--link:#7ED0A6;--tile:#161617;
}
[data-theme="dark"] body{background:#000;color:var(--ink)}
[data-theme="dark"] .lgpage .nav{background:rgba(22,22,23,.82);border-bottom:1px solid rgba(255,255,255,.14)}
[data-theme="dark"] .lgpage .navlinks a{color:#a1a1a6}
[data-theme="dark"] .lgpage .tbtn{border-color:rgba(255,255,255,.2)}
[data-theme="dark"] .lgpage .hero-glow{background:radial-gradient(680px 340px at 50% -80px,rgba(95,196,147,.14),transparent 70%)}
[data-theme="dark"] .lgpage .grad{background:linear-gradient(92deg,#5FC493,#A4E3C3);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
[data-theme="dark"] .lgpage .rail{background:#161617;border:1px solid rgba(255,255,255,.1);box-shadow:0 20px 50px rgba(0,0,0,.5)}
[data-theme="dark"] .lgpage .rail-step{background:#1d1d1f;box-shadow:0 4px 14px rgba(0,0,0,.35)}
[data-theme="dark"] .lgpage .ai-row input{background:#1d1d1f;border-color:rgba(255,255,255,.16)}
[data-theme="dark"] .lgpage .pbtn{color:#04120a}
[data-theme="dark"] .lgpage .ai-send{color:#04120a}
[data-theme="dark"] .lgpage .quick .chip{background:#1d1d1f;border-color:rgba(255,255,255,.16)}
[data-theme="dark"] .lgpage .quick .chip:hover{border-color:rgba(255,255,255,.28)}
[data-theme="dark"] .lgpage .tile{border:1px solid rgba(255,255,255,.1);box-shadow:0 10px 30px rgba(0,0,0,.4)}
[data-theme="dark"] .lgpage .foot{background:#0d0d0f;border-top:1px solid rgba(255,255,255,.12)}
</style>
