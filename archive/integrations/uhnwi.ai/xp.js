/*!
 * xp.js — Website A/B + CTR experiment snippet (sites-hub Part 3).
 *
 * Embed ONE line in each site's <head>, render-blocking (no async/defer) so it
 * runs before the body paints:
 *
 *   <script src="https://app.wtf.ca/xp.js" data-site="cobbler"></script>
 *
 * It: assigns a sticky variant, applies the variant's DOM changes before paint
 * (anti-flicker: the page is briefly hidden, then revealed), and reports CTA
 * clicks, scroll depth, form-submit leads, time-on-page and bounces.
 *
 * data-site  (required) the site slug registered in the hub
 * data-hub   (optional) override the hub origin (default: wherever this script
 *            was loaded from, else app.wtf.ca)
 * data-page  (optional) override the page key (default: location.pathname)
 *
 * ?xp-off=1 (or window.__XP_OFF__ = true): the page exactly as the site serves
 * it — no assignment, no declared winner, no beacons. The proof shot that a
 * winner now lives in the code is taken this way.
 */
(function () {
  "use strict";
  var self = document.currentScript;
  var site = self && self.getAttribute("data-site");
  if (!site || !window.fetch) return;
  // Report back to whichever host served this script, so moving the snippet to a
  // new hub hostname needs no second edit here. app.anydomain.ca was hardcoded
  // and is being retired; a site still loading the old copy keeps working
  // because the fallback below is a host we intend to keep.
  var HUB =
    (self && self.getAttribute("data-hub")) || scriptOrigin() || "https://app.wtf.ca";
  function scriptOrigin() {
    try {
      return self && self.src ? new URL(self.src, location.href).origin : "";
    } catch (e) {
      return "";
    }
  }
  // Normalised like the hub stores it (normPath, below, is hoisted); a data-page key is used as given.
  var page = (self && self.getAttribute("data-page")) || normPath(location.pathname || "/");

  // ── PREVIEW MODE (hub /experiments dashboard) ─────────────────────────────
  // The hub embeds this page in iframes (?xp-preview=1, or a headless capture
  // sets window.__XP_PREVIEW__) to show variants side-by-side. In preview we
  // never assign, never record events, and kill every tracker beacon this page
  // hosts (xp/hm/funnel/visit) so previews can't pollute any stats. The changes
  // to apply arrive from the hub via postMessage (see preview() below).
  // A preview frame keeps preview mode when it navigates (a "Continue" or a
  // link inside the page drops ?xp-preview=1): the frame's window.name carries
  // it, and window.name is per frame and survives navigation. Without this the
  // next page ran as a real visit — assigned the viewer a live arm, showed it
  // instead of the frame's variant and counted them in the test (10.11.2026).
  var PREVIEW_NAME = "xp-preview";
  var IN_FRAME = true;
  try {
    IN_FRAME = window.top !== window.self;
  } catch (e) {}
  var PREVIEW =
    window.__XP_PREVIEW__ === true ||
    /[?&]xp-preview=1/.test(location.search) ||
    (IN_FRAME && window.name === PREVIEW_NAME);
  if (PREVIEW && IN_FRAME) {
    try {
      window.name = PREVIEW_NAME;
    } catch (e) {}
  }
  var XP_OFF = window.__XP_OFF__ === true || /[?&]xp-off=1/.test(location.search);
  if (PREVIEW) window.__XP_PREVIEW__ = true;
  if (PREVIEW || XP_OFF) {
    try {
      var BLOCK = /\/api\/(xp|hm|conv|visit)(\/|\b)/;
      var _fetch = window.fetch;
      window.fetch = function (u) {
        try {
          if (BLOCK.test(String(u && u.url ? u.url : u))) {
            return Promise.resolve(new Response(null, { status: 204 }));
          }
        } catch (e) {}
        return _fetch.apply(this, arguments);
      };
      if (navigator.sendBeacon) {
        var _sb = navigator.sendBeacon.bind(navigator);
        navigator.sendBeacon = function (u, d) {
          try {
            if (BLOCK.test(String(u))) return true;
          } catch (e) {}
          return _sb(u, d);
        };
      }
      var noindex = document.createElement("meta");
      noindex.name = "robots";
      noindex.content = "noindex";
      (document.head || document.documentElement).appendChild(noindex);
    } catch (e) {}
  }
  // Off: trackers are muted above; nothing is assigned, applied or recorded.
  if (XP_OFF && !PREVIEW) return;

  // ── first-party visitor id ────────────────────────────────────────────────
  // The `xp_vid` cookie is the SHARED visitor id: hm.js (heatmap/replay) reads
  // and writes this exact cookie — same name, same attributes (path=/, 1-year
  // max-age, SameSite=Lax) — so one browser carries ONE id across xp visits and
  // heatmap sessions. Keep these attributes in lockstep with hm.js.
  function existingVid() {
    var m = document.cookie.match(/(?:^|;\s*)xp_vid=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : null;
  }
  function ensureVid() {
    var v = existingVid();
    if (v) return v;
    var id = "v-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 10);
    document.cookie = "xp_vid=" + id + "; path=/; max-age=" + 365 * 24 * 3600 + "; SameSite=Lax";
    return id;
  }
  function dropVid() {
    document.cookie = "xp_vid=; path=/; max-age=0; SameSite=Lax";
  }
  // ── consent (opt-in sites) ────────────────────────────────────────────────
  // A site with an RGPD banner writes conv_consent=granted|denied once the
  // visitor answers. The hub says in the visit answer whether this site is
  // such a site; the mode is remembered for the session. Until "granted" on
  // an opt-in site nothing identifying happens here: no xp_vid cookie, no
  // experiment, no events — only the anonymous visit row.
  function consentState() {
    var m = document.cookie.match(/(?:^|;\s*)conv_consent=([^;]+)/);
    return m ? m[1] : "";
  }
  var consentMode = "";
  try {
    consentMode = sessionStorage.getItem("xp_consent") || "";
  } catch (e) {}
  // An "open" site (no RGPD banner) is remembered across sessions, so a returning
  // visitor's first page needs no visit round-trip before the experiment starts.
  // An opt-in site's mode stays session-only: nothing is kept before consent.
  var LONG_MS = 12 * 3600 * 1000;
  function longGet(key) {
    try {
      var v = localStorage.getItem(key);
      if (!v) return "";
      var i = v.indexOf("|");
      if (i < 0 || Date.now() - Number(v.slice(i + 1)) > LONG_MS) return "";
      return v.slice(0, i);
    } catch (e) {
      return "";
    }
  }
  function longSet(key, value) {
    try {
      localStorage.setItem(key, value + "|" + Date.now());
    } catch (e) {}
  }
  if (!consentMode && longGet("xp_consent_" + site) === "open") consentMode = "open";
  // Never created here before the gate below decides; an id set on an earlier visit is reused.
  var vid = existingVid();

  // ── visit beacon: one per browser session ─────────────────────────────────
  // Records the landing page + referrer in the hub's site_visits table, where
  // the source (ChatGPT / Google / Ads / Direct / …) is classified server-side.
  //
  // Two requests since 26.11.2026. On load an `engaged: false` probe: the hub
  // answers the site's consent mode and writes nothing. The visit itself
  // (`engaged: true`) goes after the first pointer move, tap, wheel or key —
  // crawlers and scrapers render pages but never touch them, and they were
  // most of the "visitors" (aviationprivee: ~1 300 a day against ~50 people).
  // Not `scroll`: a script scrolling for lazy images fires it too. The landing
  // page and referrer are kept for the session, so a visitor who first touches
  // page two is still recorded with the page they arrived on.
  var visitReady = Promise.resolve();
  function visitBody(engaged) {
    var landing = null;
    try {
      landing = JSON.parse(sessionStorage.getItem("xp_landing") || "null");
    } catch (e) {}
    return JSON.stringify({
      site: site,
      visitorId: existingVid(),
      page: (landing && landing.p) || (location.pathname + location.search) || "/",
      referrer: landing ? landing.r : document.referrer || "",
      engaged: engaged,
    });
  }
  function postVisit(engaged) {
    // fetch rather than sendBeacon: the answer carries the site's consent mode.
    return fetch(HUB + "/api/visit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: visitBody(engaged),
      keepalive: true,
    });
  }
  try {
    if (!PREVIEW && !sessionStorage.getItem("xp_landing")) {
      sessionStorage.setItem(
        "xp_landing",
        JSON.stringify({ p: (location.pathname + location.search) || "/", r: document.referrer || "" })
      );
    }
    if (!PREVIEW && !sessionStorage.getItem("xp_visited")) {
      var HUMAN_EVENTS = ["pointerdown", "pointermove", "touchstart", "wheel", "keydown"];
      var onHuman = function () {
        for (var i = 0; i < HUMAN_EVENTS.length; i++) {
          window.removeEventListener(HUMAN_EVENTS[i], onHuman, true);
        }
        try {
          if (sessionStorage.getItem("xp_visited")) return;
          sessionStorage.setItem("xp_visited", "1");
        } catch (e) {}
        postVisit(true).catch(function () {
          try {
            sessionStorage.removeItem("xp_visited");
          } catch (e) {}
        });
      };
      for (var hi = 0; hi < HUMAN_EVENTS.length; hi++) {
        window.addEventListener(HUMAN_EVENTS[hi], onHuman, { capture: true, passive: true });
      }
    }
    if (!PREVIEW && !sessionStorage.getItem("xp_probed")) {
      sessionStorage.setItem("xp_probed", "1");
      visitReady = postVisit(false)
        .then(function (r) {
          return r.json();
        })
        .then(function (d) {
          consentMode = d && d.consent === "required" ? "required" : "open";
          try {
            sessionStorage.setItem("xp_consent", consentMode);
          } catch (e) {}
          if (consentMode === "open") longSet("xp_consent_" + site, "open");
        })
        .catch(function () {
          // No answer: the site's consent mode is unknown. Fail closed — nothing
          // identifying until a later page learns the mode (the visit is retried
          // there) or the banner already says "granted".
          try {
            sessionStorage.removeItem("xp_probed");
          } catch (e) {}
        });
    }
  } catch (e) {}

  // If we already learned this page has no running experiment this session,
  // skip the anti-flicker hide entirely — the page paints instantly and we
  // still fire assign() below (async) for pageview tracking / late experiments.
  function noneKey(p) {
    return "xp_none_" + site + "_" + p;
  }
  var skipKey = noneKey(page);
  var knownNone = false;
  try {
    knownNone = sessionStorage.getItem(skipKey) === "1";
  } catch (e) {}
  // Across sessions too (12 h), where we may keep things: open sites, or after consent.
  if (!knownNone && longGet(skipKey) === "1") knownNone = true;
  function rememberNone(p) {
    var k = noneKey(p);
    try {
      sessionStorage.setItem(k, "1");
    } catch (e) {}
    if (consentMode === "open" || consentState() === "granted") longSet(k, "1");
  }

  // ── anti-flicker: hide <html> until changes applied (0.8 s failsafe) ───────
  // Short on purpose: if the hub is slow or down, the visitor must still see the
  // page almost at once — a late variant is better than a blank page.
  var revealed = false;
  function reveal() {
    if (revealed) return;
    revealed = true;
    document.documentElement.classList.remove("xp-pending");
  }
  var failsafe = null;
  // An opt-in site without a "granted" yet cannot run an experiment: no curtain.
  var consentBlocks = consentMode === "required" && consentState() !== "granted";
  if ((!knownNone && !consentBlocks) || PREVIEW) {
    var style = document.createElement("style");
    style.id = "xp-antiflicker";
    style.textContent = "html.xp-pending{opacity:0!important}";
    (document.head || document.documentElement).appendChild(style);
    document.documentElement.classList.add("xp-pending");
    failsafe = setTimeout(reveal, 800);
  }

  // ── adapter: what the shared engine below needs from this copy ───────────
  var XPA = {
    // Created only on the experiment path, i.e. after the consent gate below.
    vid: function () {
      vid = ensureVid();
      return vid;
    },
    rememberNone: function (p) {
      rememberNone(p);
    },
    // Extra parent origins the preview driver answers (besides HUB and its app./apex twin).
    origins: [],
  };

  /* XP-SHARED-BEGIN */
  // ── shared engine ─────────────────────────────────────────────────────────
  // Everything from XP-SHARED-BEGIN to XP-SHARED-END is byte-identical in
  // apps/hub/public/xp.js and apps/wtf/public/xp.js (xp-shared.test.ts compares
  // them). It reaches copy-specific state only through XPA (defined just above)
  // and the names both copies declare above it: self, site, HUB, page, PREVIEW,
  // reveal, failsafe.
  //
  // A variant change (packages/contracts/src/collector/variant-change.ts) is:
  //   no `op`      legacy edit of every element `selector` matches: text | html
  //                (innerHTML) | attr | style (inline);
  //   op "css"     a stylesheet of this experiment: ONE <style data-xp-css> at
  //                the end of <head> carries every css change;
  //   op "hide"    `selector{display:none!important}` in that stylesheet — no
  //                node is removed;
  //   op "insert"  a new <xp-block> owned by this script, placed `position`
  //                (before/after/prepend/append) relative to the first match of
  //                `selector`; `content` is its HTML, `clone` copies a static
  //                element of the page into it.
  // React-owned nodes are never moved or removed: order, hiding and layout are
  // CSS, new content is our own custom element. React's next commit therefore
  // never meets a node it does not expect (a moved node crashes it with
  // NotFoundError on insertBefore/removeChild), and a custom tag never counts
  // for div/section :nth-of-type, so the page's selectors keep their targets.

  var HYDRATE_WAIT_MS = 1500;
  var STRUCT_WAIT_MS = 3000;
  var PERSIST_MS = 6000;
  var REINSERT_CAP = 20;
  var STICKY_MS = 30 * 60 * 1000;
  var BLOCK_TAG = "xp-block";
  var FIXED_PAGE = !!(self && self.getAttribute("data-page"));
  var applyStartedAt = 0;
  var pendingApply = 0;
  // Bumped by every revert (route change, preview re-apply): timers, observers
  // and answers of an older route compare their captured token and stand down.
  var routeToken = 0;
  var applied = []; // legacy writes, for revert: {el, kind, name, before, prio, after, frag}
  var observers = [];
  var blocks = {}; // block id -> {placed, n, dead}
  var curCtr = null; // ctrSelector of what is applied now (CTR tagging of new blocks)
  var ctx = null; // { experimentId, variantKey, ctrSelector, structural }

  /** Byte-for-byte port of normalizePath (packages/domain-experiments/src/scope.ts). */
  function normPath(p) {
    var s = String(p == null ? "" : p).trim();
    if (!s) return "/";
    if (/^https?:\/\//i.test(s)) {
      try {
        s = new URL(s).pathname;
      } catch (e) {
        /* keep the raw string */
      }
    }
    s = s.split(/[?#]/)[0] || "";
    s = s.toLowerCase();
    if (s.charAt(0) !== "/") s = "/" + s;
    s = s.replace(/\/{2,}/g, "/");
    if (s.length > 1) s = s.replace(/\/+$/, "");
    return s || "/";
  }

  function q(sel) {
    try {
      return document.querySelector(sel);
    } catch (e) {
      return null;
    }
  }
  function connected(el) {
    return el.isConnected != null ? el.isConnected : document.documentElement.contains(el);
  }
  function removeAll(sel) {
    var list = document.querySelectorAll(sel);
    for (var i = 0; i < list.length; i++) {
      if (list[i].parentNode) list[i].parentNode.removeChild(list[i]);
    }
  }
  function anyOp(changes) {
    if (!changes) return false;
    for (var i = 0; i < changes.length; i++) {
      var op = changes[i] && changes[i].op;
      if (op === "css" || op === "hide" || op === "insert") return true;
    }
    return false;
  }

  // ── React hydration gate ──────────────────────────────────────────────────
  // React hydration walks the server-rendered DOM and compares it with what it
  // renders on the client. Rewriting a text node before that walk is exactly the
  // "text content does not match" case — React error #418 (industrial.film
  // logged it on every view of its hero test). React marks every node it has
  // hydrated with a `__reactFiber$…` own property, so a change waits for its
  // target to carry that mark. Plain-HTML sites never get one, nor do elements
  // React does not own (<title>), so HYDRATE_WAIT_MS caps the wait for legacy
  // edits and STRUCT_WAIT_MS for inserted blocks; past it we apply anyway.
  function isReactPage() {
    return !!(
      window.__next_f ||
      window.__NEXT_DATA__ ||
      document.getElementById("__next") ||
      document.querySelector("[data-reactroot]")
    );
  }
  function isHydrated(el) {
    try {
      var keys = Object.keys(el);
      for (var i = 0; i < keys.length; i++) {
        if (keys[i].indexOf("__reactFiber$") === 0) return true;
        // A root container is marked at createRoot, before hydration: it counts
        // as hydrated once its first child is.
        if (keys[i].indexOf("__reactContainer$") === 0) {
          return !!el.firstElementChild && isHydrated(el.firstElementChild);
        }
      }
    } catch (e) {}
    return false;
  }
  // The marks are set while React renders, before it commits, and a concurrent
  // hydration render can still be thrown away and restarted — it would then meet
  // our edit. So the root must also have COMMITTED its hydration: its current
  // state is no longer dehydrated (the same test React itself uses).
  function rootCommitted(el) {
    try {
      var f = null;
      var keys = Object.keys(el);
      for (var i = 0; i < keys.length; i++) {
        if (keys[i].indexOf("__reactFiber$") === 0) {
          f = el[keys[i]];
          break;
        }
      }
      if (!f) return true;
      for (var n = 0; f && f.tag !== 3 && n < 10000; n++) f = f["return"];
      var st = f && f.stateNode && f.stateNode.current && f.stateNode.current.memoizedState;
      return !(st && st.isDehydrated === true);
    } catch (e) {
      return true;
    }
  }
  function mayTouch(el) {
    if (Date.now() - applyStartedAt > HYDRATE_WAIT_MS) return true;
    if (!isReactPage()) return true;
    return isHydrated(el) && rootCommitted(el);
  }
  function reactRoot() {
    // App Router hydrates the whole document; Pages Router only #__next.
    if (window.__next_f) return document.documentElement;
    return (
      document.getElementById("__next") ||
      document.querySelector("[data-reactroot]") ||
      document.documentElement
    );
  }
  /** An insert lands in a node React hydrates only after React has hydrated it. */
  function mayInsert(anchor, pos) {
    if (Date.now() - applyStartedAt > STRUCT_WAIT_MS) return true;
    if (!isReactPage()) return true;
    var host = pos === "before" || pos === "after" ? anchor.parentNode : anchor;
    if (!host || !reactRoot().contains(host)) return true; // e.g. body append on a Pages Router site
    if (!isHydrated(anchor) || !rootCommitted(anchor)) return false;
    return host === anchor || isHydrated(host);
  }

  // ── legacy edits (text | html | attr | style), revertible ────────────────
  // Each write is recorded before it happens; a repeat is a no-op once the value
  // is ours (a MutationObserver re-applies below). text/html move the element's
  // original child nodes into a fragment instead of dropping them: React's
  // fibers point at THOSE nodes, so a revert puts the same nodes back (a string
  // restore would leave React holding detached nodes and the next update throws).
  function rec(el, kind, name) {
    for (var i = 0; i < applied.length; i++) {
      var r = applied[i];
      if (r.el === el && r.kind === kind && r.name === name) return r;
    }
    return null;
  }
  function takeChildren(el) {
    var frag = document.createDocumentFragment();
    while (el.firstChild) frag.appendChild(el.firstChild);
    return frag;
  }
  function writeContent(el, kind, value) {
    var cur = kind === "text" ? el.textContent : el.innerHTML;
    var r = rec(el, kind, "");
    if (cur === value || (r && cur === r.after)) return;
    if (!r) {
      r = { el: el, kind: kind, name: "", frag: null, after: null };
      applied.push(r);
    }
    // First write, or React re-rendered the element: keep what React holds now.
    r.frag = takeChildren(el);
    if (kind === "text") el.textContent = value;
    else el.innerHTML = value;
    r.after = kind === "text" ? el.textContent : el.innerHTML;
  }
  function writeAttr(el, name, value) {
    var cur = el.getAttribute(name);
    if (cur === value) return;
    var r = rec(el, "attr", name);
    if (!r) applied.push({ el: el, kind: "attr", name: name, before: cur, after: value });
    else r.before = cur;
    el.setAttribute(name, value);
  }
  var IMPORTANT = /\s*!\s*important\s*$/i;
  function kebab(k) {
    if (k.indexOf("--") === 0) return k;
    if (k === "cssFloat") return "float";
    return k.replace(/[A-Z]/g, function (m) {
      return "-" + m.toLowerCase();
    });
  }
  // setProperty, not el.style[key] = value: a value with !important is
  // silently dropped by the property setter. The browser normalises the value
  // (#fff → rgb(…)), so "already ours" compares with what it read back.
  function writeStyle(el, key, raw) {
    var name = kebab(key);
    var v = String(raw);
    var prio = IMPORTANT.test(v) ? "important" : "";
    if (prio) v = v.replace(IMPORTANT, "");
    var st = el.style;
    var curV = st.getPropertyValue(name);
    var curP = st.getPropertyPriority(name);
    var r = rec(el, "style", name);
    if (curP === prio && (curV === v || (r && curV === r.after))) return;
    if (!r) {
      r = { el: el, kind: "style", name: name, before: curV, prio: curP, after: null };
      applied.push(r);
    } else {
      r.before = curV;
      r.prio = curP;
    }
    st.setProperty(name, v, prio);
    r.after = st.getPropertyValue(name);
  }
  function applyOne(c, el) {
    var k;
    if (c.text != null) writeContent(el, "text", String(c.text));
    else if (c.html != null) writeContent(el, "html", String(c.html));
    if (c.attr) for (k in c.attr) if (Object.prototype.hasOwnProperty.call(c.attr, k)) writeAttr(el, k, String(c.attr[k]));
    if (c.style) for (k in c.style) if (Object.prototype.hasOwnProperty.call(c.style, k)) writeStyle(el, k, c.style[k]);
  }
  /** Restores a legacy write only where the element still holds the value we wrote. */
  function revertWrites() {
    for (var i = applied.length - 1; i >= 0; i--) {
      var r = applied[i];
      var el = r.el;
      try {
        if (!connected(el)) continue;
        if (r.kind === "text" || r.kind === "html") {
          var cur = r.kind === "text" ? el.textContent : el.innerHTML;
          if (cur !== r.after || !r.frag) continue;
          while (el.firstChild) el.removeChild(el.firstChild);
          el.appendChild(r.frag);
        } else if (r.kind === "attr") {
          if (el.getAttribute(r.name) !== r.after) continue;
          if (r.before == null) el.removeAttribute(r.name);
          else el.setAttribute(r.name, r.before);
        } else if (r.kind === "style") {
          if (el.style.getPropertyValue(r.name) !== r.after) continue;
          if (r.before) el.style.setProperty(r.name, r.before, r.prio || "");
          else el.style.removeProperty(r.name);
        }
      } catch (e) {}
    }
    applied = [];
  }

  // ── variant stylesheet (op css + op hide) ────────────────────────────────
  // Head <style> only: React never reconciles it, so it is applied the moment
  // the answer arrives, before reveal — a reorder or layout variant shows with
  // no flash. `scope` (winners only) prefixes every selector, see applyWinner.
  function splitTop(s) {
    var out = [];
    var depth = 0;
    var cur = "";
    for (var i = 0; i < s.length; i++) {
      var ch = s.charAt(i);
      if (ch === "(" || ch === "[") depth++;
      else if (ch === ")" || ch === "]") depth--;
      if (ch === "," && depth === 0) {
        out.push(cur);
        cur = "";
      } else cur += ch;
    }
    out.push(cur);
    return out;
  }
  function scopeSel(sel, scope) {
    var parts = splitTop(sel);
    var out = [];
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i].trim();
      if (p) out.push(scope + " " + p);
    }
    return out.join(",");
  }
  function matchBrace(s, open) {
    var d = 0;
    for (var k = open; k < s.length; k++) {
      var ch = s.charAt(k);
      if (ch === "{") d++;
      else if (ch === "}") {
        d--;
        if (!d) return k;
      }
    }
    return -1;
  }
  // A brace and comma scan: safe because the sanitizer emits canonical CSS (no
  // comments, no braces or commas inside values or strings).
  function scopeCss(css, scope) {
    var out = "";
    var i = 0;
    while (i < css.length) {
      var open = css.indexOf("{", i);
      if (open < 0) break;
      var close = matchBrace(css, open);
      if (close < 0) break;
      var prelude = css.slice(i, open).trim();
      var body = css.slice(open + 1, close);
      if (prelude.charAt(0) === "@") out += prelude + "{" + scopeCss(body, scope) + "}";
      else if (prelude) out += scopeSel(prelude, scope) + "{" + body + "}";
      i = close + 1;
    }
    return out;
  }
  function sheetText(changes, scope) {
    var parts = [BLOCK_TAG + "{display:block}"];
    var i;
    var c;
    for (i = 0; i < changes.length; i++) {
      c = changes[i];
      if (c && c.op === "css" && c.css) parts.push(scope ? scopeCss(String(c.css), scope) : String(c.css));
    }
    for (i = 0; i < changes.length; i++) {
      c = changes[i];
      if (c && c.op === "hide" && c.selector) {
        parts.push((scope ? scopeSel(c.selector, scope) : c.selector) + "{display:none!important}");
      }
    }
    return parts.join("\n");
  }
  function laterSheet(el) {
    for (var n = el.nextElementSibling; n; n = n.nextElementSibling) {
      if (n.tagName === "STYLE" && !n.hasAttribute("data-xp-css")) return true;
      if (n.tagName === "LINK" && /stylesheet/i.test(n.rel || "")) return true;
    }
    return false;
  }
  function ensureSheet(key, changes, scope) {
    var head = document.head || document.documentElement;
    var el = q('style[data-xp-css="' + key + '"]');
    var text = sheetText(changes, scope);
    if (!el) {
      el = document.createElement("style");
      el.setAttribute("data-xp-css", key);
    }
    if (el.textContent !== text) el.textContent = text;
    // Last in <head>, so a site sheet loaded later cannot win on equal specificity.
    if (el.parentNode !== head || laterSheet(el)) head.appendChild(el);
  }

  // ── inserted blocks (op insert) ──────────────────────────────────────────
  var BLOCK_DROP = "script,style,link,meta,base,iframe,object,embed,form,input,select,textarea,button,noscript,template," + BLOCK_TAG;
  var CLONE_DROP = "form,input,select,textarea,button,iframe,script,video";
  var BAD_URL = /^(javascript|data|vbscript):/i;
  function eachEl(root, fn) {
    if (root.nodeType === 1) fn(root);
    var all = root.querySelectorAll("*");
    for (var i = 0; i < all.length; i++) fn(all[i]);
  }
  function dropAll(root, sel) {
    var list = root.querySelectorAll(sel);
    for (var i = 0; i < list.length; i++) if (list[i].parentNode) list[i].parentNode.removeChild(list[i]);
  }
  // Defence in depth: the server sanitizer already allowlists block HTML.
  function scrub(root, dropIds) {
    eachEl(root, function (el) {
      for (var k = el.attributes.length - 1; k >= 0; k--) {
        var n = el.attributes[k].name;
        var v = el.attributes[k].value;
        if (/^on/i.test(n) || (dropIds && n === "id")) el.removeAttribute(n);
        else if (/^(href|src|xlink:href|action|formaction)$/i.test(n) && BAD_URL.test(v.replace(/[\s\u0000-\u001f]+/g, ""))) {
          el.removeAttribute(n);
        }
      }
    });
  }
  function parseInto(b, html) {
    var t = document.createElement("template");
    if ("content" in t) {
      // Parsed into an inert document: no <img onerror> fires before scrub.
      t.innerHTML = html;
      dropAll(t.content, BLOCK_DROP);
      scrub(t.content, false);
      b.appendChild(t.content);
    } else {
      b.innerHTML = html;
      dropAll(b, BLOCK_DROP);
      scrub(b, false);
    }
  }
  function childPath(root, el) {
    var path = [];
    for (var x = el; x && x !== root; x = x.parentNode) {
      var i = 0;
      for (var s = x.previousElementSibling; s; s = s.previousElementSibling) i++;
      path.unshift(i);
    }
    return path;
  }
  /** A static copy of a page element: no ids, no handlers, no form controls; CTR-tagged. */
  function cleanClone(src, ctrSel) {
    try {
      if (src.matches && src.matches(CLONE_DROP)) return null;
    } catch (e) {}
    var n = src.cloneNode(true);
    if (ctrSel) {
      try {
        if (src.matches && src.matches(ctrSel)) n.setAttribute("data-xp-ctr", "1");
        var hits = src.querySelectorAll(ctrSel);
        for (var i = 0; i < hits.length; i++) {
          var path = childPath(src, hits[i]);
          var y = n;
          for (var j = 0; y && j < path.length; j++) y = y.children[path[j]];
          if (y) y.setAttribute("data-xp-ctr", "1");
        }
      } catch (e) {}
    }
    dropAll(n, CLONE_DROP);
    scrub(n, true);
    return n;
  }
  // A link in a new block that goes where the experiment's CTA goes counts as the CTA.
  function tagSameHref(b, ctrSel) {
    if (!ctrSel) return;
    var t = q(ctrSel);
    var a = t && t.closest ? t.closest("a") : null;
    if (!a || !a.href) return;
    var links = b.querySelectorAll("a[href]");
    for (var i = 0; i < links.length; i++) if (links[i].href === a.href) links[i].setAttribute("data-xp-ctr", "1");
  }
  function buildBlock(c, id) {
    var b = document.createElement(BLOCK_TAG);
    b.setAttribute("data-xp-block", id);
    b.setAttribute("data-xp-b", c.block);
    if (c.content) parseInto(b, String(c.content));
    if (c.clone) {
      var src = q(c.clone);
      var cl = src && cleanClone(src, curCtr);
      if (cl) b.appendChild(cl);
    }
    tagSameHref(b, curCtr);
    return b;
  }
  // In place = right parent and right side of the anchor. Adjacency is not
  // required, so React appending siblings later causes no re-insert churn.
  function inPlace(b, anchor, pos) {
    if (pos === "prepend" || pos === "append") return b.parentNode === anchor;
    if (b.parentNode !== anchor.parentNode) return false;
    var rel = anchor.compareDocumentPosition(b);
    return pos === "before" ? !!(rel & 2) : !!(rel & 4);
  }
  function place(b, anchor, pos) {
    if (pos === "before") anchor.parentNode.insertBefore(b, anchor);
    else if (pos === "after") anchor.parentNode.insertBefore(b, anchor.nextSibling);
    else if (pos === "prepend") anchor.insertBefore(b, anchor.firstChild);
    else anchor.appendChild(b);
  }
  /** true = settled (placed, given up, or not waited for any more); false = still waiting. */
  function ensureBlock(c, key) {
    if (!c.block) return true;
    var pos = c.position === "before" || c.position === "prepend" || c.position === "append" ? c.position : "after";
    var id = key + "-" + c.block;
    var st = blocks[id] || (blocks[id] = { placed: false, n: 0, dead: false });
    if (st.dead) return true;
    var waiting = Date.now() - applyStartedAt <= STRUCT_WAIT_MS;
    var anchor = q(c.selector);
    if (!anchor || (pos !== "prepend" && pos !== "append" && !anchor.parentNode)) return !waiting;
    var b = q(BLOCK_TAG + '[data-xp-block="' + id + '"]');
    if (b && inPlace(b, anchor, pos)) return true;
    if (!b && c.clone && !q(c.clone) && waiting) return false;
    if (!mayInsert(anchor, pos)) return false;
    // A carousel or animation that re-renders the parent would wipe the block
    // forever: past the cap, report once and stop guarding it on this route.
    if (st.placed && ++st.n > REINSERT_CAP) {
      st.dead = true;
      send([{ type: "block_thrash", selector: id, page: page }]);
      return true;
    }
    if (!b) b = buildBlock(c, id);
    place(b, anchor, pos);
    st.placed = true;
    return true;
  }

  /**
   * Applies what it can; returns how many edits still wait (for React, or for an
   * insert's anchor). `structOnly`: the sheet and the blocks only (route guard).
   */
  function applyChanges(changes, key, scope, structOnly) {
    if (!changes) return 0;
    if (!applyStartedAt) applyStartedAt = Date.now();
    var pending = 0;
    if (anyOp(changes)) {
      try {
        ensureSheet(key, changes, scope);
      } catch (e) {}
    }
    for (var i = 0; i < changes.length; i++) {
      var c = changes[i];
      if (!c || !c.selector) continue;
      try {
        if (c.op) {
          // css/hide live in the sheet; an op this copy does not know is skipped.
          if (c.op === "insert" && !ensureBlock(c, key)) pending++;
          continue;
        }
        if (structOnly) continue;
        var els = document.querySelectorAll(c.selector);
        for (var j = 0; j < els.length; j++) {
          if (mayTouch(els[j])) applyOne(c, els[j]);
          else pending++;
        }
      } catch (e) {
        /* bad selector — skip */
      }
    }
    pendingApply = pending;
    return pending;
  }

  // Hydration itself often mutates nothing the MutationObserver below would see,
  // so held-back changes need their own retry. Terminates on its own: past the
  // wait caps everything is applied or given up and pending hits zero.
  function pump(fn, tok) {
    if (tok !== routeToken) return;
    if (fn() === 0) {
      reveal();
      return;
    }
    (window.requestAnimationFrame || setTimeout)(function () {
      pump(fn, tok);
    });
  }

  // Mutation records caused by our own nodes (block content, the sheet) are not
  // a reason to re-check; a removed node is (React may have wiped a block).
  function ours(n) {
    for (; n && n.nodeType; n = n.parentNode) {
      if (n.nodeType !== 1) continue;
      if (n.tagName === "XP-BLOCK") return true;
      if (n.tagName === "STYLE" && n.hasAttribute("data-xp-css")) return true;
    }
    return false;
  }
  function relevant(list) {
    for (var i = 0; i < list.length; i++) {
      var r = list[i];
      if (ours(r.target)) continue;
      if (r.type !== "childList") return true;
      if (r.removedNodes && r.removedNodes.length) return true;
      for (var j = 0; j < r.addedNodes.length; j++) if (!ours(r.addedNodes[j])) return true;
    }
    return false;
  }
  function watch(fn, opts) {
    if (typeof MutationObserver === "undefined") return null;
    var raf = false;
    var o = new MutationObserver(function (list) {
      if (raf || !relevant(list)) return;
      raf = true;
      (window.requestAnimationFrame || setTimeout)(function () {
        raf = false;
        fn();
      });
    });
    try {
      o.observe(document.documentElement, opts);
    } catch (e) {}
    observers.push(o);
    return o;
  }
  var FULL_WATCH = { subtree: true, childList: true, characterData: true, attributes: true };
  var GUARD_WATCH = { subtree: true, childList: true };

  // React/Next SSR sites re-render body content and reset <title> during
  // hydration, which reverts a plain pre-paint mutation. So after applying we
  // keep re-applying whenever the DOM changes for PERSIST_MS (long enough to
  // outlast hydration and initial Framer-Motion mounts). After it, a guard lives
  // for the route and keeps only the sheet and the blocks in place.
  // opts.forever: full re-apply with no end (preview). opts.marker: stop and
  // revert everything once that element exists (a winner now built in code).
  function persist(changes, key, scope, opts) {
    opts = opts || {};
    var tok = routeToken;
    var marker = opts.marker || null;
    function gone() {
      if (tok !== routeToken) return true;
      if (marker && q(marker)) {
        revertAll();
        return true;
      }
      return false;
    }
    function full() {
      return gone() ? 0 : applyChanges(changes, key, scope, false);
    }
    function guard() {
      if (!gone()) applyChanges(changes, key, scope, true);
    }
    pump(full, tok);
    var o = watch(full, FULL_WATCH);
    if (!opts.forever) {
      setTimeout(function () {
        if (o) o.disconnect();
        if (tok === routeToken && anyOp(changes)) watch(guard, GUARD_WATCH);
      }, PERSIST_MS);
    }
    if (document.readyState !== "complete") {
      window.addEventListener("load", function () {
        if (tok === routeToken) full();
      });
    }
  }

  /** Our own nodes out, legacy writes back, observers off; everything older stands down. */
  function revertAll() {
    routeToken++;
    for (var i = 0; i < observers.length; i++) {
      try {
        observers[i].disconnect();
      } catch (e) {}
    }
    observers = [];
    try {
      removeAll("style[data-xp-css]");
      removeAll(BLOCK_TAG + "[data-xp-block]");
    } catch (e) {}
    revertWrites();
    blocks = {};
    pendingApply = 0;
    applyStartedAt = 0;
  }

  // ── winner serving after the hard-code ───────────────────────────────────
  // A completed/promoting winner (track:false) is applied to everyone until the
  // site's code carries it. The rebuilt markup says so with
  // data-xp-built="exp<id>-<key>" (xpBuiltMarker in contracts): the sheet is
  // scoped to pages without it (a browser without :has() drops the rules and
  // simply sees the page as built), and every other op is skipped — and what we
  // already applied reverted — the moment the marker exists.
  function applyWinner(d) {
    var changes = d.changes || [];
    var marker = '[data-xp-built="exp' + d.experimentId + "-" + d.variantKey + '"]';
    var key = "w" + d.experimentId;
    var scope = "html:not(:has(" + marker + "))";
    curCtr = null;
    if (anyOp(changes)) {
      try {
        ensureSheet(key, changes, scope);
      } catch (e) {}
    }
    var tok = routeToken;
    function go() {
      if (tok === routeToken) persist(changes, key, scope, { marker: marker });
    }
    if (document.readyState === "loading") {
      // The marker can be anywhere in the body: hold the DOM ops until it is parsed
      // (the curtain stays up meanwhile, the 0.8 s failsafe still applies).
      pendingApply++;
      document.addEventListener("DOMContentLoaded", function () {
        pendingApply = 0;
        go();
      });
    } else go();
  }

  // ── event reporting ───────────────────────────────────────────────────────
  function send(events) {
    if (!ctx || !events.length) return;
    var payload = JSON.stringify({
      experimentId: ctx.experimentId,
      visitorId: XPA.vid(),
      variantKey: ctx.variantKey,
      events: events,
    });
    try {
      if (navigator.sendBeacon) {
        navigator.sendBeacon(HUB + "/api/xp/event", new Blob([payload], { type: "application/json" }));
        return;
      }
    } catch (e) {}
    fetch(HUB + "/api/xp/event", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: payload,
      keepalive: true,
    }).catch(function () {});
  }

  var clicked = false;
  var maxScroll = 0;
  var maxScrollPx = 0;
  var startedAt = Date.now();
  var errCount = 0;
  var wired = false;

  // ── apply_miss: a variant selector that still matches nothing once the page
  // has settled (load + PERSIST_MS) means the site changed under the test. One
  // beacon per selector; the hub pauses a test whose misses pass 20%. Selectors
  // of our own blocks are not the page's; an insert's clone source is.
  function watchMisses(changes) {
    if (!changes || !changes.length) return;
    var tok = routeToken;
    function check() {
      if (tok !== routeToken) return;
      var seen = {};
      var misses = [];
      for (var i = 0; i < changes.length; i++) {
        var c = changes[i];
        if (!c) continue;
        var sels = [c.selector];
        if (c.op === "insert" && c.clone) sels.push(c.clone);
        for (var k = 0; k < sels.length; k++) {
          var sel = sels[k];
          if (!sel || seen[sel] || sel.indexOf(BLOCK_TAG) === 0) continue;
          seen[sel] = 1;
          var n = 0;
          try {
            n = document.querySelectorAll(sel).length;
          } catch (e) {
            n = 0;
          }
          if (n === 0) misses.push({ type: "apply_miss", selector: sel, page: page });
        }
      }
      send(misses);
    }
    function later() {
      setTimeout(check, PERSIST_MS);
    }
    if (document.readyState === "complete") later();
    else window.addEventListener("load", later);
  }

  // xp_error: React/DOM errors on a page view of a structural test (every arm,
  // control included, for a baseline). At most 3 per page view.
  var ERR_RE = /Minified React error #(418|423|425)|NotFoundError|insertBefore|removeChild/;
  function errText(err, msg) {
    try {
      if (err && typeof err === "object" && (err.name || err.message)) {
        return (err.name || "Error") + ": " + (err.message || "");
      }
    } catch (e) {}
    return String(msg || err || "");
  }
  function onError(text) {
    if (!ctx || !ctx.structural || errCount >= 3 || !ERR_RE.test(text)) return;
    errCount++;
    send([{ type: "xp_error", selector: text.slice(0, 200), page: page }]);
  }

  // On leave: scroll depth, time-on-page, and bounce if no interaction. A soft
  // navigation ("nav") is going deeper, never a bounce. Bounce is measured in
  // pixels so a shorter or longer arm is judged by the same yardstick.
  function flush(reason) {
    if (!ctx) return;
    var evts = [
      { type: "scroll", value: maxScroll, page: page },
      { type: "timeonpage", value: Date.now() - startedAt, page: page },
    ];
    if (reason !== "nav" && !clicked && maxScrollPx < 600 && Date.now() - startedAt < 15000) {
      evts.push({ type: "bounce", page: page });
    }
    send(evts);
  }

  // ── lead confirmation (owner 01.12.2026, В9): see the submit listener in wire().
  var leadPending = null;
  function leadConfirmed() {
    var p = leadPending;
    leadPending = null;
    if (!p || Date.now() > p.until) return;
    send([{ type: "lead", page: p.page }]);
  }
  // A beacon or an analytics call is not the form's post: this script's own, the hub's collectors, the usual tags.
  function isBeaconUrl(url) {
    try {
      var u = new URL(String(url), location.href);
      if (/\/api\/(xp|hm|conv|collect|track|events?|beacon)(\/|$)/.test(u.pathname)) return true;
      return /(^|\.)(google-analytics|googletagmanager|doubleclick|facebook|yandex|clarity|hotjar|sentry|plausible|segment)\./.test(u.hostname);
    } catch (e) {
      return true;
    }
  }
  var postsWatched = false;
  function watchPosts() {
    if (postsWatched) return;
    postsWatched = true;
    try {
      var origFetch = window.fetch;
      if (origFetch) {
        window.fetch = function (input, init) {
          var res = origFetch.apply(this, arguments);
          try {
            if (leadPending) {
              var m = (init && init.method) || (input && typeof input === "object" && input.method) || "GET";
              var url = typeof input === "string" ? input : input && input.url ? input.url : String(input);
              if (/^post$/i.test(m) && !isBeaconUrl(url)) {
                res.then(
                  function (r) {
                    if (r && r.ok) leadConfirmed();
                  },
                  function () {}
                );
              }
            }
          } catch (e) {}
          return res;
        };
      }
    } catch (e) {}
    try {
      var X = window.XMLHttpRequest && window.XMLHttpRequest.prototype;
      if (X && X.open && X.send) {
        var origOpen = X.open;
        var origSend = X.send;
        X.open = function (m, url) {
          this.__xpPost = /^post$/i.test(String(m)) && !isBeaconUrl(url);
          return origOpen.apply(this, arguments);
        };
        X.send = function () {
          var xhr = this;
          if (xhr.__xpPost && leadPending) {
            xhr.addEventListener("loadend", function () {
              if (xhr.status >= 200 && xhr.status < 300) leadConfirmed();
            });
          }
          return origSend.apply(this, arguments);
        };
      }
    } catch (e) {}
  }

  // Wired once; every listener reads the current ctx and page.
  function wire() {
    if (wired) return;
    wired = true;
    // CTA click (delegated). Match the experiment's ctrSelector if set; a cloned
    // CTA or a same-destination link in a new block carries data-xp-ctr.
    document.addEventListener(
      "click",
      function (e) {
        if (!ctx) return;
        var sel = ctx.ctrSelector;
        var t = e.target;
        var hit = null;
        if (!t || !t.closest) return;
        if (sel) {
          try {
            hit = t.closest(sel) || t.closest("[data-xp-ctr]");
          } catch (er) {
            hit = null;
          }
        } else {
          hit = t.closest("a,button");
        }
        if (hit) {
          clicked = true;
          send([{ type: "click", selector: sel || null, page: page }]);
        }
      },
      true
    );

    // Form submit → lead, only for a submission that went through (owner
    // 01.12.2026, В9). Until then any `submit` event sent `lead` — a GET form
    // that only navigates (cobbler's home card «Continue», a search box), a
    // submit the site's own validation stopped, a post the server refused —
    // and the event showed cobbler #57's wrong arm winning (A 206 / B 112
    // events against A 44 / B 86 leads in the CRM). Now:
    //  - a form submitted natively (default not prevented) is a lead only as a
    //    POST (or with data-xp-lead) — a native GET only navigates;
    //  - a form the page posts by script is a lead once a POST of the page
    //    (fetch or XHR, not a beacon) answers 2xx within 30 s of the submit.
    // The `lead` event stays a secondary column: the hub decides on CRM leads.
    document.addEventListener(
      "submit",
      function (e) {
        var f = e.target;
        if (!f || !f.getAttribute) return;
        var method = (f.getAttribute("method") || "get").toLowerCase();
        // Every form is watched: a scripted form (no method attribute, default prevented, posts by fetch/XHR) is the common case.
        leadPending = { until: Date.now() + 30000, page: page, form: f, nativeLead: method === "post" || f.hasAttribute("data-xp-lead") };
      },
      true
    );
    // Bubble phase on window: every handler of the page has run, so a prevented default means a scripted post.
    window.addEventListener("submit", function (e) {
      if (!leadPending || leadPending.form !== e.target) return;
      if (e.defaultPrevented) return; // scripted: a 2xx POST within 30 s confirms it
      // Native submit: a POST is the lead; a GET only navigates (cobbler's home card «Continue», a search box).
      if (leadPending.nativeLead) leadConfirmed();
      else leadPending = null;
    });
    watchPosts();

    // Scroll depth (max %, and max px for the bounce rule).
    window.addEventListener(
      "scroll",
      function () {
        var h = document.documentElement;
        var y = h.scrollTop || window.pageYOffset || 0;
        if (y > maxScrollPx) maxScrollPx = y;
        var denom = h.scrollHeight - h.clientHeight;
        if (denom > 0) {
          var pct = Math.round((y / denom) * 100);
          if (pct > maxScroll) maxScroll = Math.min(pct, 100);
        }
      },
      { passive: true }
    );

    window.addEventListener("pagehide", function () {
      flush("leave");
    });
    document.addEventListener("visibilitychange", function () {
      if (document.visibilityState === "hidden") flush("leave");
    });
    window.addEventListener("error", function (e) {
      onError(errText(e && e.error, e && e.message));
    });
    window.addEventListener("unhandledrejection", function (e) {
      onError(errText(e && e.reason, e && e.reason));
    });
  }
  function wireSoon() {
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wire);
    else wire();
  }

  // ── assign ────────────────────────────────────────────────────────────────
  function assign(p) {
    return fetch(HUB + "/api/xp/assign", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ site: site, page: p, visitorId: XPA.vid() }),
    }).then(function (r) {
      return r.json();
    });
  }
  // The last answer per route (30 min, this tab): a revisited route shows its
  // variant layout synchronously on the navigation, before the re-assign lands.
  function stickyKey(p) {
    return "xp:a:" + site + ":" + p;
  }
  function readSticky(p) {
    try {
      var v = JSON.parse(sessionStorage.getItem(stickyKey(p)) || "null");
      if (v && v.d && Date.now() - v.t < STICKY_MS) return v.d;
    } catch (e) {}
    return null;
  }
  function writeSticky(p, d) {
    try {
      sessionStorage.setItem(stickyKey(p), JSON.stringify({ d: d || { assigned: false }, t: Date.now() }));
    } catch (e) {}
  }
  function sameAnswer(a, b) {
    function sig(d) {
      return JSON.stringify([!!(d && d.assigned), d && d.track, d && d.experimentId, d && d.variantKey, d && d.changes]);
    }
    try {
      return sig(a) === sig(b);
    } catch (e) {
      return false;
    }
  }
  /** `shown`: the same answer is already on screen (sticky cache) — only adopt it. */
  function handleAnswer(d, shown) {
    if (d && d.assigned && d.track === false) {
      // Completed experiment with a declared winner: everyone gets the winning
      // changes, nothing is recorded.
      ctx = null;
      if (!shown) applyWinner(d);
    } else if (d && d.assigned) {
      ctx = {
        experimentId: d.experimentId,
        variantKey: d.variantKey,
        ctrSelector: d.ctrSelector || null,
        structural: d.structural === true || anyOp(d.changes),
      };
      curCtr = ctx.ctrSelector;
      if (!shown) persist(d.changes || [], String(d.experimentId), null, null); // apply now + keep through hydration
      watchMisses(d.changes);
      wireSoon();
    } else {
      // No running experiment here — remember it so future loads don't hide.
      ctx = null;
      XPA.rememberNone(page);
    }
  }
  function showCached(d) {
    if (!d || !d.assigned) return;
    if (d.track === false) {
      applyWinner(d);
      return;
    }
    curCtr = d.ctrSelector || null;
    persist(d.changes || [], String(d.experimentId), null, null);
  }

  // ── SPA navigation ────────────────────────────────────────────────────────
  // Next (and any SPA) changes the page with history.pushState: no new load, so
  // without this the first page's variant stayed on every later page and a page
  // reached by an in-site link was never tested (bacillusf /request: 0 visitors).
  var started = false;
  var shownFromCache = null;
  /** Synchronous part (inside pushState): retire the old route. True if the route changed. */
  function onRoute() {
    if (FIXED_PAGE) return false;
    var np = normPath(location.pathname);
    // Same path: a query/hash change, Next's hydration replaceState, scroll bookkeeping.
    if (np === page) return false;
    flush("nav");
    revertAll();
    page = np;
    ctx = null;
    curCtr = null;
    clicked = false;
    maxScroll = 0;
    maxScrollPx = 0;
    errCount = 0;
    startedAt = Date.now();
    shownFromCache = null;
    if (!started) return true; // before consent only `page` follows the route
    var d = readSticky(np);
    if (d) {
      shownFromCache = d;
      showCached(d);
    }
    return true;
  }
  function onRouteAssign(tok) {
    if (tok !== routeToken) return;
    var p = page;
    var cached = shownFromCache;
    // No curtain: a soft navigation must never blank the page.
    assign(p)
      .then(function (d) {
        if (tok !== routeToken) return; // the visitor moved on: a stale answer
        writeSticky(p, d);
        if (cached && sameAnswer(cached, d)) {
          handleAnswer(d, true);
          return;
        }
        if (cached) revertAll();
        handleAnswer(d, false);
      })
      .catch(function () {});
  }
  function routeChanged() {
    if (!onRoute() || !started) return;
    var tok = routeToken;
    setTimeout(function () {
      onRouteAssign(tok);
    }, 0);
  }
  function hookHistory(cb, flag) {
    if (window[flag]) return;
    window[flag] = true;
    var h = window.history;
    if (!h) return;
    ["pushState", "replaceState"].forEach(function (name) {
      var orig = h[name];
      if (typeof orig !== "function") return;
      h[name] = function () {
        var r = orig.apply(this, arguments);
        try {
          cb();
        } catch (e) {}
        return r;
      };
    });
    window.addEventListener("popstate", function () {
      try {
        cb();
      } catch (e) {}
    });
  }

  /** The experiment path: assign this page, apply, wire. Runs once (hub: after consent). */
  function start() {
    if (started) return;
    started = true;
    var tok = routeToken;
    var p = page;
    assign(p)
      .then(function (d) {
        if (tok !== routeToken) return; // already navigated: onRouteAssign handles the new page
        writeSticky(p, d);
        handleAnswer(d, false);
      })
      .catch(function () {})
      .then(function () {
        // Changes still waiting on hydration keep the anti-flicker curtain up:
        // pump() reveals the moment they land, and `failsafe` still uncovers the
        // page if hydration never arrives at all.
        if (pendingApply) return;
        if (failsafe) clearTimeout(failsafe);
        reveal();
      });
  }

  // ── preview driver (hub A/B dashboard) ────────────────────────────────────
  // Protocol (postMessage, origin-checked both ways against the hub origin):
  //   hub → page: {xp:'apply', changes, ctrSelector?}  revert what is applied,
  //                                       then apply these (kept through re-renders)
  //               {xp:'clear'}            revert everything
  //               {xp:'scrollTo', r}      scroll to ratio r (sync-scroll)
  //               {xp:'picker', on}       toggle the element picker (editor)
  //               {xp:'reload'}           reload the frame (change removed)
  //               {xp:'toChange', y?}     scroll to the first changed element (else to y)
  //   page → hub: {xp:'ready', site, page} on start/load and after an in-frame
  //                                       route change — the hub replies 'apply'
  //                                       on the experiment's page, else 'clear'
  //               {xp:'scroll', r}         user scrolled (for sync-scroll)
  //               {xp:'picked', selector, tag, text, html} picker click
  //               {xp:'changeAt', y}       where 'toChange' scrolled (null: no change here)
  // Headless capture and the rendered gate call window.__XP_APPLY__(changes, opts)
  // instead: the same applier as live visitors, resolved once everything landed.
  function preview() {
    // The dashboard may run on the hub's apex domain OR its app. subdomain
    // (uhnwi.ai ↔ app.uhnwi.ai) — accept both, and learn the actual parent
    // origin from the referrer / first valid message so replies target it.
    var allowed = {};
    var parentOrigin = null;
    try {
      var hu = new URL(HUB);
      allowed[hu.origin] = 1;
      var alt = hu.host.indexOf("app.") === 0 ? hu.host.slice(4) : "app." + hu.host;
      allowed[hu.protocol + "//" + alt] = 1;
      for (var oi = 0; oi < XPA.origins.length; oi++) allowed[XPA.origins[oi]] = 1;
      if (document.referrer) {
        var ro = new URL(document.referrer).origin;
        if (allowed[ro]) parentOrigin = ro;
      }
    } catch (e) {
      allowed[HUB] = 1;
    }
    function post(msg) {
      if (parentOrigin) {
        try {
          parent.postMessage(msg, parentOrigin);
        } catch (e) {}
        return;
      }
      // Parent origin unknown yet — offer to every allowed origin (the browser
      // only delivers to the one that matches).
      for (var o in allowed) {
        try {
          parent.postMessage(msg, o);
        } catch (e) {}
      }
    }
    // What this frame shows, for 'toChange' (the hub's «to the first difference»).
    var previewChanges = [];
    function previewApply(changes, ctrSel) {
      previewChanges = changes || [];
      revertAll();
      curCtr = ctrSel || null;
      persist(changes || [], "preview", null, { forever: true });
      reveal();
    }
    function firstChangeY() {
      var els = [];
      var i;
      for (i = 0; i < previewChanges.length; i++) {
        var c = previewChanges[i];
        if (!c || c.op === "hide") continue;
        var sel = c.op === "insert" && c.block ? BLOCK_TAG + '[data-xp-b="' + String(c.block).replace(/["\\]/g, "") + '"]' : c.selector;
        if (!sel) continue;
        try {
          var found = document.querySelectorAll(sel);
          for (var j = 0; j < found.length; j++) els.push(found[j]);
        } catch (e) {}
      }
      var best = null;
      for (i = 0; i < els.length; i++) {
        var wraps = false;
        for (var k = 0; k < els.length; k++) {
          if (els[k] !== els[i] && els[i].contains(els[k])) {
            wraps = true;
            break;
          }
        }
        if (wraps) continue;
        var r = els[i].getBoundingClientRect();
        if (!r.height) continue;
        var y = r.top + (window.pageYOffset || 0);
        if (best == null || y < best) best = y;
      }
      return best;
    }
    window.__XP_APPLY__ = function (changes, opts) {
      previewApply(changes, opts && opts.ctrSelector);
      var t0 = Date.now();
      return new Promise(function (resolve) {
        (function poll() {
          if (pendingApply === 0 || Date.now() - t0 > STRUCT_WAIT_MS + 500) {
            resolve({
              pending: pendingApply,
              blocks: document.querySelectorAll(BLOCK_TAG + "[data-xp-block]").length,
            });
          } else setTimeout(poll, 50);
        })();
      });
    };

    // Sync-scroll: report own scroll; obey scrollTo without echoing it back.
    var quietUntil = 0;
    window.addEventListener(
      "scroll",
      function () {
        if (Date.now() < quietUntil) return;
        var h = document.documentElement;
        var d = h.scrollHeight - h.clientHeight;
        post({ xp: "scroll", r: d > 0 ? (h.scrollTop || window.pageYOffset) / d : 0 });
      },
      { passive: true }
    );

    // ── element picker (visual variant editor) ──────────────────────────────
    var pickerOn = false;
    var hl = null;
    function highlight(el) {
      if (!hl) {
        hl = document.createElement("div");
        hl.style.cssText =
          "position:fixed;z-index:2147483646;pointer-events:none;border:2px solid #6366f1;background:rgba(99,102,241,.12);border-radius:3px";
        document.documentElement.appendChild(hl);
      }
      var r = el.getBoundingClientRect();
      hl.style.left = r.left - 2 + "px";
      hl.style.top = r.top - 2 + "px";
      hl.style.width = r.width + "px";
      hl.style.height = r.height + "px";
      hl.style.display = "block";
    }
    function cssEsc(s) {
      return window.CSS && CSS.escape ? CSS.escape(s) : s.replace(/([^a-zA-Z0-9_-])/g, "\\$1");
    }
    function unique(sel) {
      try {
        return document.querySelectorAll(sel).length === 1;
      } catch (e) {
        return false;
      }
    }
    /** Shortest reasonably-stable selector for an element. */
    function cssPath(el) {
      if (el.id) return "#" + cssEsc(el.id);
      var attrs = ["data-cta-id", "data-cta"];
      for (var i = 0; i < attrs.length; i++) {
        var v = el.getAttribute && el.getAttribute(attrs[i]);
        if (v) {
          var s = "[" + attrs[i] + '="' + v + '"]';
          if (unique(s)) return s;
        }
      }
      var path = "";
      var node = el;
      for (var depth = 0; node && node.nodeType === 1 && node !== document.body && depth < 6; depth++) {
        var seg = node.tagName.toLowerCase();
        var cls =
          typeof node.className === "string"
            ? node.className
                .trim()
                .split(/\s+/)
                .filter(function (c) {
                  return c && c.indexOf("xp-") !== 0;
                })
                .slice(0, 2)
            : [];
        if (cls.length) seg += "." + cls.map(cssEsc).join(".");
        var cand = path ? seg + " > " + path : seg;
        if (unique(cand)) return cand;
        var p = node.parentElement;
        if (p) {
          var nth = 0;
          var idx = 0;
          for (var j = 0; j < p.children.length; j++) {
            if (p.children[j].tagName === node.tagName) {
              nth++;
              if (p.children[j] === node) idx = nth;
            }
          }
          if (nth > 1) {
            seg += ":nth-of-type(" + idx + ")";
            cand = path ? seg + " > " + path : seg;
            if (unique(cand)) return cand;
          }
        }
        path = path ? seg + " > " + path : seg;
        node = node.parentElement;
      }
      return path;
    }
    document.addEventListener(
      "mousemove",
      function (e) {
        if (!pickerOn) return;
        var t = e.target;
        if (t && t.nodeType === 1 && t !== hl) highlight(t);
      },
      true
    );
    document.addEventListener(
      "click",
      function (e) {
        if (!pickerOn) return;
        e.preventDefault();
        e.stopPropagation();
        var t = e.target;
        if (!t || t.nodeType !== 1) return;
        post({
          xp: "picked",
          selector: cssPath(t),
          tag: t.tagName.toLowerCase(),
          text: t.textContent || "",
          html: t.innerHTML || "",
        });
      },
      true
    );

    window.addEventListener("message", function (e) {
      if (!allowed[e.origin] || !e.data || !e.data.xp) return;
      parentOrigin = e.origin;
      var m = e.data;
      if (m.xp === "apply") {
        previewApply(m.changes || [], m.ctrSelector);
      } else if (m.xp === "clear") {
        revertAll();
        reveal();
      } else if (m.xp === "scrollTo") {
        quietUntil = Date.now() + 250;
        var h = document.documentElement;
        var d = h.scrollHeight - h.clientHeight;
        window.scrollTo(0, (m.r || 0) * d);
      } else if (m.xp === "toChange") {
        // The topmost changed element (a wrapper holding another changed one is
        // skipped: a section reorder styles #main-content, the move is inside it).
        // A frame without changes — the control — goes to the y the hub passes.
        var ty = firstChangeY();
        if (ty == null && typeof m.y === "number") ty = m.y;
        if (ty != null) {
          quietUntil = Date.now() + 400;
          window.scrollTo(0, Math.max(0, ty - 24));
        }
        post({ xp: "changeAt", y: ty });
      } else if (m.xp === "picker") {
        pickerOn = !!m.on;
        if (!pickerOn && hl) hl.style.display = "none";
        document.documentElement.style.cursor = pickerOn ? "crosshair" : "";
      } else if (m.xp === "reload") {
        location.reload();
      }
    });

    // In-frame route change: drop what was applied and ask again — the hub
    // answers 'apply' only on the experiment's own page, so a variant never
    // lands on another page whose header selectors happen to match.
    hookHistory(function () {
      var np = normPath(location.pathname);
      if (FIXED_PAGE || np === page) return;
      page = np;
      revertAll();
      post({ xp: "ready", site: site, page: page });
    }, "__xpPrevHist");

    post({ xp: "ready", site: site, page: page });
    window.addEventListener("load", function () {
      post({ xp: "ready", site: site, page: page });
    });
    // Reveal even if the hub never sends changes (control / headless capture).
    setTimeout(reveal, 1200);
  }

  /** Preview runs its own driver and returns true; a live page gets the SPA hooks. */
  function boot() {
    if (PREVIEW) {
      preview();
      return true;
    }
    hookHistory(routeChanged, "__xpHist");
    return false;
  }
  /* XP-SHARED-END */

  if (boot()) return;

  // ── consent gate, then the experiment path (start) ───────────────────────
  visitReady.then(function () {
    if (consentMode === "open") {
      start();
      return;
    }
    var state = consentState();
    if (consentMode !== "required") {
      // Mode unknown (the hub did not answer): only an explicit "granted" lets
      // the experiment path run; otherwise uncover the page and do nothing.
      if (state === "granted") {
        start();
        return;
      }
      if (failsafe) clearTimeout(failsafe);
      reveal();
      return;
    }
    if (state === "granted") {
      start();
      return;
    }
    if (state === "denied") dropVid();
    // Unanswered (or refused): uncover the page and watch the banner for a
    // while — a "granted" starts the experiment path late, a "denied" ends it.
    if (failsafe) clearTimeout(failsafe);
    reveal();
    if (state === "denied") return;
    var polls = 0;
    var timer = setInterval(function () {
      var s = consentState();
      if (s === "granted") {
        clearInterval(timer);
        start();
      } else if (s === "denied") {
        clearInterval(timer);
        dropVid();
      } else if (++polls > 900) {
        clearInterval(timer);
      }
    }, 1000);
  });
})();
