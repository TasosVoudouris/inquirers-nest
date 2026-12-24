/* The Inquirer's Nest · small behaviours. Every block checks that its page needs it. */
(function () {
  "use strict";
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };

  /* Lamplight mode */
  var lamp = $(".lamp"), root = document.documentElement;
  function paintLamp() {
    var on = root.dataset.theme === "lamp";
    if (!lamp) return;
    lamp.textContent = on ? "☀" : "☾";
    lamp.setAttribute("aria-label", on ? "Switch to daylight reading mode" : "Switch to lamplight reading mode");
    var meta = $('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", on ? "#1b1d18" : "#f4eddf");
  }
  if (lamp) {
    paintLamp();
    lamp.addEventListener("click", function () {
      var on = root.dataset.theme !== "lamp";
      if (on) root.dataset.theme = "lamp"; else delete root.dataset.theme;
      try { localStorage.setItem("nest-theme", on ? "lamp" : "day"); } catch (e) {}
      paintLamp();
    });
  }

  /* Small-screen menu */
  var menu = $(".menu-toggle"), nav = $("#site-nav");
  if (menu && nav) menu.addEventListener("click", function () {
    var open = nav.classList.toggle("open");
    menu.setAttribute("aria-expanded", String(open));
  });

  /* One filter routine for the library, journal, atlas and search pages */
  function filter(opts) {
    var q = $(opts.input), sel = $(opts.select), items = $$(opts.items);
    if (!q || !items.length) return;
    var params = new URLSearchParams(location.search);
    if (params.get("q")) q.value = params.get("q");
    function norm(s) { return (s || "").toLocaleLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); }
    function run() {
      var words = norm(q.value).trim().split(/\s+/).filter(Boolean), kind = sel ? sel.value : "", n = 0;
      items.forEach(function (it) {
        var hay = norm(it.dataset.terms || it.textContent);
        var ok = (!kind || it.dataset[opts.key] === kind) && words.every(function (w) { return hay.indexOf(w) > -1; });
        it.hidden = !ok; if (ok) n++;
      });
      if (opts.groups) $$(opts.groups).forEach(function (g) { g.hidden = !g.querySelector(opts.items + ":not([hidden])"); });
      if (opts.after) opts.after(items);
      var c = $(opts.count); if (c) c.textContent = n + " " + (n === 1 ? opts.one : opts.many);
      var em = $(opts.empty); if (em) em.hidden = n !== 0;
    }
    q.addEventListener("input", run);
    if (sel) sel.addEventListener("change", run);
    run();
  }
  filter({ input: "#library-search", select: "#library-subject", items: ".shelf .book, .shelf .cave-book", key: "subject", groups: "[data-shelf]", count: "#library-count", empty: "#library-empty", one: "book", many: "books" });
  filter({ input: "#journal-search", select: "#journal-category", items: ".journal-item", key: "category", count: "#journal-count", empty: "#journal-empty", one: "entry", many: "entries" });
  filter({ input: "#discover-search", select: "#discover-kind", items: ".result[data-kind]", key: "kind", count: "#discover-count", empty: "#discover-empty", one: "result", many: "results" });
  filter({ input: "#lexicon-search", select: "#lexicon-field", items: ".lex-entry", key: "field", groups: "[data-letter]", count: "#lexicon-count", empty: "#lexicon-empty", one: "word", many: "words" });
  filter({ input: "#atlas-search", select: "#atlas-field", items: ".atlas-card", key: "field", count: "#atlas-count", empty: "#atlas-empty", one: "territory", many: "territories",
    after: function (cards) {
      var vis = {};
      cards.forEach(function (c) { if (!c.hidden) vis[c.dataset.topic] = true; });
      $$(".atlas-map .node").forEach(function (n) {
        var ok = !!vis[n.dataset.topic];
        n.classList.toggle("dim", !ok); n.setAttribute("tabindex", ok ? "0" : "-1");
      });
      $$(".atlas-map .edge").forEach(function (e) { e.classList.toggle("dim", !(vis[e.dataset.from] && vis[e.dataset.to])); });
    } });

  /* Latest CryptoCave articles: the build writes a snapshot; refresh it from the live catalog when it can be read */
  var cl = $("[data-cave-latest]");
  if (cl && window.fetch) {
    fetch(cl.dataset.catalog, { cache: "no-cache" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || d.version !== 1 || !d.articles || !d.articles.length) return;
      var titles = {}; (d.books || []).forEach(function (b) { titles[b.slug] = b.title; });
      var n = parseInt(cl.dataset.caveLatest, 10) || 3;
      var months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
      cl.textContent = "";
      d.articles.slice(0, n).forEach(function (a) {
        var li = document.createElement("li"), link = document.createElement("a"), meta = document.createElement("span");
        link.href = a.url; link.textContent = a.title;
        var p = (a.date || "").split("-");
        meta.textContent = (titles[a.book] || "") + (p.length === 3 ? " · " + parseInt(p[2], 10) + " " + months[parseInt(p[1], 10) - 1] + " " + p[0] : "");
        li.appendChild(link); li.appendChild(meta); cl.appendChild(li);
      });
    }).catch(function () { /* keep the snapshot */ });
  }

  /* Reading room: edition switcher and focus mode */
  var ed = $("#edition-select");
  if (ed) ed.addEventListener("change", function () { location.assign(ed.value); });
  function focusToggle(btn, cls) {
    if (!btn) return;
    btn.addEventListener("click", function () {
      var on = document.body.classList.toggle(cls);
      btn.setAttribute("aria-pressed", String(on));
      btn.textContent = on ? "Leave focus mode" : "Focus mode";
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && document.body.classList.contains(cls)) btn.click();
    });
  }
  focusToggle($("#focus-reader"), "reader-focus");
  focusToggle($("#journal-focus"), "journal-focus");
  var pr = $("#journal-print");
  if (pr) pr.addEventListener("click", function () { window.print(); });
})();
