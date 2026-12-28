"""Lectures réduites (src/firebase-shim.js, « lectures réduites »), base qui ne répond plus, suppressions sans reste : essais avec une copie locale
gardée d'une visite à l'autre et un compteur de lectures (tests/faux-firebase/). Données inventées. Usage : python tests/test_lectures.py [navigateur]"""
import json, sys
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
from regles import du_site
S = {"reglages/acces": {"emails": ["zoe@exemple.fr"], "chefs": ["ana@exemple.fr"], "maj": "x"}, "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "email": "ana@exemple.fr"}, "fiches/zoe": {"nom": "Zoé", "creeLe": "2026-01-02", "email": "zoe@exemple.fr"}, "fiches/dude": {"nom": "Dude", "creeLe": "2026-01-03", "membre": True},
 **{f"fiches/{f}/villes/v{i}": {"name": f"{f} {i}", "x": 250 + i, "y": 440 + k, "castle": True, "units": {"Ranger": {"home": 1000, "total": 1000}}, "troops": ["Ranger"]} for k, f in enumerate(("ana", "zoe", "dude")) for i in range(40)},
 **{f"renseignements/{300 + i % 50}_{400 + i // 50}": {"x": 300 + i % 50, "y": 400 + i // 50, "city": f"Fort {i}", "player": f"Ennemi {i % 9}", "alliance": "Eux", "castle": True, "def": ["Ranger"], "atk": [], "defDate": "2026-12-20 10:00:00", "atkDate": "", "note": "", "cls": 1} for i in range(300)},
 **{f"fichesVilles/{300 + i}_400": {"x": 300 + i, "y": 400, "v": {"Ana": {"t": ["Ranger"], "src": "csv", "maj": 5}}} for i in range(30)}, **{f"classements/r{i}": {"w": "w43", "c": "42", "sc": "p", "n": f"Ennemi {i}", "s": {"off": {"2000000300": i}}} for i in range(50)},
 "operations/o": {"nom": "opé 99", "date": "2026-12-28", "conts": [42], "contsCibles": [42], "creeLe": "2026-12-06"}, "operations/vieille": {"nom": "opé 1", "date": "2026-10-01", "contsCibles": [42], "creeLe": "2026-10-01"},
 **{f"operations/o/cibles/c{i}": {"joueur": f"Ennemi {i}", "x": 250 + i, "y": 449, "ordre": i} for i in range(5)}, "operations/o/vagues/w": {"type": "assaut", "unite": "Ranger", "heure": "10:00:00", "ordre": 0},
 **{f"operations/o/journal/j{i}": {"t": 1766000000000 + i, "par": "Ana", "txt": f"ligne {i}", "undo": []} for i in range(100)}, "fiches/dude/raids/r1": {"creeLe": "x"}, "fiches/dude/calculs/reglages": {"a": 1}, "fiches/dude/recrutement/k": {"creeLe": "x"}, "fiches/dude/recrutement/k/rapports/q": {"creeLe": "x"}}
AFF = lambda c, f, v: {"cibleId": c, "vagueId": "w", "fiche": f, "villeId": v, "heure": "", "statut": "prevu", "fake": False, "note": "", "sen": False, "senN": "", "senH": ""}
S.update({"operations/o/affectations/c0__w": AFF("c0", "ana", "v0"), "operations/o/affectations/c1__w": AFF("c1", "dude", "v0"), "operations/vieille/affectations/c1__w": AFF("c1", "dude", "v1")})
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None

with sync_playwright() as p:
    base, nav = Base(), navigateur(p); erreurs = []; base.remplit(S); base.regles = du_site("ana"); PRET = "typeof jrn!=='undefined' && ops.length && opCibles.length===5 && fiches.length && fiches.every(f=>(allCities[f.id]||[]).length>=39) && Object.keys(intel).length>=290 && jrn.length>=100"
    def page(c, nom="index.html", horloge=False):
        """une visite de plus dans le même navigateur : la copie locale est gardée"""
        pg = c.new_page(); pg.on("pageerror", lambda e: erreurs.append(str(e))); horloge and pg.clock.install(); pg.goto(f"{base.url}/{nom}"); pg.wait_for_function(PRET, timeout=20000); pg.wait_for_timeout(500); return pg
    def navig(moi): pg = base.ouvre(nav, moi); pg.on("pageerror", lambda e: erreurs.append(str(e))); pg.wait_for_function(PRET, timeout=20000); pg.wait_for_timeout(500); return pg.context, pg
    lus = lambda pg: (pg.evaluate("window.__LUS__"), pg.evaluate("window.__LUSPAR__"))
    def attends(pg, vrai):
        for _ in range(120):
            if vrai(): return True
            pg.wait_for_timeout(50)
        return False
    def vu(pg): return pg.evaluate("({villes:Object.fromEntries(fiches.map(f=>[f.id,Object.fromEntries((allCities[f.id]||[]).map(c=>[c.id,c.name]))])),rens:Object.fromEntries(Object.entries(intel).map(([k,v])=>[k,v.city])),aff:Object.keys(opAff).sort(),cibles:opCibles.map(c=>c.joueur),jrn:jrn.length,fv:Object.keys(fv.docs).length,cl:(cl.raw||[]).length})")
    def vrai(): D = lambda c: {k[len(c) + 1:]: v for k, v in base.S.items() if k.rsplit("/", 1)[0] == c}; return {"villes": {f: {i: v["name"] for i, v in D(f"fiches/{f}/villes").items()} for f in D("fiches")}, "rens": {k: v["city"] for k, v in D("renseignements").items()}, "aff": sorted(D("operations/o/affectations")), "cibles": [v["joueur"] for v in sorted(D("operations/o/cibles").values(), key=lambda v: v["ordre"])], "jrn": len(D("operations/o/journal")), "fv": len(D("fichesVilles")), "cl": len(D("classements"))}
    egal = lambda pg: attends(pg, lambda: vu(pg) == vrai())
    def ecart(pg): a, b = vu(pg), vrai(); return {k: (a[k], b[k]) for k in a if a[k] != b[k]}

    print("— Ouvertures"); c, A = navig("ana"); n1, d = lus(A); verifie(f"première visite : tout est lu ({n1} lectures)", egal(A) and n1 > 600, (n1, ecart(A)))
    A.close(); A = page(c); n2, d = lus(A); verifie(f"visite suivante : moins de 60 lectures ({n2})", egal(A) and n2 < 60, (n2, d, ecart(A))); verifie("la page ne voit pas le champ technique", "_maj" not in A.evaluate("JSON.stringify([allCities,intel,opAll,jrn,fv.docs])"))

    print("— Ce que les autres ont fait entre-temps"); z, Z = navig("zoe"); A.close()
    Z.evaluate("""Promise.all([db.doc('fiches/zoe/villes/v3').update({name:'Renommée'}), db.doc('fiches/zoe/villes/neuve').set({name:'Neuve',x:299,y:499,castle:true}), db.doc('fiches/zoe/villes/v7').delete(),
      db.doc('renseignements/301_400').set({x:301,y:400,city:'Prise',player:'Autre',def:[],atk:[]}), db.doc('renseignements/302_400').delete(), db.doc('fichesVilles/305_400').set({choix:{t:['Triari'],par:'Zoé',maj:9}},{merge:true}),
      db.transaction(async t=>{await t.get('operations/o/affectations/c2__w'); t.set('operations/o/affectations/c2__w',{cibleId:'c2',vagueId:'w',fiche:'zoe',villeId:'v1',statut:'prevu'});}), db.collection('operations/o/journal').add({t:Date.now(),par:'Zoé',txt:'essai',undo:[]}), db.lot([{p:'classements/r1',d:null},{p:'classements/neuf',d:{w:'w43',c:'42',sc:'p',n:'Zed',s:{off:{'2000000300':1}}}}])])""")
    A = page(c); n, d = lus(A); verifie(f"tout y est à la visite suivante, ajouts, changements et suppressions ({n} lectures)", egal(A) and n < 80, (n, d, ecart(A))); verifie("une fiche de ville fusionnée garde le reste", A.evaluate("fv.docs['305_400'].v.Ana.t[0]") == "Ranger")
    Z.evaluate("db.doc('fiches/zoe/villes/v9').delete()"); Z.evaluate("db.doc('fiches/zoe/villes/v8').update({name:'En direct'})"); verifie("page ouverte : changement et suppression reçus en direct", egal(A), ecart(A))
    A.evaluate("db.doc('fiches/ana/villes/v2').update({name:'À moi'})"); verifie("dans les deux sens", egal(Z) and egal(A), (ecart(Z), ecart(A)))

    print("— Quand la copie locale n'est plus sûre"); base.S.pop("renseignements/303_400"); base.S["fiches/zoe/villes/v4"]["name"] = "Vieille page"; A.close(); A = page(c); verifie("suppression faite sans trace : pas encore vue", "303_400" in A.evaluate("intel"))
    A.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('synchro:')).forEach(k=>{const e=JSON.parse(localStorage[k]);e.compte=0;localStorage[k]=JSON.stringify(e)})"); A.close(); A = page(c); verifie("vérification du jour : l'écart est vu et la collection relue", attends(A, lambda: "303_400" not in A.evaluate("intel")), "303_400")
    A.evaluate("showView('outils')"); A.click("#svRelire button"); A.wait_for_function(PRET); verifie("« Relire toute la base » rattrape une ville changée par une page d'avant", egal(A) and lus(A)[0] > 500, (lus(A)[0], ecart(A)))
    A.evaluate("localStorage.setItem('fauxCopie', JSON.stringify(Object.fromEntries(Object.entries(JSON.parse(localStorage.fauxCopie)).slice(0,200))))"); A.close(); A = page(c); verifie("copie locale abîmée : relue", egal(A), ecart(A))
    A.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('synchro:')).forEach(k=>{const e=JSON.parse(localStorage[k]);e.plein-=15*864e5;localStorage[k]=JSON.stringify(e)})"); A.close(); A = page(c); verifie("après 14 jours : tout est relu", egal(A) and lus(A)[0] > 500, lus(A)[0])

    print("— Suppressions"); Z.context.close(); A.evaluate("deleteFiche('dude')"); attends(A, lambda: "fiches/dude" not in base.S); reste = lambda x: [k for k, v in base.S.items() if x in k.split("/") or (isinstance(v, dict) and v.get("fiche") == x)]
    verifie("joueur : villes, raids, calculs, recrutement et envois des anciennes opés", not reste("dude"), reste("dude")); A.evaluate("subscribeOp('o')"); A.wait_for_function("opCibles.length===5")
    A.evaluate("$('op-del').click();$('od-nom').value=$('od-nom').placeholder;$('od-nom').dispatchEvent(new Event('input'));$('od-go').click()")
    attends(A, lambda: "operations/o" not in base.S); verifie("opé : cibles, vagues, envois et journal", not reste("o"), reste("o")); A.close()

    print("— Base qui ne répond plus"); base.remplit(S); c.close(); c, A = navig("ana"); A.close(); B = page(c, horloge=True); verifie("tout va bien : pas de bandeau", B.is_hidden("#bandeau"))
    c.set_offline(True); B.wait_for_timeout(300); B.clock.fast_forward(11000); B.wait_for_selector("#bandeau:not([hidden])", timeout=5000); t = B.inner_text("#bandeau"); verifie("sans internet : le bandeau le dit, avec l'heure des données", "Pas de connexion à internet" in t and "tu vois les données de" in t and B.inner_text("#status") == "En attente de la base", (t, B.inner_text("#status")))
    c.set_offline(False); B.clock.fast_forward(1000); verifie("retour du réseau : le bandeau s'en va", attends(B, lambda: B.is_hidden("#bandeau") and B.inner_text("#status") == "Enregistré automatiquement"), B.inner_text("#status"))
    B.evaluate("window.__MUET__=1;void db.doc('fiches/ana/villes/v1').update({name:'Tard'})"); [B.clock.fast_forward(10500) or B.wait_for_timeout(200) for _ in 2 * "x"]; B.wait_for_selector("#bandeau:not([hidden])", timeout=5000); t = B.inner_text("#bandeau"); verifie("écriture sans réponse : le bandeau le dit", "pas encore enregistrés" in t and B.inner_text("#status") == "En attente de la base", (t, B.inner_text("#status")))
    B.evaluate("window.__MUET__=0"); B.clock.fast_forward(1000); verifie("une fois enregistrée, il s'en va", attends(B, lambda: B.is_hidden("#bandeau") and base.S["fiches/ana/villes/v1"]["name"] == "Tard"), base.S["fiches/ana/villes/v1"]["name"]); B.close()
    base.rest = 429; pg = c.new_page(); pg.clock.install(); pg.goto(base.url + "/index.html"); pg.wait_for_selector("#bandeau:not([hidden])", timeout=8000); t = pg.inner_text("#bandeau"); verifie("quota du jour atteint : dit clairement, avec l'heure de reprise", "quota gratuit" in t and "09:00" in t, t)
    verifie("aucune erreur de page", not erreurs, erreurs[:5]); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
