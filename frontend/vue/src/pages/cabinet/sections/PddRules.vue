<!-- Спринт 17 (change add-pdd-learning, задача 17.4.1): секция «Правила»
     кабинета ученика — мокап design/mocks/pdd-pravila-student.html ИСТОЧНИК
     ДИЗАЙНА (two-column prav-wrap по правке Заказчика; классы toc/toc-item/
     chapter — дословно, стили — в конце styles.css). Lazy-чанк: App.vue
     монтирует через defineAsyncComponent с v-if="pddRulesVisited" (NFR-26).
     Данные — pdd-pravila.json генератора 17.2.1 (26 глав: id, заголовок
     = H1-блок корпуса, html-блоки пунктов — белая конвертация генератора с
     экранированием; v-html ТОЛЬКО для этих сгенерированных полей — контент
     корпуса доверенный, пользовательского ввода в секции нет).
     Оглавление — 26 пунктов ПО КОРПУСУ (toc мокапа из 29 пунктов —
     иллюстрация, proposal «Сверка»); переход по клику — клиентский,
     без перезагрузки; активный toc-item подсвечен.
     С24 (add-profile-readtracking, задача 2.4 — механика мокапа
     design/mocks/pdd-read-tracking.html, аппрув «Окей» 2026-12-08):
     прочитанные главы СВОЕГО аккаунта — GET /api/student/reads?kind=rule
     при монтировании чанка (= первое открытие секции); классы read/unread
     на пунктах toc (стили — в конце styles.css, язык того же мокапа:
     рамка+точка / приглушено+галочка); открытие главы — POST
     /api/student/reads {kind:'rule', item_id} (item_id — идентификатор
     главы из toc, String(chapter.id); идемпотентно). -->
<template>
  <div class="prav-wrap" data-test="pdd-prav-wrap">
    <div class="toc" data-test="pdd-toc">
      <button v-for="c in chapters" :key="c.id" type="button" class="toc-item"
              :class="{ on: c.id === activeId, unread: !chapterRead(c.id), read: chapterRead(c.id) }"
              :data-test="'pdd-toc-item-' + c.id"
              @click="openChapter(c.id)">{{ c.title }}</button>
    </div>
    <article class="chapter" data-test="pdd-chapter">
      <div class="kicker">Глава {{ activeChapter.id }}</div>
      <h2>{{ activeChapter.title }}</h2>
      <div class="chapter-body" v-html="activeHtml" data-test="pdd-chapter-body"></div>
    </article>
  </div>
</template>

<script>
// Данные всей книги (~90 КБ gzip) в одном чанке — одноцелевая lazy-загрузка
// допустима (design «Решение 5»); переходы по toc — клиентский стейт.
// С24 (2.4): wiring прочитанности — общий клиент сессии shared/api.js
// (чанк shared, ADR-008): api (X-Session-Token из sessionStorage) + toLogin.
import pravilaData from '../pdd-data/pdd-pravila.json';
import { api, toLogin } from '../../../shared/api.js';

export default {
  name: 'PddRules',
  data() {
    return {
      chapters: pravilaData,
      activeId: pravilaData.length ? pravilaData[0].id : 1,
      // С24 (2.4): прочитанные главы СВОЕГО аккаунта — item_id (строки) из
      // GET /api/student/reads?kind=rule; пусто, пока ответ не пришел —
      // все пункты toc «непрочитано» (зелёная точка/рамка)
      readIds: [],
    };
  },
  mounted() {
    // С24 (2.4): список прочитанного — при первом открытии секции (чанк
    // монтируется по visited-флагу App.vue, NFR-26)
    this.loadReads();
  },
  computed: {
    activeChapter() {
      return this.chapters.find(function (c) { return c.id === this.activeId; }, this) || this.chapters[0];
    },
    activeHtml() {
      return this.activeChapter.html.join('\n');
    },
  },
  methods: {
    // --- С24 (2.4): прочитанность глав (FR-P4/FR-P6) ---
    // GET /api/student/reads?kind=rule — id прочитанных СВОЕГО аккаунта;
    // 401/403/!ok → toLogin (FR-7, механика StudentSidebar/PddSigns).
    loadReads() {
      api('/api/student/reads?kind=rule', {}, function (res) {
        if (res.status === 401 || res.status === 403 || !res.data || !res.data.ok) { toLogin(); return; }
        this.readIds = res.data.items || [];
      }.bind(this));
    },
    // item_id — строки (backend item_id: str; id главы из toc приводится)
    chapterRead(id) {
      return this.readIds.indexOf(String(id)) !== -1;
    },
    // отметка при открытии главы: POST идемпотентен (INSERT OR IGNORE).
    // Оптимистичный класс с откатом, если сервер не сохранил.
    markRead(id) {
      if (this.chapterRead(id)) return;
      this.readIds.push(String(id));
      api('/api/student/reads', {
        method: 'POST',
        body: JSON.stringify({ kind: 'rule', item_id: String(id) }),
      }, function (res) {
        if (res.status === 401 || res.status === 403) { toLogin(); return; }
        if (!res.data || !res.data.ok) {
          var i = this.readIds.indexOf(String(id));
          if (i !== -1) this.readIds.splice(i, 1);
        }
      }.bind(this));
    },
    openChapter(id) {
      this.activeId = id;
      // С24 (2.4): открытие главы = глава прочитана (FR-P6)
      this.markRead(id);
    },
  },
};
</script>
