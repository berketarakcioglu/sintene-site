(() => {
  const doc = document.documentElement;
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sheet = document.getElementById("sheet");
  const menuBtn = document.getElementById("menuBtn");
  const EMAIL = "info@sintene.ai";
  const messages = doc.lang === "tr"
    ? { copy: "Kopyala", copied: "Kopyalandı", name: "Adınız", company: "Şirket", sector: "Sektör" }
    : { copy: "Copy", copied: "Copied", name: "Name", company: "Company", sector: "Sector" };

  const hero = document.querySelector(".hero");
  if (hero) {
    /* ── opening animation + typed headline ─────────────────────────── */
    const bk = document.getElementById("bk"), cx = document.querySelector(".cx");
    const timers = [];
    let introDone = false, typing = false;

    function splitHero(){
      hero.querySelectorAll(".h1 .ln").forEach(ln => {
        const words = ln.textContent.split(" ");
        ln.textContent = "";
        words.forEach((w, i) => {
          const ws = document.createElement("span"); ws.className = "w";
          [...w].forEach(c => { const s = document.createElement("span"); s.className = "ch"; s.textContent = c; ws.appendChild(s); });
          ln.appendChild(ws);
          if (i < words.length - 1) ln.appendChild(document.createTextNode(" "));
        });
      });
      const lead = hero.querySelector(".lead");
      const words = lead.textContent.trim().split(/\s+/);
      lead.textContent = "";
      words.forEach((w, i) => {
        const s = document.createElement("span"); s.className = "wl"; s.textContent = w; lead.appendChild(s);
        if (i < words.length - 1) lead.appendChild(document.createTextNode(" "));
      });
    }

    function typeHero(){
      if (typing) return; typing = true;
      const chars = [...hero.querySelectorAll(".h1 .ch")], words = [...hero.querySelectorAll(".lead .wl")];
      const at = (ms, fn) => timers.push(setTimeout(fn, ms));
      let t = 120, prev = null;
      const step = el => () => { if (prev) prev.classList.remove("cur"); el.classList.add("on", "cur"); prev = el; };
      const cg = [26, 46, 41, 36, 31], wg = [24, 48, 40, 32];
      chars.forEach((c, i) => { at(t, step(c)); t += cg[i % 5] + (c.textContent === "." ? 190 : 0); });
      t += 220;
      words.forEach((w, i) => { at(t, step(w)); t += wg[i % 4] + (/\.$/.test(w.textContent) ? 90 : 0); });
      at(t - 200, () => hero.classList.add("in"));
      at(t + 150, () => { hero.classList.add("done"); if (prev) prev.classList.add("blink"); });
      at(t + 3000, () => { if (prev) prev.classList.remove("cur", "blink"); doc.classList.remove("anim"); });
    }


    function endIntro(){
      if (introDone) return; introDone = true;
      bk.checked = true;
      doc.classList.remove("lk");
      window.scrollTo(0, 0);
      typeHero();
    }

    // Play the existing opening once per language per tab; navigation stays usable on return.
    let seen = false;
    try {
      const key = `sintene-intro-${doc.lang}`;
      seen = sessionStorage.getItem(key) === "1";
      sessionStorage.setItem(key, "1");
    } catch (_) { /* Private browsing may block storage. */ }
    if (!reduce && !seen) {
      bk.checked = false;
      doc.classList.add("lk", "anim");
      splitHero();
      cx.addEventListener("animationend", e => { if (e.target === cx) endIntro(); });
      bk.addEventListener("change", endIntro);
      setTimeout(endIntro, 6800);
    } else {
      introDone = true;
      bk.checked = true;
    }
  }

  /* mobile menu */
  function menu(open){
    sheet.hidden = !open;
    menuBtn.setAttribute("aria-expanded", String(open));
    doc.classList.toggle("locked", open);
  }
  menuBtn.addEventListener("click", () => {
    const open = sheet.hidden;
    menu(open);
    if (open) { const a = sheet.querySelector("a"); if (a) a.focus(); }
  });
  document.addEventListener("keydown", e => { if (e.key === "Escape" && !sheet.hidden) { menu(false); menuBtn.focus(); } });
  matchMedia("(min-width:1150px)").addEventListener("change", e => { if (e.matches) menu(false); });

  /* home demo: push back → the agent moves */
  const push = document.getElementById("pushBtn"), replay = document.getElementById("replayBtn");
  const d2 = document.getElementById("d2"), dt = document.getElementById("dt"), d3 = document.getElementById("d3");
  let dtimer = null;
  const show = el => { el.hidden = false; el.classList.remove("pop"); void el.offsetWidth; el.classList.add("pop"); };
  if (push) push.addEventListener("click", () => {
    push.hidden = true;
    show(d2);
    const finish = () => { dt.hidden = true; show(d3); replay.hidden = false; replay.focus(); };
    if (reduce) return finish();
    dt.hidden = false;
    dtimer = setTimeout(finish, 1100);
  });
  if (replay) replay.addEventListener("click", () => {
    clearTimeout(dtimer);
    d2.hidden = dt.hidden = d3.hidden = true;
    replay.hidden = true; push.hidden = false; push.focus();
  });

  /* tabs */
  document.querySelectorAll(".tabs").forEach(box => {
    const tabs = [...box.querySelectorAll('[role="tab"]')];
    const select = (i, focus) => {
      tabs.forEach((b, j) => {
        const on = i === j;
        b.setAttribute("aria-selected", String(on));
        b.tabIndex = on ? 0 : -1;
        document.getElementById(b.getAttribute("aria-controls")).hidden = !on;
      });
      if (focus) tabs[i].focus();
      const list = tabs[i].parentElement, b = tabs[i];
      if (b.offsetLeft < list.scrollLeft || b.offsetLeft + b.offsetWidth > list.scrollLeft + list.clientWidth)
        list.scrollTo({ left: b.offsetLeft - 16, behavior: reduce ? "auto" : "smooth" });
    };
    tabs.forEach((b, i) => {
      b.addEventListener("click", () => select(i));
      b.addEventListener("keydown", e => {
        const k = e.key; let n = null;
        if (k === "ArrowRight") n = (i + 1) % tabs.length;
        else if (k === "ArrowLeft") n = (i - 1 + tabs.length) % tabs.length;
        else if (k === "Home") n = 0; else if (k === "End") n = tabs.length - 1;
        if (n !== null) { e.preventDefault(); select(n, true); }
      });
    });
  });

  /* copy email */
  document.querySelectorAll("[data-copy]").forEach(b => b.addEventListener("click", () => {
    const done = () => { b.textContent = messages.copied; setTimeout(() => { b.textContent = messages.copy; }, 2000); };
    try { navigator.clipboard.writeText(EMAIL).then(done, () => {}); } catch (e) {}
  }));

  /* contact form → prefilled email */
  const form = document.getElementById("contactForm");
  if (form) form.addEventListener("submit", e => {
    e.preventDefault();
    const F = form.elements, ok = document.getElementById("formDone"), err = document.getElementById("formErr");
    const name = F["name"].value.trim(), msg = F["message"].value.trim(), company = F["company"].value.trim();
    if (!name || !msg) { ok.hidden = true; err.hidden = false; (name ? F["message"] : F["name"]).focus(); return; }
    err.hidden = true;
    const sel = F["sector"], sector = sel.selectedIndex > 0 ? sel.options[sel.selectedIndex].text : "";
    const body = [`${messages.name}: ${name}`, `${messages.company}: ${company}`, `${messages.sector}: ${sector}`, "", msg].join("\n");
    location.href = "mailto:" + EMAIL + "?subject=" + encodeURIComponent("Sintene · " + (company || name)) + "&body=" + encodeURIComponent(body);
    ok.hidden = false;
  });
})();
