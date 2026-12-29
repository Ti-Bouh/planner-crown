"""Défense : renforts sans changement de continent par la terre, seuils d'assaut et de siège, postes, lecture des attaques entrantes avec la foi ennemie.
Les valeurs attendues sont recalculées ici, sans le code du site. Données inventées. Usage : python tests/test_defense.py [navigateur]"""
import datetime as D, json, math, sys
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
U = lambda **k: {n: {"home": v, "total": v} for n, v in k.items()}
V = lambda nom, x, y, **k: {"name": nom, "x": x, "y": y, "castle": True, "units": U(**k), "troops": list(k), "ts": 0, "updatedAt": "2026-12-27T10:00:00.000Z"}
M = lambda ville, compo, type="terre", **k: {"fiche": "ana", "villeId": ville, "date": "2026-12-30", "heure": "20:00:00", "type": type, "compo": compo, "statut": "ouverte", "creeLe": "2026-12-28", **k}
# attaques entrantes : l'alliance « Eux » a 27 % de foi pour Ibria (13,5), 41 % pour Domdis (20,5) et 60 % pour Evara (30)
FOI = {"cav": 13.5, "inf": 13.5, "ecl": 13.5, "siege": 20.5, "sen": 30}; BASE = {"ecl": 8, "cav": 10, "inf": 20, "siege": 30, "sen": 40}; EXP = int(D.datetime(2026, 12, 28, 11, 0, tzinfo=D.timezone.utc).timestamp()) - 5 * 3600
def att(troupe, rech, dep, joueur, cible=(250, 440), al="Eux"):
    d = math.dist(cible, dep); arr = EXP + 7200; return ["Ana", "Alpha", *cible, 1000, joueur, al, *dep, arr, round(arr - d * BASE[troupe] / (1 + (rech + FOI[troupe]) / 100) * 60), 0, 0, ""]
S = {"reglages/acces": {"emails": ["bob@exemple.fr"], "chefs": ["ana@exemple.fr"], "maj": "x"}, "reglages/serveur": {"decalage": -5}, "reglages/foi": {"foi": {"ylanna": 40}},
     "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "email": "ana@exemple.fr"}, "fiches/bob": {"nom": "Bob", "creeLe": "2026-01-02", "email": "bob@exemple.fr"},
     "fiches/ana/villes/v1": {**V("Alpha", 250, 440), "wall": 10}, "fiches/ana/villes/v2": V("Beta", 260, 440, Ranger=3000), "fiches/bob/villes/w1": V("Loin", 301, 441, Praetor=500000), "fiches/bob/villes/w2": V("Port", 302, 442, Stinger=300),
     "fiches/bob/villes/w3": V("Gamma", 255, 445, Triari=100000), "menaces/t": M("v1", {"Vanquisher": 4000}), "menaces/n": M("v1", {"Warship": 10}, "mer")}
MIDI = "2026-12-28T11:00:00Z"; rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
def vagues(q):   # siège : 10 % par vague, doublé à 4 fois, triplé à 9 fois ; réécrit ici
    a, d, m = 1.0, float(q), lambda r: 3 if r >= 9 else 2 if r >= 4 else 1
    for n in range(1, 49):
        pa, pd = .1 * m(d / a) * (d / a) ** .5, .1 * m(a / d) * (a / d) ** .5
        if pa >= 1: return n
        a, d = a * (1 - pa), d * (1 - pd)
with sync_playwright() as p:
    base, nav = Base(), navigateur(p); base.remplit(S); P = base.ouvre(nav, "ana", maintenant=MIDI)
    P.wait_for_function("fiches.length===2 && (allCities.bob||[]).length===3 && (allCities.ana||[]).length===2 && menaces.length===2 && foiAlliance.ylanna", timeout=20000); P.evaluate("showView('defense')"); P.wait_for_timeout(500)
    A = lambda i: P.evaluate("i=>{const A=defAnalyse(menaces.find(m=>m.id===i));return {tot:A.tot,now:A.defNow,plan:A.plan.map(o=>[o.x.c.id,o.r.u,o.k]),loin:A.loin,rows:A.rows.map(r=>[r.u,r.villes.map(v=>v.c.id),r.nb,r.nb4,r.nbS,r.v])}}", i)
    carte = lambda i: P.evaluate("i=>[...document.querySelectorAll('.mcard')].find(c=>c.querySelector(`[data-medit=\"${i}\"]`)).innerText", i)
    print("— Continents"); a = A("t"); att1 = 4000 * 50
    verifie("les 500 000 Praetors du C43 ne sont pas proposés au C42", all(x[1] != "Praetor" for x in a["plan"]) and a["plan"] and next(r for r in a["rows"] if r[0] == "Praetor")[1] == [], a); verifie("l'unité conseillée est sur le continent", a["rows"][0][1] != [], a["rows"])
    verifie("le site dit pourquoi", a["loin"] == 1 and "1 ville(s) d'un autre continent non proposée(s)" in carte("t") and "aucune sur ce continent" in carte("t"), carte("t"))
    a = A("n"); verifie("menace maritime : les Stinger du C43 viennent par la mer", ["w2", "Stinger"] in [x[:2] for x in a["plan"]], a)
    P.click('[data-rfadd="t"]'); P.wait_for_timeout(300); P.select_option("#r-fiche", "bob"); P.wait_for_timeout(200); o = P.evaluate("[...document.querySelectorAll('#r-ville option')].map(o=>o.value+' '+o.text)"); verifie("ajout à la main : tout reste possible, même continent d'abord", len(o) == 4 and o[1].startswith("w3") and "C43" in next(x for x in o if x.startswith("w1")), o)
    P.select_option("#r-ville", "w1"); P.wait_for_timeout(200); t = P.inner_text("#r-warn"); verifie("ajout à la main : prévenu pour la terre", "Praetor n'y va pas par la terre" in t, t); P.select_option("#r-ville", "w2"); P.wait_for_timeout(200); t = P.inner_text("#r-warn"); verifie("pas pour des navires", "par la terre" not in t, t); P.click("#r-close")

    print("— Assaut et siège"); r = next(x for x in A("t")["rows"] if x[0] == "Triari"); v = 30 * 1.5; verifie("seuils : 1 fois, 4 fois, 11,1 fois", r[2:5] == [math.ceil(att1 / v), math.ceil(4 * att1 / v), math.ceil(att1 * 100 / 9 / v)], (r, att1 / v))
    q = [1.05, 1.5, 2, 3.9, 4, 6, 9, 11, 11.2, 20]; s = P.evaluate("q=>q.map(x=>vaguesSiege(1000,1000*x))", q); verifie("nombre de vagues d'un siège", s == [vagues(x) for x in q] and s[4] == 3 and s[8] == 1, (s, [vagues(x) for x in q])); verifie("la def cède à force inférieure ou égale", P.evaluate("[vaguesSiege(1000,900),vaguesSiege(1000,1000)]") == [None, None])
    verifie("rien : à couvrir", "À couvrir" in carte("t") and "Assaut : pas tenu" in carte("t"), carte("t")); P.click('[data-plan="t"]'); P.wait_for_timeout(1200); a = A("t"); c = carte("t")
    verifie("après le plan : l'attaque est égalée", a["now"] >= a["tot"] and "L'attaque est déjà égalée" in c, a); verifie("la pastille ne dit plus « Tenue » : un siège durerait", "Tient un assaut" in c and "Tenue" not in c and "Siège : détruit en" in c, c)
    verifie("second plan : jusqu'à 4 fois l'attaque", a["plan"] and a["now"] + sum(k * next(r[5] for r in a["rows"] if r[0] == u) for _, u, k in a["plan"]) >= 4 * a["tot"], a); P.click('[data-plan="t"]'); P.wait_for_timeout(1200); c = carte("t"); a = A("t")
    verifie("écrasée : couverte, siège cassé en 3 vagues", "Écrasée" in c and "Couverte" in c and "détruit en 3 vagues, 2 h après l'impact" in c and a["plan"] == [], c)

    print("— Postes"); r0 = {x[0]: x for x in A("t")["rows"]}; verifie("foi d'Ylanna pour les Ballistas", abs(r0["Ballista"][5] - 200 * 1.5 * 1.2) < 1e-6 and abs(r0["Triari"][5] - 45) < 1e-6, r0)
    P.evaluate("showView('fiche')"); P.click('[data-vmode="table"]'); P.evaluate("startEdit('v1','ana')"); P.wait_for_timeout(300)
    for k, n, l in (("pp", 2, 10), ("bp", 3, 10), ("rp", 1, 10)): P.fill(f"#f-{k}-n", str(n)); P.fill(f"#f-{k}-l", str(l))
    P.click("#saveBtn"); P.wait_for_timeout(700); po = base.S["fiches/ana/villes/v1"]["postes"]; verifie("saisis et enregistrés", po["priestess"] == {"n": 2, "niv": 10} and po["ballista"] == {"n": 3, "niv": 10} and po["ranger"] == {"n": 1, "niv": 10}, po)
    P.evaluate("showView('defense')"); P.wait_for_timeout(400); r = P.evaluate("['Ranger','Triari','Priestess','Ballista','Praetor'].map(u=>postCap(cityByRef('ana','v1'),u))"); verifie("4 000 Priestess et 750 Ballistas doublés", r == [2000, 0, 4000, 750, 0], r); verifie("et dits dans la menace", f"{4000:,} Priestess".replace(",", "\u202f") in carte("t") and "750 Ballistas" in carte("t"), carte("t"))
    r = {x[0]: x for x in A("t")["rows"]}["Priestess"]; v = 20 * 1.5; verifie("le nombre à envoyer baisse d'autant", r[2] == (math.ceil(att1 / (2 * v)) if att1 <= 8000 * v else math.ceil(att1 / v - 4000)), (r, att1 / v))

    print("— Attaques entrantes"); L = [att("cav", 40, (262, 447), "J1"), att("inf", 30, (271, 432), "J2"), att("inf", 15, (239, 466), "J3"), att("inf", 50, (228, 425), "J4"), att("siege", 35, (270, 460), "J5"), att("siege", 45, (222, 431), "J6"), att("siege", 6, (241, 411), "J7"), att("sen", 45, (266, 422), "J8"), att("siege", 3, (285, 455), "J9"), att("siege", 50, (215, 470), "J10")]
    charge = lambda l, foi=None: P.evaluate("([a,f])=>{enFoi=f||{};enCharge({json:JSON.stringify(a),vu:'',off:-5,exp:new Date().toISOString(),nom:'x',par:''});return Object.fromEntries(enVilles.flatMap(v=>v.att).map(l=>[l.joueur,[l.kind,l.alt,enNoms(l)]]))}", [l, foi]); r = charge(L)
    verifie("demi-pourcents lus, plus d'« Unité inconnue »", [r[f"J{i}"][0] for i in range(1, 11)] == ["cav", "inf", "inf", "inf", "siege", "siege", "siege", "sen", "siege", "siege"] and not any(x[1] for x in r.values()), r)
    verifie("foi de Domdis déduite de l'export", "l'export donne 41" in P.inner_html(".ae-foi"), P.inner_html(".ae-foi"))
    seul = [att("cav", 6.5, (262, 447), "K1")]; d = math.dist((250, 440), (262, 447)); seul[0][10] = round(seul[0][9] - d * 10 / 1.30 * 60)   # +30 % en cavalerie = +4 % en scouts
    r = charge(seul); verifie("une seule attaque, deux lectures : les deux sont affichées", r["K1"] == ["cav", "ecl", "Cavalerie ou scouts"] and "1 attaque à deux lectures" in P.inner_text(".ae-foi summary") and "deux lectures possibles" in P.inner_text("#enBody"), r)
    r = charge(seul, {"Eux": {"ibria": 60}}); verifie("foi 60 saisie : cavalerie", r["K1"][:2] == ["cav", ""], r); r = charge(seul, {"Eux": {"ibria": 2}}); verifie("foi 2 saisie : les deux restent possibles", r["K1"][1] == "ecl", r)
    r = charge([att("siege", 0, (262, 447), "K2")]); seul2 = [att("siege", 0, (290, 470), "K2")]; d = math.dist((250, 440), (290, 470)); seul2[0][10] = round(seul2[0][9] - d * 30 / 1.56 * 60); r = charge(seul2); verifie("siège à +56 % ou infanterie à +4 % : le siège n'est plus caché", r["K2"] == ["siege", "inf", "Siège ou infanterie"], r)
    dou = [att("siege", 25, (270, 460), "K3")]; r = charge(dou); verifie("siège à +45,5 % ou sénateur à +94 % : les deux", r["K3"][0] == "dou" and r["K3"][2] == "Siège ou sénateur", r); r = charge(dou, {"Eux": {"domdis": 41, "evara": 60}}); verifie("foi saisie : siège", r["K3"][0] == "siege", r); r = charge(dou, {"Eux": {"domdis": 43, "evara": 58}}); verifie("foi vieille d'un jour (2 points) : même réponse", r["K3"][0] == "siege", r)
    r = charge(L, {"Eux": {"domdis": 90}}); verifie("foi fausse : signalée, et rien n'est perdu", "La foi de Domdis saisie pour Eux ne colle pas avec les attaques sûres" in P.inner_text("#enBody") if P.evaluate("document.querySelector('.ae-foi').open=true") else False, P.inner_text("#enBody")); verifie("les troupes sûres restent les mêmes", r["J5"][0] == "siege" and r["J2"][0] == "inf", r)
    P.evaluate("([a])=>db.doc('reglages/attaquesEntrantes').set({json:JSON.stringify(a),vu:'',off:-5,exp:new Date().toISOString(),nom:'x',par:'',t:1})", [seul]); P.wait_for_timeout(600); P.evaluate("document.querySelector('.ae-foi').open=true"); P.wait_for_timeout(100)
    P.fill('[data-enfoi="ibria"]', "60"); P.press('[data-enfoi="ibria"]', "Tab"); P.keyboard.type("4"); P.wait_for_timeout(900); r = P.evaluate("[document.activeElement.dataset.enfoi,document.activeElement.value]")
    verifie("saisie à l'écran : enregistrée, la case suivante garde sa frappe", base.S["reglages/foiEnnemie"] == {"al": {"Eux": {"ibria": 60}}} and r == ["domdis", "4"], (r, base.S.get("reglages/foiEnnemie"))); P.keyboard.type("1"); P.keyboard.press("Enter"); P.wait_for_timeout(900)
    verifie("Entrée : la liste suit", base.S["reglages/foiEnnemie"] == {"al": {"Eux": {"ibria": 60, "domdis": 41}}} and "à deux lectures" not in P.inner_text(".ae-foi summary") and "Cavalerie ou scouts" not in P.inner_text("#enBody") and P.input_value('[data-enfoi="domdis"]') == "41" and P.evaluate("document.querySelector('.ae-foi').open"), base.S["reglages/foiEnnemie"])
    P.fill('[data-enfoi="domdis"]', ""); P.click('[data-enj="*"]'); P.wait_for_timeout(600); verifie("case vidée : foi oubliée, et le bouton cliqué ensuite répond", base.S["reglages/foiEnnemie"]["al"]["Eux"]["domdis"] == "" and P.evaluate("enJoueur") == "*")
    # vues 20 h pile avant l'arrivée : l'heure de détection n'est pas celle du départ
    def tard(j, dep, avant=72000, arr=EXP + 60000): return ["Ana", "Alpha", 250, 440, 1000, j, "Eux", *dep, arr, arr - avant, 0, 0, ""]
    r = charge([tard("T1", (290, 480)), tard("T2", (212, 440)), tard("T3", (255, 445))]); t = P.inner_text("#enBody")
    verifie("vue 20 h avant : siège ou sénateur, jamais une troupe déduite", r["T1"][0] == "dou" and r["T2"][0] == "dou" and r["T1"][2] == "Siège ou sénateur" and "vue 20 h avant, vitesse inconnue" in t and "à deux lectures" not in t, (r, t))
    verifie("trop près pour un sénateur en 20 h : inconnue", r["T3"][0] == "inc", r)
    P.evaluate("intel['290_480']={player:'T1',atk:['Vanquisher'],atkDate:'2026-12-10 10:00:00'}"); r = charge([tard("T1", (290, 480))]); verifie("vieux rapport sans siège : le doute reste écrit", r["T1"][2] == "Siège ou sénateur ? Au rapport : Vanquisher", r)
    verifie("heure seule dans les 24 h", P.inner_text(".ae-card .ae-l .mono") == "04:40", P.inner_text(".ae-card")); charge([tard("T1", (290, 480), arr=EXP + 100000)]); verifie("au-delà : la date aussi", P.inner_text(".ae-card .ae-l .mono") == "29/12 15:46", P.inner_text(".ae-card"))
    verifie("plus aucune carte dans les attaques entrantes", P.locator("#entr img, #entr .ae-map, #entr [data-envue]").count() == 0)
    verifie("aucune erreur de page", not getattr(P, "erreurs", []), getattr(P, "erreurs", [])); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
