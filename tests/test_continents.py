"""Défense : choisir les continents affichés dans les attaques entrantes. Données inventées. Usage : python tests/test_continents.py [navigateur]"""
import datetime as D, json, sys
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
EXP = int(D.datetime(2026, 12, 28, 11, 0, tzinfo=D.timezone.utc).timestamp()) - 5 * 3600
C34, C42, C05 = [(410, 310), (420, 320), (430, 330), (440, 340)], [(250, 440), (260, 450)], (520, 40)
V = [("Ana", *c) for c in C34[:3]] + [("Ana", *c) for c in C42] + [("Bob", *C34[3]), ("Bob", *C05), ("Cleo", 415, 345)]
att = lambda q, x, y, n=0: [q, f"V{x}", x, y, 1000, f"E{x % 7}", "Eux", x + 12, y + 15, EXP + 30000 + n, EXP - 600, 0, 0, ""]
S = {"reglages/acces": {"emails": [], "chefs": ["ana@exemple.fr"], "maj": "x"}, "reglages/serveur": {"decalage": -5}, "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "email": "ana@exemple.fr"}}
doc = lambda l, n=1: {"json": json.dumps(l), "vu": "", "off": -5, "exp": "2026-12-28T11:00:00.000Z", "nom": "x.csv", "par": "Ana", "diff": "", "t": n}
S["reglages/attaquesEntrantes"] = doc([att(*v) for v in V]); rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
with sync_playwright() as p:
    base, nav = Base(), navigateur(p); base.remplit(S); P = base.ouvre(nav, "ana", maintenant="2026-12-28T11:00:00Z"); P.wait_for_function("typeof startEntrantes==='function' && fiches.length===1", timeout=20000); P.evaluate("showView('defense')"); P.wait_for_function("enVilles.length===8", timeout=20000); P.wait_for_timeout(400)
    villes = lambda: sorted(tuple(map(int, k.split("_"))) for k in P.evaluate("[...document.querySelectorAll('.ae-card')].map(c=>c.dataset.ensel)")); de = lambda *q: sorted((x, y) for j, x, y in V if j in q)
    puces = lambda: P.evaluate("[...document.querySelectorAll('[data-enct]')].map(b=>[b.dataset.enct,b.innerText.replace(/\\s+/g,' ').trim(),b.getAttribute('aria-pressed')==='true'])"); haut = lambda: P.inner_text(".ae-top"); joueur = lambda j: P.click(f"[data-enj='{j}']"); cont = lambda c: P.click(f"[data-enct='{c}']")
    joueur("*"); q = puces(); verifie("une puce par continent attaqué, avec son nombre de villes", q == [["*", "Tous 8 villes", True], ["5", "C05 1 ville", False], ["34", "C34 5 villes", False], ["42", "C42 2 villes", False]], q); verifie("au départ : toutes les villes", villes() == de("Ana", "Bob", "Cleo") and "masquée" not in haut(), villes())
    cont(34); verifie("un continent : seulement ses villes", villes() == sorted(C34 + [(415, 345)]), villes()); h = haut(); verifie("le titre le dit, et rappelle ce qui est masqué", "sur C34" in h and "3 villes attaquées sur d'autres continents, masquées" in h, h); verifie("la ville ouverte à droite est du continent", P.evaluate("enSelV(enListe())&&enCtDe(enSelV(enListe()))") == 34)
    cont(42); verifie("deux continents ensemble", villes() == sorted(C34 + [(415, 345)] + C42) and "sur C34 et C42" in haut() and "1 ville attaquée sur le C05, masquée" in haut(), haut()); cont(34); verifie("un deuxième clic retire le continent", villes() == sorted(C42), villes()); cont(42); verifie("plus aucun choisi : tout revient", puces()[0][2] and len(villes()) == 8, puces())
    for c in (5, 34, 42): cont(c)
    verifie("tous cochés un par un : « Tous »", [x[2] for x in puces()] == [True, False, False, False] and len(villes()) == 8, puces())
    cont(42); joueur("Ana"); verifie("avec un joueur : ses villes du continent", villes() == sorted(C42) and [x[0] for x in puces()] == ["*", "34", "42"], (villes(), puces())); joueur("Cleo"); verifie("joueur sans ville sur ce continent : on voit ses villes, jamais une page vide", villes() == [(415, 345)] and puces()[0][2], (villes(), puces())); joueur("Ana"); verifie("de retour sur le premier joueur : le choix est gardé", villes() == sorted(C42), villes())
    P.click(".ae-cw .ae-dfb"); P.wait_for_timeout(500); verifie("le bouclier marche avec un continent choisi", P.locator(".ae-bl.b4 .ae-card").count() == 1 and len(villes()) == 2, villes())
    P.reload(); P.wait_for_function("typeof enVilles!=='undefined' && enVilles.length===8", timeout=20000); P.evaluate("showView('defense')"); P.wait_for_timeout(400); verifie("page rechargée : même joueur, mêmes continents", villes() == sorted(C42), villes())
    V2 = V + [("Ana", 251, 41)]; base.S["reglages/attaquesEntrantes"] = doc([att(*v) for v in V2], 2); P.evaluate("d=>enCharge(d)", doc([att(*v) for v in V2], 2)); P.wait_for_timeout(300); verifie("nouvel export avec un continent de plus : choix gardé, la ville masquée est annoncée", villes() == sorted(C42) and "4 villes attaquées sur d'autres continents, masquées" in haut() and ["2", "C02 1 ville", False] in puces(), (haut(), puces()))
    P.evaluate("d=>enCharge(d)", doc([att(*v) for v in V if v[1] > 400 and v[2] > 200], 3)); P.wait_for_timeout(300); verifie("nouvel export sans ce continent : toutes les villes, et plus de choix s'il n'en reste qu'un", villes() == sorted(C34[:3]) and puces() == [], (villes(), puces()))
    P.evaluate("localStorage.setItem('enCtChoix','abîmé')"); P.reload(); P.wait_for_function("typeof enVilles!=='undefined' && enVilles.length>0", timeout=20000); P.evaluate("showView('defense')"); P.wait_for_timeout(300); verifie("choix abîmé dans l'ordinateur : la page s'ouvre quand même", len(villes()) > 0)
    verifie("aucune erreur de page", not P.erreurs, P.erreurs); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
