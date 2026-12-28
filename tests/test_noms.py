"""Un seul nom par page et par troupe, un seul délai d'alerte, date d'import cliquable, ajout de membre sous la liste. Données inventées.
Usage : python tests/test_noms.py [navigateur]"""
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
    FR = ["Triaire", "Cavalier", "Sorcière", "Sorciers", "Druide", "Arbalétrier", "Arbalètes", "Bélier", "Baliste", "Navire de guerre", "Éclaireur", "Galère", "zerk", "Zerk"]
    print("— Un nom par page"); A = ouvre("maintenant", 1710, 960)
    noms = A.evaluate("""async()=>{const o=[];for(const b of document.querySelectorAll('.subin .vbtn[data-view]')){showView(b.dataset.view);await new Promise(r=>setTimeout(r,250));const m=[...b.childNodes].filter(n=>n.nodeType===3).map(n=>n.data).join('').trim();o.push([b.dataset.view,m,document.querySelector('h1').textContent,document.title,(document.querySelector('.view:not([hidden])').textContent)])}return o}""")
    for v, menu, h1, titre, _ in noms:
        if v == "maintenant": verifie("Accueil : l'onglet du navigateur le dit", menu == "Accueil" and titre == "Accueil · Planner Crown", [menu, titre])
        else: verifie(f"{menu} : même nom dans le menu, le titre et l'onglet", h1 == menu and titre == f"{menu} · Planner Crown", [h1, titre])
    A.evaluate("showView('maintenant')"); A.wait_for_timeout(300); verifie("raccourcis de l'Accueil : mêmes noms", A.evaluate("[...document.querySelectorAll('.accpin')].map(b=>b.textContent).slice(0,3).join()") == "Attaques,Registre,Carte")
    A.evaluate("localStorage.raccourcis=JSON.stringify([{v:'fiche',l:'Mes villes'}]);renderAccPins()"); verifie("un ancien raccourci prend le nouveau nom", A.locator(".accpin").first.text_content() == "Registre")

    print("— Noms des troupes")
    for v, *_, txt in noms:
        t = [x for x in FR if x in txt]; verifie(f"{v} : aucun nom français ni surnom", not t, t)
    verifie("à l'import, les noms français restent compris", A.evaluate("['Triaire','Cavaliers','Sorcière','Baliste','Navire de guerre','zerk','Éclaireur','Arbalétriers'].map(tcUnitOf).join()") == "Triari,Horseman,Sorcerer,Ballista,Warship,Vanquisher,Scout,Arbalist")

    print("— Date d'import et délai"); A.evaluate("showView('defense')"); A.wait_for_timeout(300)
    A.evaluate("fiches.find(f=>f.id==='ana').importVilles=fiches.find(f=>f.id==='ana').importTroupes=new Date(Date.now()-5*864e5).toISOString();renderAge();renderRegComptes()")
    d = "[$('dataAge').className,/plus de/.test($('view-fiche').textContent.split('Ana')[1]||''),vStale({_fid:'ana',units:{Vanquisher:{total:5}}})]"
    verifie("import de 5 jours : aucune alerte nulle part", A.evaluate(d) == ["age", False, False], A.evaluate(d))
    A.evaluate("$('ageMax').value=3;$('ageMax').dispatchEvent(new Event('change'))"); verifie("délai réglé à 3 jours : toutes les alertes suivent", A.evaluate(d) == ["age vieux", True, True], A.evaluate(d))
    A.click("#dataAge"); A.wait_for_timeout(300); verifie("la date d'import ouvre « Imports et villes »", A.evaluate("curView") == "imports")
    A.evaluate("localStorage.removeItem('ageJours');localStorage.setItem('ageMax','72')"); A.reload(); A.wait_for_timeout(1500); verifie("un ancien réglage de 72 h devient 3 jours", A.evaluate("ageMax") == 3)
    A.evaluate("localStorage.setItem('ageMax','24')"); A.reload(); A.wait_for_timeout(1500); verifie("l'ancien délai de départ devient 7 jours", A.evaluate("ageMax") == 7 and A.input_value("#ageMax") == "7")

    print("— Membres ajoutés"); A.evaluate("showView('alliance')"); A.wait_for_timeout(600); verifie("l'ajout vient juste sous la liste", A.evaluate("[...document.querySelectorAll('#view-alliance .almain>section')].map(s=>s.id||s.getAttribute('aria-label')).join()") == "Membres de l'alliance,alAddPanel,mrPanel,Vus dans les classements")

    print("— Début de serveur"); A.goto(f"{base.url}/calculs.html"); A.wait_for_timeout(1500); verifie("onglet du navigateur", A.title() == "Début de serveur · Planner Crown", A.title())
    for v in ("recrut", "raids", "cite", "cabines", "castle"):
        A.click(f".vbtn[data-view={v}]"); A.wait_for_timeout(400); t = A.evaluate("document.body.innerText+' '+[...document.querySelectorAll('option')].map(o=>o.textContent).join(' ')").replace("le « zerk » des joueurs", ""); t = [x for x in FR if x in t]; verifie(f"{v} : aucun nom français ni surnom", not t, t)
    A.click(".vbtn[data-view=raids]"); A.wait_for_timeout(300); verifie("les bonus enregistrés gardent leur clé", A.evaluate("[...document.querySelectorAll('[data-ub]')].map(e=>e.dataset.ub).includes('Triaire')"))
    verifie("aucune erreur dans la page", not erreurs, erreurs[:3]); nav.close()
print(f"\n{len(rate)} échec(s)"); raise SystemExit(1 if rate else 0)
