"""Carte du jeu (src/monde.js) : ce que l'extension lit dans World, rangé dans la base et réuni au relevé. Données inventées. Usage : python tests/test_monde.py [navigateur]"""
import json, sys
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
from regles import du_site
R = lambda x, y, j, vu, al="Eux", **k: {"x": x, "y": y, "name": j, "ville": f"v{x}", "al": al, "src": "releve", "vu": vu, "castle": False, **k}
VIEUX, NEUF = "2026-12-17 21:00:00", "2026-12-27 22:00:00"
S = {
 "reglages/acces": {"emails": ["zoe@exemple.fr"], "lecture": ["lea@exemple.fr"], "chefs": ["ana@exemple.fr"]},
 "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "importVilles": "2026-12-15T10:00:00.000Z"}, "fiches/zoe": {"nom": "Zoé", "creeLe": "2026-01-02"},
 "fiches/ana/villes/a1": {"name": "Perdue", "x": 431, "y": 305, "castle": True, "troops": [], "units": None, "updatedAt": "2026-12-15T10:00:00.000Z"}, "fiches/ana/villes/a2": {"name": "Gardée", "x": 432, "y": 305, "castle": True, "troops": [], "units": None, "updatedAt": "2026-12-15T10:00:00.000Z"},
 "carte/autres_C34": {"list": [R(440, 310, "Diego", VIEUX, score=1200), R(441, 310, "Diego", VIEUX), R(442, 310, "Diego", VIEUX), R(443, 310, "Tardif", NEUF), {"x": 465, "y": 325, "name": "Main"}]},
 "operations/o": {"nom": "opé 99", "date": "2026-12-28", "conts": [34], "contsCibles": [34], "creeLe": "2026-12-06"},
 "reglages/classements": {"notre": {"w43": "Nous"}, "labels": {}, "frais": {}},
 **{f"classements/{n}": {"w": "w43", "c": "all", "sc": "p", "n": n, "al": al, "s": {"off": {"2000000100": 1}}} for n, al in (("Ana", "Nous"), ("Diego", "Eux"), ("Wil", "Eux"), ("Ami", "Nous"))},
}
J = [["Ana", "1"], ["Diego", "10"], ["Wil", "10"], ["Nouveau", "10"], ["Seul", "0"], ["Remplit", "0"], ["Ami", "1"]]
def monde(t, villes, d=(485, 335, 0, 8, 486, 335, 1, 5, 487, 335, 2, 0, 488, 335, 3, 0), w="w43", j=J, plein=600):
    v = [n for e in villes for n in e] + [n for i in range(plein) for n in (300 + i % 90, 100 + i // 90, 0, 5)]   # le reste du monde : C13
    return {"ok": True, "neuf": True, "t": t, "w": w, "j": j, "v": v, "d": list(d)}
VILLES = [(431, 305, 1, 1), (432, 305, 1, 0), (440, 310, 1, 1), (441, 310, 0, 2), (443, 310, 0, 1), (450, 320, 0, 3), (451, 320, 1, 4), (452, 320, 0, 6)]
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
# fausse extension : répond à la page comme bridge.js
EXT = """window.__M__=null;window.__D__=0;addEventListener('message',e=>{const q=e.data&&e.data.__CBQ__,dis=(k,x)=>postMessage({__CB__:k,v:'0.10.0',...x},location.origin);if(q==='ping')dis('hello');
 if(q==='monde'){window.__D__++;const m=window.__M__;dis('mondeData',{res:m&&m.t>e.data.since?m:{ok:true,neuf:false}})}})"""
with sync_playwright() as p:
    base, nav = Base(), navigateur(p); base.regles = du_site("ana"); base.remplit(S)
    PRET = "fiches.length===2 && fiches.every(f=>allCities[f.id]) && ops.length && mdMeta && cbk.ready && (cl.worlds||[]).length"
    def ouvre(moi):
        pg = base.ouvre(nav, moi); pg.add_init_script(EXT); pg.reload(); pg.wait_for_function(PRET, timeout=20000)
        pg.evaluate("showView('carteatk');setCarteCont(34)"); pg.wait_for_function("autresBrut.length===5 && notreAl()==='Nous'"); return pg
    donne = lambda pg, m: (pg.evaluate("m=>{window.__M__=m;postMessage({__CB__:'monde',v:'0.10.0'},location.origin)}", m), pg.wait_for_timeout(700))
    pg = ouvre("ana"); T = pg.evaluate("Date.parse('2026-12-27T20:00:00')"); q = lambda x, y, g=None: (g or pg).evaluate("([x,y])=>{const e=maCaseAt(x,y);return e?[e.etat,e.player,e.alliance||'',e.city||'',!!e.castle]:null}", [x, y])
    pg.clock.set_fixed_time("2026-12-27T21:00:00+01:00")
    print("— Refus"); vide = lambda: not any(k.startswith("carte/monde_") for k in base.S)
    donne(pg, monde(T, VILLES, w="w44")); verifie("autre monde ignoré", vide() and "w44" in pg.inner_text("#mdEtat"), pg.inner_text("#mdEtat"))
    donne(pg, monde(T + 1, VILLES, plein=50)); verifie("carte trop petite refusée", vide() and "villes seulement" in pg.inner_text("#mdEtat"), pg.inner_text("#mdEtat"))
    donne(pg, monde(T + 2, VILLES, j=[["", a] for _, a in J])); verifie("pseudos manquants : rien d'écrit", vide() and "pseudos" in pg.inner_text("#mdEtat"), pg.inner_text("#mdEtat"))
    donne(pg, monde(T + 3, [(431, 305, 1, 99)])); verifie("données illisibles refusées", vide())
    print("— Carte reçue"); donne(pg, monde(T + 10, VILLES)); pg.wait_for_function("mondeDoc && Object.keys(mondeObj).length===4")
    verifie("rangée par continent", {k for k in base.S if k.startswith("carte/monde_")} == {"carte/monde_C34", "carte/monde_C13"} and base.S["reglages/monde"]["c"]["34"]["n"] == 8, base.S.get("reglages/monde"))
    verifie("le relevé CSV n'est pas modifié", base.S["carte/autres_C34"] == S["carte/autres_C34"])
    for nom, xy, att in [("ville de ma fiche prise par un ennemi", (431, 305), ["ennemi", "Diego", "Eux", "", True]), ("ville de ma fiche toujours à moi", (432, 305), ["nous", "Ana", "", "Gardée", True]), ("même joueur : nom de ville gardé, château à jour", (440, 310), ["ennemi", "Diego", "Eux", "v440", True]),
        ("ville conquise : ancien nom retiré", (441, 310), ["ennemi", "Wil", "Eux", "", False]), ("ville qui n'existe plus", (442, 310), None), ("relevé plus récent que World", (443, 310), ["ennemi", "Tardif", "Eux", "v443", False]),
        ("joueur absent des classements : alliance déduite", (450, 320), ["ennemi", "Nouveau", "Eux", "", False]), ("joueur sans alliance", (451, 320), ["ennemi", "Seul", "", "", True]), ("allié sans fiche", (452, 320), ["allie", "Ami", "Nous", "", False]), ("saisie à la main gardée", (465, 325), ["ennemi", "Main", "", "", False])]:
        verifie(nom, q(*xy) == att, q(*xy))
    pg.evaluate("maSelect(485,335)"); pg.wait_for_timeout(250); verifie("donjon et son niveau dans la case", "Donjon de niveau 8" in pg.inner_text(".macase"), pg.inner_text(".macase"))
    verifie("boss, sanctuaire, portail", pg.evaluate("[mdCase(486,335),mdCase(487,335),mdCase(488,335)]") == ["Boss de niveau 5", "Sanctuaire", "Portail"])
    px = "(()=>{const c=$('maMap'),d=devicePixelRatio||1;return [...c.getContext('2d').getImageData((24+85*maCell)*d,(24+35*maCell)*d,maCell*d,maCell*d).data].join()})()"
    a = pg.evaluate(px); pg.click('[data-clay="donj"]'); pg.wait_for_timeout(300); b = pg.evaluate(px); pg.click('[data-clay="donj"]'); pg.wait_for_timeout(300); verifie("calque Donjons", a != b and pg.evaluate(px) == a)
    verifie("la date et l'auteur sont affichés", "donnée par Ana" in pg.inner_text("#mdEtat") and "8 villes" in pg.inner_text("#mdEtat"), pg.inner_text("#mdEtat"))
    verifie("saisie à la main : les villes de World n'y sont pas recopiées", "450:320" not in pg.input_value("#cAutres") and "465:325" in pg.input_value("#cAutres")); pg.evaluate("$('cAutresSave').click()"); pg.wait_for_timeout(400)
    verifie("l'enregistrer ne change rien au relevé", len(base.S["carte/autres_C34"]["list"]) == 5 and not any(x.get("monde") for x in base.S["carte/autres_C34"]["list"]))
    print("— Écritures"); n = len(base.ev); donne(pg, monde(T + 10, VILLES)); verifie("même carte : rien de réécrit", len(base.ev) == n)
    donne(pg, monde(T + 60000, VILLES)); verifie("carte rouverte, inchangée : une seule écriture", base.ev[n:] == ["reglages/monde"], base.ev[n:]); n = len(base.ev)
    donne(pg, monde(T + 120000, VILLES[:-1] + [(452, 320, 0, 2)])); pg.wait_for_function("maCaseAt(452,320).player==='Wil'"); verifie("une ville prise : seul son continent est écrit", sorted(base.ev[n:]) == ["carte/monde_C34", "reglages/monde"], base.ev[n:]); n = len(base.ev)
    donne(pg, monde(T + 180000, VILLES, plein=900)); n = len(base.ev)
    donne(pg, monde(T + 240000, VILLES, plein=550)); verifie("moins de 70 % des villes d'avant : refusée", len(base.ev) == n and "au lieu de" in pg.inner_text("#mdEtat"), pg.inner_text("#mdEtat"))
    print("— Les autres joueurs"); ecrit = lambda: [e for e in base.ev[n:] if "monde" in e]   # la page relie aussi la fiche de Zoé à son adresse
    z = ouvre("zoe"); z.wait_for_function("mondeDoc"); verifie("vue par Zoé sans rien importer", q(431, 305, z) == ["ennemi", "Diego", "Eux", "", True], q(431, 305, z))
    z.clock.set_fixed_time("2026-12-27T21:00:00+01:00"); donne(z, monde(T + 20, VILLES)); verifie("une carte plus ancienne n'écrase pas la plus récente", not ecrit(), ecrit())
    l = ouvre("lea"); d0 = l.evaluate("window.__D__"); donne(l, monde(T + 9e6, VILLES)); verifie("lecture seule : rien demandé ni écrit", not ecrit() and l.evaluate("window.__D__") == d0, ecrit())
    verifie("aucune erreur de page", not (pg.erreurs + z.erreurs + l.erreurs), pg.erreurs + z.erreurs + l.erreurs); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
