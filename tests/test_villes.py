"""Mes villes (vraie couche d'accès, fausse base) : filtres groupés, châteaux d'office au-dessus de 100 000 TS, villes perdues masquées, import qui retire les villes absentes."""
import sys
from playwright.sync_api import sync_playwright
from base_essai import S, D, T
from fausse_base import Base, navigateur
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f" : {detail}")); rate.append(nom) if not ok else None
S = dict(S)
def v(k, nom, **u): S[f"fiches/ana/villes/{k}"] = {"x": int(k[:3]), "y": int(k[4:]), "name": nom, "castle": False, "units": {a: {"home": 0, "total": b} for a, b in u.items()}, "updatedAt": T(-3)}
v("450-330", "RT1", Ranger=20000, Triari=21000); v("451-330", "Perdue", Ranger=5000); v("452-330", "VT1", Vanquisher=90000, Triari=80000); v("453-330", "VT2", Vanquisher=95000, Triari=80000); v("454-330", "Arba", Arbalist=9000); v("455-330", "Troupes", Triari=100)
S["fiches/ana"] = {**S["fiches/ana"], "importVilles": T(-3), "importTroupes": T(-3)}
S["reglages/perdus"] = {"l": {"451:330": {"n": "Diego", "al": "SP", "vu": D(-1) + " 10:00:00"}}, "maj": T(-1), "par": "Ana"}
TROUPES = 'c,l,wall_lvl,spot_time,Triari_home,Triari_total,Guard_home,Guard_total\n"VT2","C34 (453:330)",1,0,10,10,0,0\n"Troupes","C34 (455:330)",1,0,10,10,0,0'
VILLES = 'City,Ref,Score,ST,Ac,Coordinates,Per Hr\n"VT2","x",10,N,N,"C34 (453:330)",1'
with sync_playwright() as p:
    b = navigateur(p); base = Base(); base.remplit(S); pg = base.ouvre(b, "ana"); pg.wait_for_function("(allCities.ana||[]).length>8"); pg.evaluate("showView('fiche')")
    pg.wait_for_function("document.getElementById('vCount').textContent.includes('perdue')", timeout=8000)
    noms = lambda: [t.split("\n")[0] for t in pg.locator("[data-vcity]").all_inner_texts()]; villes = "Object.fromEntries(allCities.ana.map(c=>[c.name,!!c.castle]))"
    verifie("ville perdue masquée, gardée en base", "Perdue" not in noms() and "Perdue" in pg.evaluate(villes), noms())
    c = pg.evaluate(villes); verifie("château d'office au-dessus de 100 000 TS", c["VT1"] and c["VT2"] and not c["RT1"] and not c["Arba"], c)
    puces = pg.locator("#vChips button").all_inner_texts(); verifie("filtres groupés, toutes les troupes", {"Rangers / Triari", "Vanquisher + Triari", "Arbalist"} <= set(puces) and not {"Ranger", "Triari"} & set(puces), puces)
    pg.click('[data-vchip="t:VT"]'); verifie("Vanquisher + Triari", noms() == ["VT1", "VT2"], noms())
    pg.click('[data-vchip="t:RT"]'); verifie("Rangers / Triari, sans les villes de Vanquisher", "RT1" in noms() and "VT1" not in noms(), noms())
    pg.evaluate("db.doc('fiches/ana/villes/452-330').update({castle:false,pasChateau:true})"); pg.wait_for_timeout(700); verifie("« Pas de château » choisi à la main est respecté", not pg.evaluate(villes)["VT1"])
    pg.evaluate("showView('imports')"); pg.set_input_files("#csvInput", [{"name": n, "mimeType": "text/csv", "buffer": t.encode()} for n, t in (("v.csv", VILLES), ("t.csv", TROUPES))]); pg.wait_for_timeout(400)
    verifie("rien n'est coché d'avance", not pg.is_checked("#impGone")); avant = pg.evaluate("allCities.ana.length"); pg.check("#impGone"); pg.click("#impApply"); pg.wait_for_timeout(1200); c = pg.evaluate(villes)
    verifie("absentes retirées ; engagées et présentes dans l'export des troupes gardées", "RT1" not in c and "Troupes" in c and "Alpha" in c, c); verifie("un château le reste quand ses troupes baissent", c.get("VT2"), c)
    pg.click(".toast button, #toast button"); pg.wait_for_timeout(1000); verifie("Annuler remet les villes", pg.evaluate("allCities.ana.length") == avant); verifie("aucune erreur de page", not pg.erreurs, pg.erreurs); b.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
