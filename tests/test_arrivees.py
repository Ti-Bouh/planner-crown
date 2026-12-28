"""Un clic amène bien au formulaire ou au tableau annoncé : éditeur d'une case, renfort, envois d'un joueur, nouvelle opé, liste des problèmes, demi-écran. Données inventées.
Usage : python tests/test_arrivees.py [navigateur]"""
import copy
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
V = lambda n, x, y: {"name": n, "x": x, "y": y, "castle": True, "troops": ["Vanquisher"], "ts": 0, "role": "off", "updatedAt": "2026-12-20T10:00:00.000Z"}
S = {"reglages/acces": {"emails": [], "chefs": ["ana@exemple.fr"], "maj": "x"}, "fiches/ana": {"nom": "Ana", "email": "ana@exemple.fr", "creeLe": "2026-01-01"}, "fiches/bob": {"nom": "Bob", "membre": True, "creeLe": "2026-01-02"},
     "operations/o": {"nom": "Opé essai", "date": "2030-02-20", "creeLe": "2026-12-01", "conts": [34], "contsCibles": [34]}}
for f in ("ana", "bob"):
    for i in range(24): S[f"fiches/{f}/villes/v{i}"] = V(f"{f} {i}", 410 + i, 310 if f == "ana" else 312)
for i in range(16): S[f"operations/o/cibles/c{i}"] = {"joueur": f"Cible {i}", "x": 440 + i, "y": 340, "ordre": i}
for i in range(8): S[f"operations/o/vagues/w{i}"] = {"type": "assaut", "unite": "", "heure": f"1{i}:00:00", "ordre": i}
for i in range(24): S[f"operations/o/affectations/c{i % 16}__w{i // 16}"] = {"cibleId": f"c{i % 16}", "vagueId": f"w{i // 16}", "fiche": "bob", "villeId": f"v{i % 3}", "heure": "", "statut": "prevu", "fake": False, "note": "", "maj": "2026-12-20"}
for i in range(8): S[f"menaces/m{i}"] = {"fiche": "ana", "villeId": f"v{i}", "date": f"2030-01-1{i}", "heure": "10:00:00", "type": "terre", "compo": {}, "statut": "ouverte", "creeLe": "2026-12-27", "attaque": "", "note": "", "tsVoulu": 0}
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
VU = """s=>{const e=document.querySelector(s),r=e.getBoundingClientRect(),n=document.querySelector('.navbar').getBoundingClientRect().bottom;
 return {montre:e.checkVisibility({contentVisibilityAuto:true}),haut:Math.round(r.top-n),bas:Math.round(innerHeight-r.bottom),y:Math.round(scrollY),focus:document.activeElement.id}}"""
with sync_playwright() as p:
    base, nav = Base(), navigateur(p); base.remplit(copy.deepcopy(S)); erreurs = []
    def ouvre(vue, l=1440, h=900):
        pg = nav.new_context(viewport={"width": l, "height": h}).new_page(); pg.on("pageerror", lambda e: erreurs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base.url) else r.abort())
        pg.add_init_script("window.__FB_BASE__=location.origin+'/tests/faux-firebase';window.__FB_REST__=location.origin;window.__MAIL__='ana@exemple.fr';localStorage.moi='ana';localStorage.opActive='o';localStorage.accueilVu='1'")
        pg.goto(f"{base.url}/index.html#{vue}"); pg.wait_for_function("typeof opAff!=='undefined' && Object.keys(opAff).length===24 && opCibles.length===16 && menaces.length===8 && fiches.length===2 && Object.keys(allCities).length===2"); pg.wait_for_timeout(700); return pg
    dedans = lambda v: v["montre"] and v["haut"] >= 0 and v["bas"] >= 0
    clic = lambda pg, s: (pg.locator(s).first.click(), pg.wait_for_timeout(500))

    print("— Éditeur d'une case"); A = ouvre("attaques")
    for nom, s in (("case occupée", "#planTable [data-cell]"), ("« + joueur »", "[data-celladd]"), ("case vide", "#planTable [data-cell].vide")):
        A.locator(s).first.scroll_into_view_if_needed(); y0 = A.evaluate("scrollY"); clic(A, s); v = A.evaluate(VU, "#cellEditor"); verifie(f"{nom} : éditeur entier à l'écran, curseur dedans", dedans(v) and v["focus"] == "e-fiche", v)
        A.keyboard.press("Escape"); A.wait_for_timeout(400); verifie(f"{nom} : Échap ferme et ramène d'où l'on vient", A.is_hidden("#cellEditor") and abs(A.evaluate("scrollY") - y0) < 3, [y0, A.evaluate("scrollY")])
    A.evaluate("scrollTo(0,0)"); clic(A, "#planTable [data-cell].vide"); A.evaluate("avOpen(true)"); A.keyboard.press("Escape"); A.wait_for_timeout(300); verifie("Échap ferme d'abord le menu ouvert, pas l'éditeur", A.is_visible("#cellEditor") and A.is_hidden("#avMenu"))
    n = len(A.evaluate("Object.keys(opAff)")); A.select_option("#e-ville", index=1); A.click("#e-save"); A.wait_for_timeout(700); verifie("Enregistrer : l'envoi est posé, l'éditeur se ferme", A.evaluate("Object.keys(opAff).length") == n + 1 and A.is_hidden("#cellEditor"))
    clic(A, "#planTable [data-cell]"); A.click("#e-clear"); A.wait_for_timeout(700); verifie("Libérer la case : l'envoi est retiré, l'éditeur se ferme", A.evaluate("Object.keys(opAff).length") == n and A.is_hidden("#cellEditor"))

    print("— Problèmes, depuis la Chronologie"); A.click("[data-pv=chrono]"); A.wait_for_timeout(500)
    if A.locator("[data-pvgo]").count():
        A.evaluate("document.querySelector('#pvProb details').open=true"); k = A.locator("[data-pvgo]").first.get_attribute("data-pvgo"); clic(A, "[data-pvgo]"); v = A.evaluate(VU, f'#planTable td[data-drop="{k}"]'); verifie("la case concernée est à l'écran", dedans(v), v)
    else: verifie("l'opé d'essai a des problèmes", False)
    A.context.close()

    print("— Renfort"); A = ouvre("defense")
    for i in (0, 5): 
        A.locator("[data-rfadd]").nth(i).click(); A.wait_for_timeout(500); v = A.evaluate(VU, "#rfEditor"); verifie(f"menace {i + 1} sur 8 : formulaire entier à l'écran", dedans(v) and v["focus"] == "r-fiche", v); A.keyboard.press("Escape"); A.wait_for_timeout(400); verifie("Échap ferme", A.is_hidden("#rfEditor"))
    A.context.close()

    print("— Envois d'un joueur et nouvelle opé"); A = ouvre("maintenant")
    for t in ("première ouverture d'Attaques", "Attaques déjà ouverte"):
        A.evaluate("showView('maintenant');scrollTo(0,0);fpPlayer('Bob')"); A.wait_for_timeout(400); clic(A, "[data-fpgo=envois]"); A.wait_for_timeout(300); v = A.evaluate(VU, "#envBox"); verifie(f"« Ses envois », {t} : c'est le bon joueur", A.evaluate("$('env-fiche').value") == "bob" and A.locator("#envTable tbody tr").count() == A.evaluate("Object.values(opAff).filter(a=>a.fiche==='bob').length") > 20, A.evaluate("[$('env-fiche').value,document.querySelectorAll('#envTable tbody tr').length,Object.values(opAff).filter(a=>a.fiche==='bob').length]")); verifie(f"« Ses envois », {t} : tableau sous la barre", v["montre"] and 0 <= v["haut"] < 400 and v["bas"] >= -1, v)
    A.evaluate("showView('maintenant');scrollTo(0,0)"); A.wait_for_timeout(300); A.locator("[data-quick]:not([data-quick=menace])").first.click(); A.wait_for_timeout(500); v = A.evaluate(VU, "#op-nom"); verifie("« Nouvelle opération » : champ affiché, curseur dedans", dedans(v) and v["focus"] == "op-nom", v); A.context.close()

    print("— Demi-écran")
    for l in (720, 855, 1440):
        A = ouvre("attaques", l); v = A.evaluate("[document.documentElement.scrollWidth,innerWidth,document.querySelector('.planscroll').scrollWidth>document.querySelector('.planscroll').clientWidth]"); verifie(f"{l} px : la page ne déborde pas, le plan défile dans son cadre", v[0] <= v[1] and v[2], v); A.context.close()
    verifie("aucune erreur dans la page", not erreurs, erreurs[:3]); nav.close()
print(f"\n{len(rate)} échec(s)"); raise SystemExit(1 if rate else 0)
