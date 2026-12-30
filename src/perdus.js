/* 281226 01 : châteaux perdus — une petite alerte (accueil, et cloche sur les autres pages) avec les 3 châteaux qui ont le plus d'attaques prévues ; tout le reste est dans Guerre → Attaques.
   Perdu = l'information la plus récente (relevé des villes ou rapport de combat) donne la case à un joueur d'une autre alliance, et elle est plus récente que la fiche.
   La liste est recalculée à chaque changement : une ville retirée de la fiche, remise à jour ou reprise en sort toute seule.
   reglages/perdus {l:{"427:305":{n:joueur, al:alliance, vu:date}}, maj, par} : écrit par le navigateur qui importe un relevé, pour que les autres n'aient pas à relire les relevés entiers. */
let pdDoc = null, pdIntel = false, pdL = [], pdIdx = {}, pdLu = false, pdOuvert = false, pdT = 0;
let pdVus = new Set(); try { pdVus = new Set(JSON.parse(localStorage.getItem("perdusVus") || "[]")); } catch {}
const pdId = o => `${o.f.id}|${o.x}:${o.y}|${o.a}`, pdS = (n, m) => `${n} ${m}${n > 1 ? (m === "château" ? "x" : "s") : ""}`;
const pdQuand = d => { const [j, h] = String(d || "").split(/[ T]/); return j ? `${j.slice(8, 10)}/${j.slice(5, 7)}${h ? " à " + h.slice(0, 5) : ""}` : "date inconnue"; };
const pdDe = (fid, c) => c && pdIdx[fid + "/" + c.id];   /* la perte de cette ville de nos fiches, ou rien */
const pdPasse = () => { const o = ops.find(z => z.id === curOp); return !!o && !!o.date && o.date < jeuNow().toISOString().slice(0, 10); };
const pdEnvoi = a => pdPasse() ? null : pdIdx[a.fiche + "/" + a.villeId];   /* pour un envoi du plan affiché : rien si l'opé est passée */
function pdCalc(){
  const na = notreAl(), rel = (pdDoc && pdDoc.l) || {}, out = [], jour = jeuNow().toISOString().slice(0, 10); if (!na) return out;
  const env = {}; ops.forEach(o => { if (o.date && o.date < jour) return; ((opAll[o.id] || {}).aff || []).forEach(a => { if (!a.villeId || !ACTIVE.includes(a.statut || "prevu")) return;
    const e = env[a.fiche + "/" + a.villeId] ||= {n:0, vrais:0, sen:0, ops:{}}, t = e.ops[o.id] ||= {op:o, n:0, vrais:0}; e.n++; t.n++; if (!a.fake){ e.vrais++; t.vrais++; if (a.sen) e.sen++; } }); });
  fiches.forEach(f => (allCities[f.id] || []).forEach(c => { if (!hasXY(c)) return;
    const x = +c.x, y = +c.y, r = rel[`${x}:${y}`], v = intel[ck(x, y)], dv = v && v.player && v.alliance ? v.vuLe || [v.defDate, v.atkDate].map(d => String(d || "")).sort().pop() : "";
    const p = r && String(r.vu || "") >= dv ? {a:r.n, al:r.al, date:String(r.vu || ""), src:"relevé"} : dv ? {a:v.player, al:v.alliance, date:dv, src:"rapport"} : null;
    if (!p || p.al === na || maDt(p.date) <= Math.max(maDt(f.importVilles), maDt(c.updatedAt || c.majMembre))) return;
    out.push({f, c, x, y, ...p, ...(env[f.id + "/" + c.id] || {n:0, vrais:0, sen:0, ops:{}})}); }));
  return out.sort((p, q) => q.n - p.n || q.vrais - p.vrais || q.sen - p.sen || q.date.localeCompare(p.date) || p.x - q.x || p.y - q.y); }   /* d'abord là où il y a le plus d'attaques */
const pdNb = L => { const c = L.filter(o => o.c.castle).length, v = L.length - c; return [c && pdS(c, "château"), v && pdS(v, "ville")].filter(Boolean).join(" et "); };
const pdTitre = L => `${pdNb(L)} perdu${L.some(o => o.c.castle) ? "" : "e"}${L.length > 1 ? "s" : ""}`;
const pdOps = L => { const m = {}; L.forEach(o => Object.values(o.ops).forEach(e => { const t = m[e.op.id] ||= {op:e.op, n:0, vrais:0}; t.n += e.n; t.vrais += e.vrais; })); return Object.values(m).sort((a, b) => b.n - a.n); };
const pdRefaire = t => `${pdS(t.n, "attaque")} à refaire${t.vrais ? `, dont ${t.vrais} vraie${t.vrais > 1 ? "s" : ""}` : ""}`;
const pdLigne = (o, qui, croix) => `<li><button type="button" class="link mono" data-fpgo="carte" data-fpxy="${o.x}:${o.y}" title="Voir sur la carte">${o.x}:${o.y}</button><span>${qui ? `<b>${esc(o.f.nom)}</b> ` : ""}<small>pris par ${esc(o.a)}</small></span><em>${o.n ? pdS(o.n, "attaque") : ""}</em>${croix ? `<button type="button" class="pdx" data-pdx="${esc(pdId(o))}" title="Retirer ce château de la fiche${o.n ? ` et ${o.n > 1 ? "ses " + o.n + " attaques" : "son attaque"} du plan` : ""}" aria-label="Retirer ${o.x}:${o.y}">✕</button>` : ""}</li>`;
/* la même alerte à l'accueil et sous la cloche : ses propres pertes d'abord, 3 lignes au plus, un seul bouton. La cloche montre d'abord ce qui n'a pas encore été vu. */
const pdMiens = L => { const m = L.filter(o => o.f.id === moi); return m.length ? m : L; }, pdNeufs = () => pdMiens(pdL.filter(o => !pdVus.has(pdId(o))));
function pdAlerte(L){ const moiSeul = L.every(o => o.f.id === moi), O = pdOps(L), d = L.map(o => o.date).sort().pop(), s = L.find(o => o.date === d);
  return {titre:moiSeul ? "Tu as perdu " + pdNb(L) : pdTitre(L),
    texte:`${O.map(t => `<p>${esc(/^op[ée]/i.test(t.op.nom) ? t.op.nom : "opé " + t.op.nom)} : <b>${pdRefaire(t)}</b></p>`).join("")}<p class="pdq">${s.src === "relevé" ? "Relevé" : "Rapport"} du ${pdQuand(d)}${L.length < pdL.length ? ` · ${pdL.length} pertes dans l'alliance` : ""}</p>`,
    liste:`<ul>${L.slice(0, 3).map(o => pdLigne(o, !moiSeul)).join("")}</ul>`, bouton:`<button type="button" class="primary" data-pd="guerre">${pdL.length > 3 ? "Voir tout dans Guerre" : "Voir dans Guerre"}</button>`}; }
function pdVu(){ pdL.forEach(o => pdVus.add(pdId(o))); try { localStorage.setItem("perdusVus", JSON.stringify([...pdVus])); } catch {} pdCloche(); }
function pdPanneau(){ const n = pdNeufs(), a = pdAlerte(n.length ? n : pdMiens(pdL)); fpCur = {k:"perdus"}; fpOpen(a.titre, `<div class="pda">${a.texte}${a.liste}${a.bouton}</div>`); }
function pdCloche(){ const b = $("pdBtn"), n = pdNeufs(); b.hidden = !pdL.length; b.classList.toggle("neuf", !!n.length); $("pdN").textContent = n.length || pdMiens(pdL).length; b.title = pdL.length ? pdTitre(pdL) : ""; b.setAttribute("aria-label", b.title + (n.length ? `, ${n.length} pas encore vu${n.length > 1 ? "s" : ""}` : "")); }
function pdAccueil(){ const s = $("accPerdus"); s.hidden = !pdL.length; if (!pdL.length) return; const a = pdAlerte(pdMiens(pdL)); s.innerHTML = `<div><h2>${a.titre}</h2>${a.texte}</div>${a.liste}${a.bouton}`; }
/* Guerre → Attaques : la liste complète au-dessus du plan, dépliée quand on arrive par le bouton */
function pdBarre(){ const s = $("pvPerdu"), t = pdOps(pdL).find(z => z.op.id === curOp), g = {}, w = !lectureSeule(); s.hidden = !pdL.length || !curOp || pdPasse(); if (s.hidden) return; pdL.forEach(o => (g[o.f.nom] ||= []).push(o));
  s.innerHTML = `<details class="pvprob perdu${t ? "" : " doux"}"${pdOuvert ? " open" : ""}><summary>✕ ${pdTitre(pdL)} : ${t ? pdRefaire(t) : "aucune attaque de cette opé n'en part"}${w ? `<button type="button" class="pdtout" data-pd="fenetre" title="Choisir ceux à retirer, tous cochés">✕ Tout retirer…</button>` : ""}</summary><div>${Object.entries(g).sort((a, b) => b[1].length - a[1].length).map(([n, l]) => `<h3>${esc(n)} (${l.length})${w && l.length > 1 ? ` <button type="button" class="pdj" data-pd="fenetre" data-pdj="${esc(l[0].f.id)}">✕ Retirer les siens…</button>` : ""}</h3><ul class="pdtous${w ? " avecx" : ""}">${l.map(o => pdLigne(o, false, w)).join("")}</ul>`).join("")}<p class="pdq">${w ? "La croix enlève le château de la fiche du joueur et ses attaques du plan. « Annuler » reste dans le journal de l'opé. " : ""}<button type="button" class="link" data-pd="fiches">Voir les châteaux perdus et gagnés dans Alliance</button></p></div></details>`;
  s.firstChild.ontoggle = e => pdOuvert = e.target.open; }
/* les listes de villes ne montrent pas les villes perdues : on les redessine quand la liste des pertes change */
function pdListes(){ ({fiche:() => { render(); renderRegComptes(); }, binome:renderBinome, alliance:renderAlliance, allvue:renderAllVue, allvilles:renderAllVilles}[curView] || (() => {}))(); }
const pdCharge = () => pdIntel && cl.loaded && fiches.length > 0 && fiches.every(f => allCities[f.id]);   /* fiches, rapports et classements sont tous arrivés */
/* appelé après chaque changement des fiches, des rapports, du relevé ou des opés */
function pdMaj(){ clearTimeout(pdT); pdT = setTimeout(() => { if (!db || !pdDoc || !pdCharge()) return;
    if (!pdDoc.l) pdDepart(); if (curView === "alliance" && !mrAutres) renderMemRap(); const avant = new Set(pdL.map(pdId)); pdL = pdCalc(); pdIdx = {}; pdL.forEach(o => pdIdx[o.f.id + "/" + o.c.id] = o);
    const neufs = pdL.filter(o => !avant.has(pdId(o)) && !pdVus.has(pdId(o))), change = neufs.length || pdL.length !== avant.size;
    pdCloche(); pdAccueil(); if (change && fpCur && fpCur.k === "perdus"){ if (pdL.length){ pdPanneau(); pdVu(); } else fpClose(); } if (curView === "attaques") change ? renderAttaques() : pdBarre(); if (pdL.length !== avant.size || pdL.some(o => !avant.has(pdId(o)))) pdListes(); if (pdFen && pdFen.open) pdL.length ? pdFenDessine() : pdFen.close(); }, 250); }

/* ---- retirer des châteaux perdus : la ville part de la fiche, ses envois partent des opés à venir et ses renforts en cours aussi, en une seule écriture.
   Tout est noté dans le journal de l'opé affichée : « Annuler » y remet l'ensemble, même plus tard. */
let pdEnCours = false, pdFen = null; const pdNon = new Set();   /* pdNon : décochés dans la fenêtre */
function pdLot(L){
  const sansId = ({id:_i, _fid:_f, ...d}) => jrnClean(d), jour = jeuNow().toISOString().slice(0, 10), cles = new Set(L.map(o => o.f.id + "/" + o.c.id)), la = a => a && cles.has(a.fiche + "/" + a.villeId), undo = [], n = {}; let envois = 0;
  L.forEach(o => { const c = (allCities[o.f.id] || []).find(z => z.id === o.c.id); if (c) undo.push({p:`fiches/${o.f.id}/villes/${c.id}`, prev:sansId(c)}); });
  ops.forEach(o => { if (o.date && o.date < jour) return; const A = (o.id === curOp ? Object.values(opAff) : (opAll[o.id] || {}).aff || []).filter(la); if (A.length) n[o.id] = A.length; envois += A.length; A.forEach(a => undo.push({p:`operations/${o.id}/affectations/${a.id}`, prev:sansId(a)})); });
  renforts.filter(r => la(r) && ACTIVE.includes(r.statut || "prevu") && menaces.some(m => m.id === r.menaceId && !menFinie(m))).forEach(r => undo.push({p:"renforts/" + r.id, prev:sansId(r)}));
  return {undo, n, envois};
}
async function pdRetire(ids){
  const L = pdL.filter(o => ids.has(pdId(o))); if (!db || pdEnCours || !L.length || lectureSeule()) return false; if (db.coupee && db.coupee()){ setStatus("Pas de connexion : rien n'est retiré. Réessaie dans un instant."); return false; } pdEnCours = true;
  const {undo, n, envois} = pdLot(L), par = (moi && ficheNom(moi)) || "", op = curOp, noms = L.slice(0, 3).map(o => `${o.f.nom} ${o.x}:${o.y}`).join(", ") + (L.length > 3 ? "…" : ""), quoi = pdTitre(L) + ` (${noms})` + (envois ? ` et ${pdS(envois, "attaque")}` : ""); let trace = null;
  try {
    if (op) trace = await db.collection(`operations/${op}/journal`).add({t:Date.now(), par, txt:"a retiré " + quoi, undo});   /* d'abord la trace : si l'écriture s'arrête en route, on peut toujours tout remettre */
    await db.lot(undo.map(u => ({p:u.p, d:null})));
    Object.keys(n).filter(id => id !== op).forEach(id => db.collection(`operations/${id}/journal`).add({t:Date.now(), par, txt:`a retiré ${pdTitre(L)} et ${pdS(n[id], "attaque")} (à annuler depuis l'opé ${(ops.find(o => o.id === op) || {}).nom || "d'où c'est parti"})`, undo:[]}).catch(() => {}));
    if (openCell && !opAff[openCell]) openCell = null;
    setStatus(`Retiré : ${pdNb(L)}${envois ? `, ${pdS(envois, "attaque")}` : ""}.`, async () => { await db.lot([...undo].reverse().map(u => ({p:u.p, d:u.prev}))); if (trace) await db.doc(`operations/${op}/journal/${trace.id}`).update({annule:true, annulePar:par}); });
    return true;
  } catch(err){ setStatus("Retrait interrompu : " + (err.message || err.code) + ". « Annuler » dans le journal remet tout."); return false; }
  finally { pdEnCours = false; }
}
/* la fenêtre : tous les châteaux perdus, cochés d'avance (ou seulement ceux d'un joueur) */
function pdFenDessine(){
  const g = {}; pdL.forEach(o => (g[o.f.id] ||= []).push(o)); const G = Object.values(g).sort((a, b) => b.length - a.length), coche = o => !pdNon.has(pdId(o)), S = pdL.filter(coche), t = S.reduce((n, o) => n + o.n, 0), v = S.reduce((n, o) => n + o.vrais, 0), haut = (pdFen.querySelector(".pdfl") || {}).scrollTop || 0, f = document.activeElement && pdFen.contains(document.activeElement) && document.activeElement.dataset;
  pdFen.innerHTML = `<form method="dialog"><h2 id="pdFT">Retirer les châteaux perdus</h2><p>Ils partent des fiches des joueurs, et leurs attaques prévues partent du plan. Décoche ceux que tu veux garder.</p>
    <div class="pdfl">${G.map(l => { const k = l.filter(coche).length; return `<div class="pdfj"><label class="chk"><input type="checkbox" data-pdf="${esc(l[0].f.id)}"${k === l.length ? " checked" : ""}> <b>${esc(l[0].f.nom)}</b> <small>${k} sur ${l.length}</small></label><div class="pdfv">${l.map(o => `<label class="chk"><input type="checkbox" data-pdc="${esc(pdId(o))}"${coche(o) ? " checked" : ""}> <span class="mono">${o.x}:${o.y}</span>${o.n ? `<small>${pdS(o.n, "attaque")}${o.vrais ? `, ${o.vrais} vraie${o.vrais > 1 ? "s" : ""}` : ""}</small>` : ""}</label>`).join("")}</div></div>`; }).join("")}</div>
    <div class="btns"><button type="button" class="danger" data-pd="ok"${S.length ? "" : " disabled"}>${S.length ? `Retirer ${pdNb(S)}${t ? ` (${pdS(t, "attaque")}${v ? `, dont ${v} vraie${v > 1 ? "s" : ""}` : ""})` : ""}` : "Rien de coché"}</button><button type="submit">Fermer</button></div></form>`;
  G.forEach(l => { const k = l.filter(coche).length; pdFen.querySelector(`[data-pdf="${CSS.escape(l[0].f.id)}"]`).indeterminate = k > 0 && k < l.length; }); pdFen.querySelector(".pdfl").scrollTop = haut;
  if (f){ const q = f.pdf ? `[data-pdf="${CSS.escape(f.pdf)}"]` : f.pdc ? `[data-pdc="${CSS.escape(f.pdc)}"]` : ""; const x = q && pdFen.querySelector(q); if (x) x.focus({preventScroll:true}); }
}
function pdFenOuvre(fid){
  if (!pdL.length || lectureSeule()) return; if (!pdFen){ pdFen = document.createElement("dialog"); pdFen.id = "pdDlg"; pdFen.className = "dupdlg"; pdFen.setAttribute("aria-labelledby", "pdFT"); document.body.append(pdFen);
    pdFen.addEventListener("change", e => { const {pdf, pdc} = e.target.dataset, L = pdf ? pdL.filter(o => o.f.id === pdf).map(pdId) : pdc ? [pdc] : []; L.forEach(k => e.target.checked ? pdNon.delete(k) : pdNon.add(k)); pdFenDessine(); }); }
  pdNon.clear(); if (fid) pdL.forEach(o => { if (o.f.id !== fid) pdNon.add(pdId(o)); }); pdFenDessine(); if (!pdFen.open) pdFen.showModal(); if (fid){ const x = pdFen.querySelector(`[data-pdf="${CSS.escape(fid)}"]`); x.scrollIntoView({block:"center"}); x.focus({preventScroll:true}); }
}
/* relevé importé : on garde, pour nos seules villes, le joueur d'une autre alliance que le relevé y donne */
async function pdReleve(rows){ const na = notreAl(), R = {}, l = {...((pdDoc && pdDoc.l) || {})}; if (!na) return; rows.forEach(r => R[ck(r.x, r.y)] = r);
  fiches.forEach(f => (allCities[f.id] || []).forEach(c => { const r = hasXY(c) && R[ck(+c.x, +c.y)]; if (!r) return; const k = `${+c.x}:${+c.y}`, al = alOff(r.name) || r.al; r.name && al && al !== na ? l[k] = {n:r.name, al, vu:String(r.vu || "")} : delete l[k]; }));
  await db.doc("reglages/perdus").set({l, maj:new Date().toISOString(), par:(moi && ficheNom(moi)) || ""}); }
/* première fois : les relevés déjà sur la carte sont lus une seule fois */
async function pdDepart(){ if (pdLu || lectureSeule()) return; pdLu = true; const rows = [];
  try { for (const c of new Set(Object.values(allCities).flat().filter(hasXY).map(v => contOf(+v.x, +v.y)))){ const d = await db.doc(`carte/autres_C${c}`).get(); rows.push(...((d.exists && d.data().list) || []).filter(a => a.src === "releve")); } await pdReleve(rows); } catch {} }
function startPerdus(){ db.doc("reglages/perdus").onSnapshot(d => { pdDoc = (d.exists && d.data()) || {}; pdMaj(); }, () => {}); }
document.addEventListener("click", async e => { const b = e.target.closest("[data-pd],[data-pdx],#pdBtn"); if (!b) return;
  if (b.dataset.pdx){ if (e.detail < 2) pdRetire(new Set([b.dataset.pdx])); return; }   /* double clic : la ligne suivante prend la place, elle ne doit pas partir aussi */
  if (b.dataset.pd === "fenetre"){ e.preventDefault(); return pdFenOuvre(b.dataset.pdj); }
  if (b.dataset.pd === "ok"){ b.disabled = true; const k = await pdRetire(new Set(pdL.map(pdId).filter(i => !pdNon.has(i)))); if (k) pdFen.close(); else if (pdFen.open) pdFenDessine(); return; }
  if (b.id === "pdBtn"){ if (fpCur && fpCur.k === "perdus") fpClose(); else pdPanneau(); return pdVu(); }
  if (b.dataset.pd === "fiches"){ showView("alliance"); requestAnimationFrame(() => $("mrList").scrollIntoView({block:"center"})); return; }
  const t = pdOps(pdL)[0]; pdOuvert = true; pdVu(); fpClose(); if (t && t.op.id !== curOp) subscribeOp(t.op.id); showView("attaques"); pdBarre(); requestAnimationFrame(() => $("pvPerdu").scrollIntoView()); });
