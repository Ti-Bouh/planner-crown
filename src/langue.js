/* Planner Crown — langue de l'affichage (français ou anglais), gardée dans ce navigateur.
   Le code et la base restent en français : en anglais, les textes sont traduits au moment où ils arrivent dans la page, d'après src/en.js.
   Un texte absent du dictionnaire reste en français. Ne sont jamais touchés : noms de joueurs, champs de saisie, messages exportés pour le jeu. */
(() => {
  let lg = "fr"; try { if (localStorage.getItem("langue") === "en") lg = "en"; } catch {}
  document.documentElement.lang = lg; window.LANGUE = lg;
  document.addEventListener("click", e => { const b = e.target.closest && e.target.closest("[data-lg]"); if (!b || b.dataset.lg === lg) return;
    try { localStorage.setItem("langue", b.dataset.lg); } catch {} location.reload(); });   /* l'adresse (#page) rouvre la même page */
  document.addEventListener("DOMContentLoaded", () => document.querySelectorAll("[data-lg]").forEach(b => b.setAttribute("aria-pressed", b.dataset.lg === lg)));
  if (lg !== "en"){ window.traduit = s => s; window.texteSource = e => e.textContent; return; }

  /* nombres et dates : 1,234.5 et jour/mois sur 24 h */
  const en = l => l === "fr-FR" || l === "fr" ? "en-GB" : l;
  [[Number, "toLocaleString"], [Date, "toLocaleString"], [Date, "toLocaleDateString"], [Date, "toLocaleTimeString"]].forEach(([C, m]) => {
    const f = C.prototype[m]; C.prototype[m] = function(l, o){ return f.call(this, en(l), o); }; });
  const chiffres = s => s.replace(/(\d),(\d{1,2}) ?%/g, "$1.$2%").replace(/(\d) %/g, "$1%").replace(/(\d) Md\b/g, "$1 B").replace(/(\d) j\b/g, "$1 d");

  const D = window.LG_EN || {}, exact = new Map(), motifs = [], cache = new Map();
  const net = s => s.replace(/[\s\u00a0\u202f]+/g, " ").trim(), rx = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  for (const [fr, an] of Object.entries(D)) if (fr.startsWith("· ") && an.startsWith("· ") && !(fr.slice(2) in D)) D[fr.slice(2)] = an.slice(2);   /* les phrases sont aussi découpées sur « · » */
  for (const [fr, an] of Object.entries(D)){
    if (!fr.includes("{}")){ exact.set(fr, an); if (/[:(«]$/.test(fr)) motifs.push(motif(fr + " {}", an + " {}")); continue; }
    motifs.push(motif(fr, an));
  }
  motifs.sort((a, b) => b.poids - a.poids);
  function motif(fr, an){
    const bouts = fr.split("{}"), accord = /\{\d?:/.test(an), plur = []; let src = "^" + rx(bouts[0]);
    for (let i = 1; i < bouts.length; i++){
      const p = accord && /[a-zà-ÿ]$/.test(bouts[i - 1]); plur.push(p);
      src += p ? "(e?nt|e?s|e|x|)" : (accord && bouts[i - 1] !== " " && /^ [a-zà-ÿ]+$/i.test(bouts[i]) && i < bouts.length - 1) || /^ [^{]*?\((s|x)\)/.test(bouts[i]) ? "([+−-]?\\d[\\d ,.]*)" : "(.*?)";
      src += rx(bouts[i]);
    }
    const mots = bouts.join(" ").split(/[^A-Za-zÀ-ÿ]+/).sort((a, b) => b.length - a.length);
    return {re:new RegExp(src + "$"), an, plur, cle:mots[0] || "", poids:bouts.join("").length, faible:mots.join("").length < 5 && bouts.join("").length < 7};
  }
  function applique(m, r){
    const val = [], pl = []; m.plur.forEach((p, i) => (p ? pl : val).push(r[i + 1])); let v = 0, q = 0;
    return m.an.replace(/\{(\d?)(?::([^{}|]*)(?:\|([^{}]*))?)?\}/g, (t, k, a, b) => t === "{}" ? trad(val[v++] || "") : (!["", "e", undefined].includes(k ? pl[k - 1] : pl[q++]) ? b : a) || "");
  }
  const court = (s, faible) => { const e = exact.get(s); if (e !== undefined) return e;   /* faible : phrases presque sans mots (« {} sur {} »), essayées en dernier */
    for (const m of motifs) if (m.faible === !!faible && s.includes(m.cle)){ const r = m.re.exec(s); if (r && (faible || !r.slice(1).some(v => /[.?!] [A-ZÉÀ«]| ; |^[^«]*»/.test(v)))) return applique(m, r); } };
  function trad(s){   /* s : texte ou morceau de texte ; espaces de bord conservés */
    if (!/[A-Za-zÀ-ÿ]/.test(s)) return chiffres(s);
    if (cache.has(s)) return cache.get(s);
    const k = net(s), g = s.match(/^[\s\u00a0\u202f]*/)[0], d = k ? s.match(/[\s\u00a0\u202f]*$/)[0] : ""; let t = court(k);
    if (t === undefined){   /* signes de bord (« · », parenthèses, deux-points…), puis morceaux séparés */
      const b = k.match(/^([^A-Za-zÀ-ÿ0-9«{]*)(.*?)([\s:.,;()…→▾▸▼▲·]*)$/); if (b && (b[1] || b[3]) && b[2]){ const c = court(b[2]) ?? (/[.?!] [A-ZÉÀ«]/.test(k) ? undefined : court(b[2], true)); if (c !== undefined) t = b[1] + c + b[3].replace(/^ (?=[:;])/, ""); }
      for (const sep of [" ; ", " · ", " | ", " → ", ". ", " (", ", ", " : ", " + "]) if (t === undefined && k.includes(sep)){
        const coupe = sep === ". " ? /(?<=[.?!]) (?=[A-ZÉÀ«])/ : sep === " (" ? / (?=\()/ : sep, p = k.split(coupe), q = p.length > 1 ? p.map(trad) : p; if (q.some((x, i) => x !== p[i])) t = q.join(sep === " : " ? ": " : typeof coupe === "string" ? sep : " "); }
      if (t === undefined) t = court(k, true);
    }
    t = chiffres(t === undefined ? (k === s.trim() ? s.trim() : k) : t); t = g + t + d;
    if (cache.size > 20000) cache.clear(); cache.set(s, t); return t;
  }
  window.traduit = trad; window.nonTraduits = () => [...cache].filter(([f, t]) => f === t && /[A-Za-zÀ-ÿ]{3}/.test(f)).map(x => x[0].trim());   /* pour les tests et la mise à jour du dictionnaire */
  ["alert", "confirm", "prompt"].forEach(n => { const f = window[n]; window[n] = (m, ...r) => f.call(window, trad(String(m ?? "")), ...r); });

  /* la page : chaque texte ajouté ou modifié est traduit avant d'être dessiné */
  const ATT = ["title", "placeholder", "aria-label", "alt", "label"], NON = "script,style,textarea,.pn,[data-fp],[data-nt]", fait = new WeakMap(), source = new WeakMap();
  function texte(n){
    const s = n.data; if (fait.get(n) === s || !s.trim()) return; const p = n.parentElement; if (!p || p.matches(NON)) return;
    const t = trad(s); if (t !== s){ if (p.tagName === "OPTION" && !p.hasAttribute("value")) p.setAttribute("value", p.value); n.data = t; source.set(n, [t, s]); } fait.set(n, t);
  }
  const attr = (e, a) => { const v = e.getAttribute(a); if (!v || e.closest("[data-nt]")) return; const c = fait.get(e) || {}; if (c[a] === v) return; const t = v.split("\n").map(trad).join("\n"); c[a] = t; fait.set(e, c); if (t !== v) e.setAttribute(a, t); };
  window.texteSource = e => { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let r = ""; for (let n; (n = w.nextNode()); ){ const o = source.get(n); r += o && o[0] === n.data ? o[1] : n.data; } return r; };   /* le texte français d'origine, pour le code qui relit la page */
  function noeud(n){
    if (n.nodeType === 3) return texte(n); if (n.nodeType !== 1) return;
    const w = document.createTreeWalker(n, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let c = n; c; c = w.nextNode()) if (c.nodeType === 3) texte(c); else for (const a of ATT) if (c.hasAttribute(a)) attr(c, a);
  }
  const mo = new MutationObserver(l => {
    for (const m of l) if (m.type === "childList") m.addedNodes.forEach(noeud); else if (m.type === "characterData") texte(m.target); else attr(m.target, m.attributeName);
    mo.takeRecords();
  });
  mo.observe(document.documentElement, {childList:true, subtree:true, characterData:true, attributes:true, attributeFilter:ATT});
})();
