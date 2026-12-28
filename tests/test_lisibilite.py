"""Guerre plus lisible : plan plus haut, export à portée, Chronologie, « + joueur », Carte et Équilibre. Données inventées.
Usage : python tests/test_lisibilite.py [navigateur]"""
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
    clic = lambda pg, s: (pg.locator(s).first.click(), pg.wait_for_timeout(400))
    haut = lambda pg, s: pg.evaluate("s=>Math.round(document.querySelector(s).getBoundingClientRect().top+scrollY)", s); large = lambda pg, s: pg.evaluate("s=>Math.round(document.querySelector(s).getBoundingClientRect().width)", s)

    print("— Haut du plan"); A = ouvre("attaques", 1710, 960)
    verifie("« Ajouter une cible » et « Ajouter une vague » côte à côte", haut(A, "#tgtPanel") == haut(A, "#wavPanel")); verifie("le plan commence dans les 600 premiers pixels", haut(A, ".planscroll") < 600, haut(A, ".planscroll"))
    p = large(A, "#planPanel .toolbar"); clic(A, "#tgtTitle"); verifie("un bloc ouvert reprend toute la largeur", large(A, "#tgtPanel") > p * .95, [large(A, "#tgtPanel"), p]); clic(A, "#tgtTitle")
    clic(A, "#pvProb summary"); verifie("la liste des problèmes ouverte aussi", large(A, "#pvProb") > p * .95); clic(A, "#pvProb summary")
    verifie("« + joueur » : 24 px de haut, sans chevaucher l'envoi au-dessus", A.evaluate("[...document.querySelectorAll('.celladd')].every(b=>{const r=b.getBoundingClientRect(),h=b.previousElementSibling?.getBoundingClientRect();return r.height>=24&&(!h||h.bottom<=r.top+.6)})"))

    print("— Export"); verifie("les trois boutons sur une ligne", len({haut(A, "#" + i) for i in ("env-copy", "env-msg", "env-msgall")}) == 1)
    for v in ("chrono", "table"):
        clic(A, f"[data-pv={v}]"); A.evaluate("scrollTo(0,0)"); clic(A, "#pv-exp"); r = A.evaluate(VU, "#env-msgall"); verifie(f"« Exporter les messages » depuis la vue {v} : boutons à l'écran", r["haut"] >= 0 and r["bas"] >= 0, r)

    print("— Chronologie")
    for l in (1710, 855):
        B = ouvre("attaques", l, 700); clic(B, "[data-pv=chrono]"); B.evaluate("document.querySelector('.pvchart').scrollIntoView()"); B.evaluate("const c=document.querySelector('.pvchart'),cadre=c.scrollHeight>c.clientHeight+2;scrollBy(0,-document.querySelector('.navbar').offsetHeight+(cadre?-8:360));c.scrollTop=300"); B.wait_for_timeout(300)
        r = B.evaluate("""()=>{const n=document.querySelector('.navbar').getBoundingClientRect().bottom,V=e=>{const r=e.getBoundingClientRect(),x=document.elementFromPoint(r.left+4,r.top+r.height/2);return r.top>=n-1&&r.bottom<=innerHeight&&(x===e||e.contains(x))};
          return [V(document.querySelector('.pvtick')),[...document.querySelectorAll('.pvrow .pvname')].some(V)]}"""); verifie(f"{l} px : heures et nom du joueur restent à l'écran en descendant", all(r), r); B.context.close()

    print("— Carte"); A.evaluate("showView('carteatk')"); A.wait_for_timeout(900); r = A.evaluate("[$('maMap').getBoundingClientRect().width,$('maWrap').clientWidth]"); verifie("la carte remplit son cadre sans déborder", r[0] <= r[1] and r[0] > .75 * r[1], r)
    B = ouvre("attaques", 1710, 960); B.evaluate("localStorage.setItem('carteAtkZoom','6');showView('carteatk')"); B.wait_for_timeout(700); verifie("un zoom déjà choisi est gardé", B.evaluate("$('ma-zoom').value") == "6"); B.context.close()

    print("— Équilibre"); A.evaluate("allCities.bob.forEach(c=>c.units={Vanquisher:{total:1000}});showView('binome');renderBinome.now()"); A.wait_for_timeout(300)
    t = A.evaluate("[...document.querySelectorAll('#bChart text')].map(e=>e.textContent)"); verifie("les joueurs sans troupe passent à la fin", t[0].startswith("Bob") and t[-1] == "AnaAucune troupe importée", t)
    r = A.evaluate("[...document.querySelectorAll('#tTable tr')].slice(0,3).map(x=>[...x.children].map(y=>y.innerText.trim()))"); verifie("chaque colonne garde les chiffres de son joueur", r[0][1].lower() == "bob" and r[0][2].lower() == "ana" and r[2][1] not in ("—", "") and r[2][2] == "—", r)
    verifie("aucune erreur dans la page", not erreurs, erreurs[:3]); nav.close()
print(f"\n{len(rate)} échec(s)"); raise SystemExit(1 if rate else 0)
