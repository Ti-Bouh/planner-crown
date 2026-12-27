/* Faux Firestore des tests : les règles d'écriture sont celles du vrai (vérifiées avec le SDK 10.12.2).
   set remplace le document, {merge:true} fusionne ; updateDoc remplace en entier chaque champ donné (« a.b » ou FieldPath : un sous-champ) ;
   une transaction est relancée si un document lu a changé entre-temps. Les données sont dans tests/fausse_base.py, partagées par toutes les pages ouvertes. */
const copie = v => v === undefined ? undefined : JSON.parse(JSON.stringify(v)), objet = v => v && typeof v === "object" && !Array.isArray(v);
const erreur = (code, m) => Object.assign(new Error(m || code), {code}), post = async (u, o) => (await fetch(u, {method:"POST", body:JSON.stringify(o)})).json();
const parent = p => p.slice(0, p.lastIndexOf("/")), ECOUTES = new Set();
let {S, n:VU} = await (await fetch("/fs/tout")).json();
const previens = p => ECOUTES.forEach(e => { if (e.doc ? e.path === p : e.path === parent(p)) e.relance(); });
const pose = (p, d) => { if (d == null) delete S[p]; else S[p] = d; previens(p); };
(async function suis(){ for (;;){ try { const r = await (await fetch("/fs/depuis?n=" + VU)).json(); VU = r.n; r.ev.forEach(([p, d]) => { if (JSON.stringify(S[p] ?? null) !== JSON.stringify(d)) pose(p, d); }); } catch { return; } await new Promise(ok => setTimeout(ok, 40)); } })();

export const initializeFirestore = () => ({}), persistentLocalCache = () => ({}), persistentMultipleTabManager = () => ({});
export class FieldPath { constructor(...s){ this.s = s; } }
export const collection = (d, p) => ({path:p}), orderBy = f => ({tri:f}), query = (c, ...o) => Object.assign({}, c, ...o);
export const doc = (d, p) => { p = p || d.path + "/" + Math.random().toString(36).slice(2, 14); return {doc:true, path:p, id:p.split("/").pop()}; };
const meta = {fromCache:false, hasPendingWrites:false};
const vueDoc = (p, d = S[p]) => ({id:p.split("/").pop(), exists:() => d != null, data:() => copie(d), metadata:meta});
const vueCol = q => { let l = Object.keys(S).filter(p => parent(p) === q.path); l = q.tri ? l.filter(p => S[p][q.tri] !== undefined).sort((a, b) => S[a][q.tri] < S[b][q.tri] ? -1 : 1) : l.sort(); const docs = l.map(p => vueDoc(p)); return {docs, size:docs.length, empty:!docs.length, metadata:meta}; };
export const getDoc = async r => { const {d} = await (await fetch("/fs/doc?p=" + encodeURIComponent(r.path))).json(); return vueDoc(r.path, d); };
export const getDocs = async q => vueCol(q);
export const onSnapshot = (q, ...a) => { if (objet(a[0])) a.shift(); let en = false; const e = {doc:q.doc, path:q.path, relance(){ if (en) return; en = true; setTimeout(() => { en = false; if (ECOUTES.has(e)) a[0](q.doc ? vueDoc(q.path) : vueCol(q)); }, 0); }}; ECOUTES.add(e); e.relance(); return () => ECOUTES.delete(e); };

const chemins = a => { if (a.length > 1){ const l = []; for (let i = 0; i < a.length; i += 2) l.push([a[i] instanceof FieldPath ? a[i].s : a[i].split("."), copie(a[i + 1])]); return l; }
  return Object.entries(copie(a[0])).map(([k, v]) => { if (/[~*/[\]]/.test(k) || k.split(".").includes("")) throw erreur("invalid-argument", "champ " + k); return [k.split("."), v]; }); };
async function ecris(o){ const r = await post("/fs/ecris", [o]); if (r.err) throw erreur(r.err); r.docs.forEach(([p, d]) => pose(p, d)); }
export const setDoc = (r, d, o) => ecris({op:"set", p:r.path, d:copie(d), merge:!!(o && o.merge)});
export const updateDoc = async (r, ...a) => ecris({op:"update", p:r.path, champs:chemins(a)});
export const deleteDoc = r => ecris({op:"delete", p:r.path});
export const addDoc = async (c, d) => { const r = doc(c); await setDoc(r, d); return r; };
export async function runTransaction(db, fn){
  for (let essai = 0; essai < 5; essai++){
    const lus = {}, ecrits = [];
    const res = await fn({ get:async r => { if (ecrits.length) throw erreur("invalid-argument", "toutes les lectures doivent précéder les écritures");
        const {v, d} = await (await fetch("/fs/doc?p=" + encodeURIComponent(r.path))).json(); lus[r.path] = v; if (window.__LENT__) await new Promise(ok => setTimeout(ok, window.__LENT__)); return vueDoc(r.path, d); },
      set:(r, d) => { ecrits.push({op:"set", p:r.path, d:copie(d)}); }, delete:r => { ecrits.push({op:"delete", p:r.path}); } });
    const r = await post("/fs/ecris", ecrits.length ? [{lus}, ...ecrits] : [{lus}]);
    if (!r.err){ r.docs.forEach(([p, d]) => pose(p, d)); return res; }
    if (r.err !== "aborted") throw erreur(r.err);
    await new Promise(ok => setTimeout(ok, 20 + Math.random() * 40));
  }
  throw erreur("aborted");
}
