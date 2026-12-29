/* Contrôle du message d'un joueur avant copie ou téléchargement.
   Ce fichier RELIT le texte fini et le compare aux données brutes de l'opération. Il n'appelle volontairement aucune
   fonction de l'export (msgRows, envChateaux, buildShare…) : une erreur dans l'export ne doit pas se retrouver ici. */
(() => {
  const TYPES = {siege:"SIEGE", assaut:"ASSAULT", cata:"CATA"};
  const heure = t => { const p = String(t || "").split(":"); return p.length < 2 ? "" : [p[0], p[1], p[2] || "00"].map(x => x.slice(0, 2).padStart(2, "0")).join(":"); };
  const plusUne = t => { if (!heure(t)) return ""; const p = heure(t).split(":").map(Number), s = (p[0] * 3600 + p[1] * 60 + p[2] + 1) % 86400; return heure([Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].join(":")); };
  /* jour d'arrivée, compté en jours après celui de l'opé : celui de la vague ; une heure changée sur l'envoi, ou celle du sénateur, tombe à moins de 12 h de l'heure qu'elle remplace */
  const min = t => { const p = heure(t).split(":").map(Number); return p[0] * 60 + p[1] + p[2] / 60; };
  const proche = (h, ref, j) => [j, j - 1, j + 1].find(k => { const e = min(h) + k * 1440 - min(ref) - j * 1440; return e >= -720 && e <= 720; });
  const MOIS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
  const decale = (iso, j) => { const [a, m, d] = iso.split("-").map(Number), x = new Date(Date.UTC(a, m - 1, d + j)); return [x.getUTCFullYear(), x.getUTCMonth() + 1, x.getUTCDate()]; };
  const vide = v => v === "" || v === null || v === undefined;
  const net = s => String(s || "").replace(/\s+/g, " ").trim();

  /* lignes attendues, lues directement dans l'opération */
  function attendu(o){
    const L = [], notes = [];
    for (const [cle, a] of Object.entries(o.affectations)){
      if (!a || !a.villeId || a.fiche !== o.fid || a.statut === "annule") continue;
      const [kc, kv] = cle.split("__"), c = o.cibles.find(x => x.id === (a.cibleId || kc)), v = o.vagues.find(x => x.id === (a.vagueId || kv));
      if (!c || !v) continue;
      const y = o.villes.find(x => x.id === a.villeId), de = !y ? "ville supprimée" : vide(y.x) || vide(y.y) ? "sans coordonnées" : `${y.x}:${y.y}`;
      const h = heure(a.heure || v.heure), jv = +v.jour > 0 ? Math.round(+v.jour) : 0, j = a.heure ? Math.max(0, proche(h, v.heure, jv)) : jv, ty = TYPES[v.type] || String(v.type || "").toUpperCase(), base = {de, cible:`${c.x}:${c.y}`, nom:net(c.joueur), fake:!!a.fake};
      L.push({...base, h, j, ty});
      if (a.sen){ const hs = heure(a.senH) || plusUne(h); L.push({...base, h:hs, j:proche(hs, h, j), ty:ty + " + SENATOR"}); }
      if (net(a.note)) notes.push(`${de} ${h} ${c.x}:${c.y} ${net(a.note)}`);
    }
    return {L, notes};
  }
  /* lignes réellement écrites dans le texte */
  function lu(texte, date){
    const jourLu = p => { if (p === undefined) return 0; if (p === "next day") return 1; if (p === "day before") return -1; for (let j = -1; date && j < 10; j++){ const [a, m, d] = decale(date, j); if (j && p === `${d} ${MOIS[m - 1]} ${a}`) return j; } return NaN; };
    const L = [], notes = [], codes = [], pb = []; let de = "", bloc = null, suite = false, total = null;
    for (const l of String(texte).split(/\r?\n/)){ let m;
      if (suite){ suite = false; try { codes.push({bloc, j:JSON.parse(l)}); bloc.code = true; } catch { pb.push(`Sharestring illisible pour ${de} à ${bloc.h}`); } continue; }
      if (m = l.match(/^(\d+) attacks? from \d+ castles?: (\d+) REAL, (\d+) fakes?$/)) total = m.slice(1).map(Number);
      else if (m = l.match(/^\[\d+\/\d+\] FROM (.*)$/)){ const q = m[1].match(/^\d+:\d+/); de = q ? q[0] : /^deleted/.test(m[1]) ? "ville supprimée" : "sans coordonnées"; }
      else if (m = l.match(/^Arrival (\S*)(?: \((.*?)\))? - (.*)$/)){ bloc = {de, h:heure(m[1]), j:jourLu(m[2]), ty:m[3], l:[]}; codes.blocs = (codes.blocs || []).concat(bloc); }
      else if (m = l.match(/^ {2}(REAL|Fake): /)){ const av = L.length;
        for (const k of l.matchAll(/<coords>(\d+:\d+)<\/coords>(?: \((.*?)\)(?=, <coords>|$))?/g)){ const r = {de, h:bloc.h, j:bloc.j, ty:bloc.ty, cible:k[1], nom:net(k[2]), fake:m[1] === "Fake"}; L.push(r); bloc.l.push(r); }
        if (L.length === av) pb.push(`Ligne illisible : ${l.trim()}`); }
      else if (m = l.match(/^ {2}Note for (\d+:\d+): (.*)$/)) notes.push(`${de} ${bloc.h} ${m[1]} ${net(m[2])}`);
      else if (/^ {2}Sharestring:$/.test(l)) suite = true;
    }
    return {L, notes, codes, blocs:codes.blocs || [], pb, total};
  }
  const cle = r => [r.de, r.j, r.h, r.ty, r.cible, r.nom, r.fake ? "fake" : "REAL"].join("|");
  const dit = r => `${r.de} → ${r.cible}${r.nom ? ` (${r.nom})` : ""} · ${r.h}${r.j ? ` (${r.j > 0 ? "+" : ""}${r.j} j)` : ""} · ${r.ty} · ${r.fake ? "fake" : "REAL"}`;
  const reste = (A, B) => { const b = B.slice(); return [A.filter(x => { const i = b.indexOf(x); if (i < 0) return true; b.splice(i, 1); return false; }), b]; };

  /* o = {texte, fid, cibles, vagues, affectations, villes, date:"AAAA-MM-JJ", dfmt, codes:true si sharestrings demandés} → {attendus, justes, ecarts:[phrases]} */
  window.controleExport = o => {
    const A = attendu(o), T = lu(o.texte, o.date), ecarts = T.pb.slice(), par = {};
    A.L.forEach(r => par[cle(r)] = r); T.L.forEach(r => par[cle(r)] = r);
    const [manque, trop] = reste(A.L.map(cle), T.L.map(cle));
    manque.forEach(k => ecarts.push(`Dans le planner, pas dans le texte : ${dit(par[k])}`)); trop.forEach(k => ecarts.push(`Dans le texte, pas dans le planner : ${dit(par[k])}`));
    const [nm, nt] = reste(A.notes, T.notes); nm.forEach(n => ecarts.push(`Note absente du texte : ${n}`)); nt.forEach(n => ecarts.push(`Note en trop dans le texte : ${n}`));
    const nf = A.L.filter(r => r.fake).length; if (A.L.length && String(T.total) !== String([A.L.length, A.L.length - nf, nf])) ecarts.push(`Total en tête du texte différent du planner (${A.L.length - nf} REAL, ${nf} fake attendus)`);
    if (o.codes && o.date){ const jourDe = b => { const [an, mo, jo] = decale(o.date, b.j || 0).map(x => String(x).padStart(2, "0")); return o.dfmt === "dmy" ? `${jo}/${mo}/${an}` : `${mo}/${jo}/${an}`; };
      T.blocs.filter(b => !b.code && b.de !== "ville supprimée").forEach(b => ecarts.push(`Sharestring absent : ${b.de} à ${b.h}, ${b.ty}`));
      T.codes.forEach(({bloc:b, j}) => { const dans = (j.x || []).map((x, i) => `${x}:${j.y[i]} ${j.type[i]}`).join(), veut = b.l.map(r => `${r.cible} ${r.fake ? 0 : 1}`).join();
        if (dans !== veut) ecarts.push(`Sharestring différent de ses cibles : ${b.de} à ${b.h}, ${b.ty}`);
        if ((j.time || []).join(" ") !== b.h.split(":").concat(jourDe(b)).join(" ")) ecarts.push(`Sharestring avec une mauvaise heure ou date : ${b.de} à ${b.h}, ${b.ty}`); }); }
    return {attendus:A.L.length, justes:A.L.length - manque.length, ecarts};
  };
})();
