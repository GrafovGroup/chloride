/*!
 * Heatmap + Session Replay tracker.
 * One-tag embed:
 *   <script async src="https://YOUR-HUB/hm.js?p=PROJECT_KEY"></script>
 * or
 *   <script async src="https://YOUR-HUB/hm.js" data-project="PROJECT_KEY"></script>
 *
 * Self-initializes, derives the collector base URL from its own <script src>,
 * and records behavior events. Sensitive input VALUES are never collected.
 * Disable per-element with data-hm-ignore / data-hm-mask.
 *
 * Session replay is recorded with rrweb (loaded lazily from the hub as
 * /hm-record.js) so dynamic UI — sticky menus, carousels, opening mobile
 * navs, class toggles — replays exactly as the user saw it. The legacy
 * static dom_snapshot is still captured once per page: it renders the
 * background under heatmap overlays.
 */
(function () {
  "use strict"
  if (window.__hmLoaded) return
  window.__hmLoaded = true

  // ── Bot / automation filter ──────────────────────────────────────────────
  // Headless scrapers were producing tens of thousands of junk sessions
  // (1-page, few-second, datacenter traffic). Refuse to record for automated
  // browsers: WebDriver-controlled (Playwright/Selenium/Puppeteer set
  // navigator.webdriver) or obvious bot UAs. Human traffic is unaffected.
  var botUa = navigator.userAgent || ""
  if (navigator.webdriver) return
  if (/HeadlessChrome|Lighthouse|PhantomJS|bot|crawler|spider|scrape/i.test(botUa)) return

  // ── Resolve own script + config ──────────────────────────────────────────
  var script = document.currentScript
  if (!script) {
    var scripts = document.getElementsByTagName("script")
    for (var i = scripts.length - 1; i >= 0; i--) {
      if (/\/hm\.js(\?|$)/.test(scripts[i].src)) { script = scripts[i]; break }
    }
  }
  if (!script) return

  var srcUrl
  try { srcUrl = new URL(script.src, location.href) } catch (e) { return }

  function attr(name) { return script.getAttribute(name) }
  var cfg = window.HeatmapTool || {}
  var projectId =
    srcUrl.searchParams.get("p") ||
    attr("data-project") ||
    cfg.projectId
  if (!projectId) return

  // Collector base = script URL with "/hm.js…" replaced by "/api/hm" (keeps basePath).
  var apiBase = srcUrl.href.replace(/\/hm\.js.*$/, "") + "/api/hm"

  var config = {
    sampleRate: num(srcUrl.searchParams.get("sample"), cfg.sampleRate, 1.0),
    recordMouse: bool(attr("data-mouse"), cfg.recordMouse, true),
    recordClicks: bool(attr("data-clicks"), cfg.recordClicks, true),
    recordScroll: bool(attr("data-scroll"), cfg.recordScroll, true),
    recordDom: bool(attr("data-dom"), cfg.recordDom, true),
    maskAllInputs: bool(attr("data-mask"), cfg.maskAllInputs, true)
  }

  function num(v, alt, def) { var n = v != null ? parseFloat(v) : alt; return isFinite(n) ? n : def }
  function bool(v, alt, def) {
    if (v != null) return v !== "false" && v !== "0"
    if (alt != null) return !!alt
    return def
  }

  // ── Identity ─────────────────────────────────────────────────────────────
  function rid(prefix) {
    var s = ""
    if (window.crypto && crypto.getRandomValues) {
      var a = new Uint8Array(12); crypto.getRandomValues(a)
      for (var i = 0; i < a.length; i++) s += (a[i] + 0x100).toString(16).slice(1)
    } else {
      s = Math.random().toString(36).slice(2) + Math.random().toString(36).slice(2)
    }
    return prefix + "_" + s
  }
  function store(area, key, gen) {
    try {
      var v = area.getItem(key)
      if (!v) { v = gen(); area.setItem(key, v) }
      return v
    } catch (e) { return gen() }
  }

  /**
   * The SHARED visitor id: `xp.js` (A/B + conversion tracking) reads and writes
   * this exact cookie — same name, same attributes (path=/, 1-year max-age,
   * SameSite=Lax) — so one browser carries ONE id across experiments and
   * heatmap sessions, and a test's arm can be joined to its session recordings
   * and its CRM leads.
   *
   * Until 08.11.2026 this script minted its own `hm_vid` in localStorage, so on
   * the .ca fleet no recorded session could ever be matched to an A/B arm:
   * cobbler.ca's running test had 1339 assigned visitors and zero linkable
   * sessions. Sessions recorded before the change keep the old id and stay
   * unlinkable; from here on they link. Keep these attributes in lockstep with
   * xp.js, which is where the other half of this cookie lives.
   */
  function readSharedVisitorId() {
    try {
      var m = document.cookie.match(/(?:^|;\s*)xp_vid=([^;]+)/)
      if (m) return decodeURIComponent(m[1])
      var id = "v-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 10)
      document.cookie = "xp_vid=" + id + "; path=/; max-age=" + 365 * 24 * 3600 + "; SameSite=Lax"
      return id
    } catch (e) {
      return rid("v")
    }
  }

  var visitorId = readSharedVisitorId()
  var sessionId = store(sessionStorage, "hm_sid", function () { return rid("s") })

  // Sampling decision is sticky per visitor so heatmaps stay consistent.
  var sampled = store(sessionStorage, "hm_sampled", function () {
    return Math.random() < config.sampleRate ? "1" : "0"
  })
  if (sampled !== "1") return

  // ── State ────────────────────────────────────────────────────────────────
  // Session-relative clock: persisted in sessionStorage so `t` stays monotonic
  // across page navigations / redirects within the same tab. Without this, each
  // page load would restart t at 0 and the multi-page replay timeline would
  // collide (and later-page DOM snapshots couldn't be ordered).
  var startTs = parseInt(
    store(sessionStorage, "hm_start", function () { return String(Date.now()) }),
    10,
  )
  if (!isFinite(startTs)) startTs = Date.now()
  var queue = []
  var serverConfig = config
  var lastMove = 0, lastScroll = 0, lastTouch = 0
  var FLUSH_MS = 3000, FLUSH_AT = 50

  function now() { return Date.now() - startTs }
  function docWidth() {
    var d = document.documentElement, b = document.body
    return Math.max(d.scrollWidth, d.offsetWidth, b ? b.scrollWidth : 0, b ? b.offsetWidth : 0)
  }
  function docHeight() {
    var d = document.documentElement, b = document.body
    return Math.max(d.scrollHeight, d.offsetHeight, b ? b.scrollHeight : 0, b ? b.offsetHeight : 0)
  }
  function push(ev) {
    ev.t = now()
    ev.path = location.pathname
    queue.push(ev)
    if (queue.length >= FLUSH_AT) flush(false)
  }

  // ── Transport ────────────────────────────────────────────────────────────
  function post(path, data, beacon) {
    var url = apiBase + path
    var body = JSON.stringify(data)
    if (beacon && navigator.sendBeacon) {
      try { navigator.sendBeacon(url, body); return } catch (e) {}
    }
    try {
      fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: body,
        keepalive: !!beacon,
        credentials: "omit"
      }).catch(function () {})
    } catch (e) {}
  }

  function flush(beacon) {
    if (!queue.length) return
    var batch = queue
    queue = []
    // `url` = where the visitor currently is; the collector uses it to keep the
    // session's exit_url fresh as the visitor navigates (SPA routes included).
    post(
      "/events/batch",
      { projectId: projectId, sessionId: sessionId, url: location.href, events: batch },
      beacon
    )
  }

  // ── Selector / target ────────────────────────────────────────────────────
  function cssPath(el) {
    if (!el || el.nodeType !== 1) return ""
    if (el.id) return "#" + cssEscape(el.id)
    var parts = []
    var node = el, depth = 0
    while (node && node.nodeType === 1 && depth < 5 && node.tagName !== "HTML") {
      var sel = node.tagName.toLowerCase()
      if (node.classList && node.classList.length) {
        sel += "." + Array.prototype.slice.call(node.classList).slice(0, 2).map(cssEscape).join(".")
      }
      var parent = node.parentNode
      if (parent) {
        var sibs = parent.children, idx = 0, cnt = 0
        for (var i = 0; i < sibs.length; i++) {
          if (sibs[i].tagName === node.tagName) { cnt++; if (sibs[i] === node) idx = cnt }
        }
        if (cnt > 1) sel += ":nth-of-type(" + idx + ")"
      }
      parts.unshift(sel)
      if (node.id) { parts[0] = "#" + cssEscape(node.id); break }
      node = node.parentNode; depth++
    }
    return parts.join(" > ")
  }
  function cssEscape(s) { return String(s).replace(/[^a-zA-Z0-9_-]/g, "\\$&") }

  function targetOf(el) {
    if (!el || el.nodeType !== 1) return undefined
    var text = (el.textContent || "").trim().replace(/\s+/g, " ").slice(0, 100)
    return {
      tag: el.tagName.toLowerCase(),
      text: text || undefined,
      selector: cssPath(el),
      classes: el.classList ? Array.prototype.slice.call(el.classList).slice(0, 8) : undefined
    }
  }
  function isIgnored(el) {
    while (el && el.nodeType === 1) {
      if (el.hasAttribute && el.hasAttribute("data-hm-ignore")) return true
      el = el.parentNode
    }
    return false
  }

  // ── Listeners ────────────────────────────────────────────────────────────
  function onMove(e) {
    if (!serverConfig.recordMouse) return
    var ts = Date.now()
    if (ts - lastMove < 80) return
    lastMove = ts
    var sx = window.scrollX || window.pageXOffset || 0
    var sy = window.scrollY || window.pageYOffset || 0
    var pageX = e.clientX + sx, pageY = e.clientY + sy
    var dw = docWidth(), dh = docHeight()
    push({
      type: "pointer_move",
      x: e.clientX, y: e.clientY, pageX: pageX, pageY: pageY,
      scrollX: sx, scrollY: sy,
      xPercent: dw ? pageX / dw : 0, yPercent: dh ? pageY / dh : 0
    })
  }

  function onClick(e) {
    if (!serverConfig.recordClicks) return
    // On touch devices a tap also fires a synthetic `click` right after
    // `touchstart`; we already recorded the tap there, so skip to avoid
    // double-counting (also covers taps on non-interactive areas, which fire
    // no native click at all).
    if (Date.now() - lastTouch < 700) return
    var el = e.target
    var sx = window.scrollX || window.pageXOffset || 0
    var sy = window.scrollY || window.pageYOffset || 0
    var pageX = e.clientX + sx, pageY = e.clientY + sy
    var dw = docWidth(), dh = docHeight()
    push({
      type: "click",
      x: e.clientX, y: e.clientY, pageX: pageX, pageY: pageY,
      scrollX: sx, scrollY: sy,
      xPercent: dw ? pageX / dw : 0, yPercent: dh ? pageY / dh : 0,
      button: e.button,
      target: isIgnored(el) ? undefined : targetOf(el)
    })
  }

  // Touch devices (mobile/tablet) fire no `mousemove` and only fire `click` on
  // interactive elements — so without these handlers their heatmaps are empty.
  // We treat a tap as a click and a drag as pointer movement.
  function touchPoint(e) {
    return (e.touches && e.touches[0]) || (e.changedTouches && e.changedTouches[0]) || null
  }

  function recordTouchMove(t) {
    if (!serverConfig.recordMouse) return
    var ts = Date.now()
    if (ts - lastMove < 80) return
    lastMove = ts
    var sx = window.scrollX || window.pageXOffset || 0
    var sy = window.scrollY || window.pageYOffset || 0
    var pageX = t.clientX + sx, pageY = t.clientY + sy
    var dw = docWidth(), dh = docHeight()
    push({
      type: "pointer_move",
      x: t.clientX, y: t.clientY, pageX: pageX, pageY: pageY,
      scrollX: sx, scrollY: sy,
      xPercent: dw ? pageX / dw : 0, yPercent: dh ? pageY / dh : 0
    })
  }

  function onTouchStart(e) {
    lastTouch = Date.now()
    var t = touchPoint(e)
    if (!t) return
    if (serverConfig.recordClicks) {
      var el = e.target
      var sx = window.scrollX || window.pageXOffset || 0
      var sy = window.scrollY || window.pageYOffset || 0
      var pageX = t.clientX + sx, pageY = t.clientY + sy
      var dw = docWidth(), dh = docHeight()
      push({
        type: "click",
        x: t.clientX, y: t.clientY, pageX: pageX, pageY: pageY,
        scrollX: sx, scrollY: sy,
        xPercent: dw ? pageX / dw : 0, yPercent: dh ? pageY / dh : 0,
        button: 0,
        target: isIgnored(el) ? undefined : targetOf(el)
      })
    }
    recordTouchMove(t)
  }

  function onTouchMove(e) {
    lastTouch = Date.now()
    var t = touchPoint(e)
    if (t) recordTouchMove(t)
  }

  function onScroll(e) {
    if (!serverConfig.recordScroll) return
    var ts = Date.now()
    if (ts - lastScroll < 150) return
    lastScroll = ts
    var t = e && e.target
    // Element scroller: some layouts (e.g. snow.ca) never scroll the window —
    // the page lives in an inner overflow container (or the <body> element is
    // the scroll root), so window.scrollY stays 0 and scroll depth read 0.00.
    // The capture-phase document listener sees those scrolls too; compute the
    // depth from the scrolling element itself. Only a viewport-filling,
    // vertically scrollable element counts as "the page" — small widgets
    // (dropdowns, code blocks, carousels, chat panes) are ignored.
    if (t && t.nodeType === 1) {
      var evh = t.clientHeight, edh = t.scrollHeight
      if (edh <= evh) return // not vertically scrollable (e.g. horizontal carousel)
      if (evh < (window.innerHeight || 0) * 0.6) return // small inner widget
      var esy = t.scrollTop
      push({
        type: "scroll",
        scrollX: t.scrollLeft || 0, scrollY: esy,
        viewportHeight: evh, documentHeight: edh,
        scrollPercent: Math.min(1, esy / Math.max(1, edh - evh))
      })
      return
    }
    // Document/window scroll — the normal case, semantics unchanged.
    var sy = window.scrollY || window.pageYOffset || 0
    var vh = window.innerHeight, dh = docHeight()
    var denom = Math.max(1, dh - vh)
    push({
      type: "scroll",
      scrollX: window.scrollX || window.pageXOffset || 0, scrollY: sy,
      viewportHeight: vh, documentHeight: dh,
      scrollPercent: Math.min(1, (sy) / denom)
    })
  }

  var resizeTimer = null
  function onResize() {
    if (resizeTimer) clearTimeout(resizeTimer)
    resizeTimer = setTimeout(function () {
      push({ type: "resize", viewportWidth: window.innerWidth, viewportHeight: window.innerHeight })
    }, 200)
  }

  function fieldName(el) {
    if (!el) return undefined
    if (el.type === "password") return "password"
    return el.getAttribute && (el.getAttribute("name") || el.getAttribute("id") || el.type) || el.tagName.toLowerCase()
  }
  function isFormField(el) {
    return el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT")
  }
  // Value capture is OFF unless the project disables masking. Passwords and
  // data-hm-mask / data-hm-ignore fields are never captured.
  function canCaptureValue(el) {
    if (serverConfig.maskAllInputs) return false
    if (!el) return false
    var t = (el.getAttribute && (el.getAttribute("type") || "")).toLowerCase()
    if (t === "password") return false
    if (el.hasAttribute && el.hasAttribute("data-hm-mask")) return false
    return !isIgnored(el)
  }
  function fieldValue(el) {
    if (!el) return ""
    if (el.type === "checkbox" || el.type === "radio") return el.checked ? "on" : ""
    return (el.value != null ? String(el.value) : "").slice(0, 2000)
  }
  var inputTimer = null, pendingInput = null
  function flushInput() {
    if (inputTimer) { clearTimeout(inputTimer); inputTimer = null }
    if (pendingInput) {
      push({
        type: "input_interaction", action: "input",
        field: pendingInput.field, target: { selector: pendingInput.selector },
        value: pendingInput.value
      })
      pendingInput = null
    }
  }
  function onInput(e) {
    var el = e.target
    if (!isFormField(el) || !canCaptureValue(el)) return
    pendingInput = { field: fieldName(el), selector: cssPath(el), value: fieldValue(el) }
    if (inputTimer) clearTimeout(inputTimer)
    inputTimer = setTimeout(flushInput, 350)
  }
  function onFocusIn(e) {
    if (!isFormField(e.target) || isIgnored(e.target)) return
    push({ type: "input_interaction", field: fieldName(e.target), action: "focus" })
  }
  function onFocusOut(e) {
    if (!isFormField(e.target) || isIgnored(e.target)) return
    flushInput()
    push({ type: "input_interaction", field: fieldName(e.target), action: "blur" })
  }
  function onChange(e) {
    if (!isFormField(e.target) || isIgnored(e.target)) return
    flushInput()
    var ev = { type: "input_interaction", field: fieldName(e.target), action: "change" }
    if (canCaptureValue(e.target)) {
      ev.target = { selector: cssPath(e.target) }
      ev.value = fieldValue(e.target)
    }
    push(ev)
  }

  // ── Text selection (masking-gated) ───────────────────────────────────────
  var selTimer = null, selActive = false
  function onSelectionChange() {
    if (serverConfig.maskAllInputs) return
    if (selTimer) clearTimeout(selTimer)
    selTimer = setTimeout(captureSelection, 300)
  }
  function captureSelection() {
    var sel = window.getSelection && window.getSelection()
    if (!sel || sel.isCollapsed || sel.rangeCount === 0) {
      if (selActive) { selActive = false; push({ type: "selection", rects: [], value: "" }) }
      return
    }
    var anchor = sel.anchorNode
    var anchorEl = anchor && (anchor.nodeType === 1 ? anchor : anchor.parentNode)
    if (anchorEl && isIgnored(anchorEl)) return
    var sx = window.scrollX || window.pageXOffset || 0
    var sy = window.scrollY || window.pageYOffset || 0
    var list = sel.getRangeAt(0).getClientRects()
    var rects = []
    for (var i = 0; i < list.length && rects.length < 80; i++) {
      var r = list[i]
      if (r.width < 1 || r.height < 1) continue
      rects.push({ x: Math.round(r.left + sx), y: Math.round(r.top + sy), w: Math.round(r.width), h: Math.round(r.height) })
    }
    if (rects.length === 0) return
    selActive = true
    push({ type: "selection", rects: rects, value: String(sel.toString()).slice(0, 2000) })
  }

  function onError(e) {
    push({
      type: "js_error",
      message: (e && e.message ? String(e.message) : "error").slice(0, 500),
      source: e && e.filename ? String(e.filename).slice(0, 300) : undefined,
      line: e && e.lineno, column: e && e.colno
    })
  }
  function onRejection(e) {
    var r = e && e.reason
    push({ type: "js_error", message: ("Unhandled rejection: " + (r && r.message ? r.message : r)).slice(0, 500) })
  }

  // ── Session replay recording (rrweb) ─────────────────────────────────────
  // rrweb serializes the DOM once, then streams every mutation / interaction,
  // so the hub replays true dynamic state. Batches ship to /api/hm/rr/batch.
  var rrQueue = []
  var rrStarted = false
  function rrFlush(final) {
    if (!rrQueue.length) return
    var batch = rrQueue
    rrQueue = []
    var body
    try {
      body = JSON.stringify({
        projectId: projectId,
        sessionId: sessionId,
        t: Math.max(0, Math.round((batch[0].timestamp || Date.now()) - startTs)),
        events: batch
      })
    } catch (e) { return }
    var url = apiBase + "/rr/batch"
    // sendBeacon / fetch-keepalive bodies are capped (~64KB) — only use them
    // for small final batches; big payloads (full snapshots) go via plain fetch.
    var small = body.length < 50000
    if (final && small && navigator.sendBeacon) {
      try { if (navigator.sendBeacon(url, body)) return } catch (e) {}
    }
    try {
      fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: body,
        keepalive: !!(final && small),
        credentials: "omit"
      }).catch(function () {})
    } catch (e) {}
  }
  // Defence in depth for the paths rrweb's own masking does not cover.
  // A project that explicitly sets maskAllInputs:false has opted into
  // full-fidelity replay, so the scrub stands down there.
  var MASKED_ATTRS = ["value", "data-value"]
  function scrubNode(n) {
    if (!n || typeof n !== 'object') return
    if (n.attributes) {
      for (var m = 0; m < MASKED_ATTRS.length; m++) {
        var k = MASKED_ATTRS[m]
        if (typeof n.attributes[k] === 'string' && n.attributes[k]) {
          n.attributes[k] = n.attributes[k].replace(/[^\s]/g, '*')
        }
      }
    }
    var kids = n.childNodes
    if (kids && kids.length) { for (var i = 0; i < kids.length; i++) scrubNode(kids[i]) }
  }
  function scrubRrEvent(ev) {
    if (!serverConfig.maskAllInputs && serverConfig.maskAllInputs !== undefined) return ev
    try {
      // Full snapshots serialise the DOM as it currently stands.
      if (ev && ev.type === 2 && ev.data && ev.data.node) scrubNode(ev.data.node)
      // Input events carry the value in data.text.
      if (ev && ev.type === 3 && ev.data && ev.data.source === 5 && typeof ev.data.text === 'string') {
        ev.data.text = ev.data.text.replace(/[^\s]/g, '*')
      }
      // Attribute mutations: React controlled inputs write value= as an attribute.
      if (ev && ev.type === 3 && ev.data && ev.data.source === 0 && ev.data.attributes) {
        for (var i = 0; i < ev.data.attributes.length; i++) {
          var a = ev.data.attributes[i] && ev.data.attributes[i].attributes
          if (!a) continue
          for (var m2 = 0; m2 < MASKED_ATTRS.length; m2++) {
            var k2 = MASKED_ATTRS[m2]
            if (typeof a[k2] === 'string' && a[k2]) a[k2] = a[k2].replace(/[^\s]/g, '*')
          }
        }
      }
      if (ev && ev.type === 3 && ev.data && ev.data.source === 0 && ev.data.texts) {
        for (var j = 0; j < ev.data.texts.length; j++) {
          var t = ev.data.texts[j]
          if (t && typeof t.value === 'string' && /[\w.+-]+@[\w-]+\.[a-z]{2,}/i.test(t.value)) {
            t.value = t.value.replace(/[\w.+-]+@[\w-]+\.[a-z]{2,}/gi, '***@***')
          }
        }
      }
    } catch (e) {}
    return ev
  }
  function onRrEvent(ev) {
    rrQueue.push(scrubRrEvent(ev))
    // Full DOM snapshots (type 2) are heavy — ship immediately so an early
    // page unload can't drop them; the rest batches on the flush timer.
    if (ev.type === 2 || rrQueue.length >= 120) rrFlush(false)
  }
  function startRrweb() {
    if (rrStarted) return
    if (!serverConfig.recordDom) return
    if (!window.MutationObserver || !window.fetch || !window.JSON) return
    rrStarted = true
    var s = document.createElement("script")
    s.async = true
    s.src = srcUrl.href.replace(/\/hm\.js.*$/, "") + "/hm-record.js"
    s.onload = function () {
      var ns = window.rrwebRecord
      var record = ns && (typeof ns === "function" ? ns : ns.record)
      if (typeof record !== "function") return
      try {
        record({
          emit: onRrEvent,
          maskAllInputs: serverConfig.maskAllInputs !== false,
          // rrweb calls this to decide HOW to mask once maskAllInputs is on. It
          // used to return the raw text unless the field opted in via
          // [data-hm-mask], which meant masking was effectively OFF for every
          // ordinary field and each input event shipped what the visitor typed.
          // Always mask; the replay still shows that a field was filled.
          maskInputFn: function (text) {
            return String(text == null ? "" : text).replace(/[^\s]/g, "*")
          },
          blockSelector: "[data-hm-ignore]",
          sampling: { mousemove: 80, scroll: 150, media: 800, input: "last" },
          inlineStylesheet: true,
          collectFonts: false
        })
        setInterval(function () { rrFlush(false) }, FLUSH_MS)
      } catch (e) {}
    }
    ;(document.head || document.documentElement).appendChild(s)
  }

  // ── SPA route changes ────────────────────────────────────────────────────
  var lastSnapPath = location.pathname
  var snapTimer = null
  // Re-snapshot after a client-side navigation (Next.js <Link>, redirects) so
  // the replay can show the new page. Debounced + delayed to let the framework
  // render the new route first.
  function scheduleSnapshot() {
    if (!serverConfig.recordDom) return
    if (snapTimer) clearTimeout(snapTimer)
    snapTimer = setTimeout(function () {
      if (location.pathname === lastSnapPath) return
      lastSnapPath = location.pathname
      snapshot()
    }, 700)
  }
  function pageView() {
    push({ type: "page_view", url: location.href, title: document.title })
  }
  function onSpaNav() { pageView(); scheduleSnapshot() }
  (function () {
    var push_ = history.pushState, replace_ = history.replaceState
    history.pushState = function () { var r = push_.apply(this, arguments); onSpaNav(); return r }
    history.replaceState = function () { var r = replace_.apply(this, arguments); onSpaNav(); return r }
    window.addEventListener("popstate", onSpaNav)
  })()

  // ── Stylesheet capture ───────────────────────────────────────────────────
  // A snapshot used to keep <link> tags pointing at the site's hashed CSS
  // chunks. The next deploy renames them, the old file 404s, and every stored
  // snapshot renders as unstyled HTML. So the CSS is copied into the snapshot
  // at capture time, straight from the live CSSOM — which also captures rules
  // that CSS-in-JS libraries inserted without any text node.
  function cssTextOf(sheet, depth) {
    var rules
    try { rules = sheet.cssRules } catch (e) { return null } // cross-origin
    if (!rules) return null
    var out = ""
    for (var i = 0; i < rules.length; i++) {
      var r = rules[i]
      // @import owns a separate sheet; its own cssText is just the statement.
      if (r.styleSheet && depth < 4) {
        var nested = cssTextOf(r.styleSheet, depth + 1)
        out += nested == null ? r.cssText + "\n" : nested
      } else {
        out += r.cssText + "\n"
      }
    }
    return out
  }

  // Relative url() in a stylesheet resolves against the stylesheet, not the
  // document — once inlined, only absolute URLs still point at the right asset.
  function absolutizeCss(css, base) {
    if (!base) return css
    return css.replace(/url\((\s*['"]?)([^'")]*)(['"]?\s*)\)/g, function (m, q1, u, q2) {
      if (!u || /^(data:|blob:|https?:|\/\/|#)/i.test(u)) return m
      try { return "url(" + q1 + new URL(u, base).href + q2 + ")" } catch (e) { return m }
    })
  }

  // The heatmap renders the snapshot in an iframe as tall as the whole document,
  // so a live 100vh resolves to 10-20k px there instead of the visitor's ~900 px
  // — heroes swallow the page. Viewport-height units are therefore resolved to
  // pixels here, where the real viewport is still known. Width units are left
  // alone: the iframe is sized to the document width, so they already match.
  var VU_RE = /(^|[\s:,(\/*+\-])(\d*\.?\d+)(vh|svh|lvh|dvh|vmin|vmax)\b/gi
  function freezeUnits(css, vw, vh) {
    // A url() may contain something that reads like a unit — leave those alone.
    var parts = css.split(/(url\([^)]*\))/i)
    for (var i = 0; i < parts.length; i += 2) {
      parts[i] = parts[i].replace(VU_RE, function (m, pre, num, unit) {
        var u = unit.toLowerCase()
        var basis = u === "vmin" ? Math.min(vw, vh) : u === "vmax" ? Math.max(vw, vh) : vh
        return pre + Math.round(parseFloat(num) * basis) / 100 + "px"
      })
    }
    return parts.join("")
  }

  /** Serialise every reachable stylesheet and mark its owner node for the clone. */
  function collectSheets() {
    var out = []
    var sheets = document.styleSheets
    for (var i = 0; i < sheets.length; i++) {
      var sh = sheets[i]
      var node = sh.ownerNode
      if (!node || node.nodeType !== 1) continue
      var css = sh.disabled ? "" : cssTextOf(sh, 0)
      // Unreadable (cross-origin, e.g. Google Fonts) — keep the <link> as-is.
      if (css == null) continue
      if (css && sh.href) css = absolutizeCss(css, sh.href)
      node.setAttribute("data-hm-css", String(out.length))
      out.push({ css: css, media: node.getAttribute("media") || "" })
    }
    return out
  }

  /** Swap each marked <link>/<style> in the clone for its captured CSS. */
  function materializeSheets(clone, sheets, vw, vh) {
    var marked = clone.querySelectorAll("[data-hm-css]")
    for (var i = 0; i < marked.length; i++) {
      var el = marked[i]
      var entry = sheets[parseInt(el.getAttribute("data-hm-css"), 10)]
      if (!entry) continue
      var st = document.createElement("style")
      if (entry.media) st.setAttribute("media", entry.media)
      st.textContent = freezeUnits(entry.css, vw, vh)
      el.parentNode.replaceChild(st, el)
    }
  }

  function freezeInlineStyles(clone, vw, vh) {
    var els = clone.querySelectorAll("[style]")
    for (var i = 0; i < els.length; i++) {
      var s = els[i].getAttribute("style")
      if (s && /\d\s*(vh|svh|lvh|dvh|vmin|vmax)\b/i.test(s)) {
        els[i].setAttribute("style", freezeUnits(s, vw, vh))
      }
    }
  }

  // Scroll-reveal libraries (GSAP, framer-motion) park a block below its resting
  // place with an inline transform and animate it away. Snapshots run without
  // JS, so that parked state is what gets stored: headings translated 115% out
  // of an overflow:hidden mask (i.e. invisible), sections sitting 40px low.
  // Reset the transform on IN-FLOW elements only — out-of-flow ones use it for
  // centering (translate(-50%,-50%)) and for hiding drawers off-canvas.
  function unparkTransforms(clone) {
    var els = clone.querySelectorAll("[style]")
    for (var i = 0; i < els.length; i++) {
      var el = els[i]
      if (el.hasAttribute("data-hm-hide") || (el.closest && el.closest("[data-hm-hide]"))) continue
      var st = el.getAttribute("style") || ""
      if (!/(^|;)\s*(-webkit-)?(transform|translate|rotate|scale)\s*:/i.test(st)) continue
      if (!/static|relative/.test(el.getAttribute("data-hm-pos") || "")) continue
      el.setAttribute(
        "style",
        st.replace(/(^|;)\s*(-webkit-)?(transform|translate|rotate|scale)\s*:[^;]*/gi, "$1"),
      )
    }
  }

  // position:fixed resolves against the iframe viewport, which on the heatmap is
  // the whole document — sticky bars then land in the middle of the page. Pin
  // them where the visitor actually saw them instead.
  function pinFixed(clone) {
    var els = clone.querySelectorAll("[data-hm-fixed]")
    for (var i = 0; i < els.length; i++) {
      var el = els[i]
      var box = el.getAttribute("data-hm-fixed").split(",")
      el.setAttribute(
        "style",
        (el.getAttribute("style") || "") +
          ";position:absolute!important;top:" + box[0] + "px!important;left:" + box[1] +
          "px!important;right:auto!important;bottom:auto!important;width:" + box[2] + "px!important;",
      )
    }
  }

  // ── DOM snapshot (privacy-masked) ────────────────────────────────────────
  function snapshot() {
    if (!serverConfig.recordDom) return
    // A snapshot taken against localhost (the QA runner hitting a dev port)
    // carries <base href="http://localhost:PORT/">, so every asset in it is
    // mixed content once the hub renders it over https — an all-black backdrop.
    if (/^(localhost|127\.|0\.0\.0\.0|\[?::1)/i.test(location.hostname)) return
    try {
      // Mark currently-hidden overlays so the reveal CSS below does NOT force
      // them visible. Decision is computed-style based, not classname guessing:
      // an element hidden via visibility/opacity that is positioned OUT of flow
      // (fixed/absolute/sticky) is an overlay — dropdown, drawer, modal, mega
      // menu — and must stay hidden. Hidden IN-flow elements are scroll-reveal
      // content that the reveal CSS must show. (The old classname heuristic
      // missed unnamed Tailwind dropdowns → menus rendered stuck-open.)
      var hiddenOverlays = []
      try {
        var all = document.body ? document.body.getElementsByTagName("*") : []
        var maxScan = Math.min(all.length, 8000)
        for (var oi = 0; oi < maxScan; oi++) {
          var oel = all[oi]
          if (!oel || oel.nodeType !== 1) continue
          var otag = oel.tagName
          if (otag === "SCRIPT" || otag === "STYLE" || otag === "LINK" || otag === "NOSCRIPT") continue
          // Subtree of a marked overlay is already hidden as a whole.
          var op = oel.parentNode
          if (op && op.nodeType === 1 && op.closest && op.closest("[data-hm-hide]")) continue
          var ocs = window.getComputedStyle(oel)
          if (ocs.display === "none") continue // display is preserved in replay
          var oHidden =
            ocs.visibility === "hidden" ||
            ocs.visibility === "collapse" ||
            parseFloat(ocs.opacity || "1") < 0.1
          if (!oHidden) continue
          var opos = ocs.position
          if (opos === "fixed" || opos === "absolute" || opos === "sticky") {
            oel.setAttribute("data-hm-hide", "1")
            hiddenOverlays.push(oel)
          } else {
            // In flow and hidden → scroll-reveal content that must be shown.
            oel.setAttribute("data-hm-reveal", "1")
            hiddenOverlays.push(oel)
          }
        }
      } catch (e) {}

      // Second pass over the same elements: remember which ones are in flow (so
      // their parked transform can be reset) and where fixed bars are pinned.
      var tagged = []
      try {
        var els2 = document.body ? document.body.querySelectorAll("[style]") : []
        for (var ti = 0; ti < Math.min(els2.length, 4000); ti++) {
          var tel = els2[ti]
          var tcs = window.getComputedStyle(tel)
          tel.setAttribute("data-hm-pos", tcs.position)
          tagged.push(tel)
        }
        var fixedEls = document.body ? document.body.getElementsByTagName("*") : []
        for (var fi = 0; fi < Math.min(fixedEls.length, 8000); fi++) {
          var fel = fixedEls[fi]
          if (fel.hasAttribute("data-hm-hide")) continue
          if (window.getComputedStyle(fel).position !== "fixed") continue
          var fr = fel.getBoundingClientRect()
          if (!fr.width && !fr.height) continue
          fel.setAttribute(
            "data-hm-fixed",
            Math.round(fr.top + (window.pageYOffset || 0)) + "," +
              Math.round(fr.left + (window.pageXOffset || 0)) + "," +
              Math.round(fr.width),
          )
          tagged.push(fel)
        }
      } catch (e) {}

      var capW = window.innerWidth || docWidth()
      var capH = window.innerHeight || 800
      var sheets = collectSheets()

      var clone = document.documentElement.cloneNode(true)
      // Markers were only needed to be copied onto the clone — restore live DOM.
      for (var ri = 0; ri < hiddenOverlays.length; ri++) {
        hiddenOverlays[ri].removeAttribute("data-hm-hide")
        hiddenOverlays[ri].removeAttribute("data-hm-reveal")
      }
      var marks = document.querySelectorAll("[data-hm-css]")
      for (var mi = 0; mi < marks.length; mi++) marks[mi].removeAttribute("data-hm-css")
      for (var gi = 0; gi < tagged.length; gi++) {
        tagged[gi].removeAttribute("data-hm-pos")
        tagged[gi].removeAttribute("data-hm-fixed")
      }
      materializeSheets(clone, sheets, capW, capH)
      freezeInlineStyles(clone, capW, capH)
      unparkTransforms(clone)
      pinFixed(clone)
      var posMarks = clone.querySelectorAll("[data-hm-pos]")
      for (var pi = 0; pi < posMarks.length; pi++) posMarks[pi].removeAttribute("data-hm-pos")
      // Strip scripts — replay must not execute page JS.
      var scripts = clone.querySelectorAll("script")
      for (var i = 0; i < scripts.length; i++) scripts[i].parentNode.removeChild(scripts[i])
      // Mask form values + ignored blocks.
      maskClone(clone)
      // Ensure relative assets resolve during replay.
      var head = clone.querySelector("head")
      if (head && !head.querySelector("base")) {
        var base = document.createElement("base")
        base.setAttribute("href", location.origin + location.pathname.replace(/[^/]*$/, ""))
        head.insertBefore(base, head.firstChild)
      }
      // Replay/heatmap renders without page JS, so scroll-reveal sections (which
      // start at opacity:0 and are revealed by JS on scroll) would stay invisible
      // — leaving the page blank below the hero. Force content visible + freeze
      // animations. We intentionally don't touch transform/display so hidden
      // menus/modals stay hidden and layout is preserved.
      if (head) {
        var fix = document.createElement("style")
        fix.textContent =
          "*,*::before,*::after{animation:none!important;transition:none!important;}" +
          // Reveal ONLY what was actually hidden by a scroll-reveal (marked
          // above: in flow + invisible). A blanket opacity:1 used to burn
          // legitimate scrims and muted captions up to full opacity.
          "[data-hm-reveal],[data-hm-reveal] *" +
          "{opacity:1!important;visibility:visible!important;}" +
          "[data-hm-hide]{visibility:hidden!important;opacity:0!important;}" +
          // Viewport-height units are already resolved to pixels above, so the
          // page keeps its captured proportions inside a full-height iframe.
          "html,body{overflow:visible!important;height:auto!important;}"
        head.appendChild(fix)
      }
      var html = "<!DOCTYPE html>" + clone.outerHTML
      // The collector rejects batches over 2MB outright — a snapshot past this
      // would silently take every event in its batch down with it.
      if (html.length > 1800000) html = html.slice(0, 1800000)
      push({
        type: "dom_snapshot", url: location.href, html: html,
        viewportWidth: capW, viewportHeight: capH,
        documentWidth: docWidth(), documentHeight: docHeight()
      })
    } catch (e) {}
  }
  // Capturing inside start() froze client-rendered pages as a "Loading…" screen
  // and missed web fonts entirely. Wait for load + fonts, with a hard backstop.
  var snapDone = false
  function takeSnapshot() {
    if (snapDone) return
    snapDone = true
    snapshot()
    // Streaming SSR may not have swapped its Suspense fallbacks in yet.
    if (document.querySelector('template[id^="B:"]')) setTimeout(snapshot, 2500)
  }
  function snapshotWhenSettled() {
    function ready() {
      var run = function () { setTimeout(takeSnapshot, 400) }
      var f = document.fonts && document.fonts.ready
      if (f && f.then) f.then(run, run)
      else run()
    }
    if (document.readyState === "complete") ready()
    else window.addEventListener("load", ready)
    setTimeout(takeSnapshot, 8000) // never lose it to one hanging resource
  }

  function maskClone(root) {
    var ignored = root.querySelectorAll("[data-hm-ignore]")
    for (var i = 0; i < ignored.length; i++) ignored[i].innerHTML = "<!-- hidden -->"
    var fields = root.querySelectorAll("input, textarea")
    for (var j = 0; j < fields.length; j++) {
      var f = fields[j]
      var t = (f.getAttribute("type") || "").toLowerCase()
      if (t === "password" || serverConfig.maskAllInputs || f.hasAttribute("data-hm-mask")) {
        f.setAttribute("value", "")
        if (f.tagName === "TEXTAREA") f.textContent = ""
      }
    }
  }

  // ── Bootstrap ────────────────────────────────────────────────────────────
  function applyServerConfig(cfg) {
    if (!cfg) return
    for (var k in cfg) if (cfg.hasOwnProperty(k)) serverConfig[k] = cfg[k]
  }
  function start() {
    // Fetch the start response so per-project dashboard settings (e.g.
    // maskAllInputs) override local defaults before we capture sensitive data.
    try {
      fetch(apiBase + "/sessions/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "omit",
        body: JSON.stringify({
          projectId: projectId,
          sessionId: sessionId,
          visitorId: visitorId,
          url: location.href,
          path: location.pathname,
          referrer: document.referrer || undefined,
          userAgent: navigator.userAgent,
          viewportWidth: window.innerWidth,
          viewportHeight: window.innerHeight,
          documentWidth: docWidth(),
          documentHeight: docHeight(),
          startedAt: startTs
        })
      })
        .then(function (r) { return r.ok ? r.json() : null })
        .then(function (d) {
          if (d && d.accepted) applyServerConfig(d.config)
          startRrweb()
        })
        .catch(function () { startRrweb() })
    } catch (e) {}
    // Config fetch may hang — don't let it hold up the replay recording.
    setTimeout(startRrweb, 2500)

    snapshotWhenSettled()
    pageView()

    document.addEventListener("mousemove", onMove, { passive: true })
    document.addEventListener("touchstart", onTouchStart, { passive: true, capture: true })
    document.addEventListener("touchmove", onTouchMove, { passive: true })
    document.addEventListener("click", onClick, { passive: true, capture: true })
    // capture:true so scrolls of inner containers (which don't bubble) are
    // seen too; a plain window listener misses them entirely.
    document.addEventListener("scroll", onScroll, { passive: true, capture: true })
    window.addEventListener("resize", onResize, { passive: true })
    document.addEventListener("focusin", onFocusIn, { passive: true })
    document.addEventListener("focusout", onFocusOut, { passive: true })
    document.addEventListener("input", onInput, { passive: true, capture: true })
    document.addEventListener("change", onChange, { passive: true, capture: true })
    document.addEventListener("selectionchange", onSelectionChange, { passive: true })
    window.addEventListener("error", onError)
    window.addEventListener("unhandledrejection", onRejection)

    setInterval(function () { flush(false) }, FLUSH_MS)

    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "hidden") { flush(true); rrFlush(true) }
    })
    window.addEventListener("pagehide", end)
    window.addEventListener("beforeunload", end)
  }

  var ended = false
  function end() {
    if (ended) return
    ended = true
    flush(true)
    rrFlush(true)
    post(
      "/sessions/end",
      { projectId: projectId, sessionId: sessionId, endedAt: Date.now(), url: location.href },
      true
    )
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start)
  } else {
    start()
  }
})()
