/* Planner Crown — carte du jeu : quand l'un de nous ouvre World, l'extension « CotG Battle Library » (0.10 et plus) lit la carte que le jeu lui envoie
   et le planner la partage. Lecture seule côté jeu : aucune requête, aucune action.
   Échange : {__CBQ__:"monde", since} → {__CB__:"mondeData", res:{ok, neuf, t, w, j:[[pseudo, n° d'alliance]], v:[x, y, château 0/1, joueur (rang dans j), …], d:[x, y, genre, niveau, …]}} ;
   {__CB__:"monde"} quand World vient d'être ouvert. Genres : 0 donjon, 1 boss, 2 sanctuaire, 3 portail.
   Base : carte/monde_Cxx {t, par, w, j:["pseudo|n°"], v:"x,y,c,j;…", d:"x,y,g,n;…"} (x et y dans le continent, 0 à 99) · reglages/monde {w, t, par, c:{34:{t, h, n}}}.
   Le relevé CSV (carte/autres_Cxx) n'est jamais modifié : les deux sont réunis à l'affichage, le plus récent l'emporte case par case. */
const MD_GENRE = ["Donjon", "Boss", "Sanctuaire", "Portail"];
const MD_HEURE = 36e5;   /* carte inchangée : on ne réécrit sa date qu'une fois par heure */
let mdMeta = null, mdOccupe = false, mdRefus = "";
const mdDepuis = Date.now();
const mdDate = t => { const d = new Date(t), z = n => String(n).padStart(2, "0"); return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())} ${z(d.getHours())}:${z(d.getMinutes())}:${z(d.getSeconds())}`; };
const mdHash = s => { let h = 5381; for (let i = 0; i < s.length; i++) h = (h * 33 ^ s.charCodeAt(i)) | 0; return (h >>> 0).toString(36); };
const mdNb = (v, max) => Number.isInteger(v) && v >= 0 && v < max;

/* ---- lecture : document de la base → villes au format du relevé ---- */
function mdVilles(doc, c){
  if (!doc || !doc.v) return [];
  const X = (c % 10) * 100, Y = Math.floor(c / 10) * 100, vu = mdDate(+doc.t || 0), voix = {};
  const J = (doc.j || []).map(s => { const i = s.lastIndexOf("|"), nom = s.slice(0, i), id = s.slice(i + 1), al = alOff(nom); if (al && id !== "0"){ const v = voix[id] ||= {}; v[al] = (v[al] || 0) + 1; } return {nom, id, al}; });
  const nomAl = id => (Object.entries(voix[id] || {}).sort((a, b) => b[1] - a[1])[0] || [""])[0];   /* World ne donne qu'un numéro : son nom est celui que les classements donnent à la plupart de ses joueurs */
  J.forEach(j => { if (!j.al && j.id !== "0") j.al = nomAl(j.id); });
  return doc.v.split(";").map(s => { const [x, y, ch, n] = s.split(",").map(Number), j = J[n] || {nom:"", al:""}; return {x:X + x, y:Y + y, name:j.nom, ville:"", al:j.al, src:"releve", monde:true, castle:ch === 1, vu}; });
}
function mdObjets(doc, c){
  const m = {}; if (!doc || !doc.d) return m; const X = (c % 10) * 100, Y = Math.floor(c / 10) * 100;
  doc.d.split(";").forEach(s => { const [x, y, g, n] = s.split(",").map(Number); m[ck(X + x, Y + y)] = {x:X + x, y:Y + y, g, n}; }); return m;
}
/* relevé CSV et saisie à la main + World : le plus récent l'emporte. World couvre tout le continent : une ville d'un relevé plus ancien qu'il ne donne pas n'existe plus.
   World ne connaît pas les noms de villes ni les scores : gardés du relevé tant que le joueur est le même. */
function mdFusion(brut, doc, c){
  const M = mdVilles(doc, c); if (!M.length) return brut;
  const t = +doc.t, out = {}, R = brut.filter(a => a.src === "releve"), neuf = R.filter(a => maDt(a.vu) > t);
  const xs = neuf.map(a => a.x), ys = neuf.map(a => a.y), zone = neuf.length >= 100 && {x0:Math.min(...xs), x1:Math.max(...xs), y0:Math.min(...ys), y1:Math.max(...ys)};
  const B = {}; brut.forEach(a => { B[ck(a.x, a.y)] = a; });
  M.forEach(m => { const k = ck(m.x, m.y), a = B[k];
    if (a && a.src === "releve" && maDt(a.vu) > t){ out[k] = a; return; }
    if (!m.name){ out[k] = a || m; return; }   /* pseudo pas encore connu de l'extension : on garde ce qu'on avait */
    if (!a && zone && m.x >= zone.x0 && m.x <= zone.x1 && m.y >= zone.y0 && m.y <= zone.y1) return;   /* un relevé plus récent couvre la case et ne la donne pas */
    out[k] = a && alNorm(a.name) === alNorm(m.name) ? {...m, ville:a.ville || "", ...(a.score ? {score:a.score} : {})} : m; });
  brut.forEach(a => { const k = ck(a.x, a.y); if (!out[k] && (a.src !== "releve" || maDt(a.vu) > t)) out[k] = a; });
  return Object.values(out);
}
/* villes connues d'un continent, hors de la carte affichée */
async function mdAutres(c){ const [a, m] = await Promise.all([db.doc(`carte/autres_C${c}`).get(), db.doc(`carte/monde_C${c}`).get()]); return mdFusion((a.exists && a.data().list) || [], m.exists ? m.data() : null, c); }

/* ---- réception ---- */
function mdDemande(){ if (!db || !cbk.bridge || !cbk.ready || mdOccupe || !mdMeta || lectureSeule()) return; window.postMessage({__CBQ__:"monde", since:Math.max(+localStorage.getItem("mondeSince") || 0, 0)}, location.origin); }
/* ce que l'extension envoie, vérifié puis rangé par continent ; {err} si la carte ne paraît pas complète */
function mdRange(res){
  const J = Array.isArray(res.j) ? res.j.map(j => [String((j && j[0]) || "").replace(/\|/g, "").slice(0, 60), /^\d{1,6}$/.test(String(j && j[1])) ? String(j[1]) : "0"]) : [], C = {};
  const de = (x, y) => C[contOf(x, y)] ||= {j:[], r:new Map(), v:[], d:[], sans:0};
  const v = Array.isArray(res.v) ? res.v : [], d = Array.isArray(res.d) ? res.d : [];
  if (v.length % 4 || d.length % 4) return {err:"données incomplètes"};
  let sans = 0; const n = v.length / 4;
  for (let i = 0; i < v.length; i += 4){ const [x, y, ch, j] = v.slice(i, i + 4); if (!mdNb(x, 600) || !mdNb(y, 600) || !mdNb(j, J.length)) return {err:"données illisibles"};
    const c = de(x, y); let r = c.r.get(j); if (r === undefined){ r = c.j.length; c.r.set(j, r); c.j.push(J[j].join("|")); } if (!J[j][0]) sans++; c.v.push([x % 100, y % 100, ch ? 1 : 0, r]); }
  for (let i = 0; i < d.length; i += 4){ const [x, y, g, l] = d.slice(i, i + 4); if (mdNb(x, 600) && mdNb(y, 600) && mdNb(g, 4) && mdNb(l, 100)) de(x, y).d.push([x % 100, y % 100, g, l]); }
  if (n < 500) return {err:`${n} villes seulement`}; if (sans > n / 10) return {err:"pseudos des joueurs pas encore reçus"};
  const avant = Object.values((mdMeta.w === res.w && mdMeta.c) || {}).reduce((s, x) => s + (+x.n || 0), 0);
  if (avant && n < avant * .7) return {err:`${n} villes au lieu de ${avant}`};
  return {C, n};
}
async function mdRecoit(res){
  if (!db || !res || res.ok !== true || !res.neuf || mdOccupe || !mdMeta || lectureSeule()) return;
  const t = +res.t, w = String(res.w || ""); if (!(t > 0) || t > Date.now() + 6e5) return;
  const attendu = (cl.worlds || []).slice(-1)[0] || (Date.now() - mdDepuis > 6e4 ? w : ""); if (!attendu) return;   /* classements pas encore lus : on redemandera */
  const fini = () => { try { localStorage.setItem("mondeSince", t); } catch {} };
  if (w !== attendu){ mdRefus = `carte de ${w} ignorée, le planner suit ${attendu}`; fini(); mdEtat(); return; }
  if (mdMeta.w === w && +mdMeta.t >= t){ fini(); return; }   /* un autre membre a déjà donné une carte plus récente */
  const R = mdRange(res); if (R.err){ mdRefus = `carte non prise en compte : ${R.err}`; mdEtat(); return; }
  mdOccupe = true;
  try {
    const par = (moi && ficheNom(moi)) || "?", ops = [], meta = {w, t, par, c:{}};
    for (const c in R.C){ const L = R.C[c], tri = (a, b) => a[1] - b[1] || a[0] - b[0], j = L.j.slice(), v = L.v.sort(tri).map(e => e.join(",")).join(";"), d = L.d.sort(tri).map(e => e.join(",")).join(";");
      const h = mdHash(L.v.map(e => [e[0], e[1], e[2], j[e[3]]].join()).join(";") + "/" + d), a = mdMeta.w === w && (mdMeta.c || {})[c];
      if (a && a.h === h && t - +a.t < MD_HEURE){ meta.c[c] = a; continue; }
      meta.c[c] = {t, h, n:L.v.length}; ops.push({p:`carte/monde_C${c}`, d:{t, par, w, j, v, d}}); }
    await db.lot([...ops, {p:"reglages/monde", d:meta}]); mdRefus = ""; fini();
    setStatus(`Carte du jeu à jour : ${fmt(R.n)} villes, ${ops.length} continent${ops.length > 1 ? "s" : ""} mis à jour.`);
  } catch(err){ setStatus("Carte du jeu non enregistrée : " + (err.message || err.code)); }
  mdOccupe = false; mdEtat();
}
window.addEventListener("message", e => {
  if (e.source !== window || e.origin !== location.origin || !e.data || typeof e.data !== "object") return; const m = e.data.__CB__;
  if (m === "monde" || m === "hello") setTimeout(mdDemande, 0); else if (m === "mondeData") mdRecoit(e.data.res);
});
setInterval(mdDemande, 30000);

/* ---- affichage ---- */
function mdEtat(){
  const el = $("mdEtat"); if (!el) return; const c = mdMeta && mdMeta.c && mdMeta.c[carteCont];
  const h = c ? `Carte du jeu du <b>${esc(new Date(+mdMeta.t).toLocaleString("fr-FR", {dateStyle:"short", timeStyle:"short"}))}</b>, donnée par ${esc(mdMeta.par || "?")} · ${fmt(+c.n || 0)} villes sur ce continent` : "Carte du jeu pas encore reçue : ouvre World dans le jeu, avec l'extension 0.10 et le planner ouverts dans le même navigateur";
  const t = h + (mdRefus ? ` · ${esc(mdRefus)}` : "") + "."; if (el.innerHTML !== t) el.innerHTML = t;
}
function mdDessine(g, px, py, C){
  if (C < 9){ for (const k in mondeObj){ const o = mondeObj[k]; g.fillStyle = ["#5d4632", "#7b1fa2", "#f9a825", "#0097a7"][o.g]; g.fillRect(px(o.x) + C * .3, py(o.y) + C * .3, C * .4, C * .4); } return; }
  for (const k in mondeObj){ const o = mondeObj[k], X = px(o.x), Y = py(o.y), m = X + C / 2, b = Y + C * .86;
    g.strokeStyle = "rgba(20,14,8,.85)"; g.lineWidth = Math.max(.8, C / 24);
    if (o.g < 2){ g.fillStyle = o.g ? "#7b1fa2" : "#6d5640"; g.beginPath(); g.moveTo(m - C * .32, b); g.lineTo(m - C * .32, b - C * .28); g.arc(m, b - C * .28, C * .32, Math.PI, 0); g.lineTo(m + C * .32, b); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = "#15100b"; g.beginPath(); g.moveTo(m - C * .18, b); g.lineTo(m - C * .18, b - C * .22); g.arc(m, b - C * .22, C * .18, Math.PI, 0); g.lineTo(m + C * .18, b); g.closePath(); g.fill();
      if (C >= 14 && o.n){ const f = Math.max(8, Math.floor(C * .34)); g.font = `700 ${f}px "IBM Plex Sans", sans-serif`; g.textAlign = "right"; g.textBaseline = "alphabetic"; g.lineWidth = 2.5; g.strokeStyle = "rgba(15,10,5,.9)"; g.strokeText(o.n, X + C - 1, Y + C - 1); g.fillStyle = "#ffb74d"; g.fillText(o.n, X + C - 1, Y + C - 1); } }
    else { g.fillStyle = o.g === 2 ? "#f9a825" : "#0097a7"; g.beginPath(); if (o.g === 2){ g.moveTo(m, Y + C * .12); g.lineTo(X + C * .84, Y + C / 2); g.lineTo(m, b); g.lineTo(X + C * .16, Y + C / 2); g.closePath(); } else g.arc(m, Y + C / 2, C * .34, 0, 7); g.fill(); g.stroke(); }
  }
}
/* pseudo sous chaque ville, comme dans le jeu, quand la carte est assez agrandie */
function mdNoms(g, px, py, C, cs){
  if (C < 28) return; const f = Math.max(8, Math.floor(C * .23)); g.font = `600 ${f}px "IBM Plex Sans", sans-serif`; g.textAlign = "center"; g.textBaseline = "middle";
  cs.forEach(e => { if (!e.player || !cLay[e.etat === "nous" ? "nous" : e.etat === "allie" ? "allie" : "enn"]) return; const X = px(e.x), h = f + 3, Y = py(e.y) + C - h;
    g.fillStyle = "rgba(16,24,44,.82)"; g.fillRect(X + 1, Y, C - 2, h); g.fillStyle = "#fff"; g.fillText(e.player, X + C / 2, Y + h / 2 + .5, C - 4); });
}
const mdCase = (x, y) => { const o = mondeObj[ck(x, y)]; return o ? MD_GENRE[o.g] + (o.g < 2 && o.n ? ` de niveau ${o.n}` : "") : ""; };
(function mdDebut(){ if (!db){ setTimeout(mdDebut, 400); return; }
  db.doc("reglages/monde").onSnapshot(d => { mdMeta = (d.exists && d.data()) || {}; mdEtat(); mdDemande(); }, () => {}); })();
