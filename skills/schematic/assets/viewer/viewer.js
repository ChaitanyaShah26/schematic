(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const DATA = JSON.parse($("#sx-data").textContent);
  const FONT_CSS = $("#sx-fonts") ? $("#sx-fonts").textContent : "";
  const KEY = "sx-theme:" + DATA.id;
  const stage = $("#stage"), canvas = $("#canvas"), panel = $("aside");
  let svg = null, scale = 1, tx = 0, ty = 0, focused = null;
  const hidden = new Set();

  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
  const toast = msg => { const t = $(".toast"); t.textContent = msg; t.classList.add("on"); setTimeout(() => t.classList.remove("on"), 2200); };
  const safeUrl = u => /^https?:\/\//i.test(u) ? u : null;

  // ---------------------------------------------------------------- theme
  function theme() { return document.documentElement.dataset.theme; }
  function mount(t) {
    canvas.innerHTML = $("#svg-" + t).innerHTML;
    svg = canvas.querySelector("svg");
    $$("g.node", svg).forEach(g => { g.setAttribute("tabindex", "0"); g.setAttribute("role", "button"); });
    hidden.forEach(k => $$(`[data-kind="${k}"]`, svg).forEach(el => el.matches(".edge,.elabel") && el.classList.add("hidden")));
    if (focused) highlight(focused, true);
  }
  function setTheme(t, persist = true) {
    document.documentElement.dataset.theme = t;
    $("#theme").textContent = t === "dark" ? "Light" : "Dark";
    $("#theme").setAttribute("aria-label", `Switch to ${t === "dark" ? "light" : "dark"} theme`);
    if (persist) { try { localStorage.setItem(KEY, t); } catch (e) { /* storage blocked */ } }
    mount(t);
  }

  // ---------------------------------------------------------------- pan / zoom
  function apply(anim) {
    canvas.classList.toggle("anim", !!anim);
    canvas.style.transform = `translate(${tx}px,${ty}px) scale(${scale})`;
  }
  function fit(anim = true) {
    const w = +svg.getAttribute("width"), h = +svg.getAttribute("height");
    const sw = stage.clientWidth, sh = stage.clientHeight;
    scale = Math.min(sw / w, sh / h) * 0.96;
    tx = (sw - w * scale) / 2; ty = (sh - h * scale) / 2; apply(anim);
  }
  function zoomAt(f, cx = stage.clientWidth / 2, cy = stage.clientHeight / 2) {
    const ns = Math.min(8, Math.max(0.1, scale * f));
    tx = cx - (cx - tx) * (ns / scale); ty = cy - (cy - ty) * (ns / scale); scale = ns; apply(false);
  }
  function centerOn(id) {
    const g = svg.querySelector(`g.node[data-id="${CSS.escape(id)}"]`); if (!g) return;
    const [x, y, w, h] = g.dataset.box.split(",").map(Number);
    scale = Math.max(scale, 1);
    tx = stage.clientWidth / 2 - (x + w / 2) * scale; ty = stage.clientHeight / 2 - (y + h / 2) * scale; apply(true);
  }
  stage.addEventListener("wheel", e => { e.preventDefault(); const r = stage.getBoundingClientRect(); zoomAt(Math.exp(-e.deltaY * 0.0015), e.clientX - r.left, e.clientY - r.top); }, {passive: false});
  let drag = null;
  stage.addEventListener("pointerdown", e => { if (e.target.closest("g.node,g.elabel,path.edge")) return; drag = {x: e.clientX - tx, y: e.clientY - ty}; stage.classList.add("drag"); stage.setPointerCapture(e.pointerId); });
  stage.addEventListener("pointermove", e => { if (!drag) return; tx = e.clientX - drag.x; ty = e.clientY - drag.y; apply(false); });
  stage.addEventListener("pointerup", () => { drag = null; stage.classList.remove("drag"); });

  // ---------------------------------------------------------------- focus + details
  const nodeById = id => DATA.nodes.find(n => n.id === id);
  function highlight(id, on) {
    svg.classList.toggle("focus", on);
    $$(".hl", svg).forEach(el => el.classList.remove("hl"));
    if (!on) return;
    const node = svg.querySelector(`g.node[data-id="${CSS.escape(id)}"]`); if (node) node.classList.add("hl");
    $$("path.edge", svg).forEach(p => {
      if (p.dataset.src !== id && p.dataset.dst !== id) return;
      p.classList.add("hl");
      $$(`g.elabel[data-i="${p.dataset.i}"]`, svg).forEach(l => l.classList.add("hl"));
      [p.dataset.src, p.dataset.dst].forEach(o => { const g = svg.querySelector(`g.node[data-id="${CSS.escape(o)}"]`); if (g) g.classList.add("hl"); });
    });
  }
  function list(title, items) { return items && items.length ? `<h3>${title}</h3><ul>${items.join("")}</ul>` : ""; }
  function showNode(id) {
    const n = nodeById(id); if (!n) return;
    focused = id; highlight(id, true);
    $$("g.node.sel", svg).forEach(g => g.classList.remove("sel"));
    const g = svg.querySelector(`g.node[data-id="${CSS.escape(id)}"]`); if (g) g.classList.add("sel");
    const d = n.details || {};
    const conn = DATA.edges.filter(e => e.from === id || e.to === id).map(e => {
      const other = e.from === id ? e.to : e.from, dir = e.from === id ? "to" : "from";
      return `<li>${dir} <button class="conn" data-go="${esc(other)}">${esc((nodeById(other) || {}).label || other)}</button>${e.label ? ` <span class="pill">${esc(e.label)}</span>` : ""}</li>`;
    });
    const ev = (d.evidence || []).map(x => `<li><code>${esc(x)}</code></li>`);
    const links = (d.links || []).map(l => { const u = safeUrl(l.url || l); return u ? `<li><a href="${esc(u)}" target="_blank" rel="noopener noreferrer">${esc(l.label || u)}</a></li>` : ""; });
    const facts = Object.entries(d).filter(([k, v]) => !["description", "evidence", "links"].includes(k) && typeof v !== "object").map(([k, v]) => `<li><b>${esc(k)}</b>: ${esc(v)}</li>`);
    panel.innerHTML = `<button class="btn close" aria-label="Close details">Close</button><h2>${esc(n.label.replace(/\n/g, " "))}</h2>
      <p class="kv">${[n.sub, n.icon].filter(Boolean).map(esc).join(" · ")}</p>
      <p>${n.status ? `<span class="pill">${esc(n.status)}</span>` : ""}${n.badge ? `<span class="pill">${esc(n.badge)}</span>` : ""}<span class="pill"><code>${esc(n.id)}</code></span></p>
      ${d.description ? `<p>${esc(d.description)}</p>` : ""}${list("Facts", facts)}${list("Connections", conn)}${list("Evidence", ev)}${list("Links", links)}`;
    panel.classList.add("on");
    history.replaceState(null, "", "#focus=" + encodeURIComponent(id));
  }
  function showEdge(i) {
    const e = DATA.edges.find(x => String(x.i) === String(i)); if (!e) return;
    const d = e.details || {};
    panel.innerHTML = `<button class="btn close" aria-label="Close details">Close</button><h2>${esc(e.label || "Connection")}</h2>
      <p class="kv">${esc((nodeById(e.from) || {}).label || e.from)} → ${esc((nodeById(e.to) || {}).label || e.to)}</p>
      <p><span class="pill">${esc(DATA.kinds[e.kind] || e.kind)}</span></p>${d.description ? `<p>${esc(d.description)}</p>` : ""}
      ${list("Evidence", (d.evidence || []).map(x => `<li><code>${esc(x)}</code></li>`))}`;
    panel.classList.add("on");
  }
  function clear() { focused = null; highlight(null, false); $$("g.node.sel", svg).forEach(g => g.classList.remove("sel")); panel.classList.remove("on"); history.replaceState(null, "", location.pathname + location.search); }
  canvas.addEventListener("click", e => {
    const n = e.target.closest("g.node"); if (n && n.dataset.kind !== "note") return showNode(n.dataset.id);
    const l = e.target.closest("g.elabel,path.edge"); if (l) return showEdge(l.dataset.i);
    clear();
  });
  canvas.addEventListener("keydown", e => { const n = e.target.closest("g.node"); if (n && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); showNode(n.dataset.id); } });
  canvas.addEventListener("mouseover", e => { const n = e.target.closest("g.node"); if (n && !focused) highlight(n.dataset.id, true); });
  canvas.addEventListener("mouseout", e => { const n = e.target.closest("g.node"); if (n && !focused) highlight(null, false); });
  panel.addEventListener("click", e => { if (e.target.closest(".close")) return clear(); const go = e.target.closest("[data-go]"); if (go) { showNode(go.dataset.go); centerOn(go.dataset.go); } });

  // ---------------------------------------------------------------- legend chips (edge-kind filter)
  const kinds = [...new Set(DATA.edges.map(e => e.kind))];
  $(".chips").innerHTML = kinds.map(k => `<button class="chip" aria-pressed="true" data-kind="${esc(k)}"><i style="color:${esc(DATA.colors[k])};border-top-style:${esc((DATA.patterns || {})[k] || "solid")}"></i>${esc(DATA.kinds[k] || k)}</button>`).join("");
  if (!kinds.length) $(".chips").remove();
  $$(".chip").forEach(c => c.addEventListener("click", () => {
    const k = c.dataset.kind, off = c.getAttribute("aria-pressed") === "true";
    c.setAttribute("aria-pressed", off ? "false" : "true");
    off ? hidden.add(k) : hidden.delete(k);
    $$(`[data-kind="${k}"]`, svg).forEach(el => el.matches(".edge,.elabel") && el.classList.toggle("hidden", off));
  }));

  // ---------------------------------------------------------------- search
  const q = $("#q");
  $("#nodes").innerHTML = DATA.nodes.map(n => `<option value="${esc(n.label.replace(/\n/g, " "))}">`).join("");
  q.addEventListener("change", () => {
    const v = q.value.trim().toLowerCase(); if (!v) return;
    const hit = DATA.nodes.find(n => n.label.replace(/\n/g, " ").toLowerCase() === v) || DATA.nodes.find(n => (n.label + " " + n.sub + " " + n.id).toLowerCase().includes(v));
    if (hit) { showNode(hit.id); centerOn(hit.id); } else toast("No component matches “" + q.value + "”");
  });

  // ---------------------------------------------------------------- export
  function svgString() {
    let s = $("#svg-" + theme()).innerHTML.trim();
    if (FONT_CSS) s = s.replace("<defs><style>", "<defs><style>" + FONT_CSS);
    return s;
  }
  function download(blob, name) { const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500); }
  function exportSvg() { download(new Blob([svgString()], {type: "image/svg+xml"}), `${DATA.id}${theme() === "dark" ? ".dark" : ""}.svg`); }
  function exportPng() {
    const w = +svg.getAttribute("width"), h = +svg.getAttribute("height"), k = 2;
    const img = new Image();
    img.onload = () => {
      const c = document.createElement("canvas"); c.width = w * k; c.height = h * k;
      const ctx = c.getContext("2d"); ctx.scale(k, k); ctx.drawImage(img, 0, 0, w, h);
      try { c.toBlob(b => download(b, `${DATA.id}${theme() === "dark" ? ".dark" : ""}.png`), "image/png"); }
      catch (err) { toast("This browser blocked PNG export; use the PNG file shipped next to this page."); }
    };
    img.onerror = () => toast("PNG export failed in this browser; use the PNG file shipped next to this page.");
    img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svgString());
  }
  let before = null;
  window.addEventListener("beforeprint", () => { before = theme(); if (before !== "light") { document.documentElement.dataset.theme = "light"; mount("light"); } });
  window.addEventListener("afterprint", () => { if (before && before !== "light") setTheme(before, false); before = null; });
  const menu = $(".menu-list");
  $("#export").addEventListener("click", e => { e.stopPropagation(); menu.classList.toggle("on"); $("#export").setAttribute("aria-expanded", menu.classList.contains("on")); });
  document.addEventListener("click", () => menu.classList.remove("on"));
  menu.addEventListener("click", e => { const b = e.target.closest("button"); if (!b) return; ({svg: exportSvg, png: exportPng, print: () => window.print()})[b.dataset.act](); });

  // ---------------------------------------------------------------- controls + keys
  $("#fit").onclick = () => fit(); $("#zin").onclick = () => zoomAt(1.25); $("#zout").onclick = () => zoomAt(0.8);
  $("#theme").onclick = () => setTheme(theme() === "dark" ? "light" : "dark");
  $("#helpbtn").onclick = () => $("#help").classList.add("on");
  $("#help").onclick = () => $("#help").classList.remove("on");
  document.addEventListener("keydown", e => {
    if (e.target.matches("input")) { if (e.key === "Escape") e.target.blur(); return; }
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const k = e.key;
    if (k === "/") { e.preventDefault(); q.focus(); }
    else if (k === "+" || k === "=") zoomAt(1.25); else if (k === "-") zoomAt(0.8); else if (k === "0") fit();
    else if (k === "t" || k === "T") $("#theme").click(); else if (k === "?") $("#help").classList.toggle("on");
    else if (k === "Escape") { clear(); $("#help").classList.remove("on"); }
  });
  window.addEventListener("resize", () => fit(false));

  // ---------------------------------------------------------------- boot
  let saved = null; try { saved = localStorage.getItem(KEY); } catch (e) { /* storage blocked */ }
  setTheme(saved || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"), false);
  fit(false);
  const m = location.hash.match(/focus=([^&]+)/);
  if (m) { const id = decodeURIComponent(m[1]); if (nodeById(id)) { showNode(id); centerOn(id); } }
})();
