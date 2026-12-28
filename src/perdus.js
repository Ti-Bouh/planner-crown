/* 281226 01 : châteaux perdus — une petite alerte (accueil, et cloche sur les autres pages) avec les 3 châteaux qui ont le plus d'attaques prévues ; tout le reste est dans Guerre → Attaques.
   Perdu = l'information la plus récente (relevé des villes ou rapport de combat) donne la case à un joueur d'une autre alliance, et elle est plus récente que la fiche.
   La liste est recalculée à chaque changement : une ville retirée de la fiche, remise à jour ou reprise en sort toute seule.
   reglages/perdus {l:{"427:305":{n:joueur, al:alliance, vu:date}}, maj, par} : écrit par le navigateur qui importe un relevé, pour que les autres n'aient pas à relire les relevés entiers. */
let pdDoc = null, pdIntel = false, pdL = [], pdIdx = {}, pdPret = false, pdLu = false, pdOuvert = false, pdT = 0;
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
const pdLigne = (o, qui) => `<li><button type="button" class="link mono" data-fpgo="carte" data-fpxy="${o.x}:${o.y}" title="Voir sur la carte">${o.x}:${o.y}</button><span>${qui ? `<b>${esc(o.f.nom)}</b> ` : ""}<small>pris par ${esc(o.a)}</small></span><em>${o.n ? pdS(o.n, "attaque") : ""}</em></li>`;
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
function pdBarre(){ const s = $("pvPerdu"), t = pdOps(pdL).find(z => z.op.id === curOp), g = {}; s.hidden = !pdL.length || !curOp || pdPasse(); if (s.hidden) return; pdL.forEach(o => (g[o.f.nom] ||= []).push(o));
  s.innerHTML = `<details class="pvprob perdu${t ? "" : " doux"}"${pdOuvert ? " open" : ""}><summary>✕ ${pdTitre(pdL)} : ${t ? pdRefaire(t) : "aucune attaque de cette opé n'en part"}</summary><div>${Object.entries(g).sort((a, b) => b[1].length - a[1].length).map(([n, l]) => `<h3>${esc(n)} (${l.length})</h3><ul class="pdtous">${l.map(o => pdLigne(o)).join("")}</ul>`).join("")}<p class="pdq">Une fois le plan refait : <button type="button" class="link" data-pd="fiches">retirer ces châteaux des fiches</button></p></div></details>`;
  s.firstChild.ontoggle = e => pdOuvert = e.target.open; }
const pdCharge = () => pdIntel && cl.loaded && fiches.length > 0 && fiches.every(f => allCities[f.id]);   /* fiches, rapports et classements sont tous arrivés */
/* appelé après chaque changement des fiches, des rapports, du relevé ou des opés */
function pdMaj(){ clearTimeout(pdT); pdT = setTimeout(() => { if (!db || !pdDoc || !pdCharge()) return;
    if (!pdDoc.l) pdDepart(); if (curView === "alliance" && !mrAutres) renderMemRap(); const avant = new Set(pdL.map(pdId)); pdL = pdCalc(); pdIdx = {}; pdL.forEach(o => pdIdx[o.f.id + "/" + o.c.id] = o);
    const neufs = pdL.filter(o => !avant.has(pdId(o)) && !pdVus.has(pdId(o))), change = neufs.length || pdL.length !== avant.size;
    if (pdPret && neufs.length) setStatus(`${pdTitre(neufs)} (${[...new Set(neufs.map(o => o.f.nom))].join(", ")})${neufs.length > 3 ? "" : " : " + neufs.map(o => `${o.x}:${o.y}`).join(", ")}`);
    pdPret = true; pdCloche(); pdAccueil(); if (change && fpCur && fpCur.k === "perdus"){ if (pdL.length){ pdPanneau(); pdVu(); } else fpClose(); } if (curView === "attaques") change ? renderAttaques() : pdBarre(); }, 250); }
/* relevé importé : on garde, pour nos seules villes, le joueur d'une autre alliance que le relevé y donne */
async function pdReleve(rows){ const na = notreAl(), R = {}, l = {...((pdDoc && pdDoc.l) || {})}; if (!na) return; rows.forEach(r => R[ck(r.x, r.y)] = r);
  fiches.forEach(f => (allCities[f.id] || []).forEach(c => { const r = hasXY(c) && R[ck(+c.x, +c.y)]; if (!r) return; const k = `${+c.x}:${+c.y}`, al = alOff(r.name) || r.al; r.name && al && al !== na ? l[k] = {n:r.name, al, vu:String(r.vu || "")} : delete l[k]; }));
  await db.doc("reglages/perdus").set({l, maj:new Date().toISOString(), par:(moi && ficheNom(moi)) || ""}); }
/* première fois : les relevés déjà sur la carte sont lus une seule fois */
async function pdDepart(){ if (pdLu || lectureSeule()) return; pdLu = true; const rows = [];
  try { for (const c of new Set(Object.values(allCities).flat().filter(hasXY).map(v => contOf(+v.x, +v.y)))){ const d = await db.doc(`carte/autres_C${c}`).get(); rows.push(...((d.exists && d.data().list) || []).filter(a => a.src === "releve")); } await pdReleve(rows); } catch {} }
function startPerdus(){ db.doc("reglages/perdus").onSnapshot(d => { pdDoc = (d.exists && d.data()) || {}; pdMaj(); }, () => {}); }
document.addEventListener("click", e => { const b = e.target.closest("[data-pd],#pdBtn"); if (!b) return;
  if (b.id === "pdBtn"){ if (fpCur && fpCur.k === "perdus") fpClose(); else pdPanneau(); return pdVu(); }
  if (b.dataset.pd === "fiches"){ showView("alliance"); requestAnimationFrame(() => $("mrList").scrollIntoView({block:"center"})); return; }
  const t = pdOps(pdL)[0]; pdOuvert = true; pdVu(); fpClose(); if (t && t.op.id !== curOp) subscribeOp(t.op.id); showView("attaques"); pdBarre(); requestAnimationFrame(() => $("pvPerdu").scrollIntoView()); });
