/* ==========================================================================
   昆虫蚂蚁  站点交互脚本
   - 原生 JavaScript，无框架、无依赖、无网络请求
   - 所有数据来自同源 data.js（构建时内联），file:// 下同样可用
   - 不写 Cookie、不做身份或行为追踪；主题切换仅作用于当前会话
   - 内容许可：CC BY 4.0
   ========================================================================== */
(function () {
  "use strict";

  var D = window.AP || {};
  var SITE = D.site || {};
  var DOMAIN = SITE.domain || "https://antplanet.com";
  var VERSION = SITE.version || "1.6.8";
  var NAME = SITE.name || "昆虫蚂蚁";
  var UPDATED = SITE.updated || "2026-12-20";
  var PAGE = document.body.getAttribute("data-page") || "index";
  var TITLE = document.body.getAttribute("data-title") || "";

  /* ---------------- 工具 ---------------- */
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }
  function toast(msg) {
    var t = $("#toast");
    if (!t) return;
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toast._t);
    toast._t = setTimeout(function () { t.classList.remove("show"); }, 2200);
  }
  function copy(text, okMsg) {
    function fallback() {
      var ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.position = "fixed";
      ta.style.top = "-1000px";
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand("copy"); toast(okMsg || "已复制到剪贴板"); }
      catch (e) { toast("复制失败，请手动选择文本"); }
      document.body.removeChild(ta);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast(okMsg || "已复制到剪贴板"); }, fallback);
    } else { fallback(); }
  }
  function today() {
    var d = new Date(), p = function (n) { return (n < 10 ? "0" : "") + n; };
    return d.getFullYear() + "-" + p(d.getMonth() + 1) + "-" + p(d.getDate());
  }
  function absUrl(u) {
    if (/^https?:\/\//.test(u)) return u;
    if (u.charAt(0) === "#") return DOMAIN + "/" + PAGE + ".html" + u;
    return DOMAIN + "/" + u.replace(/^\//, "");
  }

  /* ---------------- 主题 ---------------- */
  function initTheme() {
    var btn = $("#theme-btn");
    var apply = function (dark) {
      document.documentElement.setAttribute("data-theme", dark ? "dark" : "light");
      if (btn) {
        btn.setAttribute("aria-label", dark ? "切换到浅色模式" : "切换到深色模式");
        btn.title = dark ? "切换到浅色模式" : "切换到深色模式";
      }
    };
    var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    apply(prefersDark);
    if (btn) btn.addEventListener("click", function () {
      apply(document.documentElement.getAttribute("data-theme") !== "dark");
    });
  }

  /* ---------------- 移动导航 ---------------- */
  function initNav() {
    var t = $("#menu-toggle"), nav = $(".top-nav");
    if (t && nav) t.addEventListener("click", function () {
      nav.classList.toggle("open");
      t.setAttribute("aria-expanded", nav.classList.contains("open") ? "true" : "false");
    });
    // 点击导航链接后收起
    $$(".top-nav a").forEach(function (a) {
      a.addEventListener("click", function () { if (nav) nav.classList.remove("open"); });
    });
    // 点击外部关闭下拉
    document.addEventListener("click", function (e) {
      $$(".nav-group[open]").forEach(function (g) { if (!g.contains(e.target)) g.removeAttribute("open"); });
    });
  }

  /* ---------------- 引用格式 ---------------- */
  var FORMATS = ["bibtex", "apa", "gbt", "plain"];
  var FORMAT_LABEL = { bibtex: "BibTeX", apa: "APA", gbt: "GB/T 7714", plain: "纯文本" };

  function cite(fmt, title, url) {
    title = title || NAME;
    url = absUrl(url || (PAGE + ".html"));
    var y = UPDATED.slice(0, 4), d = today(), key = "antplanet.com_" +
      (url.split("#")[1] || PAGE).replace(/[^a-zA-Z0-9]/g, "_").toLowerCase();
    if (fmt === "bibtex") {
      return "@misc{" + key + ",\n" +
        "  author  = {" + NAME + "},\n" +
        "  title   = {" + title + " — " + NAME + "},\n" +
        "  year    = {" + y + "},\n" +
        "  url     = {" + url + "},\n" +
        "  urldate = {" + d + "},\n" +
        "  note    = {v" + VERSION + "; CC BY 4.0}\n}";
    }
    if (fmt === "apa") {
      return NAME + ". (" + y + "). " + title + " — " + NAME + ". " + url + " (访问 " + d + ", v" + VERSION + ")";
    }
    if (fmt === "gbt") {
      return NAME + ". " + title + ": " + NAME + "[EB/OL]. (" + UPDATED + ")[" + d + "]. " + url + ".";
    }
    return "来源：" + NAME + "《" + title + "》，" + url + "（v" + VERSION + "，访问 " + d + "，CC BY 4.0）";
  }

  function initCiteButtons() {
    var openMenu = null;
    function close() { if (openMenu) { openMenu.remove(); openMenu = null; } }

    $$("[data-ref]").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        var parts = btn.getAttribute("data-ref").split("|");
        var title = parts[0] || "", url = parts[1] || "";
        if (openMenu && openMenu._for === btn) { close(); return; }
        close();
        var m = document.createElement("div");
        m.className = "ref-menu";
        m._for = btn;
        m.innerHTML = FORMATS.map(function (f) {
          return '<button type="button" data-fmt="' + f + '">' + FORMAT_LABEL[f] + "</button>";
        }).join("") + '<button type="button" data-fmt="link">复制本条链接</button>';
        document.body.appendChild(m);
        var r = btn.getBoundingClientRect();
        var left = Math.min(r.left, window.innerWidth - 185);
        m.style.left = Math.max(8, left) + "px";
        m.style.top = (r.bottom + window.scrollY + 6) + "px";
        openMenu = m;
        $$("button", m).forEach(function (b) {
          b.addEventListener("click", function () {
            var f = b.getAttribute("data-fmt");
            copy(f === "link" ? absUrl(url) : cite(f, title, url),
              f === "link" ? "链接已复制" : FORMAT_LABEL[f] + " 引用已复制");
            close();
          });
        });
      });
    });
    document.addEventListener("click", close);
    document.addEventListener("keydown", function (e) { if (e.key === "Escape") close(); });
  }

  /* ---------------- 引用生成器（cite 页） ---------------- */
  function initCiteTool() {
    var form = $("#cite-tool");
    if (!form) return;
    var title = $("#cite-title"), url = $("#cite-url"), fmt = $("#cite-fmt"),
        out = $("#cite-out"), btn = $("#cite-copy");
    function render() {
      var t = (title && title.value.trim()) || (TITLE || NAME);
      var u = (url && url.value.trim()) || (PAGE + ".html");
      out.textContent = cite(fmt.value, t, u);
    }
    [title, url, fmt].forEach(function (el) { if (el) el.addEventListener("input", render); });
    if (fmt) fmt.addEventListener("change", render);
    if (btn) btn.addEventListener("click", function () { copy(out.textContent, "引用文本已复制"); });
    render();
  }

  /* ---------------- 本地全站搜索 ---------------- */
  function initSearch() {
    var open = $("#search-open"), ov = $("#search-overlay"), input = $("#search-input"),
        results = $("#search-results"), hint = $("#search-hint");
    if (!ov || !input) return;
    var index = D.search || [];
    var active = 0, items = [];

    function show() { ov.setAttribute("open", ""); input.value = ""; input.focus(); run(); }
    function hide() { ov.removeAttribute("open"); }
    if (open) open.addEventListener("click", show);
    $$("[data-search-open]").forEach(function (b) { b.addEventListener("click", show); });
    var closeBtn = $("#search-close");
    if (closeBtn) closeBtn.addEventListener("click", hide);
    ov.addEventListener("click", function (e) { if (e.target === ov) hide(); });
    document.addEventListener("keydown", function (e) {
      if ((e.key === "/" && !/input|textarea|select/i.test(document.activeElement.tagName)) ||
          ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k")) { e.preventDefault(); show(); }
      if (e.key === "Escape") hide();
      if (ov.hasAttribute("open") && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
        e.preventDefault();
        if (!items.length) return;
        active = (active + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
        paint();
      }
      if (ov.hasAttribute("open") && e.key === "Enter" && items[active]) {
        location.href = items[active].url;
      }
    });
    input.addEventListener("input", run);

    function run() {
      var q = input.value.trim().toLowerCase();
      var list;
      if (!q) {
        list = index.filter(function (x) { return x.kind === "页面"; }).slice(0, 12);
        if (hint) hint.textContent = "输入关键词搜索全站（按 / 或 Ctrl/⌘+K 打开，Esc 关闭）· 当前显示全部页面";
      } else {
        var words = q.split(/\s+/);
        list = index.filter(function (x) {
          var hay = (x.title + " " + x.text + " " + x.kind).toLowerCase();
          return words.every(function (w) { return hay.indexOf(w) !== -1; });
        }).slice(0, 40);
        if (hint) hint.textContent = "本地索引 · 共 " + list.length + " 条结果（数据全部离线，无任何网络请求）";
      }
      items = list; active = 0; paint();
    }
    function paint() {
      if (!items.length) {
        results.innerHTML = '<div class="search-empty">没有找到匹配条目，换个关键词试试。</div>';
        return;
      }
      results.innerHTML = items.map(function (x, i) {
        return '<a class="sr' + (i === active ? " active" : "") + '" href="' + esc(x.url) + '">' +
          '<span class="kind">' + esc(x.kind) + "</span>" +
          "<b>" + esc(x.title) + "</b><small>" + esc(x.text.slice(0, 92)) + "</small></a>";
      }).join("");
      $$(".sr", results).forEach(function (a, i) {
        a.addEventListener("mouseenter", function () { active = i; paint(); });
      });
    }
  }

  /* ---------------- 通用筛选（图鉴 / 术语 / FAQ） ---------------- */
  function initFilters() {
    var root = $("[data-filter]");
    if (!root) return;
    var kind = root.getAttribute("data-filter");
    var input = $("[data-filter-input]", root),
        chips = $$("[data-filter-chip]", root),
        count = $("[data-filter-count]", root),
        entries = $$("[data-entry]", root);
    var cat = "全部";

    function apply() {
      var q = (input && input.value || "").trim().toLowerCase();
      var n = 0;
      entries.forEach(function (el) {
        var hay = (el.getAttribute("data-hay") || el.textContent).toLowerCase();
        var c = el.getAttribute("data-cat") || "";
        var okQ = !q || hay.indexOf(q) !== -1;
        var okC = cat === "全部" || c === cat || c.indexOf(cat) !== -1;
        var show = okQ && okC;
        el.style.display = show ? "" : "none";
        if (show) n++;
      });
      if (count) count.textContent = "显示 " + n + " / " + entries.length + " 条";
    }
    if (input) input.addEventListener("input", apply);
    chips.forEach(function (c) {
      c.addEventListener("click", function () {
        cat = c.getAttribute("data-filter-chip");
        chips.forEach(function (x) { x.setAttribute("aria-pressed", x === c ? "true" : "false"); });
        apply();
      });
    });
    apply();
  }

  /* ---------------- 进度条 / 回到顶部 ---------------- */
  function initScroll() {
    var bar = $("#progress"), top = $("#totop");
    function onScroll() {
      var h = document.documentElement.scrollHeight - window.innerHeight;
      var p = h > 0 ? (window.scrollY / h) * 100 : 0;
      if (bar) bar.style.width = Math.min(100, p) + "%";
      if (top) top.style.display = window.scrollY > 600 ? "inline-flex" : "none";
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
    if (top) top.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });
  }

  /* ---------------- 锚点定位：展开目标 details ---------------- */
  function revealHash() {
    if (!location.hash || location.hash.length < 2) return;
    var id;
    try { id = decodeURIComponent(location.hash.slice(1)); }
    catch (e) { id = location.hash.slice(1); }
    var el = document.getElementById(id);
    if (!el) return;
    // FAQ 等条目用 <details> 折叠：打开锚点指向的条目及其祖先 details
    var node = el;
    while (node && node !== document.body) {
      if (node.tagName === "DETAILS") node.open = true;
      node = node.parentElement;
    }
    // 等内容展开后再定位，避免折叠时高度未定导致滚动偏差
    requestAnimationFrame(function () {
      try { el.scrollIntoView({ block: "start" }); }
      catch (e) { el.scrollIntoView(); }
    });
  }
  function initAnchor() {
    revealHash();
    window.addEventListener("hashchange", revealHash);
  }

  /* ---------------- 复制链接 / 复制文本便捷按钮 ---------------- */
  function initCopyLinks() {
    $$("[data-copy-link]").forEach(function (b) {
      b.addEventListener("click", function () {
        copy(absUrl(b.getAttribute("data-copy-link")), "链接已复制");
        b.classList.add("copied");
        var old = b.textContent; b.textContent = "✓ 已复制";
        setTimeout(function () { b.classList.remove("copied"); b.textContent = old; }, 1800);
      });
    });
    $$("[data-copy-text]").forEach(function (b) {
      b.addEventListener("click", function () {
        copy(b.getAttribute("data-copy-text"), b.getAttribute("data-copy-msg") || "已复制");
        b.classList.add("copied");
        var old = b.textContent; b.textContent = "✓ 已复制";
        setTimeout(function () { b.classList.remove("copied"); b.textContent = old; }, 1800);
      });
    });
  }

  /* ---------------- 离线缓存（仅 https / localhost 生效） ---------------- */
  function initSW() {
    if (!("serviceWorker" in navigator)) return;
    if (!/^https?:$/.test(location.protocol)) return;   // file:// 下跳过
    navigator.serviceWorker.register("sw.js").catch(function () { /* 静默降级，不影响离线静态浏览 */ });
  }

  /* ---------------- 初始化 ---------------- */
  function init() {
    initTheme(); initNav(); initCiteButtons(); initCiteTool();
    initSearch(); initFilters(); initScroll(); initCopyLinks(); initSW(); initAnchor();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
