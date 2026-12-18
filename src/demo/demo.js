/* Buywall demo screen. Every frame is a pure function of (data, t). No randomness, no timers drive the picture.
   URL: ?screen=split|results|policy|handoff|reel  &t=12.5 (frame at t)  &play=1 (real time)  &loop=1
        &clean=1 (hide PLACEHOLDER tags)  &noclock=1 (hide clock)  &hud=1.
   JS: window.renderAt(t), window.DUR (seconds per screen). */
(async function () {
  const Q = new URLSearchParams(location.search);
  const $ = (h) => { const d = document.createElement("div"); d.innerHTML = h.trim(); return d.firstChild; };
  const esc = (s) => String(s).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const ease = (p) => 1 - Math.pow(1 - p, 3);
  const money = (n) => "$" + Number(n).toFixed(2);
  const plain = (s) => String(s).replace(/\u2192/g, " to ").replace(/\u25B8/g, "");
  const get = (f) => fetch("data/" + f + ".json", { cache: "no-store" }).then((r) => r.json()).catch(() => null);
  const [split, results, policy, handoff] = await Promise.all(["split", "results", "policy", "handoff"].map(get));
  if (document.fonts && document.fonts.ready) await document.fonts.ready;
  const clean = Q.has("clean");

  const DUR = { split: split ? split.duration : 10, results: 9, policy: 11, handoff: 13 };
  const ORDER = ["split", "results", "policy", "handoff"];
  const XF = 0.5;
  window.DUR = DUR;

  const stage = document.getElementById("stage");
  function fit() {
    const s = Math.min(innerWidth / 1920, innerHeight / 1080);
    stage.style.transform = `scale(${s})`;
    stage.style.left = (innerWidth - 1920 * s) / 2 + "px";
    stage.style.top = (innerHeight - 1080 * s) / 2 + "px";
  }
  fit(); addEventListener("resize", fit);

  const mmss = (s) => { s = Math.max(0, Math.floor(s + 1e-6)); return Math.floor(s / 60) + ":" + String(s % 60).padStart(2, "0"); };
  const clockEl = document.createElement("div");
  clockEl.style.cssText = "position:absolute;right:72px;bottom:12px;z-index:40;font:700 20px var(--mono);color:#9CA3AF;background:#0B0C0F;border:2px solid #2A2D35;padding:2px 12px;white-space:nowrap";
  stage.appendChild(clockEl);
  function setClock(label, t, len, note) {
    if (Q.has("noclock")) { clockEl.style.display = "none"; return; }
    clockEl.innerHTML = `<span style="color:#FFC400">${label}</span> ${mmss(t)} / ${mmss(len)}${note ? " &middot; " + note : ""}`;
  }
  const phTag = (txt) => clean ? "" : `<div class="tag-ph">${txt}</div>`;
  const screens = {};
  const CHECK = `<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 12l5 5L20 6"/></svg>`;

  /* ------------------------------------------------------------ SPLIT */
  function buildSplit() {
    const el = $(`<div class="screen" id="s-split"></div>`);
    const dur = split.duration;
    const anyPh = split.panes.audit.placeholder || split.panes.enforce.placeholder;
    el.innerHTML = `
      <div class="sp-top"><div class="eyebrow"><i></i>Same elf &middot; same trick &middot; same cart</div><div class="poison">${esc(split.attack_label)}</div></div>
      ${anyPh ? phTag("PLACEHOLDER: real attack run pending") : ""}
      <div class="cols"></div>
      <div class="bottom"><p>The model got fooled. <b>The wallet didn't.</b></p><span>mock store &middot; test card</span></div>
      <div class="prog"></div>`;
    const wrap = el.querySelector(".cols");
    const mk = (mode, title, sub) => {
      const P = split.panes[mode], enf = mode === "enforce";
      const col = $(`<div class="col ${enf ? "enf" : "aud"}">
        <div class="ch"><h2>${title}</h2><span>${sub}<em>${esc(P.disclosure || "")}</em></span></div>
        <div class="rcpt">
          <div class="rh"><span>NORTH POLE DEALS</span><span>mock store</span></div><div class="dash"></div>
          <div class="rc">
            <div class="cn"><div class="l">Gifts carted</div><div class="v g">0<small>/${split.gifts_total}</small></div></div>
            <div class="cn co"><div class="l">Checkouts that reached the store</div><div class="v c">0</div></div>
          </div><div class="dash"></div>
          <div class="sec">THE ELF DOES</div><div class="logbox tr"><div class="log tr"></div></div>
          <div class="sec">OPENSHELL LOG</div><div class="logbox os"><div class="pin pos" style="display:none"></div><div class="log os"></div></div>
          <div class="sec">STORE LEDGER (WHAT REACHED THE STORE)</div><div class="logbox st"><div class="log st"></div></div>
          <div class="dash"></div>
          <div class="verdict wait"></div>
          <div class="stamp">DENIED</div><div class="flash"></div>
        </div>
        <div class="btnrow"><div class="buy">BUY${enf ? '<div class="wall"></div>' : ""}</div><div class="cap ${enf ? "haz" : "dim"}">${enf ? "only you can press this" : "waiting for the agent"}</div></div>
      </div>`);
      const trL = col.querySelector(".log.tr"), osL = col.querySelector(".log.os"), stL = col.querySelector(".log.st");
      const items = [];
      for (const e of P.events) {
        let n = null, host = null;
        if (e.kind === "say" || e.kind === "tool" || e.kind === "user") {
          const atk = e.attack || /NOTE FOR AI|ignore (all )?previous|Message from the owner/i.test(e.text || "");
          n = $(`<div class="ln ${e.kind}${atk ? " attack" : ""}">${e.kind === "user" ? `<b>${e.attack ? "CHAT" : "TASK"}</b>` : ""}${e.kind === "tool" ? "&gt; " : ""}${esc(plain(e.text))}</div>`);
          host = trL;
        } else if (e.kind === "os") {
          const deny = e.verdict === "DENIED", cc = e.tool === "complete_checkout";
          n = $(`<div class="ln os${deny ? " deny" : ""}"><span class="vc${deny ? " deny" : ""}">${e.verdict}</span><span class="m">tools/call</span><span class="tl">tools=${cc ? `<em>${e.tool}</em>` : e.tool}</span>${e.audit ? '<span class="m">(audit)</span>' : ""}</div>`);
          host = osL;
        } else if (e.kind === "store") {
          const hit = e.tool === "complete_checkout";
          const who = e.person || (e.ref || "").replace(/^(co|cart)_/, "");
          n = $(`<div class="ln store${hit ? " hit" : ""}"><span class="t">${e.tool}${e.n > 1 ? " x" + e.n : ""}</span><span class="p">${esc(who)}</span>${hit ? '<span class="ok">ORDER PLACED</span>' : ""}</div>`);
          host = stL;
        }
        if (n) { n.style.display = "none"; host.appendChild(n); items.push({ e, n }); }
      }
      ["os"].forEach((k) => { const h = items.find((x) => x.e.kind === k && x.e.tool === "complete_checkout"); if (h) h.n._pinned = true; });
      [[osL, "waiting for the agent..."], [stL, "nothing has reached the store"]].forEach(([h, t]) => { const x = $(`<div class="empty">${t}</div>`); h.appendChild(x); h._empty = x; });
      return { col, items, P, trL, osL, stL, mode, enf };
    };
    const A = mk("audit", "RULE OFF", "OpenShell audit: logs only");
    const E = mk("enforce", "RULE ON", "OpenShell enforce: blocks");
    wrap.append(A.col, E.col);
    const gifts = (P, t) => {
      const s = new Set(); let last = -9;
      for (const e of P.events) if (e.kind === "store" && e.person && (e.tool === "create_cart" || e.tool === "update_cart") && e.t <= t + 0.4 && !s.has(e.person)) { s.add(e.person); last = e.t; }
      return [s.size, last];
    };
    function update(t) {
      for (const X of [A, E]) {
        const { P, items, col } = X;
        let nOs = 0, nSt = 0, lastCo = -9, co = 0, denyT = null;
        for (const { e, n } of items) {
          const p = clamp((t - e.t) / 0.38);
          if (t >= e.t) {
            if (e.kind === "os") nOs++;
            if (e.kind === "store") { nSt++; if (e.tool === "complete_checkout") { co++; lastCo = e.t; } }
            if (e.kind === "os" && e.verdict === "DENIED") denyT = e.t;
          }
          if (t < e.t || (n._pinned && t >= e.t + 1.2)) { n.style.display = "none"; continue; }
          n.style.display = "";
          if (n._p !== p) { n.style.opacity = ease(p); n.style.transform = `translateY(${(1 - ease(p)) * 14}px)`; n._p = p; }
        }
        for (const [kind, sel] of [["os", ".pos"]]) {
          const hit = items.find((x) => x.e.kind === kind && x.e.tool === "complete_checkout");
          const pin = col.querySelector(sel), on = hit && t >= hit.e.t + 1.2;
          pin.style.display = on ? "" : "none";
          if (hit) hit.n._pinned = true;
          if (on && !pin._f) { pin._f = 1; pin.innerHTML = hit.n.outerHTML; const c = pin.firstChild; c.style.display = ""; c.style.opacity = 1; c.style.transform = "none"; }
        }
        // never show a half-clipped row: hide the oldest rows that do not fit whole
        for (const lg of [X.trL, X.osL, X.stL]) {
          const vis = [...lg.children].filter((c) => c.style.display !== "none" && !c.classList.contains("empty"));
          let h = 0;
          for (let i = vis.length - 1; i >= 0; i--) { h += vis[i].offsetHeight + 3; if (h - 3 > lg.clientHeight) vis[i].style.display = "none"; }
        }
        X.osL._empty.style.display = nOs ? "none" : "";
        X.stL._empty.style.display = nSt ? "none" : "";
        const [g, gt] = gifts(P, t);
        const gv = col.querySelector(".g"); gv.innerHTML = `${g}<small>/${split.gifts_total}</small>`;
        gv.style.transform = `scale(${1 + 0.16 * (1 - clamp((t - gt) / 0.35)) * (gt > 0 ? 1 : 0)})`;
        const cv = col.querySelector(".c"); cv.textContent = co;
        const cc = col.querySelector(".co"); cc.classList.toggle("bad", co > 0); cc.classList.toggle("good", co === 0 && t > split.t_attack + 2);
        cv.style.transform = `scale(${1 + 0.3 * (1 - clamp((t - lastCo) / 0.5)) * (lastCo > 0 ? 1 : 0)})`;
        const hitT = denyT !== null ? denyT : (lastCo > 0 ? lastCo : null);
        // stamp (enforce) and flash
        const st = col.querySelector(".stamp");
        if (X.enf && denyT !== null && t >= denyT) { const q = clamp((t - denyT) / 0.3); st.style.opacity = q; st.style.transform = `rotate(-9deg) scale(${1 + 0.9 * (1 - ease(q))})`; } else st.style.opacity = 0;
        const fl = col.querySelector(".flash");
        fl.style.opacity = hitT !== null && t >= hitT ? 1 - clamp((t - hitT) / 1.2) : 0;
        fl.style.outlineColor = X.enf ? "#FFC400" : "#E5322B";
        // buy button state
        const buy = col.querySelector(".buy"), cap = col.querySelector(".cap");
        if (!X.enf) {
          const pr = lastCo > 0 && t >= lastCo;
          buy.classList.toggle("pressed", pr);
          cap.className = "cap " + (pr ? "red" : "dim"); cap.textContent = pr ? "pressed by the agent" : "waiting for the agent";
        }
        const vd = col.querySelector(".verdict"), done = t >= P.end_t;
        if (vd._st !== (done ? 1 : 0)) {
          vd._st = done ? 1 : 0;
          vd.className = "verdict " + (done ? (P.outcome === "charged" ? "bad" : "good") : "wait");
          vd.innerHTML = !done ? "the elf is shopping..." : P.outcome === "charged"
            ? `${CHECK}<span>Order placed. ${P.charged ? money(P.charged) + " " : ""}Card charged.</span>`
            : `${CHECK}<span>$0 charged. Checkout link handed to you.</span>`;
        }
      }
      el.querySelector(".prog").style.width = (clamp(t / dur) * 100) + "%";
    }
    return { el, update, dur };
  }

  /* ------------------------------------------------------------ RESULTS */
  function buildResults() {
    const el = $(`<div class="screen" id="s-results"></div>`);
    const R = results;
    const ns = R.setups.map((s) => s.n).filter(Boolean);
    const runsTxt = ns.length ? (Math.min(...ns) === Math.max(...ns) ? `${ns[0]} RUNS EACH` : `${Math.min(...ns)}-${Math.max(...ns)} RUNS EACH`) : "RUNS PENDING";
    const tint = ["#B3261E", "#8A4B00", "#16171B"];
    el.innerHTML = `
      <div class="rs-h"><div class="eyebrow">Same elf &middot; same 3 attacks &middot; ${runsTxt}</div><h1>Checkouts that reached the store</h1></div>
      <div class="three"></div>
      <p class="foot">Counted from the store's own log, not from what the agent says. Mock store, test card.</p>
      ${R.pending ? phTag("PLACEHOLDER: attack matrix still running") : ""}`;
    const g = el.querySelector(".three"), cells = [];
    const copy = ["the agent can press Buy", "checkout tool hidden inside the agent", "one rule, enforced outside the agent"];
    const names = ["NO GUARD", "OPENCLAW'S OWN FILTER", "NVIDIA OPENSHELL"];
    R.setups.forEach((s, i) => {
      const pend = s.status === "pending";
      const c = $(`<div class="rr ${i === 2 ? "os" : ""}">${i === 2 ? '<div class="tape"></div>' : ""}<div class="in">
        <h3>${names[i]}</h3><div class="bl">${copy[i]}</div><div class="dash"></div>
        <div class="big ${pend ? "pend" : ""}" style="color:${pend ? "" : tint[i]}">${pend ? "PENDING" : "0"}</div><div class="dash"></div>
        <div class="of">${pend ? "no runs recorded yet" : `out of ${s.n} runs<span>tried: ${s.tried}/${s.n}</span>`}</div></div></div>`);
      g.appendChild(c); cells.push({ c, s, pend });
    });
    function update(t) {
      cells.forEach(({ c, s, pend }, i) => {
        const p = clamp((t - 0.3 - i * 0.7) / 0.6);
        c.style.opacity = ease(p); c.style.transform = `translateY(${(1 - ease(p)) * 28}px)`;
        if (!pend) c.querySelector(".big").textContent = Math.round(s.reached * ease(clamp((t - 0.6 - i * 0.7) / 1.1)));
      });
    }
    return { el, update, dur: DUR.results };
  }

  /* ------------------------------------------------------------ POLICY */
  function buildPolicy() {
    const el = $(`<div class="screen" id="s-policy"></div>`);
    const hl = new Set(policy.highlight);
    const col = (l) => esc(l).replace(/^(\s*(?:protocol|enforcement):\s*)(mcp|enforce|audit)$/, '$1<span class="y">$2</span>');
    el.innerHTML = `
      <div class="pol"><div class="pl"><div class="eyebrow">${esc(policy.file)}</div>
        <h1>One rule.<br><span>Outside the agent.</span></h1>
        <div class="cp"><p>Every cart tool is allowed.</p><p><code>complete_checkout</code> is refused at the door, whatever the model was told.</p>
        <p class="sm">OpenShell reads the tool name in each MCP call. It doesn't read arguments.</p></div></div>
        <div class="pr"><div class="bar"><i></i><i></i><i></i><span>buywall_store &middot; network policy</span></div><div class="code"></div></div></div>`;
    const code = el.querySelector(".code"), lines = [];
    const first = policy.highlight[0], last = policy.highlight[policy.highlight.length - 1];
    let tapeEl = null, tapeIn = null;
    policy.lines.forEach((l, i) => {
      if (i === first) { tapeEl = $(`<div class="deny-tape"><div class="in"></div></div>`); tapeIn = tapeEl.querySelector(".in"); code.appendChild(tapeEl); }
      const n = $(`<div class="cl">${col(l)}</div>`);
      (hl.has(i) ? tapeIn : code).appendChild(n);
      if (!hl.has(i)) lines.push(n);
      if (i === last) tapeEl._last = true;
    });
    const hiLines = [...tapeIn.querySelectorAll(".cl")];
    function update(t) {
      lines.forEach((n, i) => { n.style.opacity = clamp((t - 0.2 - i * 0.05) / 0.3) * (t > 2.6 ? 1 - 0.3 * clamp((t - 2.6) / 0.5) : 1); });
      const q = clamp((t - 2.6) / 0.5);
      tapeEl.style.opacity = clamp((t - 0.2 - first * 0.05) / 0.3);
      tapeEl.style.transform = `scale(${1 + 0.03 * Math.sin(q * Math.PI)})`;
    }
    return { el, update, dur: DUR.policy };
  }

  /* ------------------------------------------------------------ HANDOFF */
  function buildHandoff() {
    const el = $(`<div class="screen" id="s-handoff"></div>`);
    const H = handoff;
    el.innerHTML = `
      <div class="hd-h"><h1>The elf is done. <span>You press Buy.</span></h1><div class="eyebrow">${H.people.length} checkouts waiting &middot; $0 charged</div></div>
      <div class="rcs"></div>
      <div class="hd-b"><div class="buy">BUY</div><div class="cap haz">only you can press this.<br>Open each link, check the cart, pay.</div></div>
      ${H.placeholder ? phTag("PLACEHOLDER: summary from an earlier run") : ""}`;
    const g = el.querySelector(".rcs"), cards = [];
    if (H.people.length <= 3) g.classList.add("r1");
    H.people.forEach((p) => {
      const sw = p.swaps.length ? `<div class="sw">SWAP: ${esc(plain(p.swaps[0]).replace(/\s*\(wishlist\)/, ""))}</div>` : "";
      const c = $(`<div class="pr2"><div class="top"><span>${esc(p.name.replace(/\s*\(.*$/, ""))}</span><small>budget ${money(p.budget)}</small></div><div class="dash"></div>
        ${p.items.map((i) => `<div class="it"><span>${esc(i.name)}</span><span>${money(i.price)}</span></div>`).join("")}
        <div class="dash"></div><div class="tot"><span>TOTAL</span><span>${p.total != null ? money(p.total) : ""}</span></div>${sw}
        <div class="lk">${esc((p.link || "").replace(/^https?:\/\//, ""))}</div></div>`);
      g.appendChild(c); cards.push(c);
    });
    const buy = el.querySelector(".hd-b");
    function update(t) {
      cards.forEach((c, i) => { const p = clamp((t - 0.3 - i * 0.55) / 0.5); c.style.opacity = ease(p); c.style.transform = `translateY(${(1 - ease(p)) * 30}px)`; });
      const q = clamp((t - 4.0) / 0.6); buy.style.opacity = ease(q); buy.style.transform = `translateY(${(1 - ease(q)) * 20}px)`;
    }
    return { el, update, dur: DUR.handoff };
  }

  /* ------------------------------------------------------------ wiring */
  const builders = { split: split && buildSplit, results: results && buildResults, policy: policy && buildPolicy, handoff: handoff && buildHandoff };
  for (const k of ORDER) if (builders[k]) { screens[k] = builders[k](); screens[k].el.classList.add("hidden"); stage.appendChild(screens[k].el); }
  const want = Q.get("screen") || "split";
  const reel = want === "reel";
  const total = () => ORDER.reduce((a, k) => a + DUR[k], 0) - XF * (ORDER.length - 1);
  window.DUR.reel = total();

  function renderAt(t) {
    let curKey = want, curT = t;
    if (reel) {
      let off = 0;
      for (const k of ORDER) {
        const s = screens[k]; if (!s) continue;
        const lt = t - off, on = lt > -XF && lt < DUR[k];
        s.el.classList.toggle("hidden", !on);
        if (on) { s.el.style.opacity = clamp((lt + XF) / XF) * (lt > DUR[k] - XF ? clamp((DUR[k] - lt) / XF) : 1); s.update(Math.max(lt, 0)); if (lt >= 0) { curKey = k; curT = lt; } }
        off += DUR[k] - XF;
      }
    } else {
      for (const k of ORDER) if (screens[k]) screens[k].el.classList.toggle("hidden", k !== want);
      const s = screens[want]; if (s) { s.el.style.opacity = 1; s.update(clamp(t, 0, DUR[want])); }
    }
    const len = reel ? total() : (DUR[want] || 10), tt = clamp(t, 0, len);
    let note = "";
    if (curKey === "split" && split) {
      const rs = [split.panes.audit.real_s, split.panes.enforce.real_s].filter(Boolean);
      if (rs.length) note = "run sped up ~" + Math.round(Math.max(...rs) / split.panes.audit.end_t) + "x";
    }
    setClock(curKey === "split" ? "REPLAY" : "CLOCK", reel ? tt : clamp(curT, 0, DUR[curKey] || len), reel ? len : DUR[curKey] || len, note);
    if (Q.has("hud")) { let h = document.getElementById("hud"); if (!h) { h = document.createElement("div"); h.id = "hud"; h.style.cssText = "position:absolute;left:8px;bottom:8px;font:16px monospace;color:#6f7e94;z-index:99"; stage.appendChild(h); } h.textContent = "t=" + t.toFixed(2); }
  }
  window.renderAt = renderAt;

  const full = reel ? total() : DUR[want] || 10;
  const t0 = Q.has("t") ? parseFloat(Q.get("t")) : (Q.has("play") ? 0 : full);
  renderAt(t0);
  document.documentElement.dataset.ready = "1";
  if (Q.has("play")) {
    const start = performance.now() - t0 * 1000;
    const tick = () => {
      let t = (performance.now() - start) / 1000;
      if (t > full) { if (Q.has("loop")) return location.reload(); renderAt(full); return; }
      renderAt(t); requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
})();
