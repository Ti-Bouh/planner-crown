/* Planner Crown — Guerre → Défense : attaques entrantes lues dans l'export « Alliance Incoming » du jeu.
   L'unité la plus lente se déduit de la vitesse (arrivée - détection) / distance : bonus = recherche du joueur (0, 1, 3, 6, 10, 15 … 50 %) + la moitié de la foi de son
   alliance, donc un multiple de 0,5 %. Une même vitesse peut aller à deux troupes : la foi (saisie, ou déduite des attaques sûres) tranche, sinon les deux sont affichées.
   Base : reglages/attaquesEntrantes {json, vu, off, exp, nom, par, t} · reglages/attaquesDecisions {d:{x_y:décision}, q:{x_y:{t, c:"x_y,…" châteaux qui attaquaient}}, f:{x_y:{t, c, par}} villes défendues} · reglages/foiEnnemie {al:{alliance:{ibria, domdis, evara}}}. */
const EN_BASE = [["ecl", 8], ["cav", 10], ["inf", 20], ["siege", 30], ["sen", 40]];
const EN_NOM = {sen:"Sénateur probable", dou:"Siège ou sénateur", siege:"Siège", inf:"Infanterie", cav:"Cavalerie", mer:"Flotte, contenu caché", ecl:"Scouts", inc:"Unité inconnue"};
const EN_DEUX = {cav:"Cavalerie ou scouts", siege:"Siège ou infanterie"};   /* deux lectures possibles : la plus gênante est retenue, l'autre est dans « alt » */
const EN_DIEU = {ecl:"ibria", cav:"ibria", inf:"ibria", siege:"domdis", mer:"domdis", sen:"evara"}, EN_DIEUX = [["ibria", "Ibria", "infanterie, cavalerie, scouts"], ["domdis", "Domdis", "siège, navires"], ["evara", "Evara", "sénateurs"]];
const EN_VU_MAX = 72000;   /* détection à 20 h pile de l'arrivée : ce n'est pas l'heure du départ, la vitesse est inconnue ; le trajet dure au moins 20 h, donc troupe lente */
const EN_DERIVE = 1;   /* la foi bouge d'un jour à l'autre : 2 points, soit 1 % de vitesse, de marge avant d'écarter une lecture */
const EN_UNITES = {inf:["Vanquisher","Ranger","Triari","Sorcerer","Priestess"], cav:["Horseman","Arbalist","Druid","Praetor"], siege:["Ram","Scorpion","Ballista"]};
const EN_FAKE = 5000;         /* TS réels (connus après l'impact) jusqu'auxquels une attaque est un fake */
const EN_SEUIL = 3;            /* villes visées par un même château à partir desquelles ses attaques sont dites dispersées */
const EN_ICO = {
  sen:"M4 19h16M4.5 15.5L3 7l5 4 4-7 4 7 5-4-1.5 8.5z",
  siege:"M3 20h18M6 20l3-9M18 20l-3-9M7 14h10M5 11L19 5M19 5v4M5 11a2 2 0 1 0 0-.1",
  inf:"M19 3l-1 5-9 9-3-3 9-9zM5 13l6 6M7.5 16.5L3.5 20.5",
  cav:"M7 20H4v-3c1-2 1-4 1-6a7 7 0 0 1 14 0c0 2 0 4 1 6v3h-3M8.5 9v.1M15.5 9v.1M8.5 13v.1M15.5 13v.1",
  mer:"M3 15h18l-3 5H6zM12 15V3l6 9h-6M9 12V7l-4 5h4",
  ecl:"M2 12s4-6 10-6 10 6 10 6-4 6-10 6S2 12 2 12zM12 14.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
  inc:"M9 9a3 3 0 1 1 4 2.8c-.8.4-1 1-1 2.2M12 18v.1"
};
/* icône et nom de chaque troupe, quand un rapport de combat la donne */
const EN_TR = {
  Senator:["Senator", EN_ICO.sen], Vanquisher:["Vanquisher", EN_ICO.inf], Horseman:["Horseman", EN_ICO.cav], Warship:["Warship", EN_ICO.mer], Scout:["Scout", EN_ICO.ecl],
  Sorcerer:["Sorcerer", "M4 21L13 11M17 2l1.3 3.7L22 7l-3.7 1.3L17 12l-1.3-3.7L12 7l3.7-1.3z"], Druid:["Druid", "M5 19C4 9 10 4 20 4c0 10-5 16-15 15zM5 19l9-9"],
  Ram:["Ram", "M4 6h15M7 6v6M16 6v6M2 12h15v5H2zM17 12l5 2.5-5 2.5"], Scorpion:["Scorpion", "M4 20L20 4M20 4h-5M20 4v5M5 7c6 0 12 6 12 12"],
  Galley:["Galley", "M3 14h18l-3 5H6zM12 14V4h6v6h-6M7 19v3M12 19v3M17 19v3"], Stinger:["Stinger", "M3 15h18l-3 5H6zM12 15V5M8 9l4-4 4 4"],
  Ranger:["Ranger", "M7 3c9 3 9 15 0 18M7 3v18M3 12h17M17 9l3 3-3 3"], Triari:["Triari", "M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"], Priestess:["Priestess", "M12 10v12M7 15h10M12 10a4 4 0 1 1 .1 0"],
  Arbalist:["Arbalist", "M12 3v18M3 9c6-4 12-4 18 0M3 9l9 6 9-6"], Praetor:["Praetor", "M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6zM12 8v7M9 11h6"], Ballista:["Ballista", "M4 21h16M7 21l5-9 5 9M4 8c5-4 11-4 16 0M12 3v9"]
};
const EN_ORDRE = Object.keys(EN_TR), EN_MER = ["Warship", "Galley", "Stinger"];
const EN_SIEGE = 12, EN_AGE = 2;   /* heures : un siège reste affiché 12 h après son tic ; au-delà de 2 h, on demande un nouvel export */
let enDoc = null, enVilles = [], enA = [], enN = 0, enP = 0, enTout = false, enDec = {}, enDecQ = {}, enDf = {}, enT = 0, enJoueur = null, enCtChoix = [], enSel = "", enMasque = false, enFauxAl = "", enFoi = {}, enFoiOuv = false, enCalc = {foi:{}, dou:0, faux:[]};
try { enJoueur = localStorage.getItem("enJoueur"); enCtChoix = JSON.parse(localStorage.getItem("enCtChoix") || "[]").filter(Number.isInteger); } catch {}

/* ---- lecture du fichier ---- */
function enDateExport(nom, modifie, colle){   /* Alliance_Incoming-HMJJMMAAAA : heure et minutes sans zéro devant (16:05 → « 165 ») ; en cas de doute (« 211 » : 02:11 ou 21:01), la lecture qui colle aux attaques, sinon la plus proche de la date du fichier */
  const m = String(nom || "").match(/(\d{2,6})(\d{2})(\d{2})(20\d{2})(?!\d)/), ref = +new Date(modifie || Date.now()), C = [];
  if (m && +m[3] >= 1 && +m[3] <= 12 && +m[2] >= 1 && +m[2] <= 31){ const h = m[1], ok = (a, b) => { if (a !== "" && b !== "" && +a < 24 && +b < 60) C.push(new Date(+m[4], +m[3] - 1, +m[2], +a, +b)); };
    if (h.length >= 5) ok(h.slice(0, 2), h.slice(2, 4)); else for (let i = 1; i <= 2; i++) if (h.length - i <= 2) ok(h.slice(0, i), h.slice(i)); }
  const B = colle && C.length > 1 ? C.filter(colle) : []; return C.length ? (B.length ? B : C).sort((a, b) => Math.abs(a - ref) - Math.abs(b - ref))[0] : new Date(ref);
}
const enHeure = s => { const m = String(s).match(/^(\d{1,2}):(\d{2}):(\d{2})/); return m ? m[1] * 3600 + m[2] * 60 + +m[3] : null; };
/* notre alliance, sauf si l'export montre qu'elle nous attaque : le réglage « Notre alliance » est alors faux, et il ferait disparaître toute la liste.
   Une attaque de chez nous porte « Internal » avant l'impact ; un simple « - » vient donc d'un ennemi. L = [[alliance, type], …] */
const enNous = L => { const na = notreAl(); return !na || L.some(([al, ty]) => al === na && /^-?$/.test(String(ty ?? "").trim())) || (L.length && L.every(([al]) => al === na)) ? "" : na; };
function enLire(texte, nom, modifie, offConnu){
  const rows = parseCsv(texte.replace(/^\uFEFF/, "")), h = (rows[0] || []).map(t => t.replace(/[^A-Za-z ]/g, "").trim());   /* sans la flèche de tri (« Senator Claim ▴ ») ; les colonnes en plus (« Prediction ») ne gênent pas */
  const iD = h.indexOf("Defender"), iT = h.indexOf("Target"), iA = h.indexOf("Arrives"), iP = h.indexOf("Attacker"), iS = h.indexOf("Source"), iV = h.indexOf("Spotted");
  if ([iD, iT, iA, iP, iS, iV].includes(-1)) throw new Error("ce n'est pas un export « Alliance Incoming » du jeu");
  const iTy = h.indexOf("Type"), iAl = h.indexOf("Alliance"), iDef = h.indexOf("Defending TS"), iAtt = h.indexOf("Attacking TS"), iCl = h.indexOf("Senator Claim");
  const nous = new Set([enNous(rows.slice(1).filter(r => r.length > iAl).map(r => [r[iAl], r[iTy]])), ...rows.slice(1).filter(r => /internal/i.test(r[iTy] || "")).map(r => r[iAl])].filter(Boolean));   /* un siège interne perd sa mention « Internal » */
  const lignes = rows.slice(1).map(r => ({r, a:coordsOf(r[iT + 1]), b:coordsOf(r[iS + 1]), arr:enHeure(r[iA]), vu:enHeure(r[iV])})).filter(l => l.a && l.b && l.arr != null && !/internal/i.test(r0(l.r[iTy])) && !nous.has(l.r[iAl]));
  function r0(v){ return String(v ?? ""); }
  if (!lignes.length) throw new Error("aucune attaque ennemie dans ce fichier");
  /* décalage du serveur (heures par rapport à UTC) : la dernière détection est passée, la première arrivée est à venir.
     Une ligne en siège porte l'heure du prochain tic, et sa détection avance d'une heure à chaque tic : elle dit seulement qu'on est dans l'heure avant ce tic. */
  const sansDate = v => !/\d+\/\d+/.test(v);
  const enSiege = l => /sieg/i.test(r0(l.r[iTy])), maxVu = Math.max(0, ...lignes.filter(l => !enSiege(l) && l.vu != null && sansDate(l.r[iV])).map(l => l.vu), ...lignes.filter(l => enSiege(l) && sansDate(l.r[iA])).map(l => l.arr - 3600)), minArr = Math.min(86400, ...lignes.filter(l => sansDate(l.r[iA])).map(l => l.arr));
  const jourDe = (d, off) => (((d / 1000 + off * 3600) % 86400) + 86400) % 86400, tient = d => offConnu != null && jourDe(d, offConnu) >= maxVu - 90 && jourDe(d, offConnu) <= minArr + 900;   /* liste du jeu pas rafraîchie : une attaque tombée depuis moins d'un quart d'heure peut y être encore */
  const exp = enDateExport(nom, modifie, tient), jour = off => jourDe(exp, off);
  const apres = []; for (let o = -12; o <= 14; o++) if (jour(o) >= maxVu - 90) apres.push(o);
  const surs = apres.filter(o => jour(o) <= minArr + 60);
  const off = tient(exp) ? offConnu : surs.length === 1 ? surs[0] : offConnu != null && (!surs.length || surs.includes(offConnu)) ? offConnu : (surs.length ? surs : apres).sort((a, b) => jour(a) - jour(b))[0] ?? 0;
  const srv = new Date(+exp + off * 3600e3), base = Date.UTC(srv.getUTCFullYear(), srv.getUTCMonth(), srv.getUTCDate()) / 1000;
  const quand = (sec, txt) => { const m = String(txt).match(/(\d{1,2})\/(\d{1,2})/); if (!m) return base + sec;
    let t = Date.UTC(srv.getUTCFullYear(), m[1] - 1, +m[2]) / 1000; if (t - base > 180 * 86400) t = Date.UTC(srv.getUTCFullYear() - 1, m[1] - 1, +m[2]) / 1000; if (base - t > 180 * 86400) t = Date.UTC(srv.getUTCFullYear() + 1, m[1] - 1, +m[2]) / 1000; return t + sec; };
  const type = v => /^-?$/.test(v.trim()) ? "" : v.trim();
  return {off, exp:exp.toISOString(), att:lignes.map(({r, a, b, arr, vu}) => [r0(r[iD]), r0(r[iT]), a.x, a.y, num(r[iDef]), r0(r[iP]), r0(r[iAl]), b.x, b.y, quand(arr, r[iA]), vu == null ? 0 : quand(vu, r[iV]), num(r[iAtt]), parseFloat(r[iCl]) || 0, type(r0(r[iTy]))])};
}

/* ---- lecture des attaques ---- */
const enCle = a => `${a[2]}_${a[3]}|${a[7]}_${a[8]}`;   /* sans l'heure : pendant un siège, le jeu donne celle du prochain tic */
/* troupes d'un château d'après les rapports de combat : sur = rapport de cette attaque (moins de 12 h avant), sinon simple indice d'un rapport plus ancien */
function enRapport(a){
  const v = typeof intel === "object" && intel[ck(a.x2, a.y2)]; if (!v || (v.player && v.player !== a.joueur)) return null;
  const d = String(v.atkDate || v.defDate || ""), t = Date.parse(d.slice(0, 10) + "T" + (d.slice(11, 19) || "00:00:00") + "Z") / 1000, T = EN_ORDRE.filter(u => (v.atk || []).includes(u));
  return T.length ? {T, sur:t >= a.arr - 43200, date:d} : null;
}
/* foi possible d'une alliance pour un dieu, en % de vitesse (0 à 50) : celle qui est saisie, sinon toutes celles qui expliquent chaque bonus sûr avec une recherche du jeu ; [] = on ne sait pas */
const enPalier = (b, c, marge) => RES_PCT.some(p => Math.abs(b - c - p) <= marge);
function enFoiDe(al, dieu, B){ const f = (enFoi[al] || {})[dieu]; if (f != null && f !== "") return [Math.min(100, +f || 0) / 2];
  if (!B || !B.length) return []; const C = []; for (let c = 0; c <= 50; c += .5) if (B.every(b => enPalier(b, c, .1))) C.push(c); return C; }
/* nouvelles attaques : comptées une par une, car un château peut en envoyer deux sur la même ville ; à nombre égal rien n'est nouveau, sinon les dernières détectées le sont */
const enCompte = l => l.reduce((o, k) => (o[k] = (o[k] || 0) + 1, o), {});
function enNeuves(att, vus){ const G = {}, N = new Set(); if (!vus) return N; const si = a => /sieg/i.test(a[13]) ? 0 : 1;
  att.forEach(a => (G[enCle(a)] ||= []).push(a)); for (const k in G) G[k].sort((a, b) => si(a) - si(b) || a[10] - b[10] || a[9] - b[9]).slice(vus[k] || 0).forEach(a => N.add(a)); return N; }
function enAnalyse(att, vus, garde){
  const neuves = enNeuves(att, vus);
  const cibles = {}, L = att.map(a => { const [def, ville, x, y, ts, joueur, al, x2, y2, arr, vu, attTs, claim, type] = a;
    const s = ck(x2, y2); (cibles[s] ||= new Set()).add(ck(x, y));
    const d = Math.hypot(x - x2, y - y2), siege = /sieg/i.test(type), min = vu && !(siege && arr - vu === 3600) ? (arr - vu) / 60 : 0, mer = contOf(x, y) !== contOf(x2, y2), tard = !mer && !siege && vu > 0 && arr - vu === EN_VU_MAX, u = {};
    const teste = (n, base, m) => { if (m <= 0 || !d) return; const b = (base * d / m - 1) * 100, tol = Math.max(.02, (100 + b) * 1.5 / (m * 60)); if (b >= -tol && b <= 100 + tol && Math.abs(b * 2 - Math.round(b * 2)) / 2 <= tol) u[n] = Math.round(b * 2) / 2; };   /* heures à la seconde : 1,5 s d'écart au plus (vérifié sur 126 attaques) */
    if (!mer && !tard) EN_BASE.forEach(([n, base]) => teste(n, base, min));
    let mm = mer; if (!mer && !tard && !Object.keys(u).length){ teste("mer", 5, min - 60); if (u.mer != null){ mm = true; delete u.mer; } }
    const o = {def, ville, x, y, ts, joueur, al, x2, y2, arr, attTs, claim, type, siege, u, mer:mm, tard:tard && d * 40 >= 1200, neuf:neuves.has(a)}; o.rap = enRapport(o); return o; });
  /* lectures écartées : celles qu'aucune foi possible de l'alliance n'explique */
  const B = {}, C = {}, cleF = (al, n) => al + "|" + EN_DIEU[n]; enCalc = {foi:C, dou:0, faux:[]};
  L.forEach(l => { const k = Object.keys(l.u); if (k.length === 1 && !l.mer){ const q = B[cleF(l.al, k[0])] ||= []; if (!q.includes(l.u[k[0]])) q.push(l.u[k[0]]); } });
  [...new Set(L.map(l => l.al))].forEach(al => EN_DIEUX.forEach(([d]) => { const q = B[al + "|" + d], c = C[al + "|" + d] = enFoiDe(al, d, q); if (((enFoi[al] || {})[d] ?? "") !== "" && q){ const ko = q.filter(b => !c.some(x => enPalier(b, x, EN_DERIVE))).length; if (ko > 1 || ko && ko === q.length) enCalc.faux.push([al, d]); } }));
  L.forEach(l => { const k = Object.keys(l.u); if (k.length < 2) return; const ok = k.filter(n => { const c = C[cleF(l.al, n)]; return !c.length || c.some(x => enPalier(l.u[n], x, EN_DERIVE)); }); if (ok.length && ok.length < k.length) k.forEach(n => { if (!ok.includes(n)) delete l.u[n]; }); });
  /* siège à +n % ou sénateur : tranché si le même joueur a par ailleurs un siège certain à un autre bonus ; ce bonus de sénateur vaut alors pour son alliance */
  const siegeSur = {}, senSur = {};
  L.forEach(l => { if (l.u.siege != null && l.u.sen == null) (siegeSur[l.joueur] ||= new Set()).add(l.u.siege); });
  L.forEach(l => { if (l.u.siege != null && l.u.sen != null && siegeSur[l.joueur] && [...siegeSur[l.joueur]].every(b => Math.abs(b - l.u.siege) > 5)) (senSur[l.al] ||= new Set()).add(l.u.sen); });
  const V = new Map();
  L.forEach(l => { const u = l.u, k = Object.keys(u);
    l.kind = l.mer ? "mer" : l.tard ? "dou" : u.sen != null && (u.siege == null || (senSur[l.al] && senSur[l.al].has(u.sen))) ? "sen" : u.sen != null ? "dou" : k.length === 1 ? k[0] : k.length ? (k.includes("siege") ? "siege" : k.includes("cav") ? "cav" : k[0]) : "inc";
    l.alt = l.mer || l.kind === "dou" || l.kind === "sen" ? "" : k.find(n => n !== l.kind) || "";
    if (l.rap && l.rap.sur){ const T = l.rap.T, est = c => T.some(t => (EN_UNITES[c] || []).includes(t));
      if (T.includes("Senator")) l.kind = "sen"; else if (l.alt && est(l.kind) !== (est(l.alt) || (l.alt === "ecl" && T.includes("Scout")))){ if (!est(l.kind)) l.kind = l.alt; l.alt = ""; } else if (["dou", "inc"].includes(l.kind)) l.kind = T.some(t => EN_MER.includes(t)) ? "mer" : est("siege") ? "siege" : est("inf") ? "inf" : est("cav") ? "cav" : l.kind; }
    if (l.claim > 0) l.kind = "sen"; if (l.kind === "sen") l.alt = ""; if (l.kind !== "dou") l.tard = false; if (l.alt || l.kind === "dou" && !l.tard) enCalc.dou++;
    l.vise = cibles[ck(l.x2, l.y2)].size; l.fake = l.attTs > 0 && l.attTs <= EN_FAKE && !l.claim; l.g = l.fake ? "disp" : l.kind === "sen" ? "sen" : l.attTs > EN_FAKE ? "cible" : l.vise >= EN_SEUIL ? "disp" : "cible";   /* les TS réels priment sur l'indice « vise plusieurs villes » */
    if (garde && !garde(l)) return;   /* attaque déjà arrivée : elle sert encore à reconnaître les autres (château qui vise plusieurs villes, bonus de vitesse) */
    const c = ck(l.x, l.y); if (!V.has(c)) V.set(c, {k:c, joueur:l.def, nom:l.ville, x:l.x, y:l.y, ts:l.ts, att:[]}); V.get(c).att.push(l); });
  const og = {sen:0, cible:1, disp:2}, ok = Object.keys(EN_NOM);
  V.forEach(v => { v.att.sort((a, b) => og[a.g] - og[b.g] || ok.indexOf(a.kind) - ok.indexOf(b.kind) || a.arr - b.arr);
    const n = f => v.att.filter(f).length; v.claim = Math.max(0, ...v.att.map(a => a.claim));
    v.nCible = n(a => a.g === "cible" && a.kind !== "ecl"); v.nDisp = n(a => a.g === "disp"); v.nMer = n(a => a.kind === "mer" && !a.fake); v.nDou = n(a => a.kind === "dou" && !a.fake); v.nFake = n(a => a.fake); v.tsAtt = v.att.reduce((t, a) => t + (a.fake ? 0 : a.attTs), 0); v.siege = v.att.some(a => a.siege && !a.fake);
    v.sc = v.claim > 0 ? 0 : n(a => a.g === "sen") ? (v.nCible ? 1 : 2) : v.nDou || v.nMer ? 3 : v.nCible ? 4 : 5; v.arr = Math.min(...v.att.map(a => a.arr)); });
  return [...V.values()].sort((a, b) => a.sc - b.sc || (b.att.length - b.nDisp) - (a.att.length - a.nDisp) || a.ts - b.ts);
}
function enLecture(v){
  const p = (n, un, des) => n === 1 ? un : `${n} ${des}`;
  if (v.siege){ const f = v.nFake ? ` ${p(v.nFake, "Un fake", "fakes")} en plus.` : "", t = `siège de ${fmt(v.tsAtt)} TS`;
    return v.sc === 0 ? `Prise en cours : claim à ${v.claim} %, ${t}.${f}` : v.sc <= 2 ? (v.att.some(a => a.g === "sen" && a.attTs) ? `Sénateur sur place, claim encore à 0 % : ${t}.${f}` : `Sénateur en route vers un ${t}.${f}`) : `${t[0].toUpperCase() + t.slice(1)}, ${v.sc === 3 ? "sénateur possible" : "sans sénateur visible"}.${f}`; }
  if (v.sc === 0) return `Prise en cours : claim à ${v.claim} %.`;
  if (v.sc === 1) return `Un sénateur probable, et ${p(v.nCible, "une autre attaque ciblée", "autres attaques ciblées")}.`;
  if (v.sc === 2) return v.nDisp ? `Un sénateur probable. ${v.nDisp === 1 ? "L'autre attaque est dispersée" : `Les ${v.nDisp} autres attaques sont dispersées`}, fake possible.` : "Un sénateur probable, sans autre attaque visible.";
  if (v.sc === 3) return v.nDou ? (v.att.some(a => a.kind === "dou" && !a.tard && !a.fake) ? "Sénateur possible : la vitesse va aussi bien à du siège." : "Sénateur ou siège possible : attaque lente, vue 20 h avant l'arrivée.") : `Sénateur possible : ${p(v.nMer, "une flotte cache son contenu", "flottes cachent leur contenu")}.`;
  return v.sc === 4 ? `Pas de sénateur visible, mais ${p(v.nCible, "une attaque ciblée", "attaques ciblées")}.` : "Pas de sénateur visible, que des attaques dispersées.";
}

/* ---- affichage ---- */
const enIco = k => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${EN_ICO[k === "dou" ? "sen" : k]}"/></svg>`;
const enLocal = t => new Date((t - (enDoc.off || 0) * 3600) * 1000);
const enNbArr = () => enA.filter(a => enArrivee({arr:a[9], siege:/sieg/i.test(a[13])})).length;
const enArrivee = l => +enLocal(l.arr) + (l.siege ? EN_SIEGE * 36e5 : 0) < Date.now();
const enHM = t => { const d = enLocal(t), j = d.toDateString() !== new Date().toDateString(); return (j ? d.toLocaleDateString("fr-FR", {day:"2-digit", month:"2-digit"}) + " " : "") + d.toLocaleTimeString("fr-FR", {hour:"2-digit", minute:"2-digit"}); };
const enHC = t => { const e = +enLocal(t) - Date.now(); return e > 0 && e < 864e5 ? enLocal(t).toLocaleTimeString("fr-FR", {hour:"2-digit", minute:"2-digit"}) : enHM(t); };   /* cartes : l'heure seule dans les 24 h */
const enVu = l => enMasque ? l.filter(a => a.g !== "disp" || (!a.fake && (a.kind === "dou" || a.kind === "mer"))) : l;   /* un sénateur possible n'est jamais masqué */
const enDuJoueur = () => enJoueur === "*" ? enVilles : enVilles.filter(v => v.joueur === enJoueur), enCtDe = v => contOf(v.x, v.y);
/* continents choisis, gardés sur cet ordinateur : ceux où le joueur affiché a une ville attaquée ; aucun = tous, pour ne jamais donner une page vide */
const enCtVus = () => { const l = enDuJoueur(); return enCtChoix.filter(c => l.some(v => enCtDe(v) === c)); };
const enListe = () => { const c = enCtVus(), l = enDuJoueur(); return c.length ? l.filter(v => c.includes(enCtDe(v))) : l; };
function enCtBoutons(){   /* une ligne de boutons, dès que l'alliance est attaquée sur deux continents */
  if (new Set(enVilles.map(enCtDe)).size < 2) return ""; const l = enDuJoueur(), n = l.reduce((o, v) => (o[enCtDe(v)] = (o[enCtDe(v)] || 0) + 1, o), {}), vus = enCtVus(), t = q => `<span>${q} ville${q > 1 ? "s" : ""}</span>`;
  return `<div class="ae-chips ae-co" role="group" aria-label="Continents affichés"><span class="lbl">Continents</span><button type="button" data-enct="*" aria-pressed="${!vus.length}">Tous${t(l.length)}</button>${Object.keys(n).map(Number).sort((a, b) => a - b).map(c => `<button type="button" data-enct="${c}" aria-pressed="${vus.includes(c)}">C${enCtTxt(c)}${t(n[c])}</button>`).join("")}</div>`; }
const enCtTxt = c => String(c).padStart(2, "0");
const enSelV = l => l.find(v => v.k === enSel) || l[0];
/* troupes à montrer : celles du rapport ; un sénateur déduit garde sa couronne devant la troupe */
function enTroupes(a){ const T = a.rap ? a.rap.T : [], ok = a.rap && (a.rap.sur || a.kind === "sen" || a.kind === "inc" || a.tard || T.some(t => (EN_UNITES[a.kind] || []).includes(t) || (EN_UNITES[a.alt] || []).includes(t) || (a.kind === "mer" && EN_MER.includes(t))));
  return ok ? (a.kind === "sen" && !T.includes("Senator") ? ["Senator", ...T] : T) : []; }
/* vue trop tard : un vieux rapport sans siège ni sénateur ne suffit pas à les écarter */
const enDoute = a => a.tard && !enTroupes(a).some(t => t === "Senator" || EN_UNITES.siege.includes(t));
const enSvg = d => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
const enIcos = a => { const T = enTroupes(a); return T.length ? (enDoute(a) ? enIco("dou") : "") + T.slice(0, 3).map(t => enSvg(EN_TR[t][1])).join("") : enIco(a.kind) + (a.alt ? enIco(a.alt) : ""); };
const enNoms = a => { const T = enTroupes(a); return T.length ? (enDoute(a) ? EN_NOM.dou + " ? Au rapport : " : "") + T.map(t => EN_TR[t][0]).join(" + ") : a.alt ? EN_DEUX[a.kind] : EN_NOM[a.kind]; };
const enSource = a => !enTroupes(a).length ? (a.tard ? "vue 20 h avant, vitesse inconnue" : a.kind === "sen" ? "troupe inconnue, pas de rapport" : a.alt || a.kind === "dou" ? "deux lectures possibles" : "déduit de la vitesse") : a.rap.sur ? "vu en rapport" : a.rap.date ? `à confirmer, rapport du ${a.rap.date.slice(8, 10)}/${a.rap.date.slice(5, 7)}` : "à confirmer, rapport sans date";
function enJetons(v){
  const P = {}; enVu(v.att).forEach(a => (P[a.g + a.kind + enNoms(a)] ||= []).push(a));
  const j = (a, n) => `<span class="ae-j ${a.g} ${a.kind}${a.rap && !a.rap.sur && enTroupes(a).length ? " flou" : ""}" title="${esc(enNoms(a))}, ${n ? n + " attaques" : esc(a.joueur)}${a.attTs && !n ? ", " + fmt(a.attTs) + " TS" : ""} (${enSource(a)})">${enIcos(a)}${n ? "×" + n : ""}</span>`;
  return Object.values(P).map(q => q.length > 2 ? j(q[0], q.length) : q.map(a => j(a)).join("")).join("") || `<span class="msub">fakes seuls</span>`;
}
const enTs = n => n >= 1e6 ? (n / 1e6).toLocaleString("fr-FR", {maximumFractionDigits:1}) + " M" : n >= 1e4 ? Math.round(n / 1e3) + " k" : fmt(n);
/* ville défendue : choisie d'un clic, pour tous les joueurs. Elle le reste tant qu'un des châteaux qui l'attaquaient est là (48 h au plus, sauf siège en cours) ; un autre château qui s'y ajoute est signalé */
const EN_BOU = "M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z";
function enDfDe(v){ const f = enDf[v.k]; if (!f || !f.t) return null; const c = String(f.c || "").split(","), S = enSrc(v);
  return !S.some(k => c.includes(k)) || Date.now() - f.t > 1728e5 && !v.siege ? null : {...f, neuf:S.some(k => !c.includes(k))}; }
async function enDefend(v){
  if (!db) return; const avant = enDf[v.k], f = enDfDe(v), n = f && !f.neuf ? {t:0, c:"", par:""} : {t:Date.now(), c:enSrc(v).join(","), par:(moi && ficheNom(moi)) || ""};   /* déjà défendue et rien de neuf : on la remet dans la liste */
  enDf = {...enDf, [v.k]:n}; enDessine();
  try { await db.doc("reglages/attaquesDecisions").set({f:{[v.k]:n}}, {merge:true}); } catch(err){ enDf = {...enDf, [v.k]:avant}; enDessine(); setStatus("Non enregistré : " + (err.message || err.code)); }
}
function enCarte(v, sel){
  const neuf = v.att.filter(a => a.neuf).length, dc = enDecDe(v), f = enDfDe(v), td = f ? (f.neuf ? "Confirmer que la ville est défendue" : "Remettre dans la liste") : "Marquer défendue";
  return `<div class="ae-cw${f ? " fait" : ""}"><button type="button" class="ae-card${v === sel ? " on" : ""}" data-ensel="${v.k}" aria-pressed="${v === sel}" title="${esc(v.nom)} (${esc(v.joueur)}), def ${fmt(v.ts)} TS, ${v.siege ? "tic" : "arrivée"} ${enHM(v.arr)}"><span class="ae-l"><b>${esc(v.nom)}</b><span class="mono">${v.siege ? "siège" : enHC(v.arr)}</span></span>
    <span class="ae-l"><span class="mono ae-xy">${v.x}:${v.y}</span><span>${enTs(v.ts)} TS</span></span><span class="ae-js">${enJetons(v)}</span>${enJoueur === "*" ? `<span class="msub">${esc(v.joueur)}</span>` : ""}${v.claim || neuf || dc.d || f && f.neuf ? `<span class="ae-js">${v.claim ? `<span class="pill p-ko">Claim ${v.claim} %</span>` : ""}${f && f.neuf ? `<span class="pill p-ko" title="Un autre château l'attaque depuis que tu l'as marquée">nouvelle attaque</span>` : neuf ? `<span class="pill p-none">${neuf} nouv.</span>` : ""}${dc.d ? `<span class="pill ${dc.revoir ? "p-ko" : "p-ok"}"${dc.revoir ? ` title="Décision prise avant l'arrivée d'une autre attaque"` : ""}>${esc(dc.d)}${dc.revoir ? ", à revoir" : ""}</span>` : ""}</span>` : ""}</button><button type="button" class="ae-dfb" data-endf="${v.k}" aria-pressed="${!!f}" title="${td}" aria-label="${td} : ${esc(v.nom)}">${enSvg(EN_BOU)}</button></div>`;
}
const enBloc = v => enDfDe(v) ? 4 : v.sc <= 2 ? 1 : v.sc <= 4 ? 2 : 3;
/* menace ouverte pour cette vague : pas une menace finie, ni celle d'une vague passée depuis plus de 6 h quand la ville n'est pas en siège */
const enMenT = m => Date.parse(`${m.date}T${normT(m.heure) || "00:00:00"}Z`) / 1000;
const enMenace = v => menaces.find(m => { if (menFinie(m)) return false; const p = menPos(m); return p.x === v.x && p.y === v.y && (v.siege || !(v.arr - enMenT(m) > 21600)); });
/* décision d'une ville : elle vaut pour les châteaux qui l'attaquaient quand elle a été prise, 48 h au plus ; « à revoir » si un autre s'y est ajouté depuis */
const enSrc = v => [...new Set(v.att.map(a => `${a.x2}_${a.y2}`))];
function enDecDe(v){ const d = enDec[v.k], q = enDecQ[v.k]; if (!d) return {d:"", revoir:false}; if (!q) return {d, revoir:false};
  const c = String(q.c || "").split(","), S = enSrc(v); return Date.now() - q.t > 1728e5 || !S.some(k => c.includes(k)) ? {d:"", revoir:false} : {d, revoir:S.some(k => !c.includes(k))}; }
function enDetail(v){
  const df = enDfDe(v), dc = enDecDe(v), m = enMenace(v), tot = m && !v.siege && enMenT(m) - v.arr > 60, rf = m ? renforts.filter(r => r.menaceId === m.id && rfLive(r)).length : 0;
  return `<aside class="ae-det"><div class="ae-h"><b>${esc(v.nom)}</b><span class="mono">${v.x}:${v.y}</span></div><div class="ae-b">
    <p class="msub">Ville de ${esc(v.joueur)}, def ${fmt(v.ts)} TS</p><p class="ae-lec">${enLecture(v)}</p>
    <ul class="ae-att">${enVu(v.att).map(a => `<li><span class="ae-j ${a.g} ${a.kind}">${enIcos(a)}</span><span class="g"><b>${esc(enNoms(a))}</b><span class="msub">${esc(a.joueur)} · C${contOf(a.x2, a.y2)} <span class="mono">${a.x2}:${a.y2}</span>${a.neuf ? " · nouvelle" : ""}</span><span class="msub">${enSource(a)}</span></span><span class="d">${a.attTs ? `<b>${fmt(a.attTs)} TS</b>` : ""}${a.claim ? `<span class="pill p-ko">claim ${a.claim} %</span>` : a.fake ? `<span class="pill p-none">fake</span>` : ""}<span class="msub">${a.siege ? "tic " + enHM(a.arr) : `<span class="mono">${enHM(a.arr)}</span>`}</span>${a.attTs ? "" : `<span class="msub">vise ${a.vise} ville${a.vise > 1 ? "s" : ""}</span>`}</span></li>`).join("")}</ul>
    <div class="ae-dfp${df ? " on" : ""}"><button type="button" data-endf="${v.k}" aria-pressed="${!!df}">${enSvg(EN_BOU)}${df ? (df.neuf ? "Toujours défendue" : "Défendue · remettre dans la liste") : "Marquer défendue"}</button>${df ? `<p class="msub">${df.neuf ? `<b class="ko">Un autre château l'attaque depuis.</b> ` : ""}Marquée${df.par ? " par " + esc(df.par) : ""}, ${depuis(new Date(df.t).toISOString())}.</p>` : ""}</div>
    <div><span class="lbl">Décision pour cette ville${dc.revoir ? " · à revoir, une autre attaque est arrivée depuis" : ""}</span><div class="ae-dec">${["Tenir", "Renforcer", "Évacuer", "Ignorer"].map(d => `<button type="button" data-endec="${d}" aria-pressed="${dc.d === d}">${d}</button>`).join("")}</div></div>
    <button type="button" class="primary" data-enrf="${v.k}">${m ? `Voir les renforts (${rf})` : "Organiser les renforts"}</button>${tot ? `<p class="ae-al">La menace est réglée sur ${enHM(enMenT(m))}, mais une attaque arrive avant. <button type="button" class="link" data-enavance="${v.k}">La passer à ${enHM(v.arr)}</button></p>` : ""}</div></aside>`;
}
function enChoisitJoueur(){   /* par défaut : le joueur dont les villes attaquées sont dans ma fiche */
  const js = [...new Set(enVilles.map(v => v.joueur))]; if (enJoueur === "*" || js.includes(enJoueur)) return;
  const mes = new Set((allCities[moi] || []).map(c => ck(+c.x, +c.y))), n = {}; enVilles.forEach(v => { if (mes.has(v.k)) n[v.joueur] = (n[v.joueur] || 0) + 1; });
  enJoueur = Object.keys(n).sort((a, b) => n[b] - n[a])[0] || "*";
}
function enLegende(L){   /* seulement les icônes présentes à l'écran */
  const A = L.flatMap(v => enVu(v.att)), T = new Set(A.flatMap(enTroupes)), K = new Set(A.filter(a => !enTroupes(a).length).flatMap(a => a.alt ? [a.kind, a.alt] : [a.kind === "dou" ? "sen" : a.kind])); if (K.has("sen")){ K.delete("sen"); T.add("Senator"); }
  return EN_ORDRE.filter(t => T.has(t)).map(t => `<span>${enSvg(EN_TR[t][1])}${EN_TR[t][0]}</span>`).join("") + Object.keys(EN_NOM).filter(k => K.has(k)).map(k => `<span>${enIco(k)}${EN_NOM[k]} (déduit)</span>`).join("");
}
/* foi de l'alliance qui attaque : saisie facultative, une ligne par alliance de l'export */
function enFoiBloc(){
  const als = [...new Set(enA.map(a => a[6]).filter(Boolean))].slice(0, 6), nd = d => EN_DIEUX.find(x => x[0] === d)[1]; if (!als.length) return "";
  const seul = (al, d) => { const c = enCalc.foi[al + "|" + d] || []; return ((enFoi[al] || {})[d] ?? "") === "" && c.length === 1 ? `l'export donne ${c[0] * 2}` : ""; };
  return `<details class="ae-foi"${enFoiOuv ? " open" : ""}><summary>Foi de l'alliance ennemie${enCalc.dou ? ` · ${enCalc.dou} attaque${enCalc.dou > 1 ? "s" : ""} à deux lectures` : ""}</summary>
    <p class="msub">Facultatif. Dans le jeu : Rankings, onglet Temples. Elle dit quelle troupe va à cette vitesse quand deux sont possibles.</p>
    ${enCalc.faux.map(([al, d]) => `<p class="ae-al">La foi de ${nd(d)} saisie pour ${esc(al)} ne colle pas avec les attaques sûres de l'export : à vérifier.</p>`).join("")}
    ${als.map(al => `<div class="row"><b>${esc(al)}</b>${EN_DIEUX.map(([d, n, t]) => `<label class="field"><span class="lbl">${n} (%)</span><input type="number" min="0" max="999" step="any" data-enfoi="${d}" data-al="${esc(al)}" value="${esc((enFoi[al] || {})[d] ?? "")}" placeholder="?"><span class="chint">${seul(al, d) || t}</span></label>`).join("")}</div>`).join("")}</details>`;
}
/* pendant la saisie de la foi, la liste attend : la redessiner couperait la frappe. Elle suit dès qu'on sort du bloc. */
const enSaisitFoi = () => !!(document.activeElement && document.activeElement.dataset && document.activeElement.dataset.enfoi);
function renderEntrantes(){ if (!enSaisitFoi()) enDessine(); }
function enDessine(){
  const box = $("enBody"); if (!box || $("view-defense").hidden) return;
  $("enVider").hidden = !enN;
  if (!enN){ $("enInfo").textContent = ""; box.innerHTML = `<p class="empty">Aucun export chargé. Dans le jeu, exporte la liste des attaques entrantes de l'alliance (fichier « Alliance_Incoming »), puis dépose-la ici ou utilise le bouton « Importer ».</p>`; return; }
  const exp = new Date(enDoc.exp), lien = enP ? ` <button type="button" class="link" data-entout>${enTout ? "Masquer les attaques arrivées" : enVilles.length ? "Les revoir" : "Revoir l'ancienne liste"}</button>` : "";
  $("enInfo").textContent = `Export du ${exp.toLocaleString("fr-FR", {dateStyle:"short", timeStyle:"short"})} (${depuis(enDoc.exp)})${enDoc.par ? ", par " + enDoc.par : ""}${enDoc.diff ? " · " + enDoc.diff : ""}`;
  if (!enVilles.length){ box.innerHTML = `<p class="ae-vieux" role="status"><b>Export dépassé : les ${enN} attaques de cette liste sont déjà arrivées.</b> Exporte de nouveau la liste depuis le jeu, puis importe-la ici.${lien}</p>`; return; }
  const vieux = (Date.now() - exp) / 36e5 > EN_AGE ? `<b>Export ${depuis(enDoc.exp).replace("il y a", "d'il y a")} :</b> les nouvelles attaques et les claims n'y sont pas. Exporte de nouveau la liste depuis le jeu.` : "";
  const alerte = vieux || enP ? `<p class="ae-vieux${vieux ? "" : " doux"}" role="status">${[vieux, enP ? `${enP} attaque${enP > 1 ? "s" : ""} déjà arrivée${enP > 1 ? "s" : ""}${enTout ? "" : enP > 1 ? ", masquées" : ", masquée"}.${lien}` : ""].filter(Boolean).join(" ")}</p>` : "";
  enChoisitJoueur();
  const L = enListe(), V = enSelV(L), js = [...new Set(enVilles.map(v => v.joueur))].sort((a, b) => a.localeCompare(b, "fr")), nS = l => l.filter(v => v.sc <= 2).length;
  const tot = g => L.reduce((n, v) => n + v.att.filter(a => a.g === g).length, 0), dec = Math.round(-exp.getTimezoneOffset() / 60 - enDoc.off), s = nS(L), cv = enCtVus().sort((a, b) => a - b), hors = enDuJoueur().filter(v => !L.includes(v)), autres = hors.length, ac = [...new Set(hors.map(enCtDe))];
  const blocs = [[4, "Défendues", "def envoyée"], [1, "Sénateur en approche", "à défendre en premier"], [2, "À surveiller", "sénateur possible ou attaques ciblées"], [3, "Attaques dispersées", "fakes probables, sans sénateur visible"]];
  box.innerHTML = `${alerte}${enFauxAl ? `<p class="ae-al" role="status"><b>« Notre alliance » est réglé sur ${esc(enFauxAl)}, qui vous attaque.</b> À corriger dans Renseignement, Classements : d'autres pages la traitent comme alliée.</p>` : ""}<div class="ae-top"><div><h3>${s} ville${s > 1 ? "s" : ""} ${enJoueur === "*" ? "de l'alliance" : "de " + esc(enJoueur)} visée${s > 1 ? "s" : ""} par un sénateur${cv.length ? `, sur ${cv.map(c => "C" + enCtTxt(c)).join(", ").replace(/, ([^,]*)$/, " et $1")}` : ""}</h3>
      <p class="msub">${L.some(v => v.siege) ? "Prochain tic" : "Première arrivée"} : ${enHM(Math.min(...L.map(v => v.arr)))}, à l'heure de ton ordinateur.${autres ? ` <b>${autres} ville${autres > 1 ? "s" : ""} attaquée${autres > 1 ? "s" : ""} sur ${ac.length > 1 ? "d'autres continents" : "le C" + enCtTxt(ac[0])}, masquée${autres > 1 ? "s" : ""}.</b>` : ""}</p></div>
      <label class="field"><span class="lbl">Avance sur le serveur</span><select id="enOff">${Array.from({length:27}, (_, i) => i - 12).map(n => `<option value="${n}"${n === dec ? " selected" : ""}>${n > 0 ? "+" : ""}${n} h</option>`).join("")}</select></label></div>
    <div class="ae-chips" role="group" aria-label="Joueur affiché">${[...js, "*"].map(j => `<button type="button" data-enj="${esc(j)}" aria-pressed="${j === enJoueur}">${j === "*" ? "Toute l'alliance" : esc(j)}<span title="Villes visées par un sénateur">${enIco("sen")}${nS(j === "*" ? enVilles : enVilles.filter(v => v.joueur === j))}</span></button>`).join("")}</div>${enCtBoutons()}
    <div class="ae-bar">${[["sen", "Sénateur probable"], ["cible", "Attaque ciblée ou forte"], ["disp", "Dispersée ou très faible, fake possible"]].map(([g, t]) => { const n = tot(g); return n ? `<span class="${g}" style="flex:${n} 1 0" title="${t}">${n}</span>` : ""; }).join("")}</div>
    <div class="ae-leg"><span><i class="sen"></i>Sénateur probable</span><span><i class="cible"></i>Attaque ciblée ou forte</span><span><i class="disp"></i>Dispersée ou très faible, fake possible</span>
      <label class="chk"><input type="checkbox" id="enMasque"${enMasque ? " checked" : ""}> Masquer les fakes possibles</label></div>
    <div class="ae-leg ico">${enLegende(L)}</div>
    <div class="ae-cols"><div class="ae-main">${blocs.map(([b, t, d]) => { const l = L.filter(v => enBloc(v) === b); return l.length ? `<section class="ae-bl b${b}"><div class="ae-bt"><b>${t}</b><span>${l.length} ville${l.length > 1 ? "s" : ""}, ${d}</span></div><div class="ae-gr">${l.map(v => enCarte(v, V)).join("")}</div></section>` : ""; }).join("")}</div>${enDetail(V)}</div>${enFoiBloc()}
    <p class="note">La vitesse donne l'unité la plus lente de l'envoi, jamais le nombre de troupes. « Dispersée » : le château vise ${EN_SEUIL} villes ou plus, mais une de ses attaques peut être la vraie. Après l'impact, les TS réels tranchent : jusqu'à ${fmt(EN_FAKE)} TS, c'est un fake. La troupe vient des rapports de combat ouverts dans le jeu.</p>`;
}

/* nouveaux rapports : les troupes et le classement sont relus (appelé par l'écoute de « renseignements ») */
function enRenseigne(){ if (enDoc && !$("view-defense").hidden) enCharge(enPropre()); }
/* ---- base ---- (menaces créées ici : date et heure du serveur, à régler telles quelles dans le jeu ; impactMs = l'instant réel, pour « partir avant ») */
function enCharge(d){
  try { enDoc = d && d.json ? {...d, att:JSON.parse(d.json)} : null; const nous = enDoc ? enNous(enDoc.att.map(a => [a[6], a[13]])) : ""; enFauxAl = enDoc && !nous ? notreAl() : ""; enA = enDoc ? enDoc.att.filter(a => !a[6] || a[6] !== nous) : [];
    enN = enA.length; enP = enNbArr(); enVilles = enAnalyse(enA, enDoc && d.vu ? enCompte(JSON.parse(d.vu).map(k => k.split("|").slice(0, 2).join("|"))) : null, enTout ? null : l => !enArrivee(l)); }
  catch(e){ console.warn("Attaques entrantes illisibles", e); enDoc = null; enVilles = enA = []; enN = enP = 0; }
  renderEntrantes();
}
function startEntrantes(){
  db.doc("reglages/attaquesEntrantes").onSnapshot(d => { const v = d.exists ? d.data() : null, t = v ? v.t || 0 : 0; if (t !== enT){ enT = t; enTout = false; }   /* nouvel export : on revient aux attaques à venir */
    enCharge(v); }, err => setStatus("Attaques entrantes indisponibles : " + (err.message || err.code)));
  db.doc("reglages/foiEnnemie").onSnapshot(d => { enFoi = (d.exists && d.data().al) || {}; if (enDoc) enCharge(enPropre()); }, () => {});
  db.doc("reglages/attaquesDecisions").onSnapshot(d => { enDec = (d.exists && d.data().d) || {}; enDecQ = (d.exists && d.data().q) || {}; enDf = (d.exists && d.data().f) || {}; renderEntrantes(); }, () => {});
}
/* les attaques arrivent pendant que la page est ouverte : la liste suit */
setInterval(() => { if (enDoc && !enTout && curView === "defense" && !document.hidden && enNbArr() !== enP) enCharge(enPropre()); }, 60000);
const enPropre = () => enDoc ? {json:enDoc.json, vu:enDoc.vu || "", off:enDoc.off, exp:enDoc.exp, nom:enDoc.nom || "", par:enDoc.par || "", diff:enDoc.diff || "", t:enDoc.t || 0} : null;
async function enImporte(file){
  if (!file) return; if (!db){ setStatus("Base indisponible : recharge la page."); return; }
  const quandTxt = iso => new Date(iso).toLocaleString("fr-FR", {day:"2-digit", month:"2-digit", hour:"2-digit", minute:"2-digit"});
  try {
    const texte = await file.text(), avant = enPropre(), r = enLire(texte, file.name, file.lastModified, avant ? avant.off : srvDec), json = JSON.stringify(r.att), t = Date.now(), ici = enCompte(r.att.map(enCle));
    if (avant && avant.exp === r.exp && avant.json === json){ setStatus("Cet export est déjà affiché : rien à changer."); return; }
    if (avant && Date.parse(r.exp) < Date.parse(avant.exp) - 6e4 && !confirm(`Ce fichier date du ${quandTxt(r.exp)}. La liste affichée est plus récente : ${quandTxt(avant.exp)}${avant.par ? ", par " + avant.par : ""}.\n\nRevenir quand même à l'ancien fichier ?`)){ setStatus("Import annulé : la liste affichée est plus récente."); return; }
    let vu = "", diff = "";
    if (avant){ const cles = enDoc.att.map(enCle), old = enCompte(cles), plus = (a, b) => Object.keys(a).reduce((n, k) => n + Math.max(0, a[k] - (b[k] || 0)), 0), n = plus(ici, old), p = plus(old, ici);
      if (n < r.att.length){ vu = JSON.stringify(cles); diff = `${n} nouvelle${n > 1 ? "s" : ""}, ${p} disparue${p > 1 ? "s" : ""} depuis l'export précédent`; } }
    if (enSaisitFoi()) document.activeElement.blur();
    await db.doc("reglages/attaquesEntrantes").set({json, vu, off:r.off, exp:r.exp, nom:file.name, par:(moi && ficheNom(moi)) || "", diff, t});
    setStatus(`${r.att.length} attaques importées.`, avant ? () => { if (!enDoc || enDoc.t !== t) return setStatus("La liste a changé depuis : rien n'est annulé."); return db.doc("reglages/attaquesEntrantes").set(avant); } : undefined);
  } catch(err){ setStatus("Import impossible : " + (err.message || err.code)); }
}
/* impact d'une menace créée d'ici : date et heure du serveur, et l'instant réel */
function enImpact(v){ const srv = new Date(v.arr * 1000).toISOString(), date = srv.slice(0, 10), heure = srv.slice(11, 19); return {date, heure, impactMs:+enLocal(v.arr), impactCle:date + "T" + heure}; }
const enCree = {};   /* double clic : une seule menace */
async function enRenforts(v){
  const m = enMenace(v), vers = () => $("menList").scrollIntoView({block:"start", behavior:"smooth"});
  if (m){ openRf = m.id; $("rfEditor").dataset.m = ""; renderDefense(); vers(); return; }
  if (!db || Date.now() - (enCree[v.k] || 0) < 5000) return; enCree[v.k] = Date.now();
  const c = cityMap()[v.k], ville = c && (allCities[c.fid] || []).find(x => +x.x === v.x && +x.y === v.y), imp = enImpact(v), S = enVu(v.att).filter(a => a.g !== "disp");
  const txt = [...new Set((S.length ? S : v.att).map(enNoms))].join(" + ").slice(0, 60);
  try { const ref = await db.collection("menaces").add({fiche:ville ? c.fid : "", villeId:ville ? ville.id : "", nom:ville ? "" : `${v.nom} (${v.joueur})`.slice(0, 40), x:ville ? null : v.x, y:ville ? null : v.y,
      ...imp, type:v.att.every(a => a.mer) ? "mer" : "terre", attaque:txt, tsVoulu:0, note:`${v.att.length} attaque${v.att.length > 1 ? "s" : ""}, heure du jeu ${imp.heure.slice(0, 5)} = ${enHM(v.arr)} chez toi`, compo:{}, statut:"ouverte", creeLe:new Date().toISOString()});
    openRf = ref && ref.id || null; setStatus("Menace créée : ajoute les renforts ci-dessous."); setTimeout(vers, 400); }
  catch(err){ enCree[v.k] = 0; setStatus("Menace non enregistrée : " + (err.message || err.code)); }
}
$("enFile").addEventListener("change", e => { enImporte(e.target.files[0]); e.target.value = ""; });
$("entr").addEventListener("dragover", e => { e.preventDefault(); $("entr").classList.add("over"); });
$("entr").addEventListener("dragleave", e => { if (!$("entr").contains(e.relatedTarget)) $("entr").classList.remove("over"); });
$("entr").addEventListener("drop", e => { e.preventDefault(); $("entr").classList.remove("over"); enImporte(e.dataTransfer.files[0]); });
$("enVider").addEventListener("click", async () => { const avant = enPropre(); if (!avant || !db) return;
  try { await db.doc("reglages/attaquesEntrantes").delete(); setStatus("Attaques entrantes retirées.", () => db.doc("reglages/attaquesEntrantes").set(avant)); } catch(err){ setStatus("Suppression impossible : " + (err.message || err.code)); } });
$("enBody").addEventListener("focusout", e => { if (e.target.dataset.enfoi) setTimeout(renderEntrantes, 300); });
$("enBody").addEventListener("keydown", e => { if (e.key === "Enter" && e.target.dataset.enfoi) e.target.blur(); });
$("enBody").addEventListener("toggle", e => { if (e.target.matches(".ae-foi")) enFoiOuv = e.target.open; }, true);
$("enBody").addEventListener("change", async e => {
  if (e.target.dataset.enfoi && db){ const {enfoi:d, al} = e.target.dataset, t = e.target.value.trim(), v = t === "" ? "" : Math.max(0, +t || 0);
    try { await db.doc("reglages/foiEnnemie").set({al:{[al]:{[d]:v}}}, {merge:true}); setStatus(v === "" ? "Foi retirée." : `Foi enregistrée pour ${al}.`); } catch(err){ setStatus("Foi non enregistrée : " + (err.message || err.code)); } return; }
  if (e.target.id === "enMasque"){ enMasque = e.target.checked; renderEntrantes(); }
  if (e.target.id === "enOff" && db && enDoc){ const n = +e.target.value, exp = new Date(enDoc.exp);
    try { await db.doc("reglages/attaquesEntrantes").update({off:-exp.getTimezoneOffset() / 60 - n}); setStatus("Décalage du serveur corrigé."); } catch(err){ setStatus("Non enregistré : " + (err.message || err.code)); } }
});
$("enBody").addEventListener("click", async e => {
  const b = e.target.closest("button"); if (!b) return; const D = b.dataset, L = enListe();
  if ("entout" in D){ enTout = !enTout; return enCharge(enPropre()); }
  if (D.enct){ const c = +D.enct, vus = enCtVus(); let n = D.enct === "*" ? [] : vus.includes(c) ? vus.filter(q => q !== c) : [...vus, c]; if (n.length === new Set(enDuJoueur().map(enCtDe)).size && n.length > 1) n = [];   /* tous cochés un par un = « Tous » */
    enCtChoix = n; try { localStorage.setItem("enCtChoix", JSON.stringify(n)); } catch {} enDessine(); const q = $("enBody").querySelector(`[data-enct="${D.enct}"]`); if (q) q.focus({preventScroll:true}); return; }
  if (D.enj){ enJoueur = D.enj; enSel = ""; try { localStorage.setItem("enJoueur", enJoueur); } catch {} }
  else if (D.ensel) enSel = D.ensel;
  else if (D.endf){ if (e.detail > 1) return; const v = L.find(q => q.k === D.endf), der = b.closest(".ae-det"); if (!v) return;
    const bl = b.closest(".ae-bl"), cl = bl && [...bl.classList].find(n => /^b\d$/.test(n)), haut = bl ? bl.getBoundingClientRect().top : 0, p = enDefend(v), ap = cl && $("enBody").querySelector(".ae-bl." + cl); if (ap) window.scrollBy({top:ap.getBoundingClientRect().top - haut, behavior:"instant"});   /* « Défendues » s'agrandit au-dessus : la liste ne bouge pas sous la souris */
    const c = $("enBody").querySelector(`${der ? ".ae-det" : ".ae-cw"} [data-endf="${D.endf}"]`); if (c) c.focus({preventScroll:true}); return p; }   /* double clic : la carte suivante prend la place, elle ne doit pas partir aussi */
  else if (D.enrf) return enRenforts(enSelV(L));
  else if (D.enavance){ const v = enSelV(L), m = enMenace(v); if (!db || !m) return; try { await db.doc("menaces/" + m.id).update(enImpact(v)); setStatus("Heure de la menace avancée : revois les départs des renforts."); } catch(err){ setStatus("Non enregistré : " + (err.message || err.code)); } }
  else if (D.endec){ if (!db) return; const v = enSelV(L), dc = enDecDe(v), d = dc.d === D.endec && !dc.revoir ? "" : D.endec, q = {t:Date.now(), c:enSrc(v).join(",")}; enDec = {...enDec, [v.k]:d}; enDecQ = {...enDecQ, [v.k]:q};
    try { await db.doc("reglages/attaquesDecisions").set({d:{[v.k]:d}, q:{[v.k]:q}}, {merge:true}); } catch(err){ setStatus("Décision non enregistrée : " + (err.message || err.code)); } }
  renderEntrantes();
});
