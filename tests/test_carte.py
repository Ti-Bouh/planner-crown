"""Carte unique : à qui est chaque case, ressources, terrain, relevé. Données inventées. Usage : python tests/test_carte.py [navigateur]"""
import pathlib, sys, tempfile
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
from regles import du_site
V = lambda n, x, y, maj, **k: {"name": n, "x": x, "y": y, "castle": True, "troops": ["Vanquisher"], "units": None, "updatedAt": maj, **k}
R = lambda x, y, j, al, vu="2026-12-27 17:17:36", **k: {"x": x, "y": y, "name": j, "ville": f"v{x}", "al": al, "src": "releve", "vu": vu, "castle": False, **k}
AV, AP = "2026-12-19T12:00:00.000Z", "2026-12-28T12:00:00.000Z"
plein = [R(410 + i % 70, 340 + i // 70 * 20, "Remplit", "Eux") for i in range(140)] + [R(400, 300, "Remplit", "Eux"), R(499, 399, "Remplit", "Eux")]   # relevé complet du continent
rel = plein + [R(431, 305, "Diego", "Eux"), R(432, 305, "Diego", "Eux"), R(433, 305, "Diego", "Eux"), R(441, 311, "Zed", "Nous"),
  *[R(440 + i, 310, "dudeinblack", "Nous") for i in range(4)], R(450, 310, "Bob", "Nous"), R(451, 311, "Wil", "Eux"), R(452, 311, "Wil", "Eux"), R(453, 311, "Allie", "Nous")]
def rens(x, y, j, al, d="", **k): return {"x": x, "y": y, "city": "", "player": j, "alliance": al, "castle": True, "def": ["Ranger"], "atk": [], "defDate": d, "atkDate": "", "note": "", **k}
S = {
 "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "importVilles": "2026-12-15T10:00:00.000Z"}, "fiches/dude": {"nom": "DUDE", "creeLe": "2026-01-02", "membre": True}, "fiches/bob": {"nom": "Bob", "creeLe": "2026-01-03", "membre": True},
 "fiches/ana/villes/a1": V("Perdue", 431, 305, AV), "fiches/ana/villes/a2": V("Reprise", 432, 305, AP), "fiches/ana/villes/a3": V("Disparue", 460, 320, AV), "fiches/ana/villes/a4": V("Neuve", 461, 320, AP),
 **{f"fiches/dude/villes/d{i}": V(f"D{i}", 440 + i, 310, AV) for i in range(4)}, "fiches/dude/villes/d8": V("D8", 433, 305, AV), "fiches/dude/villes/d9": V("Donnee", 450, 310, AV), "fiches/bob/villes/b1": V("B1", 450, 310, AV),
 "carte/autres_C34": {"list": rel + [{"x": 465, "y": 325, "name": "Main"}]}, "carte/terrain_C34": {"cells": {"470_330": "foret"}},
 "renseignements/451_311": rens(451, 311, "Ancien", "Eux", "2026-12-20 10:00:00"), "renseignements/452_311": rens(452, 311, "Recent", "Eux", "2026-12-28 10:00:00"), "renseignements/466_326": rens(466, 326, "Parti", "Eux", "2026-12-20 10:00:00"),
 "renseignements/467_326": rens(467, 326, "Arrive", "Eux", "2026-12-28 10:00:00"),
 "reservations/471_331": {"x": 471, "y": 331, "fiche": "ana", "type": "Off", "note": "", "statut": "reservee", "date": "2026-12-20T10:00:00.000Z"},
 "barons/b": {"x": 472, "y": 332, "fiche": "ana", "date": "2030-01-01", "heure": "10:00:00", "note": "", "statut": "envoye"},
 "operations/o": {"nom": "opé 99", "date": "2026-12-28", "conts": [34], "contsCibles": [34], "creeLe": "2026-12-06"},
 "operations/o/cibles/a": {"joueur": "Wil", "x": 452, "y": 311, "ordre": 0},
 "reglages/classements": {"notre": {"w43": "Nous"}, "labels": {}, "frais": {}},
 "classements/r1": {"w": "w43", "c": "all", "sc": "p", "n": "Diego", "al": "Eux", "s": {"off": {"2000000100": 1}}},
}
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
with sync_playwright() as p:
    base, nav = Base(), navigateur(p); base.regles = du_site("ana", "bob"); base.remplit(S)
    pg = base.ouvre(nav, "ana"); pg.on("dialog", lambda d: d.accept())
    pg.wait_for_function("fiches.length===3 && fiches.every(f=>allCities[f.id]) && ops.length", timeout=20000)
    pg.evaluate("localStorage.setItem('maRelief','0');localStorage.setItem('maStyle','0');localStorage.setItem('raccourcis',JSON.stringify([{v:'barons',l:'Barons'},{v:'carte',l:'Carte et réservations'},{v:'carteatk',l:\"Carte d'attaque\"},{v:'plans',l:'Plans'}]));localStorage.setItem('secLast',JSON.stringify({cont:'barons'}))")
    pg.reload(); pg.wait_for_function("fiches.length===3 && fiches.every(f=>allCities[f.id]) && ops.length", timeout=20000)   # réglages d'avant la carte unique, gardés dans le navigateur
    print("— Pages retirées"); pg.evaluate("showView('maintenant')"); pg.wait_for_timeout(400)
    verifie("raccourcis : la page retirée disparaît, une seule carte", pg.eval_on_selector_all("#accPins .accpin", "l=>l.map(b=>b.textContent)") == ["Carte", "Plans"], pg.inner_text("#accPins"))
    pg.click('.sec[data-sec="cont"]'); verifie("Continent s'ouvre sur Plans, plus d'onglet Barons", pg.evaluate("[curView,[...document.querySelectorAll('.vgrp[data-sec=cont] .vbtn')].map(b=>b.textContent).join()]") == ["plans", "Plans"])
    pg.evaluate("showView('barons')"); verifie("ancien lien #barons : l'accueil", pg.evaluate("curView") == "maintenant" and "aron" not in pg.inner_text("body"))
    pg.evaluate("showView('carte')"); pg.wait_for_timeout(300); pg.evaluate("setCarteCont(34)"); pg.wait_for_function("autres.length>100 && Object.keys(intel).length===4 && notreAl()==='Nous' && terrain['470_330']"); pg.wait_for_timeout(400)
    verifie("l'ancienne adresse #carte ouvre la carte unique", pg.evaluate("curView") == "carteatk" and pg.evaluate("document.querySelectorAll('[data-view=carte],#view-carte,#cMap').length") == 0)
    q = lambda x, y: pg.evaluate("([x,y])=>{const e=maCaseAt(x,y);return e?[e.etat,e.player,!!e.perdue,!!e.absente]:null}", [x, y])
    print("— À qui est la case")
    for nom, xy, att in [("prise par un ennemi, relevé plus récent", (431, 305), ["ennemi", "Diego", True, False]), ("fiche plus récente que le relevé", (432, 305), ["nous", "Ana", False, False]),
        ("prise à un membre", (433, 305), ["ennemi", "Diego", True, False]), ("fiche au nom différent du pseudo", (440, 310), ["nous", "DUDE", False, False]), ("la même ville dans deux fiches", (450, 310), ["nous", "Bob", False, False]),
        ("allié sans fiche", (453, 311), ["allie", "Allie", False, False]), ("rapport plus ancien que le relevé", (451, 311), ["ennemi", "Wil", False, False]), ("rapport plus récent que le relevé", (452, 311), ["ennemi", "Recent", False, False]),
        ("fiche absente du relevé", (460, 320), ["nous", "Ana", False, True]), ("ville fondée après le relevé", (461, 320), ["nous", "Ana", False, False]), ("ennemi absent du relevé", (466, 326), ["ennemi", "Parti", False, True]),
        ("ennemi vu après le relevé", (467, 326), ["ennemi", "Arrive", False, False]), ("case vide", (480, 333), None)]:
        verifie(nom, q(*xy) == att, q(*xy))
    verifie("liste à vérifier", pg.text_content("#maVerifT") == "2 villes perdues · 3 à vérifier", pg.text_content("#maVerifT"))
    verifie("une ville perdue n'est plus proposée au départ", not pg.evaluate("maOurCities().some(o=>(o.x===431||o.x===433)&&o.y===305)") and pg.evaluate("maOurCities().filter(o=>o.x===450).map(o=>o.fid).join()") == "bob")
    print("— Case choisie")
    sel = lambda x, y: (pg.evaluate("([x,y])=>maSelect(x,y)", [x, y]), pg.wait_for_timeout(250), pg.inner_text(".macase"))[2]
    t = sel(431, 305); verifie("ville perdue : ciblable, avec l'explication", "Ville perdue" in t and "Diego" in t and pg.is_visible("#ma-atk") and pg.is_visible("#ma-tadd") and "Réserver" not in t, t)
    pg.click("#ma-tadd"); pg.wait_for_timeout(400); verifie("ajoutée comme cible", any(k.startswith("operations/o/cibles/") and v.get("x") == 431 for k, v in base.S.items()))
    t = sel(440, 310); verifie("ville à nous : pas ciblable", "ne peut pas être ciblée" in t, t)
    t = sel(480, 333); verifie("case vide : plus de réservation, on peut toujours la cibler", "Aucune ville connue" in t and "éserv" not in t and "Ajouter quand même" in t, t)
    verifie("plus aucune trace de réservation à l'écran, l'ancienne reste dans la base", "éserv" not in pg.inner_text("#view-carteatk") and "reservations/471_331" in base.S)
    verifie("ni baron à l'écran, l'ancien reste dans la base", "aron" not in sel(472, 332) and "aron" not in pg.inner_text("#view-carteatk") and "barons/b" in base.S)
    print("— Ressources toujours affichées")
    pg.wait_for_function("maReliefImg[34]"); verifie("plus de case pour cacher les ressources, l'ancien réglage ne compte plus", pg.evaluate("document.querySelectorAll('#ma-relief,#ma-style,#ma-fond').length") == 0)
    couleurs = "(()=>{const c=$('maMap'),g=c.getContext('2d'),d=window.devicePixelRatio||1,v=new Set();for(let i=2;i<98;i+=3)for(let j=2;j<98;j+=3){const p=g.getImageData((24+(i+.5)*maCell)*d,(24+(j+.5)*maCell)*d,1,1).data;v.add(p[0]>>4<<8|p[1]>>4<<4|p[2]>>4)}return v.size})()"
    pg.wait_for_timeout(300); n34 = pg.evaluate(couleurs); pg.evaluate("setCarteCont(31)"); pg.wait_for_function("maReliefImg[31]===false"); pg.wait_for_timeout(300); n31 = pg.evaluate(couleurs); pg.evaluate("setCarteCont(34)"); pg.wait_for_function("autres.length>100 && terrain['470_330']")
    verifie("relief sur le C34, carte dessinée là où il manque (C31)", n34 > 40 and n31 > 5, (n34, n31))
    print("— Terrain, calques, souris")
    sel(485, 335); pg.select_option("#cTerr", "montagne"); pg.wait_for_timeout(300); verifie("type de case", base.S["carte/terrain_C34"]["cells"].get("485_335") == "montagne")
    case = lambda x, y: pg.evaluate("([x,y])=>{const w=$('maWrap');w.scrollLeft=24+(x%100)*maCell-150;w.scrollTop=24+(y%100)*maCell-150;w.scrollIntoView({block:'center'});const r=$('maMap').getBoundingClientRect();return [r.left+24+(x%100+.5)*maCell,r.top+24+(y%100+.5)*maCell]}", [x, y])
    c = case(490, 350); pg.mouse.click(*c); pg.wait_for_timeout(200); verifie("clic sur la carte", pg.evaluate("[maSel.x,maSel.y]") == [490, 350], pg.evaluate("maSel"))
    pg.click("#cModeTerr"); pg.click('[data-brush="eau"]'); c = case(486, 336); pg.mouse.click(*c); pg.wait_for_timeout(300); verifie("pinceau", base.S["carte/terrain_C34"]["cells"].get("486_336") == "eau")
    pg.select_option("#cBrushSize", "rect"); a, b = case(487, 337), None; b = (a[0] + 2 * pg.evaluate("maCell"), a[1] + pg.evaluate("maCell")); pg.mouse.move(*a); pg.mouse.down(); pg.mouse.move(*b, steps=4); pg.mouse.up(); pg.wait_for_timeout(300)
    verifie("rectangle", all(base.S["carte/terrain_C34"]["cells"].get(f"{x}_{y}") == "eau" for x in (487, 488, 489) for y in (337, 338)), base.S["carte/terrain_C34"]["cells"]); pg.click("#cModeCase")
    z = pg.evaluate("maCell"); pg.click("#maZoomIn"); verifie("zoom", pg.evaluate("maCell") > z)
    for k in ("nous", "allie", "enn", "cib", "donj"): pg.click(f'[data-clay="{k}"]')
    verifie("calques", pg.evaluate("Object.values(cLay).some(Boolean)") is False)
    for k in ("nous", "allie", "enn", "cib", "donj"): pg.click(f'[data-clay="{k}"]')
    print("— Nouveau relevé")
    f = pathlib.Path(tempfile.mkdtemp()) / "r.csv"; f.write_text("Ville;Joueur;Score;Alliance;X;Y;Type;Date relevé\n" + "\n".join(f"{a['ville']};{'Ana' if (a['x'], a['y']) == (431, 305) else a['name']};;{a['al']};{a['x']};{a['y']};ville;2026-12-29 10:00:00" for a in rel), "utf-8")
    pg.evaluate("$('cReleveBox').open=true"); pg.set_input_files("#cReleveFile", str(f)); pg.wait_for_selector("#cReleveApply:visible"); pg.click("#cReleveApply"); pg.wait_for_function("autres.some(a=>String(a.vu).startsWith('2026-12-29'))"); pg.wait_for_timeout(400)
    verifie("ville reprise dans le nouveau relevé", q(431, 305) == ["nous", "Ana", False, False], q(431, 305)); verifie("la fiche périmée cède au nouveau relevé", q(432, 305) == ["ennemi", "Diego", True, False], q(432, 305))
    verifie("aucune erreur de page", not pg.erreurs if hasattr(pg, "erreurs") else True, getattr(pg, "erreurs", ""))
    pg.context.close(); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
