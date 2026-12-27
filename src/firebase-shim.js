/* Planner Crown — couche Firebase (Cloud Firestore + connexion Google), partagée par index.html et calculs.html.
   Elle recrée l'interface window.claude.use("db" | "user") utilisée par la page,
   au-dessus de Cloud Firestore et de la connexion Google (Firebase Auth). */
(function(){
  const FB_VERSION = "10.12.2";
  const FB_BASE = window.__FB_BASE__ || `https://www.gstatic.com/firebasejs/${FB_VERSION}`;
  const firebaseConfig = {
    apiKey: "AIzaSyBsN1rV_N9h-G2G-blu2q43b-iPG1YGTZ8",
    authDomain: "planner-crown.firebaseapp.com",
    projectId: "planner-crown",
    storageBucket: "planner-crown.firebasestorage.app",
    messagingSenderId: "978521794830",
    appId: "1:978521794830:web:095b92c86ed017b7f04f5f"
  };

  let ready = null, currentUser = null;

  /* ---------- écran de connexion ---------- */
  function styles(){
    if (document.getElementById("fbCss")) return;
    const css = document.createElement("style"); css.id = "fbCss";
    css.textContent = `
      #fbGate{position:fixed;inset:0;z-index:50;display:grid;place-items:center;background:var(--bg,#eef0f3);padding:16px}
      #fbGate .box{max-width:440px;width:100%;background:var(--panel,#fff);color:var(--ink,#1c2230);border:1px solid var(--line,#d6dae3);border-radius:12px;padding:24px;display:grid;gap:14px}
      #fbGate h2{margin:0;font-family:var(--f-display,Georgia,serif);font-size:1.6rem}
      #fbGate p{margin:0;color:var(--muted,#5d6577);font-size:14px;line-height:1.5}
      #fbGate .err{color:var(--off,#b23a3a);font-weight:600}
      #fbGate button{font:inherit;font-weight:600;padding:10px 16px;border-radius:8px;border:1px solid var(--brass,#9a6b12);background:var(--brass,#9a6b12);color:var(--panel,#fff);cursor:pointer;justify-self:start}
      #fbUser{font-size:12px;color:var(--muted,#5d6577);display:flex;gap:4px 8px;align-items:center;flex-wrap:wrap}
      #fbUser button{font:inherit;box-shadow:none;min-height:0;font-size:12px;border:none;background:none;color:var(--muted,#5d6577);text-decoration:underline;cursor:pointer;padding:0}
      #avMenu #fbUser{border-top:1px solid var(--line,#d6dae3);padding-top:10px;max-width:260px}
      #avMenu #fbUser span{overflow-wrap:anywhere}
      #bandeau{background:#7a4a08;color:#fff;font-size:13.5px;padding:7px 16px;text-align:center}`;
    document.head.appendChild(css);
  }
  function gate(){
    let el = document.getElementById("fbGate");
    if (el) return el;
    styles();
    el = document.createElement("div"); el.id = "fbGate";
    el.innerHTML = `<div class="box"><h2>Planner Crown</h2><p id="fbGateMsg">Connecte-toi avec ton compte Google pour ouvrir le planner.</p><button type="button" id="fbGateBtn">Se connecter avec Google</button></div>`;
    document.body.appendChild(el);
    return el;
  }
  /* bandeau en haut des deux pages */
  function bandeau(texte){
    let el = document.getElementById("bandeau"); if (!el && !texte) return;
    if (!el){ el = document.createElement("div"); el.id = "bandeau"; el.setAttribute("role", "status"); document.body.prepend(el); }
    styles(); el.textContent = texte; el.hidden = !texte;
  }
  /* adresse et déconnexion : dans le menu de l'avatar, pour que l'adresse ne parte pas avec les captures d'écran */
  function showUser(quitter, toutEnvoye){
    const menu = document.getElementById("avMenu"), host = menu || document.querySelector(".hright"); if (!host || document.getElementById("fbUser")) return;
    styles();
    const d = document.createElement("div"); d.id = "fbUser";
    d.innerHTML = `<span></span><button type="button">Se déconnecter</button>`;
    const info = d.querySelector("span"), b = d.querySelector("button"); let sur = false;
    if (menu) info.textContent = currentUser?.email || ""; else b.title = currentUser?.email || "";
    b.addEventListener("click", async () => {
      b.disabled = true; b.textContent = "Déconnexion…";
      if (!sur && !await toutEnvoye()){ sur = true; b.disabled = false; b.textContent = "Se déconnecter quand même"; info.textContent = "Des changements ne sont pas encore envoyés : ils seront perdus."; return; }
      await quitter();
    });
    host.appendChild(d);
  }

  /* ---------- adaptateur Firestore ---------- */
  function isPlain(v){ return v && typeof v === "object" && !Array.isArray(v) && Object.getPrototypeOf(v) === Object.prototype; }
  // la page attend qu'un update fusionne les objets imbriqués ; Firestore les remplace.
  // On aplatit donc en chemins de champs pour garder le même comportement.
  function flatten(obj, prefix, out){
    out = out || [];
    for (const k in obj){ const v = obj[k], p = prefix.concat(k);
      if (v === undefined) continue;
      if (isPlain(v) && Object.keys(v).length) flatten(v, p, out); else out.push([p, v]); }
    return out;
  }
  function mapErr(e){
    const code = e && e.code === "permission-denied" ? "invalid_argument"
      : e && e.code === "not-found" ? "invalid_argument"
      : e && e.code === "unavailable" ? "unavailable" : (e && e.code) || "unavailable";
    const err = new Error(e && e.code === "permission-denied" ? "droits insuffisants pour cette action" : e && e.message || String(e)); err.code = code; return err;
  }

  async function build(){
    const [{initializeApp}, F, A] = await Promise.all([
      import(`${FB_BASE}/firebase-app.js`),
      import(`${FB_BASE}/firebase-firestore.js`),
      import(`${FB_BASE}/firebase-auth.js`)
    ]);
    const app = initializeApp(firebaseConfig);
    /* mémoire locale (IndexedDB) : la page s'affiche tout de suite avec les dernières données connues, puis se met à jour.
       Sans IndexedDB (navigation privée de certains navigateurs), on garde le fonctionnement sans mémoire. */
    let fdb;
    try { fdb = F.initializeFirestore(app, { ignoreUndefinedProperties: true, localCache: F.persistentLocalCache({ tabManager: F.persistentMultipleTabManager() }) }); }
    catch(e){ console.warn("Mémoire locale indisponible", e); fdb = F.initializeFirestore(app, { ignoreUndefinedProperties: true }); }
    const auth = A.getAuth(app), attend = (p, ms) => Promise.race([p, new Promise((ok, ko) => setTimeout(() => ko(new Error("délai dépassé")), ms))]);
    /* copie locale : effacée à la déconnexion, et au chargement suivant si un autre onglet la tenait ouverte */
    const VIDER = "viderCopie", note = (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch {} };
    async function vider(){ note(VIDER, "1"); try { await F.terminate(fdb); await attend(F.clearIndexedDbPersistence(fdb), 3000); note(VIDER, null); } catch(e){ console.warn("Copie locale à vider au prochain chargement", e); } }
    let aVider = null; try { aVider = localStorage.getItem(VIDER); } catch {}
    if (aVider) try { await attend(F.clearIndexedDbPersistence(fdb), 3000); note(VIDER, null); } catch(e){ console.warn("Copie locale non vidée", e); }

    // attendre la session Google (persistée) ou la demander
    currentUser = await new Promise(res => { const off = A.onAuthStateChanged(auth, u => { off(); res(u); }); });
    if (!currentUser){
      const g = gate();
      currentUser = await new Promise(res => {
        g.querySelector("#fbGateBtn").addEventListener("click", async () => {
          try { const r = await A.signInWithPopup(auth, new A.GoogleAuthProvider()); res(r.user); }
          catch(e){ g.querySelector("#fbGateMsg").innerHTML = `<span class="err">Connexion impossible (${e.code || e.message}).</span> Réessaie, et autorise les fenêtres pop-up pour cette page.`; }
        });
      });
    }
    let parti = false;
    async function quitter(){ parti = true; await A.signOut(auth); await vider(); location.reload(); }
    A.onAuthStateChanged(auth, u => { if (!u && !parti){ parti = true; location.reload(); } });   /* déconnecté depuis un autre onglet */

    /* droits, d'après reglages/acces : « emails » = joueurs, « lecture » = lecture seule. Un compte qui entre sans être dans une liste
       est écrit dans les règles Firebase : c'est un responsable (« chef »). La vraie protection est dans ces règles. */
    const moiMail = (currentUser.email || "").toLowerCase(), dans = l => (Array.isArray(l) ? l : []).some(m => String(m || "").trim().toLowerCase() === moiMail);
    let acces = null, inscrit = false, doute = false; const surAcces = new Set();
    const role = () => !acces || doute ? "joueur" : dans(acces.chefs) ? "chef" : dans(acces.emails) ? "joueur" : dans(acces.lecture) ? "lecture" : "chef";
    const garde = () => { if (role() === "lecture") throw Object.assign(new Error("ton accès est en lecture seule"), {code:"lecture-seule"}); };
    const ecrit = async f => { garde(); try { return await f(); } catch(e){ throw mapErr(e); } };

    const wrapDoc = s => ({ id: s.id, exists: s.exists(), data: () => s.exists() ? s.data() : undefined, metadata: { fromCache: s.metadata.fromCache, hasPendingWrites: s.metadata.hasPendingWrites } });
    const wrapQuery = s => ({ docs: s.docs.map(wrapDoc), size: s.size, empty: s.empty, docChanges: () => [], metadata: { fromCache: s.metadata.fromCache, hasPendingWrites: s.metadata.hasPendingWrites } });

    function docRef(path){
      const r = F.doc(fdb, path);
      return {
        id: r.id, path,
        get: async () => { try { return wrapDoc(await F.getDoc(r)); } catch(e){ throw mapErr(e); } },
        set: (d, o) => ecrit(() => o && o.merge ? F.setDoc(r, d, {merge:true}) : F.setDoc(r, d)),   /* {merge:true} : fusionne champs et sous-objets */
        update: d => ecrit(async () => {
          const pairs = flatten(d, []); if (!pairs.length) return;
          const args = []; pairs.forEach(([p, v]) => args.push(new F.FieldPath(...p), v));
          await F.updateDoc(r, ...args);
        }),
        /* update garde les anciens sous-objets ; replace remplace en entier chaque champ donné (« a.b » vise le champ b de a) */
        replace: d => ecrit(() => F.updateDoc(r, d)),
        delete: () => ecrit(() => F.deleteDoc(r)),
        onSnapshot: (next, err) => F.onSnapshot(r, s => next(wrapDoc(s)), e => err && err(mapErr(e))),
        collection: sub => colRef(path + "/" + sub)
      };
    }
    function colRef(path, orderField){
      const c = F.collection(fdb, path);
      const q = () => orderField ? F.query(c, F.orderBy(orderField)) : c;
      return {
        path,
        doc: id => docRef(id ? path + "/" + id : F.doc(c).path),
        add: d => ecrit(async () => docRef((await F.addDoc(c, d)).path)),
        orderBy: f => colRef(path, f),
        get: async () => { try { return wrapQuery(await F.getDocs(q())); } catch(e){ throw mapErr(e); } },
        serveur: async () => { try { return wrapQuery(await F.getDocsFromServer(q())); } catch(e){ throw mapErr(e); } },   /* échoue sans réseau, au lieu de rendre la copie locale */
        onSnapshot: (next, err) => F.onSnapshot(q(), s => next(wrapQuery(s)), e => err && err(mapErr(e))),
        /* appelle fn une seule fois, dès que la copie locale est confirmée par le serveur (même si rien n'a changé : onSnapshot ne prévient pas dans ce cas) */
        onSync: fn => { let fini = false, stop = null; stop = F.onSnapshot(q(), { includeMetadataChanges: true }, s => { if (fini || s.metadata.fromCache) return; fini = true; if (stop) stop(); fn(); }, () => {}); if (fini) stop(); }
      };
    }
    /* lit puis écrit d'un seul geste : si un document lu change entre-temps, Firestore relance fn avec la nouvelle version.
       Toutes les lectures avant la première écriture. Sans réseau, échoue au lieu de garder l'écriture pour plus tard. */
    async function transaction(fn){
      garde();
      if (navigator.onLine === false) throw Object.assign(new Error("pas de connexion à internet"), {code:"unavailable"});
      const at = p => F.doc(fdb, p);
      try { return await F.runTransaction(fdb, t => fn({ get: async p => wrapDoc(await t.get(at(p))), set: (p, d) => { t.set(at(p), d); }, delete: p => { t.delete(at(p)); } })); }
      catch(e){ throw e && e.code === "unavailable" ? Object.assign(new Error("la base ne répond pas, réessaie"), {code:e.code}) : mapErr(e); }
    }
    /* écrit une liste [{p, d}] par paquets de 300, chacun en entier ou pas du tout ; d null = effacer */
    const lot = (ops, avance) => ecrit(async () => { for (let i = 0; i < ops.length; i += 300){ const b = F.writeBatch(fdb);
      ops.slice(i, i + 300).forEach(({p, d}) => d === null ? b.delete(F.doc(fdb, p)) : b.set(F.doc(fdb, p), d)); await b.commit(); if (avance) avance(Math.min(ops.length, i + 300)); } });
    /* nouvelles règles publiées ? Elles interdisent de lire « regles » ; les anciennes laissent passer. null : pas de réponse */
    const reglesAJour = async () => { try { await F.getDocFromServer(F.doc(fdb, "regles/essai")); return false; } catch(e){ return e && e.code === "permission-denied" ? true : null; } };
    const dbApi = { doc: docRef, collection: p => colRef(p), transaction, lot, role, reglesAJour, surAcces: f => { surAcces.add(f); f(); }, acces: () => acces || {}, email: moiMail };

    // vérifier que ce compte a accès : réponse du serveur, ou copie locale s'il ne répond pas
    function refuse(){
      const g = gate();
      g.querySelector("#fbGateMsg").innerHTML = `<span class="err">Le compte ${currentUser.email} n'a pas accès à ce planner.</span> Demande à Emeline d'ajouter cette adresse, ou connecte-toi avec un autre compte.`;
      const b = g.querySelector("#fbGateBtn"); b.textContent = "Changer de compte";
      b.replaceWith(b.cloneNode(true)); g.querySelector("#fbGateBtn").addEventListener("click", quitter);
      vider();
    }
    const entre = await new Promise(ok => {
      const ref = F.doc(fdb, "reglages/acces"), non = e => { if (e && e.code === "permission-denied"){ refuse(); ok(false); } else ok(true); };
      let t = null; setTimeout(() => ok(true), 10000);
      F.onSnapshot(ref, { includeMetadataChanges: true }, s => {
        if (s.metadata.fromCache && !s.exists()) return;
        const neuf = s.exists() ? s.data() : {}, change = JSON.stringify(neuf) !== JSON.stringify(acces); acces = neuf;
        const la = dans(acces.emails) || dans(acces.lecture), previens = () => { bandeau(role() === "lecture" ? "Lecture seule : tu peux tout consulter, mais tes changements ne sont pas enregistrés." : ""); surAcces.forEach(f => f()); };
        if (inscrit && !la){ doute = true; F.getDocFromServer(F.doc(fdb, "reglages/essai")).then(() => { doute = false; previens(); }, non); }   /* retiré de la liste pendant la visite : le serveur dit s'il entre encore (document jamais écouté : la réponse est toujours fraîche) */
        inscrit = la; if (change) previens();
        if (!s.metadata.fromCache) ok(true); else if (!t) t = setTimeout(() => ok(true), navigator.onLine === false ? 0 : 2500);
      }, non);
    });
    if (!entre) return new Promise(() => {}); // reste bloqué sur l'écran
    const g = document.getElementById("fbGate"); if (g) g.remove();
    showUser(quitter, () => attend(F.waitForPendingWrites(fdb), 4000).then(() => true, () => false));
    return dbApi;
  }

  window.claude = {
    use: async name => {
      if (name === "db"){ if (!ready) ready = build().catch(e => { console.error(e); return null; }); return ready; }
      return null;
    }
  };
})();
