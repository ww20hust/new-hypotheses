/* New Hypotheses from Everyday Unpadded Research — interactions (no dependencies) */
(function () {
  'use strict';
  var doc = document.documentElement;

  /* ---------- dark plate tooltip ---------- */
  var tip = null;
  function ensureTip() {
    if (!tip) { tip = document.createElement('div'); tip.className = 'plate-tip'; tip.setAttribute('role', 'tooltip'); document.body.appendChild(tip); }
    return tip;
  }
  function showTip(el, x, y) {
    var t = ensureTip();
    var title = el.getAttribute('data-title') || el.getAttribute('aria-label') || '';
    var st = el.getAttribute('data-sub') || '';
    t.innerHTML = '';
    var s = document.createElement('span'); s.className = 't-seq'; s.textContent = st; t.appendChild(s);
    t.appendChild(document.createTextNode(title));
    t.classList.add('show');
    var r = t.getBoundingClientRect();
    var left = Math.min(window.innerWidth - r.width - 12, Math.max(12, x - r.width / 2));
    var top = y - r.height - 14; if (top < 8) top = y + 18;
    t.style.left = left + 'px'; t.style.top = top + 'px';
  }
  function hideTip() { if (tip) tip.classList.remove('show'); }
  document.querySelectorAll('.band').forEach(function (b) {
    b.addEventListener('mouseenter', function (e) { showTip(b, e.clientX, e.clientY); });
    b.addEventListener('mousemove', function (e) { showTip(b, e.clientX, e.clientY); });
    b.addEventListener('mouseleave', hideTip);
    b.addEventListener('focus', function () { var r = b.getBoundingClientRect(); showTip(b, r.left + r.width / 2, r.top); });
    b.addEventListener('blur', hideTip);
  });
  window.addEventListener('scroll', hideTip, { passive: true });

  /* ---------- catalog: filter + search + sort + paginate ---------- */
  var grid = document.getElementById('cat-grid');
  if (grid) {
    var rows = Array.prototype.slice.call(grid.querySelectorAll('.hrow'));
    var state = { field: 'all', chapter: 'all', approach: 'all', difficulty: 'all', bridge: 'all', q: '', sort: 'default', page: 1 };
    var PER = 48;
    var qEl = document.getElementById('cat-q');
    var countEl = document.getElementById('cat-count');
    var pagerEl = document.getElementById('cat-pager');
    var emptyEl = document.getElementById('cat-empty');
    var params = new URLSearchParams(location.search);
    var norm = function (s) { return (s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); };
    rows.forEach(function (r) {
      r._field = r.getAttribute('data-field'); r._chap = r.getAttribute('data-chapter'); r._app = r.getAttribute('data-approach');
      r._diff = r.getAttribute('data-diff'); r._bridge = r.getAttribute('data-bridge'); r._seq = +r.getAttribute('data-seq');
      r._text = norm(r.getAttribute('data-text') || '');
      r._title = norm(r.getAttribute('data-title') || '');
    });
    function apply() {
      var q = state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
      var shown = [];
      rows.forEach(function (r) {
        var ok = (state.field === 'all' || r._field === state.field) && (state.chapter === 'all' || r._chap === state.chapter) &&
                 (state.approach === 'all' || r._app === state.approach) && (state.difficulty === 'all' || r._diff === state.difficulty) &&
                 (state.bridge === 'all' || (state.bridge === 'yes' ? r._bridge === '1' : r._bridge === '0'));
        if (ok && q.length) { for (var i = 0; i < q.length; i++) { if (r._text.indexOf(q[i]) === -1) { ok = false; break; } } }
        if (ok) shown.push(r);
        r.classList.add('is-hidden');
      });
      if (state.sort !== 'default') {
        shown.sort(function (a, b) {
          if (state.sort === 'title') return a._title < b._title ? -1 : a._title > b._title ? 1 : 0;
          if (state.sort === 'diff') { var o = { low: 0, medium: 1, high: 2 }; return (o[a._diff] - o[b._diff]) || (a._seq - b._seq); }
          if (state.sort === 'diffdesc') { var o2 = { low: 0, medium: 1, high: 2 }; return (o2[b._diff] - o2[a._diff]) || (a._seq - b._seq); }
          if (state.sort === 'approach') return (a._app < b._app ? -1 : a._app > b._app ? 1 : a._seq - b._seq);
          return a._seq - b._seq;
        });
      }
      var n = shown.length; var pages = Math.max(1, Math.ceil(n / PER));
      if (state.page > pages) state.page = pages; if (state.page < 1) state.page = 1;
      var start = (state.page - 1) * PER, end = Math.min(n, start + PER);
      var frag = document.createDocumentFragment();
      for (var k = 0; k < shown.length; k++) {
        var r = shown[k];
        if (k >= start && k < end) { r.classList.remove('is-hidden'); frag.appendChild(r); }
      }
      grid.appendChild(frag);
      if (countEl) countEl.textContent = n.toLocaleString() + ' of ' + rows.length.toLocaleString() + ' hypotheses';
      if (emptyEl) emptyEl.hidden = n !== 0;
      syncURL();
      if (pagerEl) {
        pagerEl.innerHTML = '';
        if (n > PER) {
          var mk = function (label, page, dis, cur) { var b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.disabled = !!dis; if (cur) b.setAttribute('aria-current', 'page'); b.addEventListener('click', function () { state.page = page; apply(); window.scrollTo({ top: Math.max(0, grid.getBoundingClientRect().top + window.scrollY - 140), behavior: 'smooth' }); }); pagerEl.appendChild(b); };
          mk('← Prev', state.page - 1, state.page <= 1);
          var lab = document.createElement('span'); lab.textContent = 'Page ' + state.page + ' of ' + pages; pagerEl.appendChild(lab);
          mk('Next →', state.page + 1, state.page >= pages);
        }
      }
    }
    var chSel = document.getElementById('cat-chapter');
    function chapterField(slug) {
      if (!chSel || !slug || slug === 'all') return null;
      var o = chSel.querySelector('option[value="' + slug + '"]');
      return o ? (o.getAttribute('data-field') || null) : null;
    }
    function syncURL() {
      if (!window.history || !history.replaceState) return;
      var u = new URLSearchParams();
      if (state.field !== 'all') u.set('field', state.field);
      if (state.chapter !== 'all') u.set('chapter', state.chapter);
      if (state.approach !== 'all') u.set('approach', state.approach);
      if (state.difficulty !== 'all') u.set('difficulty', state.difficulty);
      if (state.bridge !== 'all') u.set('bridge', state.bridge);
      if (state.q.trim()) u.set('q', state.q.trim());
      if (state.sort !== 'default') u.set('sort', state.sort);
      var qs = u.toString(); history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
    }
    function setChip(group, val) {
      val = val || 'all';
      if (group === 'field' && val !== 'all' && state.chapter !== 'all') {
        var cf = chapterField(state.chapter);
        if (cf && cf !== val) { state.chapter = 'all'; if (chSel) chSel.value = 'all'; }
      }
      if (group === 'chapter' && val !== 'all' && chSel) {
        var f = chapterField(val);
        if (f) { state.field = f; document.querySelectorAll('[data-filter="field"]').forEach(function (c) { c.setAttribute('aria-pressed', c.getAttribute('data-val') === f ? 'true' : 'false'); }); }
      }
      document.querySelectorAll('[data-filter="' + group + '"]').forEach(function (c) { c.setAttribute('aria-pressed', c.getAttribute('data-val') === val ? 'true' : 'false'); });
      if (group === 'chapter' && chSel && chSel.value !== val) chSel.value = chSel.options.length && chSel.querySelector('option[value="' + val + '"]') ? val : 'all';
      state[group] = val; state.page = 1; apply();
    }
    document.querySelectorAll('[data-filter]').forEach(function (c) {
      c.addEventListener('click', function () { setChip(c.getAttribute('data-filter'), c.getAttribute('data-val')); });
    });
    if (qEl) {
      var timer = null;
      qEl.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(function () { state.q = qEl.value; state.page = 1; apply(); }, 120); });
    }
    if (chSel) chSel.addEventListener('change', function () { setChip('chapter', chSel.value); });
    var sortEl = document.getElementById('cat-sort');
    if (sortEl) sortEl.addEventListener('change', function () { state.sort = sortEl.value; state.page = 1; apply(); });
    var ft = document.getElementById('filter-toggle');
    if (ft) ft.addEventListener('click', function () { var f = document.getElementById('filters'); var o = f.classList.toggle('open'); ft.setAttribute('aria-expanded', o ? 'true' : 'false'); });
    /* initial state from URL */
    if (params.get('field')) state.field = params.get('field');
    if (params.get('chapter')) state.chapter = params.get('chapter');
    if (params.get('approach')) state.approach = params.get('approach');
    if (params.get('difficulty')) state.difficulty = params.get('difficulty');
    if (params.get('bridge')) state.bridge = params.get('bridge');
    if (params.get('q')) { state.q = params.get('q'); if (qEl) qEl.value = state.q; }
    if (location.hash === '#cat-q' && qEl) { try { qEl.focus({ preventScroll: false }); } catch (e) { qEl.focus(); } }
    if (params.get('sort')) { state.sort = params.get('sort'); if (sortEl) sortEl.value = state.sort; }
    if (state.chapter !== 'all' && chSel) { var cf0 = chapterField(state.chapter); if (cf0 && params.get('field') && params.get('field') !== cf0) state.field = 'all'; }
    ['field', 'chapter', 'approach', 'difficulty', 'bridge'].forEach(function (g) { setChip(g, state[g] || 'all'); });
    document.addEventListener('keydown', function (e) {
      if (e.key === '/' && qEl && document.activeElement !== qEl && !/input|textarea|select/i.test(document.activeElement.tagName)) { e.preventDefault(); qEl.focus(); qEl.select(); }
    });
    apply();
  }

  /* ---------- detail: rail scroll-spy + open evidence ---------- */
  var railLinks = Array.prototype.slice.call(document.querySelectorAll('.rail a[href^="#"]'));
  if ('IntersectionObserver' in window && railLinks.length) {
    var map = {};
    railLinks.forEach(function (a) { var t = document.getElementById(a.getAttribute('href').slice(1)); if (t) map[t.id] = a; });
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { railLinks.forEach(function (a) { a.classList.remove('active'); }); var a = map[en.target.id]; if (a) a.classList.add('active'); } });
    }, { rootMargin: '-90px 0px -70% 0px', threshold: 0 });
    Object.keys(map).forEach(function (id) { obs.observe(document.getElementById(id)); });
  }
  document.addEventListener('click', function (ev) {
    var a = ev.target.closest ? ev.target.closest('a.cite') : null;
    if (!a) return;
    var id = a.getAttribute('data-ref'); var el = document.getElementById(id);
    if (!el) return;
    ev.preventDefault();
    var d = el.closest('details'); if (d) d.open = true;
    el.scrollIntoView({ block: 'center', behavior: 'smooth' });
    el.classList.remove('flash'); void el.offsetWidth; el.classList.add('flash');
    clearTimeout(el._ft); el._ft = setTimeout(function () { el.classList.remove('flash'); }, 2400);
    history.replaceState(null, '', '#' + id);
  });
})();
