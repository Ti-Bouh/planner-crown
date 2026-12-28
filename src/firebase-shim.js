/* Planner Crown — couche Firebase (Cloud Firestore + connexion Google), partagée par index.html et calculs.html.
   Elle recrée l'interface window.claude.use("db" | "user") utilisée par la page,
   au-dessus de Cloud Firestore et de la connexion Google (Firebase Auth). */
(function(){
  const FB_VERSION = "10.12.2";
  const FB_BASE = window.__FB_BASE__ || `https://www.gstatic.com/firebasejs/${FB_VERSION}`, FB_REST = window.__FB_REST__ || "https://firestore.googleapis.com";   /* __FB_…__ : essais seulement */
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
  const MAJ = "_maj";   /* heure du serveur posée à chaque écriture : voir « lectures réduites » */
  /* le quota gratuit repart à minuit, heure du Pacifique */
  const reprise = () => { const [h, m] = new Date().toLocaleTimeString("en-GB", { timeZone: "America/Los_Angeles", hour12: false }).split(":").map(Number); return new Date(Date.now() + (1440 - h * 60 - m) * 6e4).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }); };
  function mapErr(e){
    const code = e && e.code === "permission-denied" ? "invalid_argument"
      : e && e.code === "not-found" ? "invalid_argument"
      : e && e.code === "unavailable" ? "unavailable" : (e && e.code) || "unavailable";
    const err = new Error(e && e.code === "permission-denied" ? "droits insuffisants pour cette action" : e && e.code === "resource-exhausted" ? `le quota gratuit de la base est atteint pour aujourd'hui, réessaie après ${reprise()}` : e && e.message || String(e)); err.code = code; return err;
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
    const toutRelire = () => { try { Object.keys(localStorage).filter(k => k.startsWith("synchro:")).forEach(k => localStorage.removeItem(k)); } catch {} };
    const efface = async () => { toutRelire(); await attend(F.clearIndexedDbPersistence(fdb), 3000); note(VIDER, null); };
    async function vider(){ note(VIDER, "1"); try { await F.terminate(fdb); await efface(); } catch(e){ console.warn("Copie locale à vider au prochain chargement", e); } }
    let aVider = null; try { aVider = localStorage.getItem(VIDER); } catch {}
    if (aVider) try { await efface(); } catch(e){ console.warn("Copie locale non vidée", e); }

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
    /* bandeau : la base ne répond plus (vu sur l'écoute de reglages/acces), ou une écoute s'est arrêtée */
    let joint = null, alerte = "", arret = "", minuterie = null, jointLe = 0, enSouffrance = 0;
    const surEtat = new Set(), annonce = () => { surEtat.forEach(f => f()); bandeau(arret || alerte || (enSouffrance ? "Tes derniers changements ne sont pas encore enregistrés : la base ne répond pas à leur envoi. Ils sont gardés sur cet appareil et partiront dès que possible." : "") || (role() === "lecture" ? "Lecture seule : tu peux tout consulter, mais tes changements ne sont pas enregistrés." : "")); };
    const QUOTA = () => `Données non à jour : le quota gratuit de la base est atteint pour aujourd'hui. Recharge la page après ${reprise()}.`;
    function signale(e){ if (parti) return; const c = e && e.code; arret = c === "resource-exhausted" ? QUOTA() : c === "permission-denied" ? "Données non à jour : une partie de la base a refusé de répondre. Recharge la page." : "Données non à jour : une partie de la base ne répond plus. Recharge la page."; annonce(); }
    function contact(oui){
      if (oui === joint) return; if (joint) jointLe = Date.now(); joint = oui; clearTimeout(minuterie);
      if (oui){ alerte = ""; annonce(); if (jointLe) setTimeout(() => revoit(true), 3000); } else minuterie = setTimeout(cherche, 10000);
    }
    async function cherche(){   /* pourquoi la base ne répond pas : internet, quota du jour, ou panne */
      let cause = "internet";
      if (navigator.onLine !== false) try {
        const r = await attend(fetch(`${FB_REST}/v1/projects/${firebaseConfig.projectId}/databases/(default)/documents/reglages/acces`, { headers: { Authorization: "Bearer " + await currentUser.getIdToken() } }), 8000);
        cause = r.status === 429 ? "quota" : "panne"; } catch {}
      if (joint || parti) return; const h = jointLe ? " de " + new Date(jointLe).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }) : " de ta dernière visite";
      alerte = cause === "quota" ? QUOTA() : `${cause === "internet" ? "Pas de connexion à internet" : "La base ne répond pas"} : tu vois les données${h}. Tes changements restent sur cet appareil et partiront au retour de la connexion.`;
      annonce(); minuterie = setTimeout(cherche, 60000);
    }
    contact(false);
    const garde = () => { if (role() === "lecture") throw Object.assign(new Error("ton accès est en lecture seule"), {code:"lecture-seule"}); };
    /* écriture sans réponse alors que la connexion est bonne (quota d'écritures dépassé) : le bandeau le dit au bout de 10 à 20 secondes */
    function suit(p){ let n = 0; const t = setInterval(() => { n = joint ? n + 1 : 0; if (n === 2){ enSouffrance++; clearInterval(t); annonce(); } }, 10000), fini = () => { clearInterval(t); if (n === 2){ enSouffrance--; annonce(); } }; p.then(fini, fini); return p; }
    const ecrit = async f => { garde(); try { return await suit(f()); } catch(e){ throw mapErr(e); } };

    const donnees = s => { const d = s.data(); if (d) delete d[MAJ]; return d; };   /* la page ne voit jamais _maj */
    const wrapDoc = s => ({ id: s.id, exists: s.exists(), data: () => donnees(s), metadata: { fromCache: s.metadata.fromCache, hasPendingWrites: s.metadata.hasPendingWrites } });
    const wrapQuery = (s, ancien = s.metadata.fromCache) => ({ docs: s.docs.map(wrapDoc), size: s.size, empty: s.empty, docChanges: () => [], metadata: { fromCache: ancien, hasPendingWrites: s.metadata.hasPendingWrites } });

    /* ---------- lectures réduites ----------
       Firestore compte une lecture par document reçu, et recompte toute la collection après 30 minutes d'absence. Les grosses collections (LEGER)
       sont donc lues dans la copie locale ; le serveur n'envoie que ce qui a bougé depuis la dernière visite :
       - chaque écriture porte l'heure du serveur dans « _maj » : on demande les documents plus récents que le dernier reçu ;
       - une suppression laisse une trace dans « supprimes » {l:[chemins], _maj}, demandée de la même façon ;
       - localStorage « synchro:<collection> » {t : dernier _maj reçu, n : nombre de documents, plein : dernière lecture complète, compte : dernière vérification}.
       Tout est relu à la première visite, quand la copie locale est incomplète, 3 jours après la première lecture puis tous les 14 jours, et si le
       nombre de documents, vérifié une fois par jour, n'est pas celui du serveur. Seule une modification écrite sans « _maj » attend cette
       relecture : les règles Firebase (firestore.rules) les refusent, sauf dans la console. */
    const LEGER = /^(?:renseignements|fichesVilles|classements|fiches\/[^/]+\/villes|operations\/[^/]+\/(?:cibles|vagues|affectations|journal))$/;
    const TRACES = "supprimes", JOUR = 864e5, MARGE = 600, leger = p => LEGER.test(p), dossier = p => p.slice(0, p.lastIndexOf("/"));
    const tampon = (p, d) => leger(dossier(p)) ? { ...d, [MAJ]: F.serverTimestamp() } : d, trace = l => ({ l, [MAJ]: F.serverTimestamp() }), neuveTrace = () => F.doc(F.collection(fdb, TRACES));
    const memoLit = p => { try { const e = JSON.parse(localStorage.getItem("synchro:" + p)); return e && e.v === 1 ? e : null; } catch { return null; } }, memoPose = (p, e) => note("synchro:" + p, JSON.stringify(e));
    const apres = (a, b) => a[0] > b[0] || (a[0] === b[0] && a[1] > b[1]);
    const dernier = (docs, t) => { docs.forEach(d => { const m = d.metadata.hasPendingWrites ? null : d.get(MAJ); if (m && m.seconds && apres([m.seconds, m.nanoseconds], t)) t = [m.seconds, m.nanoseconds]; }); return t; };
    /* une écriture peut arriver un peu après une autre plus récente : tant que le dernier _maj a moins de dix minutes, on redemande aussi les dix minutes d'avant */
    const depuis = e => F.where(MAJ, ">", e.sur ? new F.Timestamp(e.t[0], e.t[1]) : new F.Timestamp(Math.max(0, e.t[0] - MARGE), 0));
    const avance = (e, t) => { if (apres(t, e.t)) Object.assign(e, { t, vu: Date.now(), sur: false }); else if (Date.now() - e.vu > MARGE * 1000) e.sur = true; };
    const neuf = t => ({ v: 1, t, n: 0, plein: Date.now(), compte: Date.now(), vu: Date.now(), sur: false });

    /* suppressions faites par les autres : la copie locale les oublie */
    const suivis = new Map(), aOublier = new Set(); let tracesP = null, tracesOk = false;
    const traces = () => tracesP || (tracesP = suitTraces());
    async function suitTraces(){   /* rend vrai si la copie locale peut servir : aucune suppression manquée depuis la dernière visite */
      const c = F.collection(fdb, TRACES); let e = memoLit(TRACES); const connue = !!e && Date.now() - e.plein < 30 * JOUR;
      if (!connue) try { e = neuf(dernier((await attend(F.getDocsFromServer(F.query(c, F.orderBy(MAJ, "desc"), F.limit(1))), 8000)).docs, [0, 0])); } catch { return false; }
      let file = Promise.resolve();
      F.onSnapshot(F.query(c, depuis(e)), { includeMetadataChanges: true }, s => {
        s.docChanges().forEach(k => { if (k.type === "added") (k.doc.data().l || []).forEach(p => aOublier.add(p)); });
        if (s.metadata.fromCache) return; const t = dernier(s.docs, e.t);
        file = file.then(oublie).then(() => { if (aOublier.size) return; avance(e, t); e.plein = Date.now(); memoPose(TRACES, e); tracesOk = true; suivis.forEach(x => { enPhase(x); allege(x); }); });
      }, signale);
      return connue;
    }
    async function oublie(){   /* le serveur confirme avant : le document a pu être remis entre-temps */
      const l = [...aOublier]; for (let i = 0; i < l.length; i += 25) await Promise.all(l.slice(i, i + 25).map(async p => {
        const r = F.doc(fdb, p), x = suivis.get(dossier(p)), id = p.slice(p.lastIndexOf("/") + 1); let d = null; try { d = await F.getDocFromCache(r); } catch {}
        const affiche = !!x && !!x.vue && x.vue.docs.some(k => k.id === id);   /* un autre onglet a pu mettre la copie locale à jour sans que cette page le sache */
        try { if (affiche || (d && d.exists())) await F.getDocFromServer(r); aOublier.delete(p); } catch {} }));
    }

    /* un suivi par collection, partagé par toutes ses écoutes : « vue » = la copie locale, « source » = ce qui la tient à jour.
       Une même requête ne sert jamais aux deux : Firebase se trompe alors de compte quand un autre onglet l'écoute aussi (SDK 10.12.2,
       syncEngineApplyActiveTargetsChange et triggerRemoteStoreUnlisten). TOUT demande donc la même collection autrement : tous les noms à partir de l'espace
       (une limite ne convient pas, Firestore la refuse au-delà de 10 000). */
    const TOUT = c => F.query(c, F.where(F.documentId(), ">=", " "));
    function suivi(path){
      let x = suivis.get(path);
      if (!x){ x = { path, c: F.collection(fdb, path), n: 0, ok: false, e: null, vue: null, source: null, stopVue: null, clients: new Set(), attente: [], erreurs: new Set() }; suivis.set(path, x); x.pret = demarre(x); }
      x.n++; return x;
    }
    const phase = x => x.ok && (x.entier || tracesOk);   /* une lecture complète voit elle-même les suppressions */
    function lache(x){ if (--x.n) return; x.fini = true; if (suivis.get(x.path) === x) suivis.delete(x.path); if (x.stopVue) x.stopVue(); if (x.source) x.source(); }
    async function demarre(x){
      const e = memoLit(x.path), sures = await traces(); if (x.fini) return;
      await regarde(x);
      if (x.fini) return;
      if (sures && e && x.vue && x.vue.size >= e.n && Date.now() - e.plein < (e.jours || 14) * JOUR){ x.e = e; partiel(x); } else await complet(x);
    }
    const regarde = x => new Promise(ok => { x.stopVue = F.onSnapshot(x.c, { source: "cache", includeMetadataChanges: true }, s => { x.vue = s; if (x.ok && x.e && s.size !== x.e.n){ x.e.n = s.size; memoPose(x.path, x.e); } ok(); }, ok); });
    function partiel(x){
      x.entier = false;
      x.source = F.onSnapshot(F.query(x.c, depuis(x.e)), { includeMetadataChanges: true }, s => { x.ok = !s.metadata.fromCache; if (x.ok){ avance(x.e, dernier(s.docs, x.e.t)); aJour(x); } }, e => panne(x, e));
    }
    function complet(x){   /* tout relire, puis passer à l'écoute légère */
      if (x.source) x.source(); x.ok = false; x.e = null; x.entier = true; const jours = memoLit(x.path) ? 14 : 3;
      return new Promise(ok => { x.source = F.onSnapshot(TOUT(x.c), { includeMetadataChanges: true }, s => { ok(); x.ok = !s.metadata.fromCache; if (x.ok){ x.e = x.e || { ...neuf([0, 0]), jours }; avance(x.e, dernier(s.docs, x.e.t)); aJour(x); allege(x); } }, e => { ok(); panne(x, e); }); });
    }
    function allege(x){   /* cinq secondes plus tard, pour ne pas ralentir le premier affichage */
      if (!x.entier || x.prevu) return; x.prevu = true;
      setTimeout(() => { x.prevu = false; if (!x.fini && x.entier && x.ok && tracesOk){ x.source(); partiel(x); } }, 5000);
    }
    function aJour(x){ if (x.vue) x.e.n = x.vue.size; memoPose(x.path, x.e); enPhase(x); if (Date.now() - x.e.compte > JOUR) verifie(x); }
    function enPhase(x){ if (phase(x)) x.attente.splice(0).forEach(f => f()); }
    setInterval(() => suivis.forEach(x => { if (phase(x)){ avance(x.e, x.e.t); memoPose(x.path, x.e); } }), 11 * 6e4);   /* page restée ouverte : la prochaine visite n'aura rien à redemander */
    const quandAJour = x => new Promise(ok => { x.attente.push(ok); enPhase(x); });
    async function verifie(x){
      if (x.verif || Date.now() - (x.verifLe || 0) < 6e5) return; x.verif = true; x.verifLe = Date.now();   /* au plus un essai toutes les dix minutes : quota dépassé, le compte est refusé */
      try { for (let essai = 0; essai < 2; essai++){
        await attend(F.waitForPendingWrites(fdb), 10000); const n = (await F.getCountFromServer(x.c)).data().count; if (x.fini || !x.ok) break;
        if (n === x.vue.size){ x.e.compte = Date.now(); memoPose(x.path, x.e); break; }
        if (essai){ console.warn(`${x.path} : ${x.vue.size} documents ici, ${n} sur le serveur. Tout est relu.`); complet(x); break; }
        await new Promise(ok => setTimeout(ok, 5000));   /* un ajout a pu passer entre les deux comptes */
      } } catch {}
      x.verif = false;
    }
    function panne(x, e){ x.ok = false; signale(e); x.erreurs.forEach(f => f(mapErr(e))); }
    const pareil = (a, b) => !!a && JSON.stringify(donnees(a)) === JSON.stringify(donnees(b));
    function ecoute(path, q, next, err){
      const x = suivi(path); let avant = null, fini = false; if (err) x.erreurs.add(err);
      const k = { stop: null, lance(){ k.stop = F.onSnapshot(q, { source: "cache" }, s => {   /* le serveur a seulement daté notre écriture, ou la vue vient d'être refaite à l'identique : rien à redessiner */
        const rien = !!avant && s.size === avant.size && s.docChanges().every(c => c.type !== "removed" && pareil(avant.get(c.doc.id), c.doc)); avant = new Map(s.docs.map(d => [d.id, d]));
        if (!rien) next(wrapQuery(s, !phase(x))); }, e => err && err(mapErr(e))); } };
      x.pret.then(() => { if (!fini){ x.clients.add(k); k.lance(); } });
      return () => { if (fini) return; fini = true; x.clients.delete(k); if (k.stop) k.stop(); if (err) x.erreurs.delete(err); lache(x); };
    }
    /* Avec deux onglets ouverts, Firebase peut oublier de prévenir l'un d'eux d'un changement arrivé pendant une écriture. En revenant sur la page (au plus
       une fois par minute) et après une coupure, chaque vue est comparée à la copie locale, sans rien demander au serveur, et refaite si elle diffère. */
    let revuLe = Date.now();
    async function revoit(tout){
      if (parti || (!tout && Date.now() - revuLe < 60000)) return; revuLe = Date.now();
      for (const x of [...suivis.values()]){
        if (!x.vue) continue; let s = null; try { s = await F.getDocsFromCache(x.c); } catch {} if (!s || x.fini) continue;
        const la = new Map(x.vue.docs.map(d => [d.id, d])); if (s.size === la.size && s.docs.every(d => pareil(la.get(d.id), d))) continue;
        x.clients.forEach(k => k.stop && k.stop()); x.stopVue(); regarde(x); x.clients.forEach(k => k.lance());
      }
    }
    window.addEventListener("focus", () => revoit()); document.addEventListener("visibilitychange", () => { if (!document.hidden) revoit(); });
    async function lit(path, q){   /* à jour, sans tout relire ; si le serveur tarde, lecture ordinaire */
      const x = suivi(path);
      try { await x.pret; await attend(quandAJour(x), 10000); return wrapQuery(await F.getDocsFromCache(q), false); }
      catch { const s = await F.getDocs(TOUT(x.c)); return wrapQuery(await F.getDocsFromCache(q), s.metadata.fromCache); } finally { lache(x); }
    }

    function docRef(path){
      const r = F.doc(fdb, path);
      return {
        id: r.id, path,
        get: async () => { try { return wrapDoc(await F.getDoc(r)); } catch(e){ throw mapErr(e); } },
        set: (d, o) => ecrit(() => o && o.merge ? F.setDoc(r, tampon(path, d), {merge:true}) : F.setDoc(r, tampon(path, d))),   /* {merge:true} : fusionne champs et sous-objets */
        update: d => ecrit(async () => {
          const pairs = flatten(d, []); if (!pairs.length) return;
          const args = []; pairs.forEach(([p, v]) => args.push(new F.FieldPath(...p), v)); if (leger(dossier(path))) args.push(new F.FieldPath(MAJ), F.serverTimestamp());
          await F.updateDoc(r, ...args);
        }),
        /* update garde les anciens sous-objets ; replace remplace en entier chaque champ donné (« a.b » vise le champ b de a) */
        replace: d => ecrit(() => F.updateDoc(r, tampon(path, d))),
        delete: () => ecrit(() => { if (!leger(dossier(path))) return F.deleteDoc(r); const b = F.writeBatch(fdb); b.delete(r); b.set(neuveTrace(), trace([path])); return b.commit(); }),
        onSnapshot: (next, err) => F.onSnapshot(r, s => next(wrapDoc(s)), e => { signale(e); if (err) err(mapErr(e)); }),
        collection: sub => colRef(path + "/" + sub)
      };
    }
    function colRef(path, orderField){
      const c = F.collection(fdb, path);
      const q = () => orderField ? F.query(c, F.orderBy(orderField)) : c;
      return {
        path,
        doc: id => docRef(id ? path + "/" + id : F.doc(c).path),
        add: d => ecrit(async () => docRef((await F.addDoc(c, tampon(path + "/", d))).path)),
        orderBy: f => colRef(path, f),
        get: async () => { try { return leger(path) ? await lit(path, q()) : wrapQuery(await F.getDocs(q())); } catch(e){ throw mapErr(e); } },
        serveur: async () => { try { return wrapQuery(await F.getDocsFromServer(TOUT(c))); } catch(e){ throw mapErr(e); } },   /* échoue sans réseau, au lieu de rendre la copie locale */
        onSnapshot: (next, err) => leger(path) ? ecoute(path, q(), next, err) : F.onSnapshot(q(), s => next(wrapQuery(s)), e => { signale(e); if (err) err(mapErr(e)); }),
        /* appelle fn une seule fois, dès que la copie locale est confirmée par le serveur (même si rien n'a changé : onSnapshot ne prévient pas dans ce cas) */
        onSync: fn => { if (leger(path)){ const x = suivi(path); quandAJour(x).then(() => { lache(x); fn(); }); return; } let fini = false, stop = null; stop = F.onSnapshot(q(), { includeMetadataChanges: true }, s => { if (fini || s.metadata.fromCache) return; fini = true; if (stop) stop(); fn(); }, () => {}); if (fini) stop(); }
      };
    }
    /* lit puis écrit d'un seul geste : si un document lu change entre-temps, Firestore relance fn avec la nouvelle version.
       Toutes les lectures avant la première écriture. Sans réseau, échoue au lieu de garder l'écriture pour plus tard.
       Quota de lectures du jour dépassé : Firestore refuse ces relectures mais sert encore les écoutes (constaté sur la vraie base le 27/12/2026), et les
       écritures ont leur propre quota. fn lit alors la copie locale, tenue à jour par les écoutes, au lieu de bloquer toute l'équipe jusqu'au lendemain. */
    let epuise = 0;
    const at = p => F.doc(fdb, p), geste = (t, get) => ({ get, set: (p, d) => { t.set(at(p), tampon(p, d)); }, delete: p => { t.delete(at(p)); if (leger(dossier(p))) t.set(neuveTrace(), trace([p])); } });
    async function transaction(fn){
      garde();
      if (navigator.onLine === false) throw Object.assign(new Error("pas de connexion à internet"), {code:"unavailable"});
      const sansQuota = () => Date.now() - epuise < 6e5;   /* nouvel essai dix minutes plus tard */
      if (!sansQuota()) try {
        return await F.runTransaction(fdb, t => fn(geste(t, async p => { try { return wrapDoc(await t.get(at(p))); } catch(e){ if (e && e.code === "resource-exhausted"){ epuise = Date.now(); throw new Error("quota"); } throw e; } }))); }   /* erreur sans code : Firebase n'insiste pas pendant sept secondes */
      catch(e){ if (!sansQuota()) throw e && e.code === "unavailable" ? Object.assign(new Error("la base ne répond pas, réessaie"), {code:e.code}) : mapErr(e); }
      if (arret || !joint) throw mapErr({code:"resource-exhausted"});   /* écoutes arrêtées aussi : la copie locale n'est plus à jour */
      const b = F.writeBatch(fdb), absent = p => ({ id: at(p).id, exists: false, data: () => undefined, metadata: { fromCache: true, hasPendingWrites: false } });
      const r = await fn(geste(b, async p => { try { return wrapDoc(await F.getDocFromCache(at(p))); } catch { return absent(p); } }));
      await Promise.race([ecrit(() => b.commit()), new Promise(ok => setTimeout(ok, 10000))]); return r;
    }
    /* écrit une liste [{p, d}] par paquets de 300, chacun en entier ou pas du tout ; d null = effacer ; m vrai = ne changer que les champs donnés */
    const lot = async (ops, avance) => { garde(); try { for (let i = 0; i < ops.length; i += 300){ const b = F.writeBatch(fdb);
      const l = ops.slice(i, i + 300), otes = l.filter(({p, d}) => d === null && leger(dossier(p))).map(({p}) => p); l.forEach(({p, d, m}) => d === null ? b.delete(F.doc(fdb, p)) : b.set(F.doc(fdb, p), tampon(p, d), {merge:!!m})); if (otes.length) b.set(neuveTrace(), trace(otes)); await suit(b.commit()); if (avance) avance(Math.min(ops.length, i + 300)); } } catch(e){ throw mapErr(e); } };
    /* nouvelles règles publiées ? Elles interdisent de lire « regles » ; les anciennes laissent passer. null : pas de réponse */
    const reglesAJour = async () => { try { await F.getDocFromServer(F.doc(fdb, "regles/essai")); return false; } catch(e){ return e && e.code === "permission-denied" ? true : null; } };
    const dbApi = { doc: docRef, collection: p => colRef(p), transaction, lot, role, reglesAJour, toutRelire, coupee: () => !!(arret || alerte || enSouffrance), surEtat: f => surEtat.add(f), surAcces: f => { surAcces.add(f); f(); }, acces: () => acces || {}, email: moiMail };

    // vérifier que ce compte a accès : réponse du serveur, ou copie locale s'il ne répond pas
    function refuse(){
      if (parti) return;   /* deux écoutes peuvent être refusées en même temps */
      const g = gate();
      g.querySelector("#fbGateMsg").innerHTML = `<span class="err">Le compte ${currentUser.email} n'a pas accès à ce planner.</span> Demande à Emeline d'ajouter cette adresse, ou connecte-toi avec un autre compte.`;
      const b = g.querySelector("#fbGateBtn"); b.textContent = "Changer de compte";
      b.replaceWith(b.cloneNode(true)); g.querySelector("#fbGateBtn").addEventListener("click", quitter);
      parti = true; vider();
    }
    const entre = await new Promise(ok => {
      const ref = F.doc(fdb, "reglages/acces"), non = e => { if (e && e.code === "permission-denied"){ refuse(); ok(false); } else { signale(e); ok(true); } };
      let t = null; setTimeout(() => ok(true), 10000);
      F.onSnapshot(ref, { includeMetadataChanges: true }, s => {
        contact(!s.metadata.fromCache); if (s.metadata.fromCache && !s.exists()) return;
        const neuf = s.exists() ? s.data() : {}, change = JSON.stringify(neuf) !== JSON.stringify(acces); acces = neuf;
        const la = dans(acces.emails) || dans(acces.lecture), previens = () => { annonce(); surAcces.forEach(f => f()); };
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
