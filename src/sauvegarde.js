/* Planner Crown : Réglages → Sauvegarde. Toute la base dans un fichier, puis remise en place joueur par joueur ou opé par opé.
   Fichier : {"planner-crown":1, date, par, docs:{"collection/id…": données}}, sans adresse mail ni liste des accès.
   Firestore ne sait pas donner la liste de ses collections : une nouvelle collection doit être ajoutée ici (tests/test_acces.py le vérifie). */
const SV_BASE = ["fiches", "operations", "renseignements", "fichesVilles", "classements", "troupesC33", "barons", "plans", "menaces", "renforts", "reservations", "suggestions", "reglages", "carte"];
const SV_SOUS = {fiches:["villes", "raids", "calculs", "recrutement"], operations:["cibles", "vagues", "affectations", "journal"]};
const SV_CONTS = [...Array(56).keys()].filter(n => n % 10 < 6);
const SV_CHEMIN = new RegExp("^(?:(?:" + SV_BASE.join("|") + ")/[^/]+" + "|fiches/[^/]+/(?:" + SV_SOUS.fiches.join("|") + ")/[^/]+|fiches/[^/]+/recrutement/[^/]+/rapports/[^/]+|operations/[^/]+/(?:" + SV_SOUS.operations.join("|") + ")/[^/]+|carte/[^/]+/tuiles/[^/]+)$");
/* quoi : [au singulier, au pluriel] */
const SV_QUOI = {fiches:["fiche", "fiches"], villes:["ville", "villes"], raids:["raid", "raids"], calculs:["réglage de calcul", "réglages de calcul"], recrutement:["ville de recrutement", "villes de recrutement"], rapports:["raid de recrutement", "raids de recrutement"],
  operations:["opé", "opés"], cibles:["cible", "cibles"], vagues:["vague", "vagues"], affectations:["envoi", "envois"], journal:["ligne de journal", "lignes de journal"], renseignements:["ville ennemie", "villes ennemies"], fichesVilles:["fiche de ville", "fiches de villes"],
  classements:["ligne de classement", "lignes de classement"], troupesC33:["joueur C33", "joueurs C33"], barons:["baron", "barons"], plans:["plan", "plans"], menaces:["menace", "menaces"], renforts:["renfort", "renforts"], reservations:["réservation", "réservations"], suggestions:["suggestion", "suggestions"],
  reglages:["réglage", "réglages"], carte:["carte", "cartes"], tuiles:["image de carte", "images de carte"]};
const SV_GROUPES = {renseignements:"Villes ennemies", fichesVilles:"Fiches de villes", classements:"Classements", troupesC33:"Troupes C33", barons:"Barons", plans:"Plans", menaces:"Défense", renforts:"Défense", reservations:"Réservations", suggestions:"Suggestions", reglages:"Réglages", carte:"Cartes"};
let sv = null;   /* fichier en cours de restauration : {nom, date, par, docs, base, groupes} */

const svMsg = (t, ok) => { $("svMsg").className = "fmsg " + (ok ? "ok" : ok === false ? "ko" : ""); $("svMsg").textContent = t; };
const svNb = (n, q) => `${n.toLocaleString("fr-FR")} ${SV_QUOI[q][n > 1 ? 1 : 0]}`, svType = p => { const l = p.split("/"); return l[l.length - 2]; };
/* champs triés, pour comparer deux versions ; une date Firestore devient un texte */
function svPropre(v){
  if (Array.isArray(v)) return v.map(svPropre); if (!v || typeof v !== "object") return v;
  if (typeof v.toDate === "function") return v.toDate().toISOString();
  const o = {}; Object.keys(v).sort().forEach(k => { o[k] = svPropre(v[k]); }); return o;
}
/* toute la base, lue sur le serveur : sans réseau, on échoue au lieu d'enregistrer une copie incomplète */
async function svLire(avance){
  const docs = {}; let fait = 0, prevu = 0;
  const lit = async chemin => { const s = await db.collection(chemin).serveur(), l = [];
    s.docs.forEach(d => { const p = chemin + "/" + d.id; if (p === "reglages/acces") return; const v = svPropre(d.data()); if (chemin === "fiches") delete v.email; docs[p] = v; l.push(p); });
    avance(++fait, prevu); return l; };
  const tous = async l => { prevu += l.length; const r = [], suite = [...l]; await Promise.all(Array.from({length:8}, async () => { while (suite.length) r.push(...await lit(suite.shift())); })); return r; };
  const un = await tous(SV_BASE), deux = [];
  un.forEach(p => { const [a, , trop] = p.split("/"); if (SV_SOUS[a] && !trop) SV_SOUS[a].forEach(s => deux.push(p + "/" + s)); });
  const sous = await tous([...deux, ...SV_CONTS.map(c => `carte/fond_C${c}/tuiles`)]);
  await tous(sous.filter(p => svType(p) === "recrutement").map(p => p + "/rapports"));
  return docs;
}
function svTelecharge(docs, quoi){
  const d = new Date(), z = n => String(n).padStart(2, "0"), nom = `planner-crown-${quoi}-${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}-${z(d.getHours())}h${z(d.getMinutes())}.json`;
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify({"planner-crown":1, date:d.toISOString(), par:(moi && ficheNom(moi)) || "?", docs})], {type:"application/json"})); a.download = nom;
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); return nom;
}
function svDernier(){ let t = 0; try { t = +localStorage.getItem("sauvegardeLe") || 0; } catch {}
  $("svDernier").textContent = t ? `Dernière sauvegarde faite dans ce navigateur : ${new Date(t).toLocaleString("fr-FR", {dateStyle:"long", timeStyle:"short"})}.` : "Aucune sauvegarde faite dans ce navigateur."; }
const svLecture = (n, t) => svMsg(`Lecture de la base… ${n} / ${t}`);
$("svFaire").addEventListener("click", async e => {
  const b = e.currentTarget; if (!db) return; b.disabled = true;
  try { const docs = await svLire(svLecture), nom = svTelecharge(docs, "sauvegarde"); try { localStorage.setItem("sauvegardeLe", String(Date.now())); } catch {}
    svDernier(); svMsg(`${Object.keys(docs).length.toLocaleString("fr-FR")} éléments enregistrés dans « ${nom} ».`, true); }
  catch(err){ svMsg("Sauvegarde impossible : " + (err.message || err.code) + ". Rien n'a été enregistré.", false); }
  b.disabled = false;
});

/* la page garde une copie de la base et ne demande que les changements (src/firebase-shim.js) : ici, on repart de zéro */
$("svRelire").querySelector("button").addEventListener("click", () => { if (db && db.toutRelire){ db.toutRelire(); location.reload(); } });

/* ---------- restauration ---------- */
$("svOuvrir").addEventListener("click", () => $("svFichier").click());
$("svFichier").addEventListener("change", async e => {
  const f = e.target.files[0]; e.target.value = ""; if (!f || !db) return; svFerme();
  try {
    let j; try { j = JSON.parse(await f.text()); } catch { j = null; }
    if (!j || j["planner-crown"] !== 1 || !j.docs || typeof j.docs !== "object") throw new Error("ce fichier n'est pas une sauvegarde du planner");
    const docs = {}; for (const p in j.docs) if (SV_CHEMIN.test(p) && p !== "reglages/acces" && j.docs[p] && typeof j.docs[p] === "object" && !Array.isArray(j.docs[p])) docs[p] = svPropre(j.docs[p]);
    if (!Object.keys(docs).length) throw new Error("ce fichier est vide");
    const base = await svLire(svLecture); sv = {nom:f.name, date:j.date, par:String(j.par || "?"), docs, base}; sv.groupes = svCompare(docs, base); svMsg(""); svMontre();
  } catch(err){ svMsg("Restauration impossible : " + (err.message || err.code) + ".", false); }
});
function svFerme(){ sv = null; $("svBox").hidden = true; $("svBox").innerHTML = ""; }
/* par joueur, par opé ou par page : ce qui a disparu de la base et ce qui y a changé depuis le fichier */
function svCompare(docs, base){
  const G = new Map(), nomF = id => (docs["fiches/" + id] || base["fiches/" + id] || {}).nom || id, nomO = id => { const n = (docs["operations/" + id] || base["operations/" + id] || {}).nom || id; return (/^op[ée]?\b/i.test(n) ? "" : "Opé ") + n; };
  const parti = id => id && !base["fiches/" + id] && docs["fiches/" + id];   /* joueur supprimé : ses renforts, et ses envois si l'opé existe encore, reviennent avec lui */
  for (const p in docs){
    const etat = !(p in base) ? "absents" : JSON.stringify(docs[p]) !== JSON.stringify(base[p]) ? "changes" : ""; if (!etat) continue;
    const [a, id, sous] = p.split("/"), f = a === "fiches" ? id : (a === "renforts" || (sous === "affectations" && base["operations/" + id])) && parti(docs[p].fiche) ? docs[p].fiche : "";
    const [ordre, nom] = f ? [1, "Joueur " + nomF(f)] : a === "operations" ? [2, nomO(id)] : [3, SV_GROUPES[a]], k = ordre + (f || (a === "operations" ? id : nom));
    if (!G.has(k)) G.set(k, {ordre, nom, absents:[], changes:[]}); G.get(k)[etat].push(p);
  }
  return [...G.values()].sort((x, y) => x.ordre - y.ordre || x.nom.localeCompare(y.nom, "fr"));
}
const svDetail = l => { const n = {}; l.forEach(p => { const t = svType(p); n[t] = (n[t] || 0) + 1; }); return Object.keys(SV_QUOI).filter(t => n[t]).map(t => svNb(n[t], t)).join(", ") || "—"; };
function svMontre(){
  const G = sv.groupes, quand = new Date(sv.date); $("svBox").hidden = false;
  $("svBox").innerHTML = `<p style="margin:10px 0 0"><b>Fichier du ${esc(isNaN(quand) ? "?" : quand.toLocaleString("fr-FR", {dateStyle:"long", timeStyle:"short"}))}</b>, fait par ${esc(sv.par)} · ${Object.keys(sv.docs).length.toLocaleString("fr-FR")} éléments.</p>`
    + (G.length ? `<div class="altabw"><table class="altab svt"><thead><tr><th></th><th>Quoi</th><th>Disparu depuis</th><th>Modifié depuis</th></tr></thead><tbody>${G.map((g, i) => `<tr><td><input type="checkbox" id="svg${i}" data-svg="${i}" aria-label="${esc(g.nom)}"></td><td><label for="svg${i}"><b>${esc(g.nom)}</b></label></td><td>${svDetail(g.absents)}</td><td>${svDetail(g.changes)}</td></tr>`).join("")}</tbody></table></div>
    <label class="chk"><input type="checkbox" id="svEcrase"> Remettre aussi ce qui a été modifié depuis (les changements plus récents des lignes cochées seront perdus)</label>
    <p class="note" style="margin:6px 0 10px">Coche ce que tu veux remettre. Ce qui a été ajouté depuis n'est jamais effacé.</p>` : `<p class="fmsg ok">La base contient déjà tout ce qui est dans ce fichier.</p>`)
    + `<div class="btns">${G.length ? `<button type="button" class="primary" id="svRemet" disabled>Rien de coché</button>` : ""}<button type="button" id="svAnnule">Fermer</button></div>`;
}
const svChoix = () => { const G = [...document.querySelectorAll("[data-svg]:checked")].map(x => sv.groupes[+x.dataset.svg]), avec = $("svEcrase")?.checked; return G.flatMap(g => avec ? [...g.absents, ...g.changes] : g.absents); };
$("svBox").addEventListener("change", () => { const b = $("svRemet"), n = svChoix().length; if (!b) return; delete b.dataset.armed; b.classList.remove("confirm"); b.disabled = !n;
  b.textContent = n ? `Remettre ${n.toLocaleString("fr-FR")} élément${n > 1 ? "s" : ""}` : document.querySelector("[data-svg]:checked") ? "Rien n'a disparu dans les lignes cochées" : "Rien de coché"; });
$("svBox").addEventListener("click", e => {
  if (e.target.closest("#svAnnule")){ svFerme(); svMsg(""); return; }
  const b = e.target.closest("#svRemet"); if (b) armDelete(b, () => svRemet(b));
});
async function svRemet(b){
  const l = svChoix(), {docs, base} = sv; if (!l.length || !estChef()) return; b.disabled = true;
  /* une fiche garde l'adresse à laquelle elle est reliée : elle n'est pas dans le fichier */
  const rendu = (p, d) => { const f = d && /^fiches\/[^/]+$/.test(p) && fiches.find(x => "fiches/" + x.id === p); return {p, d:f && f.email ? {...d, email:f.email} : d}; };
  try {
    const avant = l.map(p => rendu(p, base[p] || null)); let copie = "";
    if (l.some(p => p in base)) copie = svTelecharge(base, "avant-restauration");
    await db.lot(l.map(p => rendu(p, docs[p])), n => svMsg(`Remise en place… ${n} / ${l.length}`));
    const t = `Restauré : ${svDetail(l)}.`; svFerme(); svMsg(t + (copie ? ` La version d'avant est dans « ${copie} ».` : ""), true); setStatus(t, () => db.lot(avant));
  } catch(err){ b.disabled = false; svMsg("Restauration incomplète : " + (err.message || err.code) + ". Rouvre le fichier pour voir ce qui manque encore.", false); }
}
svDernier();
