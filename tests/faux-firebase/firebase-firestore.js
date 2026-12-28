/* Faux Firestore des tests : mêmes règles que le vrai, vérifiées avec le SDK 10.12.2. Les données sont dans tests/fausse_base.py, partagées par toutes les pages ouvertes.
   - écritures : set remplace le document, {merge:true} fusionne ; updateDoc remplace en entier chaque champ donné (« a.b » ou FieldPath : un sous-champ) ;
     serverTimestamp prend l'heure du serveur ; une transaction est relancée si un document lu a changé entre-temps ;
   - lectures : la copie locale (localStorage « fauxCopie ») ne connaît que ce qu'une écoute ou une lecture du serveur a rapporté, ou ce que la page a écrit.
     Une écoute {source:"cache"} ne demande rien au serveur. window.__LUS__ compte les lectures comme Firebase : une par document reçu, au moins une par demande ;
   - window.__MUET__ : les écritures restent sans réponse. */
const copie = v => v === undefined ? undefined : JSON.parse(JSON.stringify(v)), objet = v => v && typeof v === "object" && !Array.isArray(v), attends = ms => new Promise(ok => setTimeout(ok, ms));
const erreur = (code, m) => Object.assign(new Error(m || code), {code}), post = async (u, o) => (await fetch(u + "?mail=" + encodeURIComponent(window.__MAIL__ || "x@y.z"), {method:"POST", body:JSON.stringify(o)})).json();
const refus = r => { if (r.err) throw erreur(r.err, r.err === "permission-denied" ? "Missing or insufficient permissions." : r.err === "resource-exhausted" ? "Quota exceeded." : r.err); return r; };
const parent = p => p.slice(0, p.lastIndexOf("/")); window.__LUS__ = 0; window.__LUSPAR__ = {};
const compte = (quoi, n) => { window.__LUS__ += n; window.__LUSPAR__[quoi] = (window.__LUSPAR__[quoi] || 0) + n; };

/* ---------- valeurs ---------- */
export class Timestamp { constructor(s, n){ this.seconds = s; this.nanoseconds = n; } toMillis(){ return this.seconds * 1000 + this.nanoseconds / 1e6; } toDate(){ return new Date(this.toMillis()); } toJSON(){ return {"§t":[this.seconds, this.nanoseconds]}; } }
export class FieldPath { constructor(...s){ this.s = s; } }
export const serverTimestamp = () => ({"§maintenant":1});
const vrai = v => Array.isArray(v) ? v.map(vrai) : !objet(v) ? v : v["§t"] ? new Timestamp(...v["§t"]) : v["§maintenant"] ? null : Object.fromEntries(Object.entries(v).map(([k, x]) => [k, vrai(x)]));
const rang = v => v && v["§t"] ? v["§t"][0] + v["§t"][1] / 1e9 : v;

/* ---------- copie locale et écoutes ---------- */
let C = {}; try { C = JSON.parse(localStorage.getItem("fauxCopie") || "{}"); } catch {}
let garde = null; const pose = (p, d) => { C[p] = d ?? null; clearTimeout(garde); garde = setTimeout(() => localStorage.setItem("fauxCopie", JSON.stringify(C)), 0); };   /* null : document connu comme supprimé */
const ECOUTES = new Set(), CIBLES = new Map(); let VU = null, joint = true;
export const initializeFirestore = () => ({}), persistentLocalCache = () => ({}), persistentMultipleTabManager = () => ({});
export const collection = (d, p) => ({path:p}), orderBy = (f, sens) => ({tri:f, sens}), limit = n => ({max:n}), where = (f, op, v) => ({filtre:[f, op, copie(v)]}), documentId = () => "__name__";
export const query = (c, ...o) => Object.assign({}, c, ...o), doc = (d, p) => { p = p || d.path + "/" + Math.random().toString(36).slice(2, 14); return {doc:true, path:p, id:p.split("/").pop()}; };
const cle = q => JSON.stringify([q.path, q.doc, q.filtre, q.tri, q.sens, q.max]);
const passe = (q, p, d) => { if (d == null || (q.doc ? p !== q.path : parent(p) !== q.path)) return false; if (!q.filtre) return q.tri ? d[q.tri] !== undefined : true;
  const [f, op, v] = q.filtre, x = f === "__name__" ? p.slice(p.lastIndexOf("/") + 1) : d[f]; if (x == null || x["§maintenant"] || !!x["§t"] !== !!(v && v["§t"])) return false; const a = rang(x), b = rang(v); return op === ">" ? a > b : op === ">=" ? a >= b : op === "<" ? a < b : a === b; };
const trie = (q, l) => { const s = q.sens === "desc" ? -1 : 1; if (q.tri) l.sort((a, b) => (rang(a[1][q.tri]) < rang(b[1][q.tri]) ? -s : s)); else l.sort((a, b) => a[0] < b[0] ? -1 : 1); return q.max ? l.slice(0, q.max) : l; };
const vueDoc = (p, d, fc = false) => ({id:p.split("/").pop(), exists:() => d != null, data:() => d == null ? undefined : vrai(copie(d)), get:f => vrai(copie(d ? d[f] : undefined)), metadata:{fromCache:fc, hasPendingWrites:false}});
const vueCol = (l, fc) => { const docs = l.map(([p, d]) => vueDoc(p, d, fc)); return {docs, size:docs.length, empty:!docs.length, metadata:{fromCache:fc, hasPendingWrites:false}}; };
const local = q => trie(q, Object.entries(C).filter(([p, d]) => passe(q, p, d)));
/* prévient une écoute si sa vue a changé (ou si « à jour » a changé, quand elle le demande) */
function dis(e){
  const c = e.cache ? null : CIBLES.get(e.cle), fc = e.cache || !(c && c.ok && joint), l = local(e.q), s = JSON.stringify(l); if (e.dit !== undefined && s === e.dit && !(e.meta && fc !== e.fc)) return;
  if (e.dit === undefined && !e.cache && fc && joint && !l.length) return;   /* copie locale vide : on attend le serveur */
  const avant = new Map((e.liste || []).map(([p, d]) => [p, JSON.stringify(d)])), changes = l.filter(([p, d]) => avant.get(p) !== JSON.stringify(d)).map(([p, d]) => ({type:avant.has(p) ? "modified" : "added", doc:vueDoc(p, d, fc)})); const ici = new Set(l.map(([p]) => p));
  avant.forEach((d, p) => { if (!ici.has(p)) changes.push({type:"removed", doc:vueDoc(p, JSON.parse(d), fc)}); }); Object.assign(e, {dit:s, liste:l, fc});
  const v = e.q.doc ? vueDoc(e.q.path, C[e.q.path], fc) : Object.assign(vueCol(l, fc), {docChanges:() => changes}); setTimeout(() => { if (ECOUTES.has(e)) e.next(v); }, 0);
}
const disTout = () => ECOUTES.forEach(dis);
async function demande(q){ if (q.max > 10000) throw erreur("invalid-argument", "Limit value in the structured query is over the maximum value of 10000."); const r = refus(await post("/fs/cible", copie(q))); if (VU == null) VU = r.n; compte(q.path.replace(/^(fiches|operations)\/[^/]+/, "$1/*") + (q.filtre && q.filtre[0] === "_maj" ? " (depuis)" : ""), Math.max(1, r.docs.length)); return r; }
/* ouvre une demande au serveur ; ce que la copie locale croit bon et que le serveur n'a plus est oublié */
async function ouvre(c){
  try { const r = await demande(c.q); if (!CIBLES.has(c.cle)) return; const la = new Set(r.docs.map(x => x[0])); if (!c.q.max) local(c.q).forEach(([p]) => { if (!la.has(p)){ pose(p, null); compte("vérifiés", 1); } }); r.docs.forEach(([p, d]) => pose(p, d)); if (c.q.doc && !la.has(c.q.path)) pose(c.q.path, null); c.a = la; c.ok = true; disTout(); }
  catch(e){ if (!e.code) return; CIBLES.delete(c.cle); [...ECOUTES].filter(x => !x.cache && x.cle === c.cle).forEach(x => { ECOUTES.delete(x); if (x.err) x.err(e); }); }
}
(async function suis(){ for (;;){ await attends(40); if (VU == null) continue;
  try { const r = await (await fetch("/fs/depuis?n=" + VU)).json(); if (!joint){ joint = true; CIBLES.forEach(c => { c.ok = false; ouvre(c); }); } if (r.n === VU) continue; VU = r.n;
    r.ev.forEach(([p, d]) => CIBLES.forEach(c => { if (!c.ok) return; if (passe(c.q, p, d)){ c.a.add(p); if (JSON.stringify(C[p] ?? null) !== JSON.stringify(d)) compte("en direct", 1); pose(p, d); } else if (c.a.delete(p) && d == null) pose(p, null); }));
    if (r.ev.some(([p]) => p === "reglages/acces")) CIBLES.forEach(async c => { const x = await post("/fs/droit", copie(c.q)); if (!x.ok) ouvre(c); }); disTout(); }
  catch { if (joint){ joint = false; disTout(); } } } })();

/* ---------- lectures ---------- */
export const onSnapshot = (q, ...a) => { const o = objet(a[0]) ? a.shift() : {}, e = {q, cle:cle(q), cache:o.source === "cache", meta:!!o.includeMetadataChanges, next:a[0], err:a[1]}; ECOUTES.add(e);
  if (!e.cache){ let c = CIBLES.get(e.cle); if (!c){ c = {q, cle:e.cle, a:new Set(), ok:false}; CIBLES.set(e.cle, c); ouvre(c); } } dis(e);
  return () => { ECOUTES.delete(e); if (!e.cache && ![...ECOUTES].some(x => !x.cache && x.cle === e.cle)) CIBLES.delete(e.cle); }; };
const enLigne = () => { if (navigator.onLine === false || !joint) throw erreur("unavailable", "Failed to get document from server."); };
const suivie = q => { const c = CIBLES.get(cle(q)); return c && c.ok; };   /* déjà écouté : le vrai SDK rend ce qu'il a, sans rien redemander ni revérifier les droits */
const range = r => { r.docs.forEach(([p, d]) => pose(p, d)); disTout(); return r.docs; };
export const getDocsFromCache = async q => vueCol(local(q), true), getDocFromCache = async r => { if (!(r.path in C)) throw erreur("unavailable", "Failed to get document from cache."); return vueDoc(r.path, C[r.path], true); };
export const getDocsFromServer = async q => { enLigne(); if (suivie(q)) return vueCol(local(q), false); return vueCol(trie(q, range(await demande(q))), false); }, getDocs = async q => navigator.onLine === false ? getDocsFromCache(q) : getDocsFromServer(q);
export const getDocFromServer = async r => { enLigne(); if (suivie(r)) return vueDoc(r.path, C[r.path]); const l = range(await demande(r)); if (!l.length){ pose(r.path, null); disTout(); } return vueDoc(r.path, l.length ? l[0][1] : null); }, getDoc = getDocFromServer;
export const getCountFromServer = async q => { enLigne(); const {docs:n} = refus(await post("/fs/combien", copie(q))); compte("count", Math.max(1, Math.ceil(n / 1000))); return {data:() => ({count:n})}; };
export const waitForPendingWrites = async () => {}, terminate = async () => { ECOUTES.clear(); CIBLES.clear(); }, clearIndexedDbPersistence = async () => { C = {}; clearTimeout(garde); localStorage.removeItem("fauxCopie"); localStorage.setItem("copieVidee", String(1 + (+localStorage.getItem("copieVidee") || 0))); };

/* ---------- écritures ---------- */
const chemins = a => { if (a.length > 1){ const l = []; for (let i = 0; i < a.length; i += 2) l.push([a[i] instanceof FieldPath ? a[i].s : a[i].split("."), copie(a[i + 1])]); return l; }
  return Object.entries(copie(a[0])).map(([k, v]) => { if (/[~*/[\]]/.test(k) || k.split(".").includes("")) throw erreur("invalid-argument", "champ " + k); return [k.split("."), v]; }); };
async function ecris(...o){ while (window.__MUET__) await attends(100); const r = refus(await post("/fs/ecris", o)); r.docs.forEach(([p, d]) => pose(p, d)); disTout(); }
export const setDoc = (r, d, o) => ecris({op:"set", p:r.path, d:copie(d), merge:!!(o && o.merge)});
export const updateDoc = async (r, ...a) => ecris({op:"update", p:r.path, champs:chemins(a)});
export const deleteDoc = r => ecris({op:"delete", p:r.path});
export const writeBatch = () => { const l = []; return {set:(r, d, o) => { l.push({op:"set", p:r.path, d:copie(d), merge:!!(o && o.merge)}); }, delete:r => { l.push({op:"delete", p:r.path}); }, commit:() => ecris(...l)}; };
export const addDoc = async (c, d) => { const r = doc(c); await setDoc(r, d); return r; };
export async function runTransaction(db, fn){
  for (let essai = 0; essai < 5; essai++){
    const lus = {}, ecrits = [];
    const res = await fn({ get:async r => { if (ecrits.length) throw erreur("invalid-argument", "toutes les lectures doivent précéder les écritures");
        const {v, docs} = refus(await post("/fs/cible", {...copie(r), rest:1})); compte("transaction", 1); lus[r.path] = v; if (window.__LENT__) await attends(window.__LENT__); return vueDoc(r.path, docs.length ? docs[0][1] : null); },
      set:(r, d) => { ecrits.push({op:"set", p:r.path, d:copie(d)}); }, delete:r => { ecrits.push({op:"delete", p:r.path}); } });
    const r = await post("/fs/ecris", [{lus}, ...ecrits]);
    if (!r.err){ r.docs.forEach(([p, d]) => pose(p, d)); disTout(); return res; }
    if (r.err !== "aborted") refus(r);
    await attends(20 + Math.random() * 40);
  }
  throw erreur("aborted");
}
