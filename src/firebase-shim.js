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
      #fbUser{font-size:12px;color:var(--muted,#5d6577);display:flex;gap:8px;align-items:center}
      #fbUser button{font:inherit;box-shadow:none;min-height:0;font-size:12px;border:none;background:none;color:var(--muted,#5d6577);text-decoration:underline;cursor:pointer;padding:0}`;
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
  function showUserBadge(auth, signOut){
    const host = document.querySelector(".hright"); if (!host || document.getElementById("fbUser")) return;
    styles();
    const d = document.createElement("div"); d.id = "fbUser";
    d.innerHTML = `<span></span><button type="button">Se déconnecter</button>`;
    d.querySelector("span").textContent = currentUser?.email || "";
    d.querySelector("button").addEventListener("click", async () => { await signOut(auth); location.reload(); });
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
    const err = new Error(e && e.message || String(e)); err.code = code; return err;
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
    const auth = A.getAuth(app);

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

    const wrapDoc = s => ({ id: s.id, exists: s.exists(), data: () => s.exists() ? s.data() : undefined, metadata: { fromCache: s.metadata.fromCache, hasPendingWrites: s.metadata.hasPendingWrites } });
    const wrapQuery = s => ({ docs: s.docs.map(wrapDoc), size: s.size, empty: s.empty, docChanges: () => [], metadata: { fromCache: s.metadata.fromCache, hasPendingWrites: s.metadata.hasPendingWrites } });

    function docRef(path){
      const r = F.doc(fdb, path);
      return {
        id: r.id, path,
        get: async () => { try { return wrapDoc(await F.getDoc(r)); } catch(e){ throw mapErr(e); } },
        set: async (d, o) => { try { if (o && o.merge) await F.setDoc(r, d, {merge:true}); else await F.setDoc(r, d); } catch(e){ throw mapErr(e); } },   /* {merge:true} : fusionne champs et sous-objets */
        update: async d => { try {
          const pairs = flatten(d, []); if (!pairs.length) return;
          const args = []; pairs.forEach(([p, v]) => args.push(new F.FieldPath(...p), v));
          await F.updateDoc(r, ...args);
        } catch(e){ throw mapErr(e); } },
        /* update garde les anciens sous-objets ; replace remplace en entier chaque champ donné (« a.b » vise le champ b de a) */
        replace: async d => { try { await F.updateDoc(r, d); } catch(e){ throw mapErr(e); } },
        delete: async () => { try { await F.deleteDoc(r); } catch(e){ throw mapErr(e); } },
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
        add: async d => { try { const r = await F.addDoc(c, d); return docRef(r.path); } catch(e){ throw mapErr(e); } },
        orderBy: f => colRef(path, f),
        get: async () => { try { return wrapQuery(await F.getDocs(q())); } catch(e){ throw mapErr(e); } },
        onSnapshot: (next, err) => F.onSnapshot(q(), s => next(wrapQuery(s)), e => err && err(mapErr(e))),
        /* appelle fn une seule fois, dès que la copie locale est confirmée par le serveur (même si rien n'a changé : onSnapshot ne prévient pas dans ce cas) */
        onSync: fn => { let fini = false, stop = null; stop = F.onSnapshot(q(), { includeMetadataChanges: true }, s => { if (fini || s.metadata.fromCache) return; fini = true; if (stop) stop(); fn(); }, () => {}); if (fini) stop(); }
      };
    }
    /* lit puis écrit d'un seul geste : si un document lu change entre-temps, Firestore relance fn avec la nouvelle version.
       Toutes les lectures avant la première écriture. Sans réseau, échoue au lieu de garder l'écriture pour plus tard. */
    async function transaction(fn){
      if (navigator.onLine === false) throw Object.assign(new Error("pas de connexion à internet"), {code:"unavailable"});
      const at = p => F.doc(fdb, p);
      try { return await F.runTransaction(fdb, t => fn({ get: async p => wrapDoc(await t.get(at(p))), set: (p, d) => { t.set(at(p), d); }, delete: p => { t.delete(at(p)); } })); }
      catch(e){ throw e && e.code === "unavailable" ? Object.assign(new Error("la base ne répond pas, réessaie"), {code:e.code}) : mapErr(e); }
    }
    const dbApi = { doc: docRef, collection: p => colRef(p), transaction, email: (currentUser && currentUser.email || "").toLowerCase() };

    // vérifier que ce compte a accès
    try { await F.getDoc(F.doc(fdb, "reglages/acces")); }
    catch(e){
      if (e && e.code === "permission-denied"){
        const g = gate();
        g.querySelector("#fbGateMsg").innerHTML = `<span class="err">Le compte ${currentUser.email} n'a pas accès à ce planner.</span> Demande à Emeline d'ajouter cette adresse, ou connecte-toi avec un autre compte.`;
        const b = g.querySelector("#fbGateBtn"); b.textContent = "Changer de compte";
        b.replaceWith(b.cloneNode(true)); g.querySelector("#fbGateBtn").addEventListener("click", async () => { await A.signOut(auth); location.reload(); });
        return new Promise(() => {}); // reste bloqué sur l'écran
      }
    }
    const g = document.getElementById("fbGate"); if (g) g.remove();
    showUserBadge(auth, A.signOut);
    return dbApi;
  }

  window.claude = {
    use: async name => {
      if (name === "db"){ if (!ready) ready = build().catch(e => { console.error(e); return null; }); return ready; }
      return null;
    }
  };
})();
