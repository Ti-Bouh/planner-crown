"""Départs : recherches de vitesse et foi, sénateur, navires, vagues d'après minuit. Les heures attendues sont recalculées ici, sans le code du site.
Données inventées. Usage : python tests/test_departs.py [navigateur]"""
import datetime as D, json, math, sys
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
U = lambda **k: {n: {"home": v, "total": v} for n, v in k.items()}
V = lambda nom, x, y, **k: {"name": nom, "x": x, "y": y, "castle": True, "units": U(**k), "troops": list(k), "ts": 0, "updatedAt": "2026-12-27T10:00:00.000Z"}
A = lambda c, v, f, ville, **k: {"cibleId": c, "vagueId": v, "fiche": f, "villeId": ville, "heure": "", "statut": "prevu", "fake": False, "note": "", "sen": False, "senN": "", "senH": "", **k}
VILLES = {("ana", "a1"): V("A1", 250, 440, Ram=20000, Senator=1), ("ana", "a2"): V("A2", 230, 440, Vanquisher=90000), ("bob", "b1"): V("B1", 260, 440, Horseman=50000), ("bob", "b2"): V("B2", 270, 450, Stinger=300), ("bob", "b4"): V("B4", 150, 350, Warship=200)}
O = "operations/o/"
S = {"reglages/acces": {"emails": ["bob@exemple.fr"], "chefs": ["ana@exemple.fr"], "maj": "x"}, "reglages/serveur": {"decalage": -5}, "reglages/vitessesJoueurs": {"joueurs": {"Diego": {"inf": 5}}},
     "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "email": "ana@exemple.fr"}, "fiches/bob": {"nom": "Bob", "creeLe": "2026-01-02", "email": "bob@exemple.fr"}, **{f"fiches/{f}/villes/{i}": v for (f, i), v in VILLES.items()},
     "operations/o": {"nom": "opé 99", "date": "2026-12-31", "conts": [42], "contsCibles": [42], "creeLe": "2026-12-06"}, O + "cibles/k0": {"joueur": "Diego", "x": 250, "y": 460, "ordre": 0},
     O + "vagues/w1": {"type": "siege", "unite": "Ram", "heure": "10:00:00", "ordre": 1, "sen": True}, O + "vagues/w2": {"type": "assaut", "unite": "", "heure": "13:00:00", "ordre": 2},
     O + "vagues/w3": {"type": "assaut", "unite": "Vanquisher", "heure": "23:30:00", "ordre": 3}, O + "vagues/w4": {"type": "assaut", "unite": "Warship", "heure": "12:00:00", "ordre": 4},
     O + "affectations/k0__w1": A("k0", "w1", "ana", "a1", sen=True), O + "affectations/k0__w2": A("k0", "w2", "bob", "b1"), O + "affectations/k0__w3": A("k0", "w3", "ana", "a2"), O + "affectations/k0__w4": A("k0", "w4", "bob", "b4"),
     "menaces/m": {"fiche": "ana", "villeId": "a1", "date": "2026-12-29", "heure": "20:00:00", "type": "mer", "compo": {"Warship": 100}, "statut": "ouverte", "creeLe": "2026-12-28"},
     "renseignements/255_455": {"x": 255, "y": 455, "city": "E", "player": "Diego", "alliance": "Eux", "castle": True, "def": ["Ranger", "Stinger"], "atk": [], "defDate": "2026-12-25 16:00:00", "atkDate": "", "note": "", "cls": 1}}
MIDI = "2026-12-28T11:00:00Z"   # 06:00 au serveur
CIBLE = (250, 460); BASE = {"Ram": 30, "Vanquisher": 20, "Horseman": 10, "Senator": 40, "Warship": 5, "Stinger": 5}
def depart(jour, heure, ville, troupe, bonus=0, vers=CIBLE):   # minutes de trajet, puis heure de départ à la seconde
    d = math.dist((ville["x"], ville["y"]), vers); m = d * BASE[troupe] / (1 + bonus / 100) + (60 if troupe in ("Warship", "Stinger") else 0)
    return D.datetime.fromisoformat(f"{jour}T{heure}") - D.timedelta(minutes=m)
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
def pareil(iso, d): return iso is not None and abs((D.datetime.fromisoformat(iso[:19]) - d).total_seconds()) <= 1
with sync_playwright() as p:
    base, nav = Base(), navigateur(p); base.remplit(S); pages = []
    def ouvre(moi="ana", quand=MIDI):
        pg = base.ouvre(nav, moi, maintenant=quand); pages.append(pg); pg.wait_for_function("ops.length>=1 && fiches.length===2 && (allCities.bob||[]).length===3 && (allCities.ana||[]).length===2 && opAll.o && opAll.o.aff.length===4 && menaces.length===1", timeout=20000); pg.wait_for_timeout(400)
        pg.evaluate("showView('attaques');subscribeOp('o')"); pg.wait_for_function("opVagues.length>=4 && Object.keys(opAff).length===4 && opCibles.length===1"); pg.wait_for_timeout(400); return pg
    P = ouvre(); a1, a2, b1, b2, b4 = (VILLES[k] for k in (("ana", "a1"), ("ana", "a2"), ("bob", "b1"), ("bob", "b2"), ("bob", "b4")))
    deps = lambda pg: pg.evaluate("Object.fromEntries(pvRows().map(r=>[r.a.vagueId,[r.dep&&r.dep.toISOString(),r.sDep&&r.sDep.toISOString(),r.arr.toISOString()]]))")

    print("— Sans bonus : comme avant"); d = deps(P)
    verifie("Ram, cavalerie et infanterie aux vitesses de base", pareil(d["w1"][0], depart("2026-12-31", "10:00:00", a1, "Ram")) and pareil(d["w2"][0], depart("2026-12-31", "13:00:00", b1, "Horseman")) and pareil(d["w3"][0], depart("2026-12-31", "23:30:00", a2, "Vanquisher")), d)
    verifie("les vagues déjà saisies gardent le jour de l'opé", all(x[2].startswith("2026-12-31") for x in d.values()), d)
    print("— Sénateur"); s0 = depart("2026-12-31", "10:00:01", a1, "Senator"); verifie("il part de la même ville, à sa vitesse : 13 h 20 avant", pareil(d["w1"][1], s0), (d["w1"], s0))
    P.evaluate("document.querySelector('[data-cell=\"k0__w1\"]').click()"); P.wait_for_timeout(300); t = P.inner_text("#e-warn"); verifie("éditeur : les deux départs", "Sénateur : trajet 13 h 20, partir avant mer. 20:40" in t and "Troupes : trajet 10 h 00, partir avant jeu. 00:00" in t, t)
    P.uncheck("#e-sen"); P.wait_for_timeout(200); t = P.inner_text("#e-warn"); verifie("case décochée : les troupes seules", "Sénateur" not in t and "Trajet 10 h 00 : partir avant" in t, t); P.click("#e-close")
    verifie("case du tableau : départ du sénateur au survol", "partir avant mer. 20:40" in P.inner_html('#planTable [data-cell="k0__w1"]'), P.inner_html('#planTable [data-cell="k0__w1"]'))
    P.click('[data-pv="chrono"]'); P.wait_for_timeout(300); t = P.inner_text("#pvChrono"); verifie("chronologie : sa propre barre, et le premier départ de l'opé", P.locator(".pvbar.pvsen").count() == 1 and P.locator(".pvbar").count() == 5 and "Ana part à mer. 20:40 (sénateur) : le plus tôt" in t, t)
    P.click('[data-pv="joueurs"]'); P.wait_for_timeout(300); t = P.inner_text('[data-pvaff="k0__w1"]'); verifie("par joueur : les deux heures", "★ mer. 20:40" in t and "puis" in t and "00:00" in t, t); P.click('[data-pv="table"]')
    Q = ouvre(quand="2026-12-31T03:00:00Z"); f = Q.evaluate("(()=>{const o=ops.find(x=>x.id===curOp),v=opVagues.find(x=>x.id==='w1'),a=opAff.k0__w1,f=atkFeas(cityByRef('ana','a1'),opCibles[0],'Ram',arrAff(o,a,v),'ana',arrSen(o,a,v));return [f.ok,f.aMarge>0,f.sMarge<0,atkTard(f)]})()")   # 22:00 au serveur : troupes à temps, sénateur non
    verifie("troupes à temps, sénateur non : « SÉNATEUR TROP TARD »", f == [False, True, True, "SÉNATEUR TROP TARD"], f); verifie("compteur de la case : zéro", Q.evaluate("atkDispo(opCibles[0],opVagues.find(v=>v.id==='w1'),{used:{}})") == 0 and Q.evaluate("atkDispo(opCibles[0],{...opVagues.find(v=>v.id==='w1'),sen:false},{used:{}})") == 1)
    verifie("départ passé du sénateur : rappelé", Q.evaluate("pvProbs.passe.map(r=>[r.a.vagueId,!!r.isSen]).join()") == "w1,true", Q.evaluate("pvProbs.passe.map(r=>[r.a.vagueId,!!r.isSen])"))
    Q.evaluate("showView('carteatk');setCarteCont(42);atkOpen(250,460);$('atk-type').value='siege';document.querySelectorAll('[data-af]').forEach(i=>i.checked=i.dataset.af==='art');$('atk-date').value='2026-12-31';$('atk-heure').value='10:00:00';$('atk-sen').value='avec'"); r = Q.evaluate("atkRows().rows.map(r=>[r.c.id,r.marge<0])"); verifie("« Attaquer » donne la même réponse", r == [["a1", True]], r); Q.evaluate("$('atkDlg').close()")

    print("— Navires"); d = deps(P); n0 = depart("2026-12-31", "12:00:00", b4, "Warship"); verifie("plan : 5 min par case + 1 h, d'un continent à l'autre", pareil(d["w4"][0], n0), (d["w4"], n0))
    P.evaluate("showView('carteatk');setCarteCont(42);maSelect(250,460)"); P.wait_for_timeout(300); r = P.evaluate("($('ma-wave').value='w4',$('ma-wave').dispatchEvent(new Event('change')),maProposals({x:250,y:460}).avec.map(o=>[o.c.id,o.dep.toISOString()]))"); verifie("carte : même départ", len(r) == 1 and r[0][0] == "b4" and pareil(r[0][1], n0), r)
    P.evaluate("atkOpen(250,460);$('atk-type').value='assaut';document.querySelectorAll('[data-af]').forEach(i=>i.checked=i.dataset.af==='nav');$('atk-date').value='2026-12-31';$('atk-heure').value='12:00:00';$('atk-sen').value=''"); r = P.evaluate("atkRows().rows.map(r=>[r.c.id,r.dep.toISOString(),r.autre])"); verifie("« Attaquer » : même départ", len(r) == 1 and pareil(r[0][1], n0) and r[0][2] is False, r); P.evaluate("$('atkDlg').close()")
    r = P.evaluate("maRadius('Stinger',{player:'Diego',nous:false},2)"); verifie("zone d'un navire ennemi : 12 cases en 2 h", abs(r - 12) < 1e-6, r)
    r = P.evaluate("defAnalyse(menaces[0]).plan.map(x=>[x.r.u,x.trajet])"); att = math.dist((270, 450), (250, 440)) * 5 + 60; verifie("défense : l'heure de chargement des Stinger est comptée", len(r) == 1 and r[0][0] == "Stinger" and abs(r[0][1] - att) < 1e-6, (r, att))

    print("— Recherches et foi"); P.evaluate("showView('rech')"); P.wait_for_timeout(300)
    for k, n in (("inf", 4), ("art", 7), ("sen", 12)): P.select_option(f'[data-vit="{k}"]', str(n))
    for k, n in (("ibria", 40), ("domdis", 86), ("evara", 100)): P.fill(f'[data-foi="{k}"]', str(n))
    P.click("#rechSave"); P.wait_for_timeout(900); r = base.S["reglages/vitessesJoueurs"]["joueurs"]; verifie("niveaux enregistrés sans toucher ceux des autres", r == {"Diego": {"inf": 5}, "Ana": {"inf": 4, "art": 7, "sen": 12}}, r); verifie("foi enregistrée", base.S["reglages/foi"]["foi"] == {"ibria": 40, "domdis": 86, "evara": 100}, base.S["reglages/foi"])
    d = deps(P); att = {"w1": depart("2026-12-31", "10:00:00", a1, "Ram", 25 + 43), "w2": depart("2026-12-31", "13:00:00", b1, "Horseman", 20), "w3": depart("2026-12-31", "23:30:00", a2, "Vanquisher", 10 + 20), "w4": depart("2026-12-31", "12:00:00", b4, "Warship", 43)}
    verifie("chaque départ suit la recherche du joueur et la foi", all(pareil(d[k][0], v) for k, v in att.items()), (d, att)); verifie("sénateur : niveau 12 et Evara 100, deux fois plus vite", pareil(d["w1"][1], depart("2026-12-31", "10:00:01", a1, "Senator", 100)), d["w1"])
    r = P.evaluate("[maMpt('Ranger',{player:'Diego',nous:false}),maMpt('Ranger',{player:'Ana',nous:true})]"); verifie("zones : notre foi ne vaut pas pour l'ennemi", abs(r[0] - 20 / 1.15) < 1e-6 and abs(r[1] - 20 / 1.3) < 1e-6, r)
    r = P.evaluate("defAnalyse(menaces[0]).plan[0].trajet"); att = math.dist((270, 450), (250, 440)) * 5 / 1.43 + 60; verifie("défense : foi de Domdis comptée", abs(r - att) < 1e-6, (r, att))
    verifie("l'autre joueur voit les mêmes départs", Q.evaluate("pvRows().map(r=>+r.dep).join()") == P.evaluate("pvRows().map(r=>+r.dep).join()"))
    P.evaluate("window.confirm=()=>true;$('rn-name').value='Anaïs';$('renFiche').requestSubmit()"); P.wait_for_timeout(900); verifie("fiche renommée : les vitesses suivent", base.S["reglages/vitessesJoueurs"]["joueurs"].get("Anaïs") == {"inf": 4, "art": 7, "sen": 12} and pareil(deps(P)["w3"][0], depart("2026-12-31", "23:30:00", a2, "Vanquisher", 30)), deps(P)["w3"])

    print("— Après minuit"); P.evaluate("showView('attaques');$('wavPanel').open=true"); P.select_option("#w-type", "assaut"); P.select_option("#w-unite", "Vanquisher"); P.fill("#w-heure", "00:30"); P.locator("#w-heure").dispatch_event("change"); verifie("00:30 après une vague de 23:30 : « Lendemain » proposé", P.is_checked("#w-jour")); P.click("#w-save"); P.wait_for_timeout(700)
    w5 = next(k.split("/")[-1] for k, v in base.S.items() if "/vagues/" in k and v["heure"] == "00:30:00"); verifie("vague enregistrée au lendemain, affichée après celle de 23:30", base.S[O + "vagues/" + w5]["jour"] == 1 and P.evaluate("opVagues.at(-1).id") == w5 and "+1 j" in P.inner_text("#planTable"))
    base_ecris = lambda k, v: P.evaluate("([p,d])=>db.doc(p).set(d)", [O + "affectations/" + k, v])
    base_ecris(f"k0__{w5}", A("k0", w5, "ana", "a2")); base_ecris("k0__w3__2", A("k0", "w3", "ana", "a1", heure="00:05:00")); base_ecris("k0__w3__3", A("k0", "w3", "bob", "b1", heure="23:59:59", sen=True)); P.wait_for_timeout(900)
    r = P.evaluate("Object.fromEntries(pvRows().map(r=>[r.a.id,[r.arr.toISOString().slice(0,19),r.sArr&&r.sArr.toISOString().slice(0,19)]]))")
    verifie("vague de 00:30 : le 1er janvier", r[f"k0__{w5}"][0] == "2027-01-01T00:30:00", r); verifie("envoi décalé à 00:05 : le lendemain aussi", r["k0__w3__2"][0] == "2027-01-01T00:05:00", r); verifie("sénateur 1 s après 23:59:59 : le lendemain", r["k0__w3__3"] == ["2026-12-31T23:59:59", "2027-01-01T00:00:00"], r)
    for f, dates in (("ana", {"10:00:00": "12/31/2026", "10:00:01": "12/31/2026", "23:30:00": "12/31/2026", "00:05:00": "01/01/2027", "00:30:00": "01/01/2027"}), ("bob", {"12:00:00": "12/31/2026", "13:00:00": "12/31/2026", "23:59:59": "12/31/2026", "00:00:00": "01/01/2027"})):
        t = P.evaluate("f=>msgText(f)", f); c = {":".join(j["time"][:3]): j["time"][3] for j in map(json.loads, (l for l in t.splitlines() if l.startswith("{")))}; verifie(f"sharestrings de {f} : chaque heure avec son jour", c == dates, (c, t)); r = P.evaluate("f=>msgControle(f)", f); verifie("contrôle indépendant : conforme", not r["ecarts"] and r["attendus"] == len(c), r)
    verifie("message : la date est écrite sur les blocs du lendemain", "Arrival 00:30:00 (1 Jan 2027) - ASSAULT" in P.evaluate("msgText('ana')") and "Arrival 23:30:00 - ASSAULT" in P.evaluate("msgText('ana')"))
    for nom, av, ap in (("code du lendemain daté du jour même", '"00","30","00","01/01/2027"', '"00","30","00","12/31/2026"'), ("bloc sans sa date", "00:30:00 (1 Jan 2027)", "00:30:00")): r = P.evaluate("([a,b])=>msgControle('ana',msgText('ana').replace(a,b)).ecarts", [av, ap]); verifie("contrôle : détecte « " + nom + " »", len(r) > 0, r)
    P.select_option("#env-fiche", "ana"); P.locator("#env-fiche").dispatch_event("change"); r = P.evaluate("$('shareList')._codes.map(c=>JSON.parse(c).time.join(' ')).filter(x=>x.startsWith('00 30'))"); verifie("code copié à l'écran : même jour", r == ["00 30 00 01/01/2027"], r)
    r = P.evaluate("myOrders().filter(o=>o.kind==='att').map(o=>o.date+' '+o.t)"); verifie("Mes ordres : bonne date et bon ordre", r[-1] == "2027-01-01 00:30:00" and r == sorted(r), r)
    P.click(f'[data-wedit="{w5}"]'); P.wait_for_timeout(200); verifie("« modifier » : la case est relue", P.is_checked("#w-jour")); P.uncheck("#w-jour"); P.click("#w-save"); P.wait_for_timeout(700); t = P.evaluate("[...document.querySelectorAll('.toast')].map(t=>t.innerText).join('|')"); verifie("décochée : la vague repasse au jour de l'opé, et le site prévient", base.S[O + "vagues/" + w5]["jour"] == 0 and "coche « Lendemain »" in t, t)
    P.evaluate(f"db.doc('{O}vagues/{w5}').update({{jour:1}})"); P.wait_for_timeout(500); P.evaluate("$('op-dup').click()"); P.wait_for_timeout(300); P.evaluate("$('dup-date').value='2027-02-01';$('dup-heure').value='21:00:00';$('dup-nom').value='copie'"); P.click("#dup-go"); P.wait_for_timeout(1200)
    n = next(k for k, v in base.S.items() if k.count("/") == 1 and v.get("nom") == "copie"); r = sorted((v["jour"] if "jour" in v else 0, v["heure"]) for k, v in base.S.items() if k.startswith(n + "/vagues/")); verifie("opé dupliquée et décalée de 11 h : chaque vague passe minuit quand il faut", r == [(0, "21:00:00"), (0, "23:00:00"), (1, "00:00:00"), (1, "10:30:00"), (1, "11:30:00")], r)
    verifie("aucune erreur de page", not [e for pg in pages for e in getattr(pg, "erreurs", [])], [e for pg in pages for e in getattr(pg, "erreurs", [])]); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
