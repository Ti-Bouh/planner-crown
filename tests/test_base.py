"""Heures du jeu, enregistrement des troupes et des classements, deux joueurs sur la même case : essais avec la vraie couche d'accès
(src/firebase-shim.js) et une base partagée par plusieurs navigateurs. Données inventées. Usage : python tests/test_base.py [navigateur]"""
import sys
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
from regles import du_site
U = lambda **k: {t: {"home": n, "total": n} for t, n in k.items()}
S = {
 "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01"}, "fiches/bob": {"nom": "Bob", "creeLe": "2026-01-02"}, "fiches/cyr": {"nom": "Cyr", "creeLe": "2026-01-03", "membre": True},
 "fiches/ana/villes/v1": {"name": "Alpha", "x": 250, "y": 440, "castle": True, "units": U(Horseman=50000), "troops": ["Horseman"]},      # 9 cases de la cible a = 1 h 30 en cavalerie
 "fiches/ana/villes/v2": {"name": "Mur", "x": 260, "y": 440, "castle": True, "wall": 7, "reference": "x", "units": U(Ranger=40000, Ballista=900, Guard=0), "troops": ["Ranger", "Ballista"], "ts": 49000},
 "fiches/bob/villes/v1": {"name": "Beta", "x": 250, "y": 458, "castle": True, "units": U(Horseman=60000), "troops": ["Horseman"]},
 "fiches/bob/villes/v2": {"name": "Aide", "x": 250, "y": 443, "castle": True, "units": U(Ranger=900000), "troops": ["Ranger"]},
 "fiches/cyr/villes/300-410": {"name": "300:410", "x": 300, "y": 410, "units": U(Vanquisher=100000), "troops": ["Vanquisher"], "troopSource": "Membres de l'alliance"},
 "fiches/cyr/villes/301-411": {"name": "praets", "x": 301, "y": 411, "units": {}, "troops": ["Praetor"], "troopSource": "Membres de l'alliance"},
 "operations/o": {"nom": "opé 99", "date": "2026-12-28", "conts": [42], "contsCibles": [42], "creeLe": "2026-12-06"},
 "operations/o/cibles/a": {"joueur": "Diego", "x": 250, "y": 449, "ordre": 0}, "operations/o/cibles/b": {"joueur": "Wil", "x": 251, "y": 449, "ordre": 1},
 "operations/o/vagues/w1": {"type": "assaut", "unite": "Horseman", "heure": "10:00:00", "ordre": 0}, "operations/o/vagues/w2": {"type": "assaut", "unite": "Horseman", "heure": "15:00:00", "ordre": 1},
 "menaces/m": {"fiche": "ana", "villeId": "v1", "date": "2026-12-28", "heure": "10:00:00", "type": "terre", "compo": {"Vanquisher": 100000}, "statut": "ouverte", "creeLe": "2026-12-27"},
 "reglages/classements": {"notre": {"w43": "Nous"}, "labels": {}, "frais": {"w43": {"42|p:off": {"t": 2000000300, "par": "Ana"}, "34|p:off": {"t": 2000000300, "par": "Ana"}}, "w41": {"42|p:off": {"t": 5}}}},
 "classements/r1": {"w": "w43", "c": "42", "sc": "p", "n": "Zed", "al": "Eux", "maj": "x", "s": {"off": {"2000000100": 1, "2000000200": 2, "2000000300": 3}, "def": {"2000000300": 9}}},
 "classements/r2": {"w": "w43", "c": "42", "sc": "p", "n": "Yan", "s": {"off": {"2000000300": 7}}},
 "classements/r3": {"w": "w43", "c": "34", "sc": "p", "n": "Zed", "s": {"off": {"2000000300": 8}}},
}
AFF = "operations/o/affectations/"
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None

with sync_playwright() as p:
    base, nav = Base(), navigateur(p); pages = []; base.regles = du_site("ana", "bob")
    def ouvre(moi, **k):
        pg = base.ouvre(nav, moi, **k); pages.append(pg); pg.wait_for_function("ops.length && opCibles.length===2 && opVagues.length===2 && fiches.length===3 && fiches.every(f=>allCities[f.id]) && menaces.length", timeout=20000); pg.evaluate("showView('attaques')"); pg.wait_for_selector("#planTable [data-drop]"); return pg
    ferme = lambda *l: [x.context.close() for x in l]
    envois = lambda: {k[len(AFF):]: (v["fiche"], v["villeId"]) for k, v in sorted(base.S.items()) if k.startswith(AFF)}
    dit = lambda pg: pg.inner_text("#status")
    def attends(pg, vrai):
        for _ in range(100):
            if vrai(): return
            pg.wait_for_timeout(50)
    def choisit(pg, cle, fiche, ville):
        pg.click(f'[data-cell="{cle}"]'); pg.wait_for_selector("#cellEditor #e-save"); pg.select_option("#e-fiche", fiche); pg.select_option("#e-ville", ville)

    print("— Heures du jeu (serveur à UTC − 5 h)")
    vus = {}
    for fuseau in ("Europe/Paris", "America/Toronto", "Asia/Tokyo"):
        base.remplit(S); base.S[AFF + "b__w1"] = {"cibleId": "b", "vagueId": "w1", "fiche": "bob", "villeId": "v1", "heure": "", "statut": "prevu"}; base.v[AFF + "b__w1"] = 1
        t = {}
        for quand, h in (("tôt", "2026-12-28T11:00:00Z"), ("tard", "2026-12-28T14:00:00Z")):   # 06:00 puis 09:00 au serveur ; départ limite 08:30
            pg = ouvre("ana", fuseau=fuseau, maintenant=h); choisit(pg, "a__w1", "ana", "v1")
            t[quand] = [pg.inner_text("#e-warn"), pg.inner_text('[data-cell="a__w1"] .dispo'), pg.text_content("#pvProb")]
            pg.evaluate("pvMode='chrono';renderAttaques()"); pg.wait_for_selector("#pvChrono .pvtick"); t[quand] += [pg.inner_text("#pvChrono"), pg.evaluate("msgText('bob')")]
            pg.evaluate("showView('carteatk')"); pg.wait_for_timeout(250); pg.evaluate("setCarteCont(42);maSelect(250,449,false);$('ma-wave').value='w1';$('ma-wave').dispatchEvent(new Event('change'));renderAtkMap();atkOpen(250,449);$('atk-heure').value='10:00:00';atkRender()"); pg.wait_for_function("!$('maProp').textContent.includes('Choisis une case')"); pg.wait_for_timeout(150)
            t[quand] += [pg.inner_text("#maProp"), pg.inner_text("#atkNote"), pg.inner_text("#atkTable")]
            if quand == "tôt": pg.evaluate("$('atkTable').querySelector('[data-atkagain]').click()"); t["refrappe"] = pg.evaluate("[$('atk-date').value,$('atk-heure').value]"); pg.evaluate("$('atkDlg').close();showView('maintenant')"); pg.wait_for_timeout(1200); t["horloge"] = pg.inner_text("#accClock")
            t["menace " + quand] = pg.evaluate("defAnalyse(menaces[0]).plan.map(o=>o.depart.toISOString())")
            ferme(pg)
        vus[fuseau] = t
    t = vus["Europe/Paris"]
    verifie("06:00 au serveur : encore à temps", t["tôt"][0] == "Trajet 1 h 30 : partir avant lun. 08:30, heure du jeu (dans 2 h 30)." and t["tôt"][1] == "1 dispo à temps", t["tôt"][:2])
    verifie("09:00 au serveur : trop tard", t["tard"][0] == "Trop tard : trajet 1 h 30, il aurait fallu partir avant lun. 08:30, heure du jeu." and t["tard"][1] == "aucune à temps", t["tard"][:2])
    verifie("départ dépassé signalé seulement après l'heure", not t["tôt"][2] and "1 départ déjà passé" in t["tard"][2] and "Bob 08:29" in t["tard"][2], [t["tôt"][2], t["tard"][2]])
    verifie("chronologie à l'heure du jeu", "Impact 10:00" in t["tôt"][3] and "08:30" in t["tôt"][3], t["tôt"][3])
    verifie("carte et fenêtre Attaquer", "partir avant lun. 08:30 (dans 2 h 30)" in t["tôt"][5] and "trop tard de 30 min" in t["tard"][5] and "Arrivée lun. 10:00, heure du jeu : 1 ville(s)" in t["tôt"][6] and "trop tard" in t["tard"][7], t["tôt"][5:8])
    verifie("refrappe après l'aller-retour", t["refrappe"] == ["2026-12-28", "13:01:00"], t["refrappe"])
    verifie("horloge de l'accueil", t["horloge"] == "06:00:00", t["horloge"])
    verifie("menace saisie à la main : départ réel", t["menace tôt"] == t["menace tard"] == ["2026-12-28T14:00:00.000Z"], [t["menace tôt"], t["menace tard"]])
    verifie("mêmes réponses à Paris, Toronto et Tokyo", all(v == t for v in vus.values()), [[k, a, b] for f, v in vus.items() for k, a in v.items() for b in [t[k]] if a != b][:2])
    base.remplit(S); pg = ouvre("ana", maintenant="2026-12-28T14:00:00Z")
    dep = "([j,h,y])=>{ops[0].date=j;return hmJ(atkFeas({x:250,y:440},{x:250,y:y},'Horseman',h).dep)}"
    verifie("nuits de changement d'heure", [pg.evaluate(dep, ["2027-03-28", "04:00:00", 458]), pg.evaluate(dep, ["2027-10-31", "04:00:00", 476])] == ["dim. 01:00", "sam. 22:00"], pg.evaluate(dep, ["2027-03-28", "04:00:00", 458]))
    pg.evaluate("ops[0].date='2026-12-28'"); base.ecris([{"op": "set", "p": "reglages/serveur", "d": {"decalage": -6}}]); pg.wait_for_function("srvDec===-6"); pg.wait_for_function("document.querySelector('[data-cell=\"a__w1\"] .dispo').innerText==='2 dispo à temps'", timeout=5000)
    verifie("réglage « Heure du serveur » suivi en direct", pg.evaluate("$('set-srv').value") == "-6"); ferme(pg)

    print("— Troupes d'une ville")
    base.remplit(S); pg = ouvre("ana"); pg.on("dialog", lambda d: d.accept()); pg.evaluate("selectFiche('ana');showView('fiche')"); pg.click('[data-vmode="table"]'); pg.click('#regBody [data-edit="v2"]'); pg.wait_for_selector("#saveBtn")
    pg.evaluate("document.querySelectorAll('#troopChips input').forEach(i=>i.checked=i.value==='Priestess');$('f-ts').value=50000"); pg.click("#saveBtn"); attends(pg, lambda: base.S["fiches/ana/villes/v2"]["ts"] == 50000)
    v = base.S["fiches/ana/villes/v2"]; verifie("ville corrigée à la main : les anciennes troupes s'en vont", v["units"] == U(Priestess=50000) and v["troops"] == ["Priestess"], v)
    verifie("le reste de la ville est gardé", v["castle"] is True and v["wall"] == 7 and v["reference"] == "x" and v["x"] == 260, v)
    imp = "async l=>{await memSave(memGroup(l));return 1}"
    pg.evaluate(imp, [{"joueur": "Cyr", "xy": "300:410", "troupe": "Druid", "nombre": "80000", "nom": ""}]); v = base.S["fiches/cyr/villes/300-410"]
    verifie("château de membre réimporté : la nouvelle troupe remplace l'ancienne", v["units"] == U(Druid=80000) and v["troops"] == ["Druid"], v)
    pg.evaluate(imp, [{"joueur": "Cyr", "xy": "300:410", "troupe": "", "nombre": "", "nom": "Nord"}, {"joueur": "Cyr", "xy": "301:411", "troupe": "", "nombre": "", "nom": "Est"}]); v = [base.S["fiches/cyr/villes/300-410"], base.S["fiches/cyr/villes/301-411"]]
    verifie("ligne sans troupe : on garde ce qu'on savait", v[0]["name"] == "Nord" and v[0]["units"] == U(Druid=80000) and v[1]["name"] == "Est" and v[1]["troops"] == ["Praetor"], v)
    base.remplit(S); ferme(pg); pg = ouvre("ana"); verifie("type connu sans nombre : le château n'est plus vide", pg.evaluate("troopTypes(allCities.cyr.find(c=>c.id==='301-411'))") == "Praetor", pg.evaluate("allCities.cyr"))

    print("— Classements : retrait ciblé")
    pg.on("dialog", lambda d: d.accept()); pg.evaluate("showView('classements')"); pg.wait_for_function("cl.loaded")
    pg.evaluate("$('clResetPanel').open=true"); pg.wait_for_function("$('clCutCont').options.length===2"); pg.select_option("#clCutCont", "42")
    pg.evaluate("(()=>{const d=new Date(2000000240*1000);$('clCutFrom').value=new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,16)})()"); pg.evaluate("$('clCut').click()"); pg.wait_for_function("$('clCutMsg').textContent.includes('retiré')")
    verifie("les points partent, les plus anciens restent", base.S["classements/r1"]["s"] == {"off": {"2000000100": 1, "2000000200": 2}} and "classements/r2" not in base.S and base.S["classements/r3"]["s"] == {"off": {"2000000300": 8}}, {k: v for k, v in base.S.items() if k.startswith("classements/")})
    f = base.S["reglages/classements"]; verifie("fraîcheur corrigée, sans champ parasite", f["frais"] == {"w43": {"42|p:off": {"t": 2000000200, "par": "Ana"}, "34|p:off": {"t": 2000000300, "par": "Ana"}}, "w41": {"42|p:off": {"t": 5}}} and set(f) == {"notre", "labels", "frais"}, f)
    pg.evaluate("$('clReset').click()"); pg.wait_for_function("$('clResetMsg').textContent.includes('effacé')"); f = base.S["reglages/classements"]
    verifie("réinitialiser un monde garde les autres", f["frais"] == {"w41": {"42|p:off": {"t": 5}}} and f["notre"] == {"w43": "Nous"}, f); ferme(pg)

    print("— Deux joueurs sur la même case")
    base.remplit(S); A, B = ouvre("ana"), ouvre("bob")
    for x, f in ((A, "ana"), (B, "bob")): choisit(x, "a__w1", f, "v1"); x.focus("#e-note")
    A.click("#e-save"); A.wait_for_function("$('status').textContent.startsWith('Case attribuée')"); B.wait_for_function("Object.keys(opAff).length===1"); B.click("#e-save"); B.wait_for_function("$('status').textContent.startsWith('Case attribuée')")
    verifie("les deux envois sont gardés", envois() == {"a__w1": ("ana", "v1"), "a__w1__2": ("bob", "v1")}, envois()); verifie("le second joueur est prévenu", "les deux envois sont gardés" in dit(B) and "gardés" not in dit(A), [dit(A), dit(B)])
    for x in (A, B): x.evaluate("window.__LENT__=200")
    for x, f in ((A, "ana"), (B, "bob")): x.evaluate("f=>{window.__fin=dropTile('b__w1',f+'|v1')}", f)
    for x in (A, B): x.evaluate("window.__fin")
    verifie("deux tuiles déposées en même temps : aucune perdue", {k: v for k, v in envois().items() if k.startswith("b__w1")} in ({"b__w1": ("ana", "v1"), "b__w1__2": ("bob", "v1")}, {"b__w1": ("bob", "v1"), "b__w1__2": ("ana", "v1")}), envois())
    for x in (A, B): x.evaluate("()=>{window.__fin=dropTile('b__w2','ana|v1')}")
    for x in (A, B): x.evaluate("window.__fin")
    verifie("même château déposé deux fois : un seul envoi", [k for k in envois() if k.startswith("b__w2")] == ["b__w2"] and any("déjà sur cette case" in dit(x) for x in (A, B)), [envois(), dit(A), dit(B)])
    for x in (A, B): x.wait_for_function("opAff['b__w2']")
    for x, c in ((A, "a__w1"), (B, "a__w2")): x.evaluate("c=>{window.__fin=moveAff('b__w2',c)}", c)
    for x in (A, B): x.evaluate("window.__fin")
    n = [k for k, v in envois().items() if v == ("ana", "v1") and not k.startswith("b__w1")]; verifie("même envoi déplacé par deux joueurs : un seul exemplaire", "b__w2" not in envois() and (len(n) == 2 and "a__w2" in n or n == ["a__w1"]), envois())
    for x in (A, B): x.evaluate("window.__LENT__=0")

    base.remplit({**S, AFF + "a__w1": {"cibleId": "a", "vagueId": "w1", "fiche": "ana", "villeId": "v1", "heure": "", "statut": "prevu", "fake": False, "note": "", "sen": False, "senN": "", "senH": "", "maj": "x"}}); ferme(A, B); A, B = ouvre("ana"), ouvre("bob")
    A.click('[data-cell="a__w1"]'); A.fill("#e-note", "par le nord"); base.ecris([{"op": "update", "p": AFF + "a__w1", "champs": [[["statut"], "envoye"]]}]); A.wait_for_function("opAff['a__w1'].statut==='envoye'"); A.click("#e-save"); A.wait_for_function("$('status').textContent.startsWith('Case attribuée')")
    v = base.S[AFF + "a__w1"]; verifie("statut changé pendant la saisie : gardé", v["statut"] == "envoye" and v["note"] == "par le nord", v)
    A.click('[data-cell="a__w1"]'); A.fill("#e-note", "par le sud"); B.wait_for_function("opAff['a__w1'].note==='par le nord'"); B.click('[data-cell="a__w1"]'); B.check("#e-fake"); B.click("#e-save"); B.wait_for_function("$('status').textContent.startsWith('Case attribuée')"); A.wait_for_function("opAff['a__w1'].fake"); A.click("#e-save"); A.wait_for_function("$('status').textContent.includes('changé par un autre joueur')"); A.wait_for_timeout(150)
    v = base.S[AFF + "a__w1"]; verifie("envoi changé par un autre : rien n'est écrasé, la nouvelle version s'affiche", v["fake"] is True and v["note"] == "par le nord" and A.is_checked("#e-fake") and A.input_value("#e-note") == "par le nord", [v, dit(A)])
    verifie("le refus s'affiche en rouge", A.locator("#toasts .toast.err").count() == 1)
    note = lambda *l: [x.evaluate("jrnFlush()") for x in l]   # une ligne de journal par geste (sinon les gestes rapprochés sont regroupés)
    note(A, B); A.click("#e-close"); A.evaluate("moveAff('a__w1','b__w2')"); A.wait_for_function("opAff['b__w2']&&!opAff['a__w1']"); note(A); verifie("déplacement", envois() == {"b__w2": ("ana", "v1")}, envois())
    A.click(".toast:last-child .toastundo"); A.wait_for_function("opAff['a__w1']&&!opAff['b__w2']"); note(A); verifie("déplacement annulé", envois() == {"a__w1": ("ana", "v1")} and base.S[AFF + "a__w1"]["statut"] == "envoye", envois())
    A.evaluate("removeAff('a__w1')"); A.wait_for_function("!opAff['a__w1']"); B.wait_for_function("!opAff['a__w1']"); B.evaluate("dropTile('a__w1','bob|v1')"); A.wait_for_function("opAff['a__w1']"); A.click(".toast:last-child .toastundo"); A.wait_for_function("opAff['a__w1__2']")
    verifie("retrait annulé alors que la place est prise : personne n'est effacé", envois() == {"a__w1": ("bob", "v1"), "a__w1__2": ("ana", "v1")}, envois())
    note(A, B); A.wait_for_timeout(200); j = [x["txt"] for k, x in base.S.items() if "/journal/" in k]; verifie("journal de l'opé", "a passé l'envoi de Ana (Alpha) sur Diego · vague 10:00 en fake" in j and any(x.startswith("a déplacé Ana (Alpha) sur Wil") for x in j) and "a mis Bob (Beta) sur Diego · vague 10:00" in j, j)
    A.evaluate("showView('carteatk')"); base.ecris([{"op": "update", "p": "operations/o/vagues/w2", "champs": [[["sen"], True]]}]); A.wait_for_function("opVagues.find(v=>v.id==='w2').sen"); A.evaluate("setCarteCont(42);maSelect(250,449,false);$('ma-wave').value='w2';$('ma-wave').dispatchEvent(new Event('change'))"); A.click('[data-maatt="ana|v1"]'); A.wait_for_function("opAff['a__w2']")
    v = base.S[AFF + "a__w2"]; verifie("« Attribuer » depuis la carte, avec le sénateur de la vague", (v["fiche"], v["villeId"], v["sen"]) == ("ana", "v1", True), v)
    A.context.set_offline(True); A.evaluate("showView('attaques')"); A.evaluate("dropTile('b__w2','ana|v1')"); verifie("sans réseau : refus clair, rien d'écrit plus tard", "pas de connexion" in dit(A) and not any(k.startswith("b__w2") for k in envois()), dit(A)); ferme(A, B)

    print("— Quota de lectures du jour dépassé"); base.remplit(S); A, B = ouvre("ana"), ouvre("bob"); base.quota = True; A.evaluate("dropTile('a__w1','ana|v1')"); verifie("l'attaque est enregistrée quand même", envois() == {"a__w1": ("ana", "v1")}, [envois(), dit(A)])
    B.wait_for_function("opAff['a__w1']"); k = B.evaluate("affPose('a__w1',{cibleId:'a',vagueId:'w1',fiche:'bob',villeId:'v1',heure:'',statut:'prevu'})"); verifie("case déjà prise : les deux envois sont gardés", k == "a__w1__2" and envois() == {"a__w1": ("ana", "v1"), "a__w1__2": ("bob", "v1")}, envois())
    A.evaluate("moveAff('a__w1','b__w2')"); B.wait_for_function("opAff['b__w2']&&!opAff['a__w1']"); verifie("déplacement, sans bandeau", envois() == {"a__w1__2": ("bob", "v1"), "b__w2": ("ana", "v1")} and A.is_hidden("#bandeau"), envois())
    r = B.evaluate("affPose('b__w2',{fiche:'bob',villeId:'v2',cibleId:'b',vagueId:'w2'},{vu:{...opAff['b__w2'],note:'ancienne'}}).then(()=>'fait',e=>e.message)"); verifie("envoi changé par un autre : refusé", "changé par un autre joueur" in r and envois()["b__w2"] == ("ana", "v1"), r); base.quota = False; ferme(A, B)
    e = [x for pg in pages for x in pg.erreurs]; verifie("aucune erreur de page", not e, e); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
