"""Lot C : villes ennemies sans les nôtres, volet d'une case, couleurs des joueurs, pseudos reliés et noms des champs. Données inventées.
Usage : python tests/test_joueurs.py [navigateur]"""
import copy, sys, time
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
NOUS, EUX = "Les Nôtres", "Les Autres"
V = lambda nom, x, y, **k: {"name": nom, "x": x, "y": y, "castle": True, "troops": ["Horseman"], "ts": 18, "role": "off", "updatedAt": "2026-12-10T10:00:00.000Z", **k}
I = lambda x, y, j, al, ville="V", d="2026-12-20 10:00:00": {"x": x, "y": y, "city": ville, "player": j, "alliance": al, "castle": True, "def": ["Ranger"], "atk": [], "defDate": d, "atkDate": "", "note": ""}
S = {"reglages/acces": {"emails": ["zoe@exemple.fr"], "chefs": ["ana@exemple.fr"], "maj": "x"}, "reglages/classements": {"notre": {"w1": NOUS}, "labels": {}, "frais": {}},
     **{f"fiches/j{i:02}": {"nom": n, "creeLe": f"2026-01-{i + 1:02}", **({"membre": True} if i else {})} for i, n in enumerate(["Ana", "Loup", "Loupgris", "Chevrette", "Tortue99", "Mario", "Marguerite"] + ["Zebulon", "Orfeo", "Krakatoa", "Willow", "Quichotte", "Bengale", "Fusilli", "Hibiscus", "Yakuza", "Domino"])},
     "fiches/j00/villes/250-440": V("Alpha", 250, 440), "fiches/j00/villes/251-440": V("Prise", 251, 440), "fiches/j01/villes/252-440": V("Un", 252, 440), "fiches/j01/villes/253-440": V("Deux", 253, 440), "fiches/j02/villes/sans-chateau-a-preciser": V("Château à préciser", "", ""), "fiches/j03/villes/254-440": V("Chèvre", 254, 440), "fiches/j04/villes/350-440": V("Ailleurs", 350, 440),
     "troupesC33/a": {"nom": "chevrete", "troupes": {"Ram": 5}, "maj": "2026-11-11"}, "troupesC33/b": {"nom": "Tor tue", "troupes": {"Ram": 7}, "maj": "2026-11-11"}, "troupesC33/c": {"nom": "Inconnu", "troupes": {}, "maj": "2026-11-11"},
     "renseignements/251_440": I(251, 440, "Diego", EUX, "Prise"), "renseignements/260_440": I(260, 440, "Diego", EUX), "renseignements/261_440": I(261, 440, "Copain", NOUS), "renseignements/262_440": I(262, 440, "Errant", ""),
     "classements/w1-x": {"w": "w1", "c": "all", "sc": "a", "n": NOUS, "al": NOUS, "s": {"ascore": {"1766800000": 1}}}}
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
def attends(pg, f, ms=8000):
    t = time.time()
    while time.time() - t < ms / 1000:
        if f(): return True
        pg.wait_for_timeout(50)
    return False
with sync_playwright() as p:
    base, nav = Base(), navigateur(p); base.remplit(copy.deepcopy(S)); erreurs = []
    def ouvre(qui, page="index.html"):
        pg = nav.new_context(viewport={"width": 1440, "height": 900}).new_page(); pg.on("pageerror", lambda e: erreurs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base.url) else r.abort())
        pg.add_init_script(f"window.__FB_BASE__=location.origin+'/tests/faux-firebase';window.__FB_REST__=location.origin;window.__MAIL__='{qui}@exemple.fr';localStorage.moi='j00'")
        pg.goto(base.url + "/" + page); return pg
    A = ouvre("ana"); A.wait_for_function("typeof pdL!=='undefined' && fiches.length===17 && Object.keys(allCities).length===17 && Object.keys(intel).length===4 && notreAl() && pdL.length===1")

    print("— Villes ennemies"); A.evaluate("en.g='city';enMode='liste';showView('ennemis');renderEnnemis()"); t = A.inner_text("#enList"); verifie("nos villes n'y sont plus, les sans alliance restent", "Copain" not in t and "Errant" in t and "260:440" in t, t); verifie("un château qu'on nous a pris y est", "251:440" in t, t); verifie("notre alliance n'est plus dans le filtre", NOUS not in A.inner_text("#en-al"))
    print("— Volet d'une case"); volet = lambda x, y: A.evaluate(f"fpCase({x},{y});[...document.querySelectorAll('.fpsub')].map(e=>e.parentElement.innerText).join('|')")
    t = volet(251, 440); verifie("ville prise : son nouveau propriétaire, et la fiche en retard", "Diego" in t and "La fiche de Ana la donne encore" in t and "ville de Ana" not in t and "Attaquer" in t, t)
    t = volet(250, 440); verifie("notre ville", "ville de Ana" in t and "Attaquer" not in t, t); t = volet(261, 440); verifie("ville alliée : pas de bouton Attaquer", "alliée" in t and "Attaquer" not in t, t); t = volet(260, 440); verifie("ville ennemie : Attaquer", "Diego" in t and "Attaquer" in t, t); t = volet(270, 441); verifie("case vide", "Rien de connu" in t, t)
    print("— Couleurs"); C = A.evaluate("fiches.map(f=>pVar(f.id))"); verifie("17 joueurs, 17 couleurs", len(set(C)) == 17 and all(c.startswith("#") for c in C), C)
    for th in ("light", "dark"):
        r = A.evaluate("""t=>{document.documentElement.dataset.theme=t;const c=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim(),L=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)/255).map(x=>x<=.03928?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0),k=(a,b)=>{const p=L(a)+.05,q=L(b)+.05;return p>q?p/q:q/p};
          return Math.min(...[...Array(20).keys()].flatMap(i=>[k(c('--p'+i),c('--p'+i+'-soft')),k(c('--p'+i),c('--panel'))]))}""", th); verifie(f"noms lisibles, thème {th} ({r:.1f})", r >= 4.5, r)
    A.evaluate("delete document.documentElement.dataset.theme;showView('carteatk');setCarteCont(42)"); A.wait_for_timeout(400); t = A.inner_text("#maLegend"); verifie("légende : les joueurs du continent seulement", "Ana" in t and "Chevrette" in t and "Tortue99" not in t and "Zebulon" not in t and A.locator("#maLegend > span").count() <= 12, t)

    print("— Même joueur"); A.evaluate("fpClose();showView('allvue')"); A.wait_for_function("tcList.length===3"); lignes = lambda: A.evaluate("[...document.querySelectorAll('#avTable tbody tr th')].map(t=>t.innerText)")
    n0 = len(lignes()); t = A.inner_text("#avPseudos"); verifie("trois paires proposées, rien d'autre", all(x in t for x in ("chevrete = Chevrette", "Tor tue = Tortue99", "Loupgris = Loup")) and t.count("=") == 3, t); verifie("rien n'est relié sans clic", "reglages/pseudos" not in base.S and n0 == 19, n0)
    A.locator("#avPseudos .pslien", has_text="Loupgris").get_by_text("Non").click(); verifie("« Non » : plus proposé", attends(A, lambda: "Loupgris =" not in A.inner_text("#avPseudos")) and len(lignes()) == n0); A.locator(".toastundo").last.click(); verifie("« Annuler » le repropose", attends(A, lambda: "Loupgris =" in A.inner_text("#avPseudos")))
    A.click("[data-ps=tous]"); verifie("« Tout relier » : trois lignes de moins", attends(A, lambda: len(lignes()) == n0 - 3) and not A.is_visible("#avPseudos"), lignes()); L = lignes(); verifie("la fiche garde son nom, l'autre est rappelé", any(x.startswith("Loup") and "aussi Loupgris" in x for x in L), L)
    P = A.evaluate("avPlayers().filter(P=>P.aussi.length).map(P=>[P.nom,P.vs.length,!!P.tc])"); verifie("villes et relevé C33 réunis", sorted(P) == [["Chevrette", 1, True], ["Loup", 2, False], ["Tortue99", 1, True]], P)
    A.fill("#av-q", "tor tue"); verifie("chercher l'autre nom trouve le joueur", len(lignes()) == 1, lignes()); A.fill("#av-q", ""); A.locator("#avTable tr", has_text="Tortue99").first.click(); A.locator("#avSide [data-ps]").click(); verifie("« séparer » défait le lien", attends(A, lambda: len(lignes()) == n0 - 2), lignes()); verifie("fiches et relevés inchangés", sum(k.startswith("fiches/") and k.count("/") == 1 for k in base.S) == 17 and "troupesC33/b" in base.S)

    print("— Noms des champs"); sans = "[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].filter(e=>!(e.labels&&e.labels.length)&&!e.getAttribute('aria-label')&&!e.getAttribute('aria-labelledby')&&!e.title).map(e=>e.outerHTML.slice(0,90))"
    r = A.evaluate(sans); verifie("planner : tous nommés", not r, r); B = ouvre("ana", "calculs.html"); B.wait_for_timeout(1200); r = B.evaluate(sans); verifie("début de serveur : tous nommés", not r, r)
    verifie("aucune erreur de page", not erreurs, erreurs[:5]); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
