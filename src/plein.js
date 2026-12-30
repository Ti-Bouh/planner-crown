/* Planneur d'attaque en plein écran : les mêmes cases que le tableau (clic, glisser, + joueur), présentées pour être lues de loin.
   Une ligne par cible, rangées par joueur ennemi ; les vrais envois en grand avec leur heure de départ, les fakes comptés ou détaillés.
   renderAttaques() appelle pleinHtml() à la place du tableau habituel quand pleinOn est vrai. */
let pleinOn = false, pleinNatif = false, pleinTuiles = false, pleinFakes = false, pleinY = 0;
try { pleinFakes = localStorage.getItem("pleinFakes") === "1"; } catch {}

/* premier départ d'un envoi, avec le jour s'il n'est pas celui de l'arrivée ; ★ quand c'est le sénateur qui part en premier */
const pleinJour = (d, arr) => (jourJ(d) !== jourJ(arr) ? new Date(d).toLocaleDateString("fr-FR", {weekday:"short", timeZone:"UTC"}) + " " : "") + new Date(d).toLocaleTimeString("fr-FR", {hour:"2-digit", minute:"2-digit", timeZone:"UTC"});
function pleinEnvoi(a, v, r){
  const city = cityByRef(a.fiche, a.villeId), perdu = !!pdEnvoi(a), pb = perdu ? null : pvProbs.byAff[a.id], fait = a.statut === "envoye" || a.statut === "arrive", nom = city ? city.name : "ville supprimée";
  const dep = r && r.dep ? pleinJour(r.dep, r.arr) : "", sen = r && r.sDep ? pleinJour(r.sDep, r.sArr) : "", tot = sen && (!r.dep || r.sDep < r.dep) ? sen : dep;
  const tip = [`${ficheNom(a.fiche)}, ${nom}${city ? " " + xyTxt(city) : ""}`, city ? troopTxt(city) : "", sen ? `sénateur : part ${sen}` : a.sen ? "avec un sénateur" : "", dep ? `troupes : partent ${dep}` : "départ inconnu", `arrivée ${hhmm(a.heure || v.heure)}${a.heure && a.heure !== v.heure ? " (décalée)" : ""}`, a.statut === "annule" ? "annulé" : fait ? (a.statut === "arrive" ? "arrivé" : "parti") : "", perdu ? "✕ château perdu : à refaire" : pb ? "⚠ " + pb.join(" · ") : ""].filter(Boolean).join("\n");
  const cls = `ty-${esc(v.type || "assaut")} st-${esc(a.statut || "prevu")}${perdu ? " pd" : pb ? " ko" : ""}${a.fiche === moi ? " mine" : ""}`, att = `draggable="true" data-move="${esc(a.id)}" data-cell="${esc(a.id)}" aria-expanded="${openCell === a.id}" title="${esc(tip)}"`;
  const tete = `${perdu ? "✕ " : pb ? "⚠ " : ""}${a.sen ? "★ " : ""}${esc(ficheNom(a.fiche))}`;
  return a.fake ? `<button type="button" class="plf ${cls}" style="--tc:${pMap(a.fiche)}" ${att}>${fait ? "✓ " : ""}${tete}<span>${esc(nom)}</span></button>`
    : `<button type="button" class="plr ${cls}" ${att}><b>${tete}</b><span>${esc(nom)}</span><em>${perdu ? "perdu" : fait ? "✓ parti" : tot ? "↗ " + tot : ""}</em></button>`;
}
function pleinCase(c, v, st, R){
  const k = affKey(c.id, v.id), l = affsAt(c.id, v.id), vrais = l.filter(a => !a.fake), fk = l.filter(a => a.fake);
  if (!l.length){ const nd = atkDispo(c, v, st); return `<td data-drop="${k}"><button type="button" class="plv${v.prio ? " prio" : ""}" data-cell="${k}" aria-expanded="${(openCell || "").startsWith(k)}" title="${nd ? nd + " ville" + (nd > 1 ? "s" : "") + " encore à temps" : "Aucune ville encore à temps"}">+ attribuer</button></td>`; }
  const ouvert = pleinFakes || !!pvOpenSum[k], nP = fk.filter(a => pdEnvoi(a)).length, nK = fk.filter(a => !pdEnvoi(a) && pvProbs.byAff[a.id]).length;
  return `<td data-drop="${k}">${vrais.map(a => pleinEnvoi(a, v, R[a.id])).join("")}${!fk.length ? "" : ouvert ? `<div class="plfs">${fk.map(a => pleinEnvoi(a, v, R[a.id])).join("")}${pleinFakes ? "" : `<button type="button" class="pln" data-cellsum="${k}" title="Replier les fakes de cette case">▴</button>`}</div>`
    : `<button type="button" class="pln" data-cellsum="${k}" title="${esc("Voir les fakes de cette case :\n" + fk.map(a => ficheNom(a.fiche) + ", " + ((cityByRef(a.fiche, a.villeId) || {}).name || "ville supprimée")).join("\n"))}">${fk.length} fake${fk.length > 1 ? "s" : ""}${nP ? ` <u>✕ ${nP} à refaire</u>` : ""}${nK ? ` <u class="w">⚠ ${nK}</u>` : ""}</button>`}
    <button type="button" class="plp" data-celladd="${k}" title="Ajouter un autre joueur sur cette case" aria-label="Ajouter un autre joueur sur cette case">+</button></td>`;
}
function pleinHtml(cibles, vagues, st){
  const R = Object.fromEntries(pvRows().map(r => [r.a.id, r])), par = {}; cibles.forEach(c => (par[c.joueur] ||= []).push(c));
  const G = Object.entries(par).sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0], "fr"));
  return `<colgroup><col style="width:118px"><col style="width:118px">${vagues.map(() => "<col>").join("")}</colgroup><thead><tr><th class="plj" colspan="2">Cible</th>${vagues.map(v => `<th class="${v.prio ? "prio" : ""}"><b class="plh">${hhmm(v.heure)}${jourVag(v) ? ` +${jourVag(v)} j` : ""}</b><span class="vt vt-${esc(v.type)}">${VT_LABEL[v.type] || esc(v.type)}</span>${v.unite ? `<span class="plu">${unitLabel(v.unite)}</span>` : ""}${v.sen ? `<span class="plu" title="Sénateur sur chaque envoi">★</span>` : ""}</th>`).join("")}</tr></thead><tbody>`
    + G.map(([j, l]) => l.slice().sort((a, b) => a.x - b.x || a.y - b.y).map((c, i) => `<tr class="${i ? "" : "g1"}">${i ? "" : `<th class="plj" rowspan="${l.length}"><button type="button" class="link fplink" data-fp="${esc(j)}">${esc(j)}</button>${l.length > 1 ? `<small>${l.length} châteaux</small>` : ""}</th>`}<th class="plxy"><span class="cont">C${String(contOf(+c.x, +c.y)).padStart(2, "0")}</span><button type="button" class="link fplink mono" data-fxy="${c.x}:${c.y}">${c.x}:${c.y}</button>${c.def || c.note ? `<small title="${esc([c.def, c.note].filter(Boolean).join(" · "))}">${esc([c.def, c.note].filter(Boolean).join(" · "))}</small>` : ""}</th>${vagues.map(v => pleinCase(c, v, st, R)).join("")}</tr>`).join("")).join("") + `</tbody>`;
}
function pleinBarre(){
  const b = $("pleinBar"); if (!b) return; document.body.classList.toggle("plein", pleinOn); document.body.classList.toggle("pleintuiles", pleinOn && pleinTuiles); if (!pleinOn){ document.body.classList.remove("pleing"); b.innerHTML = b._h = ""; return; }
  { const td = openCell && document.querySelector(`#planTable [data-drop="${CSS.escape(openCell.split("__").slice(0, 2).join("__"))}"]`); document.body.classList.toggle("pleing", !!td && td.getBoundingClientRect().right > innerWidth - 440); }   /* l'éditeur s'ouvre du côté opposé à la case */
  const op = ops.find(o => o.id === curOp), A = Object.values(opAff).filter(a => a && a.villeId && a.statut !== "annule"), nV = A.filter(a => !a.fake).length, nP = A.filter(a => pdEnvoi(a)).length, st = opStats(), vides = Math.max(0, st.total - st.filled), cs = opConts(), filtre = [$("pf-mine").checked ? "mes cases" : "", $("pf-prio").checked ? "vagues prioritaires" : ""].filter(Boolean).join(", ");
  const h = `<b class="plop">${esc(op ? op.nom : "")}</b><span>${A.length} envoi${A.length > 1 ? "s" : ""} · <b>${nV} vrai${nV > 1 ? "s" : ""}</b> · ${A.length - nV} fake${A.length - nV > 1 ? "s" : ""}${vides ? ` · <b class="al">${vides} case${vides > 1 ? "s" : ""} vide${vides > 1 ? "s" : ""}</b>` : ""}${nP ? ` · <button type="button" class="al" data-pd="fenetre" title="Retirer les châteaux perdus et leurs attaques">✕ ${nP} à refaire</button>` : ""}</span>
    ${cs.length > 1 ? `<span class="plc" role="group" aria-label="Continents">${[null, ...cs].map(n => `<button type="button" data-plein="c${n ?? ""}" aria-pressed="${pfCont === n}">${n == null ? "Tous" : "C" + String(n).padStart(2, "0")}</button>`).join("")}</span>` : ""}
    ${filtre ? `<button type="button" data-plein="filtre" title="Enlever le filtre">Filtre : ${filtre} ×</button>` : ""}
    <span class="plleg"><span class="vrai">vrai</span><span>★ sénateur</span><span>↗ départ, heure du jeu</span><span class="al">✕ perdu</span><span class="al">⚠ problème</span></span>
    <button type="button" data-plein="fakes" aria-pressed="${pleinFakes}">${pleinFakes ? "Réduire les fakes" : "Voir les fakes"}</button><button type="button" data-plein="tuiles" aria-pressed="${pleinTuiles}">☰ Tuiles</button><button type="button" data-plein="fin">Quitter le plein écran <small>Échap</small></button>`;
  if (b._h === h) return; const f = b.contains(document.activeElement) && document.activeElement.dataset.plein; b.innerHTML = b._h = h; if (f){ const q = b.querySelector(`[data-plein="${f}"]`); if (q) q.focus(); }
}
function pleinBasc(on){
  if (on === pleinOn) return; pleinOn = on; if (on) pleinY = scrollY; if (openCell){ openCell = null; } renderAttaques(); pleinBarre(); document.querySelector(".planscroll").scrollTo(0, 0);   /* pleinBarre : renderAttaques ne dessine rien quand la page est cachée */
  if (on){ const d = document.documentElement; if (d.requestFullscreen && !document.fullscreenElement) Promise.resolve(d.requestFullscreen()).then(() => { pleinNatif = !!document.fullscreenElement; if (!pleinOn && pleinNatif) document.exitFullscreen(); }).catch(() => {}); }   /* refusé par le navigateur : le tableau remplit quand même la fenêtre */
  else { if (document.fullscreenElement) document.exitFullscreen().catch(() => {}); pleinNatif = false; if (!$("view-attaques").hidden){ scrollTo(0, pleinY); $("pv-plein").focus({preventScroll:true}); } }
}
document.addEventListener("fullscreenchange", () => { if (!document.fullscreenElement && pleinNatif){ pleinNatif = false; pleinBasc(false); } });
new MutationObserver(() => { if (pleinOn && $("view-attaques").hidden) pleinBasc(false); }).observe($("view-attaques"), {attributes:true, attributeFilter:["hidden"]});   /* on change de page depuis une fiche */
document.addEventListener("keydown", e => { if (e.key !== "Escape" || !pleinOn || document.querySelector("dialog[open]") || !$("cellEditor").hidden || !$("fpDrawer").hidden) return; e.preventDefault(); pleinBasc(false); }, true);   /* une case ou une fiche ouverte : Échap la ferme d'abord */
$("pv-plein").addEventListener("click", () => pleinBasc(true));
$("pleinBar").addEventListener("click", e => { const b = e.target.closest("[data-plein]"); if (!b) return; const k = b.dataset.plein;
  if (k === "fin") return pleinBasc(false);
  if (k === "tuiles") pleinTuiles = !pleinTuiles;
  else if (k === "fakes"){ pleinFakes = !pleinFakes; try { localStorage.setItem("pleinFakes", pleinFakes ? "1" : ""); } catch {} }
  else if (k === "filtre"){ $("pf-mine").checked = $("pf-prio").checked = false; }
  else if (k[0] === "c"){ const t = document.querySelector(`#pf-tabs [data-pfc="${k.slice(1)}"]`); if (t) t.click(); }
  renderAttaques(); });
