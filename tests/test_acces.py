"""Droits (responsable, joueur, lecture seule), adresses mail, sauvegarde et restauration : essais avec la vraie couche d'accès
(src/firebase-shim.js), les règles de firestore.rules et une base partagée par plusieurs navigateurs. Données inventées.
Usage : python tests/test_acces.py [navigateur]"""
import copy, json, pathlib, re, sys
from playwright.sync_api import sync_playwright
from fausse_base import LEGER, RACINE, Base, navigateur
from regles import du_site
U = lambda **k: {t: {"home": n, "total": n} for t, n in k.items()}
V = lambda nom, x, y, **k: {"name": nom, "x": x, "y": y, "castle": True, "units": U(**k), "troops": list(k), "updatedAt": "2026-12-20T10:00:00.000Z"}
AFF = lambda c, v, f, ville, **k: {"cibleId": c, "vagueId": v, "fiche": f, "villeId": ville, "heure": "", "statut": "prevu", "fake": False, "note": "", "sen": False, "senN": "", "senH": "", **k}
S = {
 "reglages/acces": {"emails": ["zoe@exemple.fr"], "lecture": ["lea@exemple.fr"], "maj": "2026-11-10"}, "reglages/foi": {"foi": {"Ylanna": 3}}, "reglages/serveur": {"decalage": -5},
 "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "email": "ana@exemple.fr"}, "fiches/bob": {"nom": "Bob", "creeLe": "2026-01-02", "email": "bob@exemple.fr"},
 "fiches/zoe": {"nom": "Zoé", "creeLe": "2026-01-03", "email": "zoe@exemple.fr"}, "fiches/dude": {"nom": "Dude", "creeLe": "2026-01-04", "membre": True},
 "fiches/ana/villes/v1": V("Alpha", 250, 440, Horseman=50000), "fiches/ana/villes/v2": V("Mur", 260, 440, Ranger=40000, Ballista=900), "fiches/bob/villes/v1": V("Beta", 250, 458, Horseman=60000),
 "fiches/dude/villes/d1": V("Un", 300, 410, Vanquisher=100000), "fiches/dude/villes/d2": V("Deux", 301, 411, Praetor=90000), "fiches/dude/villes/d3": V("Trois", 302, 412, Scout=100),
 "fiches/zoe/raids/r1": {"creeLe": "2026-12-01", "nom": "raid"}, "fiches/zoe/calculs/reglages": {"a": 1}, "fiches/zoe/recrutement/k1": {"nom": "Camp", "creeLe": "2026-12-01"}, "fiches/zoe/recrutement/k1/rapports/q1": {"creeLe": "2026-12-02", "res": {"or": 5}},
 "operations/o": {"nom": "opé 99", "date": "2026-12-28", "conts": [42], "contsCibles": [42], "creeLe": "2026-12-06"},
 "operations/o/cibles/a": {"joueur": "Diego", "x": 250, "y": 449, "ordre": 0}, "operations/o/vagues/w1": {"type": "assaut", "unite": "Horseman", "heure": "10:00:00", "ordre": 0},
 "operations/o/affectations/a__w1": AFF("a", "w1", "ana", "v1"), "operations/o/affectations/a__w1__2": AFF("a", "w1", "dude", "d1"), "operations/o/journal/j1": {"t": 1766000000000, "par": "Ana", "txt": "a créé", "undo": []},
 "renseignements/250_449": {"x": 250, "y": 449, "city": "Fort", "player": "Diego", "alliance": "Eux", "castle": True, "def": ["Ranger"], "atk": [], "defDate": "2026-12-20 10:00:00", "atkDate": "", "note": "", "cls": 1},
 "fichesVilles/250_449": {"x": 250, "y": 449, "v": {"Ana": {"t": ["Ranger"], "src": "csv", "maj": 5}}}, "classements/r1": {"w": "w43", "c": "42", "sc": "p", "n": "Zed", "s": {"off": {"2000000300": 7}}},
 "troupesC33/t1": {"nom": "Max", "troupes": {}, "maj": "x"}, "barons/b1": {"x": 250, "y": 451, "fiche": "ana", "statut": "envoye", "maj": "x"}, "plans/p1": {"nom": "Plan", "texte": "aller"},
 "menaces/m": {"fiche": "ana", "villeId": "v1", "date": "2026-12-28", "heure": "10:00:00", "type": "terre", "compo": {}, "statut": "ouverte", "creeLe": "2026-12-27"}, "renforts/f1": {"menaceId": "m", "fiche": "dude", "villeId": "d1", "unite": "Ranger", "nombre": 5, "statut": "prevu"},
 "reservations/250_452": {"x": 250, "y": 452, "fiche": "ana"}, "suggestions/s1": {"texte": "idée", "statut": "afaire"},
 "carte/terrain_C42": {"cells": {"250_440": "foret"}}, "carte/fond_C42/tuiles/0_0": {"img": "data:image/gif;base64,R0lGODlhAQABAAAAACwAAAAAAQABAAA=", "p": 12},
}
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
regles = du_site("ana", "bob")

print("— Règles Firebase")
qui = {"responsable": "Ana@exemple.fr", "joueur": "zoe@exemple.fr", "lecture": "lea@exemple.fr", "inconnu": "max@exemple.fr", "pas connecté": None}
DATE = {"_maj": {"§maintenant": 1}}
def droits(action, chemin, donnees=DATE): return [n for n, m in qui.items() if regles.permis(S, m, action, chemin, donnees=donnees)]
tous = ["responsable", "joueur", "lecture"]
for nom, action, chemin, attendu in (("lire une ville", "read", "fiches/ana/villes/v1", tous), ("lire la liste des accès", "read", "reglages/acces", tous), ("modifier une ville", "update", "fiches/ana/villes/v1", tous[:2]), ("ajouter un envoi", "create", "operations/o/affectations/z", tous[:2]),
    ("supprimer une opé", "delete", "operations/o", tous[:1]), ("effacer le journal", "delete", "operations/o/journal/j1", tous[:1]), ("retirer un envoi", "delete", "operations/o/affectations/a__w1", tous[:2]), ("changer un réglage", "update", "reglages/foi", tous[:2]), ("créer une fiche", "create", "fiches/neuf", tous[:2]), ("changer les accès", "update", "reglages/acces", tous[:1]), ("supprimer un joueur", "delete", "fiches/dude", tous[:1]), ("lire la page témoin", "read", "regles/essai", [])):
    verifie(f"{nom} : {', '.join(attendu) or 'personne'}", droits(action, chemin) == attendu, droits(action, chemin))
legers = ["renseignements/x", "fichesVilles/x", "classements/x", "fiches/ana/villes/v1", *(f"operations/o/{s}/x" for s in ("cibles", "vagues", "affectations", "journal"))]
verifie("les collections datées sont celles de la page", all(LEGER.fullmatch(c.rsplit("/", 1)[0]) for c in legers) and LEGER.pattern.count("|") == len(legers) - 1, LEGER.pattern)
verifie("écriture sans l'heure du serveur : refusée à tous là où elle est attendue", not any(droits(a, c, {}) + droits(a, c, {"_maj": {"§t": [1798000000, 0]}}) for a in ("create", "update") for c in legers))
verifie("ailleurs, rien n'est demandé", all(droits("create", c, {}) == tous[:2] for c in ("operations/neuve", "fiches/neuve", "fiches/ana/raids/r", "fiches/ana/recrutement/k/rapports/q", "barons/b", "carte/fond_C42/tuiles/0_0")))
verifie("adresse non vérifiée par Google : refusée", not regles.permis(S, "ana@exemple.fr", "read", "barons/b1", False)); verifie("liste des accès effacée : les responsables entrent encore", regles.permis({}, "bob@exemple.fr", "read", "barons/b1") and not regles.permis({}, "zoe@exemple.fr", "read", "barons/b1"))

with sync_playwright() as p:
    base, nav = Base(), navigateur(p); pages = []; base.regles = regles
    def ouvre(moi, pret=True, **k):
        pg = base.ouvre(nav, moi, **k); pages.append(pg)
        if pret: pg.wait_for_function("fiches.length>=3 && ops.length && Object.keys(allCities).length>=3 && Object.keys(intel).length", timeout=20000)
        return pg
    ferme = lambda *l: [x.context.close() for x in l]
    dit = lambda pg, s="#status": pg.inner_text(s)
    acces = lambda: {k: base.S["reglages/acces"].get(k) for k in ("emails", "lecture", "chefs")}
    def attends(pg, vrai):
        for _ in range(100):
            if vrai(): return True
            pg.wait_for_timeout(50)
        return False
    def reglages(pg): pg.evaluate("showView('outils')"); pg.wait_for_function("!estChef() || accRegles!==null")
    liste = lambda pg: [re.sub(r"\s+", " ", t).strip() for t in pg.locator("#accList > span").all_inner_texts()]

    print("— Accès"); base.remplit(S); A = ouvre("ana"); attends(A, lambda: acces()["chefs"])
    verifie("un responsable s'inscrit lui-même, la liste reste intacte", acces() == {"emails": ["zoe@exemple.fr"], "lecture": ["lea@exemple.fr"], "chefs": ["ana@exemple.fr"]}, acces())
    B = ouvre("bob"); attends(B, lambda: len(acces()["chefs"]) == 2); reglages(A); reglages(B)
    verifie("liste : toujours, joueur, lecture seule", [(re.search(r"toujours$|joueur Passer en lecture seule Retirer$|lecture seule Passer joueur Retirer$", x) or [x])[0] for x in liste(A)] == ["toujours", "toujours", "joueur Passer en lecture seule Retirer", "lecture seule Passer joueur Retirer"], liste(A))
    verifie("nouvelles règles reconnues", A.is_hidden("#accRegles") and A.evaluate("accRegles") is True)
    for pg in (A, B): pg.evaluate("window.__LENT__=150")
    A.fill("#acc-mail", "Nina@exemple.fr "); B.fill("#acc-mail", "omar@exemple.fr"); B.select_option("#acc-droit", "lecture"); A.click("#accForm button"); B.click("#accForm button"); attends(A, lambda: len(acces()["emails"] + acces()["lecture"]) == 4)
    verifie("deux ajouts en même temps : aucune adresse perdue", acces()["emails"] == ["zoe@exemple.fr", "nina@exemple.fr"] and acces()["lecture"] == ["lea@exemple.fr", "omar@exemple.fr"], acces())
    A.fill("#acc-mail", "zoe@exemple.fr"); A.click("#accForm button"); verifie("adresse déjà dans la liste", "déjà cet accès" in dit(A, "#acc-msg"), dit(A, "#acc-msg"))
    A.fill("#acc-mail", "bob@exemple.fr"); A.click("#accForm button"); verifie("un responsable ne peut pas être mis dans la liste", "déjà cet accès" in dit(A, "#acc-msg") and "bob@exemple.fr" not in acces()["emails"], dit(A, "#acc-msg"))
    for _ in 2 * "x": A.click('[data-accdroit="nina@exemple.fr"]')
    attends(A, lambda: "nina@exemple.fr" in acces()["lecture"]); verifie("passer un joueur en lecture seule", acces()["emails"] == ["zoe@exemple.fr"] and acces()["lecture"][-1] == "nina@exemple.fr", acces())

    print("— Joueur"); Z = ouvre("zoe"); reglages(Z)
    verifie("ni formulaire, ni adresses, ni suppression", Z.is_hidden("#accForm") and not liste(Z) and not Z.locator("#playerList .pdel").count() and Z.is_visible("#svFaire") and Z.is_hidden("#svOuvrir") and Z.is_hidden("#bandeau"))
    verifie("il sait à qui demander", "gérés par Ana et Bob" in Z.text_content("#accInfo"), Z.text_content("#accInfo"))
    n = len(base.ev); r = Z.evaluate("deleteFiche('dude').then(()=>'fait',e=>e.message)"); verifie("supprimer un joueur : refusé avant toute écriture", "réservé" in r and len(base.ev) == n, r)
    r = Z.evaluate("db.doc('fiches/dude').delete().then(()=>'fait',e=>e.message)"); verifie("même en contournant la page, en français", "droits insuffisants" in r and "fiches/dude" in base.S, r)
    Z.evaluate("db.doc('barons/b1').update({statut:'pris'})"); verifie("il modifie le reste", attends(Z, lambda: base.S["barons/b1"]["statut"] == "pris"))
    for _ in 2 * "x": A.click('[data-accdel="zoe@exemple.fr"]')
    Z.wait_for_selector("#fbGate", timeout=8000); verifie("accès retiré pendant la visite : l'écran se ferme", "n'a pas accès" in dit(Z, "#fbGate") and attends(Z, lambda: Z.evaluate("localStorage.copieVidee") == "1"), dit(Z, "#fbGate"))

    print("— Lecture seule"); base.remplit({**S, "reglages/acces": {**S["reglages/acces"], "chefs": ["ana@exemple.fr", "bob@exemple.fr"]}}); L = ouvre("lea"); L.evaluate("showView('attaques')"); L.wait_for_selector("#planTable [data-drop]"); L.wait_for_timeout(600)
    verifie("bandeau visible, rien d'écrit en ouvrant", "Lecture seule" in dit(L, "#bandeau") and dit(L) == "Lecture seule" and not base.ev, (dit(L), base.ev))
    L.evaluate("dropTile('a__w1','bob|v1')"); L.wait_for_timeout(300); verifie("un envoi est refusé, avec la raison", "lecture seule" in dit(L) and not base.ev, dit(L))
    L.evaluate("db.doc('barons/b1').update({statut:'pris'}).catch(e=>setStatus('Non enregistré : '+e.message))"); L.wait_for_timeout(200); verifie("message en rouge", "lecture seule" in dit(L) and L.locator(".toast.err").count() >= 1 and not base.ev, dit(L))
    reglages(L); verifie("ni accès ni sauvegarde", L.is_hidden("#accForm") and L.is_hidden("#svPanel"))
    M = ouvre("max", False); M.wait_for_selector("#fbGate"); M.wait_for_timeout(200); verifie("un inconnu ne voit rien", "n'a pas accès" in dit(M, "#fbGate") and not M.evaluate("fiches.length"), dit(M, "#fbGate"))

    print("— Adresses mail"); ferme(L, M); vues = A.evaluate("[...new Set([...document.querySelectorAll('.vbtn[data-view]')].map(b=>b.dataset.view))]"); vu = []
    for pg, moi in ((A, "ana"), (B, "bob")):
        for v in vues:
            pg.evaluate("v=>showView(v)", v); pg.wait_for_timeout(120); t = pg.evaluate("document.body.innerText")
            if "@exemple.fr" in t and v != "outils": vu.append((moi, v))
    A.evaluate("fpPlayer('Ana')"); vu += [("tiroir",)] if "@" in dit(A, "#fpDrawer") else []; A.evaluate("fpClose()"); verifie(f"aucune adresse sur les {len(vues) - 1} pages, sauf Réglages", len(vues) > 15 and not vu, vu)
    A.click("#avBtn"); verifie("elle est dans le menu de l'avatar", "ana@exemple.fr" in dit(A, "#avMenu") and "Se déconnecter" in dit(A, "#avMenu"), dit(A, "#avMenu")); A.keyboard.press("Escape")
    C = ouvre("ana", False, page="calculs.html"); C.wait_for_selector("#fbUser"); verifie("Début de serveur : déconnexion sans l'adresse", "Se déconnecter" in dit(C, "#fbUser") and "@" not in C.evaluate("document.body.innerText")); ferme(C); C = ouvre("lea", False, page="calculs.html"); C.wait_for_selector("#bandeau"); verifie("Début de serveur : lecture seule annoncée", "Lecture seule" in dit(C, "#bandeau")); ferme(C)

    print("— Sauvegarde"); neuf = lambda: base.remplit({**S, "reglages/acces": {**S["reglages/acces"], "chefs": ["ana@exemple.fr", "bob@exemple.fr"]}}); ferme(A, B); neuf(); A = ouvre("ana"); reglages(A)
    sans = lambda S: {k: ({x: y for x, y in v.items() if x != "email"} if re.fullmatch(r"fiches/[^/]+", k) else v) for k, v in S.items() if k != "reglages/acces"}
    with A.expect_download() as d: A.click("#svFaire")
    f = pathlib.Path(d.value.path()); t = f.read_text("utf-8"); j = json.loads(t)
    verifie("toute la base est dans le fichier", j["docs"] == sans(S), sorted(set(sans(S)) ^ set(j["docs"])))
    verifie("sans adresse mail ni liste des accès", "@" not in t and "reglages/acces" not in t); verifie("nom du fichier daté", re.fullmatch(r"planner-crown-sauvegarde-\d{4}-\d\d-\d\d-\d\dh\d\d\.json", d.value.suggested_filename), d.value.suggested_filename)
    A.context.set_offline(True); A.click("#svFaire"); A.wait_for_function("document.querySelector('#svMsg').textContent.includes('impossible')"); verifie("sans réseau : refus, pas de fichier incomplet", "Rien n'a été enregistré" in dit(A, "#svMsg"), dit(A, "#svMsg")); A.context.set_offline(False); A.wait_for_timeout(300)

    print("— Restauration"); fichier = {"name": "sauvegarde.json", "mimeType": "application/json", "buffer": t.encode()}
    def rouvre(f=fichier): A.evaluate("svFerme();svMsg('')"); A.set_input_files("#svFichier", f); A.wait_for_function("!document.querySelector('#svBox').hidden || document.querySelector('#svMsg').textContent.includes('impossible')")
    lignes = lambda: [re.sub(r"\s+", " ", x).strip() for x in A.locator("#svBox tbody tr").all_inner_texts()]
    def remet(*noms, ecrase=False):
        for n in noms: A.check(f'#svBox input[aria-label="{n}"]')
        if ecrase: A.check("#svEcrase")
        A.click("#svRemet"); A.click("#svRemet"); A.wait_for_function("document.querySelector('#svMsg').textContent.startsWith('Restauré')")
    rouvre(); verifie("rien à remettre quand rien n'a changé", "contient déjà tout" in dit(A, "#svBox"), dit(A, "#svBox"))
    A.evaluate("deleteFiche('dude')"); attends(A, lambda: "fiches/dude" not in base.S); journal = lambda: [k for k, v in base.S.items() if "/journal/" in k and v["txt"] == "a supprimé le joueur Dude et son envoi"]; attends(A, journal)
    verifie("joueur supprimé avec ses villes, son envoi et son renfort, noté au journal de l'opé", len(journal()) == 1 and not any("dude" in json.dumps([k, v]) for k, v in base.S.items()), sorted(k for k, v in base.S.items() if "dude" in json.dumps([k, v]))); base.S.pop(journal()[0])
    rouvre(); verifie("il est proposé avec tout ce qui est parti avec lui", lignes() == ["Joueur Dude 1 fiche, 3 villes, 1 envoi, 1 renfort —"], lignes())
    remet("Joueur Dude"); verifie("la base est revenue comme avant", sans(base.S) == sans(S), sorted(set(sans(S)) ^ set(sans(base.S)))); verifie("les adresses déjà reliées sont gardées", base.S["fiches/ana"].get("email") == "ana@exemple.fr")
    A.click(".toast:last-child .toastundo"); verifie("« Annuler » retire ce qui vient d'être remis", attends(A, lambda: len(base.S) == len(S) - 6), len(base.S)); neuf(); A.reload(); A.wait_for_function("ops.length && opCibles.length"); reglages(A)
    A.evaluate("$('op-del').click();$('od-nom').value=$('od-nom').placeholder;$('od-nom').dispatchEvent(new Event('input'));$('od-go').click()")
    attends(A, lambda: "operations/o" not in base.S); base.S.pop("operations/o/journal/j1", None); rouvre(); verifie("opé supprimée", lignes() == ["opé 99 1 opé, 1 cible, 1 vague, 2 envois, 1 ligne de journal —"], lignes()); remet("opé 99"); verifie("opé revenue avec ses envois et son journal", sans(base.S) == sans(S), sorted(set(sans(S)) ^ set(sans(base.S))))
    base.ecris([{"op": "set", "p": "fiches/ana/villes/v1", "d": V("Alpha", 250, 440, Horseman=1)}, {"op": "set", "p": "fiches/ana", "d": {**S["fiches/ana"], "nom": "Anna"}}, {"op": "set", "p": "barons/b2", "d": {"x": 1, "y": 1}}, {"op": "delete", "p": "plans/p1"}]); rouvre()
    verifie("modifié et disparu séparés", lignes() == ["Joueur Ana — 1 fiche, 1 ville", "Plans 1 plan —"], lignes()); A.check('#svBox input[aria-label="Joueur Ana"]'); verifie("un changement plus récent n'est pas écrasé par défaut", A.is_disabled("#svRemet") and "Rien n'a disparu" in dit(A, "#svRemet"), dit(A, "#svRemet"))
    with A.expect_download() as d: remet("Joueur Ana", "Plans", ecrase=True)
    avant = json.loads(pathlib.Path(d.value.path()).read_text("utf-8"))["docs"]; verifie("la version d'avant est d'abord enregistrée", avant["fiches/ana/villes/v1"]["units"]["Horseman"]["total"] == 1 and "avant-restauration" in d.value.suggested_filename, d.value.suggested_filename)
    x = dict(base.S); neuf_baron = x.pop("barons/b2", None); verifie("tout est revenu, l'ajout récent est gardé, l'adresse aussi", sans(x) == sans(S) and neuf_baron and base.S["fiches/ana"]["email"] == "ana@exemple.fr", sorted(k for k in sans(S) if sans(x).get(k) != sans(S)[k]))
    for nom, contenu in (("autre fichier", b'{"a":1}'), ("fichier illisible", b"villes;x;y"), ("chemins interdits", json.dumps({"planner-crown": 1, "docs": {"reglages/acces": {"emails": []}, "x/y": {"a": 1}, "fiches/a/b": {"c": 1}}}).encode())):
        n = len(base.ev); rouvre({**fichier, "buffer": contenu}); verifie(f"{nom} : refusé", "impossible" in dit(A, "#svMsg") and len(base.ev) == n, dit(A, "#svMsg"))

    # reservations et barons : plus utilisées par le site (pages retirées), gardées dans la sauvegarde pour les anciens fichiers
    print("— Collections"); code = "".join((RACINE / f).read_text("utf-8") for f in ("index.html", "calculs.html", "src/entrantes.js", "src/planner-addons.js")); sv = (RACINE / "src/sauvegarde.js").read_text("utf-8")
    racines = set(re.findall(r"(?:collection|doc)\([\"`]([A-Za-z0-9]+)", code)) - {"regles"}; connues = set(json.loads(re.search(r"SV_BASE = (\[.*?\]);", sv)[1])); sous = {a: set(re.findall(rf"{a}/\$\{{[^}}]+\}}/([a-zA-Z]+)", code)) for a in ("fiches", "operations")}; dit_sous = {a: set(re.findall(r'"(\w+)"', re.search(rf"{a}:\[(.*?)\]", sv)[1])) for a in sous}
    verifie(f"les {len(racines)} collections utilisées par le site sont dans la sauvegarde", racines | {"reservations", "barons"} == connues and all(sous[a] <= dit_sous[a] for a in sous), (racines ^ connues, {a: sous[a] - dit_sous[a] for a in sous}))

    print("— Anciennes règles, déconnexion"); ferme(A); base.regles = None; neuf(); A = ouvre("ana"); reglages(A); A.wait_for_function("accRegles===false")
    verifie("anciennes règles : signalées, « Lecture seule » indisponible", A.is_visible("#accRegles") and A.evaluate("$('acc-droit').querySelector('[value=lecture]').disabled") and not any("Passer en lecture" in x for x in liste(A)), liste(A))
    A.click("#avBtn"); A.click("#fbUser button"); A.wait_for_selector("#fbGate", timeout=8000); verifie("déconnexion : écran de connexion, copie locale vidée", "Connecte-toi" in dit(A, "#fbGate") and A.evaluate("localStorage.copieVidee") == "1" and A.evaluate("localStorage.viderCopie") is None, dit(A, "#fbGate"))
    A.click("#fbGateBtn"); A.wait_for_function("fiches.length===4"); verifie("reconnexion", A.locator("#fbGate").count() == 0)
    e = [x for pg in pages for x in pg.erreurs]; verifie("aucune erreur de page", not e, e); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
