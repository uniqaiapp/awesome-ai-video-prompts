/* Filters, copy buttons and cookieless analytics. No dependencies. */
(function () {
  var cfg = window.UQ || {};
  var id = "gh-" + Math.random().toString(36).slice(2) + Date.now().toString(36); // in memory only, no cookie, no storage
  function track(event, props) {
    if (!cfg.key || navigator.doNotTrack === "1") return;
    var body = JSON.stringify({
      api_key: cfg.key, event: event, distinct_id: id,
      properties: Object.assign({ $current_url: location.href, $pathname: location.pathname, $referrer: document.referrer,
        $process_person_profile: false, site: "github-pages", repo: cfg.repo }, props || {})
    });
    try {
      if (navigator.sendBeacon) navigator.sendBeacon("https://eu.i.posthog.com/i/v0/e/", new Blob([body], { type: "text/plain" }));
      else fetch("https://eu.i.posthog.com/i/v0/e/", { method: "POST", body: body, keepalive: true, mode: "no-cors" });
    } catch (e) {}
  }
  track("$pageview");

  document.addEventListener("click", function (e) {
    var a = e.target.closest("a[data-out]");
    if (a) track("outbound_click", { placement: a.getAttribute("data-out"), href: a.href, card: (a.closest(".card") || {}).id });
  });

  // copy
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-copy]");
    if (!b) return;
    var card = document.getElementById(b.getAttribute("data-copy"));
    var text = card.querySelector("pre").textContent;
    var done = function () {
      b.classList.add("done"); b.textContent = "Copied";
      setTimeout(function () { b.classList.remove("done"); b.textContent = "Copy prompt"; }, 1600);
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, done);
    else { var t = document.createElement("textarea"); t.value = text; document.body.appendChild(t); t.select(); try { document.execCommand("copy"); } catch (x) {} t.remove(); done(); }
    track("tool_used", { action: "copy_prompt", prompt_id: card.id, models: card.getAttribute("data-models") });
  });

  // filters
  var cards = [].slice.call(document.querySelectorAll(".card"));
  if (!cards.length) return;
  var q = document.getElementById("q"), shown = document.getElementById("shown"), empty = document.getElementById("empty");
  var state = { model: null, mode: null, uc: null };
  function apply() {
    var words = (q.value || "").toLowerCase().trim().split(/\s+/).filter(Boolean), n = 0;
    cards.forEach(function (c) {
      var ok = (!state.model || c.getAttribute("data-models").split(" ").indexOf(state.model) > -1) &&
        (!state.mode || c.getAttribute("data-mode") === state.mode) &&
        (!state.uc || c.getAttribute("data-uc") === state.uc) &&
        words.every(function (w) { return c.getAttribute("data-q").indexOf(w) > -1; });
      c.hidden = !ok; if (ok) n++;
    });
    shown.textContent = n; empty.hidden = n > 0;
  }
  [].forEach.call(document.querySelectorAll(".chip"), function (ch) {
    ch.addEventListener("click", function () {
      var g = ch.getAttribute("data-f"), v = ch.getAttribute("data-v"), on = state[g] === v;
      state[g] = on ? null : v;
      [].forEach.call(document.querySelectorAll('.chip[data-f="' + g + '"]'), function (o) { o.setAttribute("aria-pressed", String(!on && o === ch)); });
      apply();
      track("tool_used", { action: "filter", filter: g, value: state[g] });
    });
  });
  var timer;
  q.addEventListener("input", function () {
    apply(); clearTimeout(timer);
    timer = setTimeout(function () { if (q.value.trim()) track("tool_used", { action: "search", query: q.value.trim().slice(0, 60) }); }, 1200);
  });
  var m = location.search.match(/[?&]q=([^&]+)/);
  if (m) { q.value = decodeURIComponent(m[1].replace(/\+/g, " ")); apply(); }
})();
