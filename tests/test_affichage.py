"""Affichage : pages alignées, barre sur une ligne, contrastes, page gardée au rechargement, « Mes ordres », collage d'image, suppression d'une ville engagée,
« Début de serveur » avec la même barre et les mêmes couleurs que le planner. Données inventées. Usage : python tests/test_affichage.py [navigateur]"""
import re, sys
from playwright.sync_api import sync_playwright
from fausse_base import RACINE, Base, navigateur
U = lambda **k: {t: {"home": n, "total": n} for t, n in k.items()}
V = lambda nom, x, y, **k: {"name": nom, "x": x, "y": y, "castle": True, "units": U(**k), "troops": list(k), "updatedAt": "2026-12-26T10:00:00.000Z"}
AFF = lambda c, v, f, ville: {"cibleId": c, "vagueId": v, "fiche": f, "villeId": ville, "heure": "", "statut": "prevu", "fake": False, "note": "", "sen": False, "senN": "", "senH": ""}
S = {"reglages/acces": {"emails": ["zoe@exemple.fr"], "chefs": ["ana@exemple.fr"], "maj": "x"}, "reglages/serveur": {"decalage": -5},
 **{f"fiches/{f}": {"nom": n, "creeLe": f"2026-01-0{i}", **({"membre": True} if m else {"email": f"{f}@exemple.fr"})} for i, (f, n, m) in enumerate((("ana", "Ana", 0), ("bob", "Bob", 0), ("zoe", "Zoé", 0), ("dude", "Dude", 1)), 1)},
 **{f"fiches/{f}/villes/v{i}": V(f"{f} {i}", 250 + i, 430 + k, **({"Horseman": 50000} if i % 2 else {"Ranger": 40000})) for k, f in enumerate(("ana", "bob", "zoe", "dude")) for i in range(1, 7)},
 "operations/o": {"nom": "opé 99", "date": "2026-12-28", "conts": [42], "contsCibles": [42], "creeLe": "2026-12-06"}, "operations/p": {"nom": "opé 98", "date": "2026-12-20", "conts": [42], "contsCibles": [42], "creeLe": "2026-12-01"},
 **{f"operations/{o}/cibles/a": {"joueur": "Diego", "x": 250, "y": 449, "ordre": 0} for o in "op"}, **{f"operations/{o}/vagues/w{i}": {"type": "assaut", "unite": "Horseman", "heure": f"{8 + i}:00:00".zfill(8), "ordre": i} for o in "op" for i in (1, 2)},
 "operations/o/affectations/a__w1": AFF("a", "w1", "ana", "v1"), "operations/o/affectations/a__w2": AFF("a", "w2", "ana", "v3"), "operations/p/affectations/a__w1": AFF("a", "w1", "ana", "v1"), "operations/p/affectations/a__w2": AFF("a", "w2", "ana", "v5"),
 "renseignements/250_449": {"x": 250, "y": 449, "city": "Fort", "player": "Diego", "alliance": "Eux", "castle": True, "def": ["Ranger"], "atk": [], "defDate": "2026-12-20 10:00:00", "atkDate": "", "note": "", "cls": 1},
 "troupesC33/t1": {"nom": "Max", "troupes": {"Vanquisher": 5000}, "maj": "x"}, "barons/b1": {"x": 250, "y": 451, "fiche": "ana", "statut": "envoye", "maj": "x"}, "plans/p1": {"nom": "Plan", "texte": "aller"},
 "menaces/m": {"fiche": "ana", "villeId": "v1", "date": "2026-12-28", "heure": "10:00:00", "type": "terre", "compo": {}, "statut": "ouverte", "creeLe": "2026-12-27"}, "renforts/f1": {"menaceId": "m", "fiche": "ana", "villeId": "v2", "unite": "Ranger", "nombre": 5, "statut": "prevu"}}
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
PLACE = """()=>{const r=e=>e.getBoundingClientRect(), b=[...document.querySelectorAll('.view:not([hidden]) .panel')].map(r).filter(x=>x.width), t=r(document.querySelector('.wrap>header'));
  return {bord:[t.left,...b.map(x=>x.left)].map(Math.round).reduce((a,x)=>Math.min(a,x)), titre:Math.round(t.left), droite:Math.round(Math.max(...b.map(x=>x.right))), fin:Math.round(t.right), deborde:document.documentElement.scrollWidth-innerWidth, barre:Math.round(r(document.querySelector('.topbar')).height)}}"""
CONTRASTE = r"""()=>{const cx=document.createElement('canvas').getContext('2d',{willReadFrequently:true}), rgba=c=>{cx.clearRect(0,0,1,1);cx.fillStyle=c;cx.fillRect(0,0,1,1);const d=cx.getImageData(0,0,1,1).data;return [d[0],d[1],d[2],d[3]/255]};
  const sur=(a,b)=>{const al=a[3]+b[3]*(1-a[3]);return al?[0,1,2].map(i=>(a[i]*a[3]+b[i]*b[3]*(1-a[3]))/al).concat(al):[0,0,0,0]}, L=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.03928?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
  const l=[], w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT); let t; while(t=w.nextNode()){const s=t.data.trim(), e=t.parentElement; if(!/[\p{L}\p{N}]/u.test(s)||!e||e.closest('script,style,option,svg,:disabled')||!e.getClientRects().length) continue; const cs=getComputedStyle(e); let f=[0,0,0,0], op=1;
    for(let x=e;x;x=x.parentElement){const k=getComputedStyle(x); op*=+k.opacity; if(f[3]<1) f=sur(f,rgba(k.backgroundColor));} if(op<.05) continue; f=sur(f,[255,255,255,1]); let c=rgba(cs.color); c=sur([c[0],c[1],c[2],c[3]*op],f); const a=L(c), b=L(f), r=(Math.max(a,b)+.05)/(Math.min(a,b)+.05), px=parseFloat(cs.fontSize);
    if(r<(px>=24||(px>=18.66&&+cs.fontWeight>=700)?3:4.5)) l.push(s.slice(0,30)+' '+r.toFixed(2));} return [...new Set(l)]}"""
COLLE = """cible=>{const c=document.createElement('canvas');c.width=c.height=4;return new Promise(ok=>c.toBlob(b=>{const d=new DataTransfer();d.items.add(new File([b],'c.png',{type:'image/png'}));(cible?document.querySelector(cible):document.body).dispatchEvent(new ClipboardEvent('paste',{clipboardData:d,bubbles:true,cancelable:true}));setTimeout(()=>ok(location.pathname),600)}))}"""
SOIR, idx, cal = "2026-12-28T12:00:00Z", (RACINE / "index.html").read_text("utf-8"), (RACINE / "calculs.html").read_text("utf-8")   # 07:00 au serveur, avant les vagues de 9 h et 10 h

print("— Textes et barre commune")
verifie("ni « binôme » ni « vous deux »", not re.search(r">[^<$]*(?:[Bb]inôme|vous deux)", idx + cal) and "Binôme</a>" not in cal)
sections = lambda t: re.findall(r'class="sec" data-sec="(\w+)"[^>]*>([^<]+)', t); verifie("mêmes sections dans les deux pages", len(sections(idx)) == 7 and sections(idx) == sections(cal), (sections(idx), sections(cal)))
couleurs = lambda t: re.findall(r"--(\w[\w-]*):([^;]+);", t[t.index("--f-nav:"):t.index("a{color:var(--link)}", t.index("--f-nav:"))]); verifie("mêmes couleurs dans les deux pages", couleurs(idx) == couleurs(cal), set(couleurs(idx)) ^ set(couleurs(cal)))

with sync_playwright() as p:
    base, nav = Base(), navigateur(p); base.remplit(S); pages = []
    def pret(pg): pg.wait_for_function("ops.length===2 && opCibles.length===1 && fiches.length===4 && fiches.every(f=>(allCities[f.id]||[]).length>=5) && Object.keys(opAll).length===2", timeout=20000); pg.wait_for_timeout(300)
    def ouvre(moi="ana", **k): pg = base.ouvre(nav, moi, maintenant=SOIR, **k); pages.append(pg); k.get("page") or pret(pg); return pg

    print("— Pages"); A = ouvre(); vues = A.evaluate("Object.keys(VIEW_SEC)"); verifie("19 pages, chacune avec son onglet", len(vues) == 19 and all(A.locator(f'.vbtn[data-view="{v}"]').count() for v in vues), vues)
    for th in ("light", "dark"):
        A.evaluate("t=>applyTheme(t)", th); mal, pale = {}, {}
        for v in vues:
            A.evaluate("v=>showView(v)", v); A.wait_for_timeout(200); m = A.evaluate(PLACE); c = A.evaluate(CONTRASTE)
            if m["bord"] != m["titre"] or m["droite"] > m["fin"] or m["deborde"] > 0 or m["barre"] > 64: mal[v] = m
            if c: pale[v] = c
        verifie(f"{th} : blocs alignés avec le titre, barre sur une ligne", not mal, mal); verifie(f"{th} : textes lisibles (contraste d'au moins 4,5)", not pale, pale)
    A.set_viewport_size({"width": 1280, "height": 800}); A.evaluate("showView('attaques')"); A.wait_for_timeout(200); m = A.evaluate(PLACE); verifie("de même sur un écran de 1 280 pixels", m["bord"] == m["titre"] and m["deborde"] <= 0 and m["barre"] <= 64, m)

    print("— Adresse, rechargement, retour"); B = ouvre(); verifie("on arrive sur l'accueil", B.evaluate("curView") == "maintenant" and "#" not in B.url, B.url)
    B.click('.sec[data-sec="guerre"]'); B.click('[data-view="defense"]'); verifie("la page est dans l'adresse", B.url.endswith("#defense"), B.url); B.reload(); pret(B); verifie("rechargement : même page", B.evaluate("curView") == "defense" and B.is_visible("#view-defense") and B.url.endswith("#defense"), B.url)
    B.go_back(); B.wait_for_timeout(200); verifie("« Précédent » revient à la page d'avant", B.evaluate("curView") == "attaques", B.url); B.go_back(); B.wait_for_timeout(200); verifie("puis à l'accueil", B.evaluate("curView") == "maintenant", B.url)
    B.go_forward(); B.wait_for_timeout(200); verifie("« Suivant » aussi", B.evaluate("curView") == "attaques", B.url); B.goto(base.url + "/index.html#nimporte"); B.reload(); pret(B); verifie("adresse inconnue : accueil", B.evaluate("curView") == "maintenant" and B.is_visible("#view-maintenant"), B.url)

    print("— Mes ordres"); C = ouvre(); n = lambda pg: pg.locator("#nowOrders tbody tr").count(); info = lambda pg: pg.inner_text("#nowInfo"); verifie("les envois de l'opé passée ne sont plus en tête", n(C) == 3 and "3 ordres en cours pour Ana" in info(C) and "voir les 2 passés" in info(C) and "opé 98" not in C.inner_text("#nowOrders"), (n(C), info(C))); t = C.inner_text("#nowOrders"); verifie("avec leur ville de départ", "ana 1 251:430" in re.sub(r"\s+", " ", t) and "supprimée" not in t and "NaN" not in t, t)
    C.click("#nowOld"); verifie("on peut les revoir", n(C) == 5 and "masquer les 2 passés" in info(C), info(C)); C.context.close(); C = base.ouvre(nav, "ana", maintenant="2026-12-28T14:30:00Z"); pret(C); verifie("09:30 au serveur : la vague de 9 h est passée, celles de 10 h restent", n(C) == 2, C.inner_text("#nowOrders")); C.context.close()

    print("— Coller une image"); C = ouvre(); C.fill("#sug-txt", "une idée"); C.focus("#sug-txt"); verifie("pendant une saisie : rien ne bouge", C.evaluate(COLLE, "#sug-txt").endswith("index.html") and C.input_value("#sug-txt") == "une idée"); C.evaluate("document.activeElement.blur()")
    with C.expect_navigation(timeout=8000): C.evaluate(COLLE.replace("setTimeout(()=>ok(location.pathname),600)", "ok(1)"), None)
    verifie("ailleurs : la capture part dans Début de serveur", "calculs.html" in C.url, C.url)

    print("— Supprimer une ville"); D = ouvre(); bouton = lambda: D.inner_text("#delCityBtn"); D.evaluate("showView('fiche')"); D.click('[data-vcity="ana/v1"]'); D.click('[data-vside="edit"]')
    D.wait_for_selector("#delCityBtn"); D.click("#delCityBtn"); verifie("ville engagée : l'opé est citée, pas celle qui est passée", "opé 99 (1 envoi)" in bouton() and "opé 98" not in bouton() and "Supprimer quand même" in bouton(), bouton()); verifie("rien n'est encore supprimé", "fiches/ana/villes/v1" in base.S)
    D.evaluate("resetForm();startEdit('v2','ana')"); D.click("#delCityBtn"); verifie("ville en renfort : signalé", "1 renfort" in bouton(), bouton()); D.evaluate("resetForm();startEdit('v5','ana')"); D.click("#delCityBtn"); verifie("ville libre : confirmation simple", bouton() == "Confirmer la suppression ?", bouton())
    D.click("#delCityBtn"); D.wait_for_function("allCities.ana.length===5"); verifie("puis supprimée", "fiches/ana/villes/v5" not in base.S)
    D.evaluate("showView('imports')"); D.evaluate("impSel.add('v1');impSel.add('v4');renderImpVilles()"); D.click("#impVDel"); t = D.inner_text("#impVDel"); verifie("plusieurs villes : celles engagées sont comptées", "2 villes" in t and "dont 1 engagée : opé 99" in t, t)

    print("— Début de serveur"); E = ouvre(page="calculs.html"); E.wait_for_timeout(800)
    for th in ("light", "dark"):
        E.evaluate("t=>localStorage.setItem('theme',t)", th); E.reload(); E.wait_for_timeout(900); pale = {}
        for v in ("cite", "castle", "cabines", "raids", "recrut"):
            E.click(f'.subviews [data-view="{v}"]'); E.wait_for_timeout(250); c = E.evaluate(CONTRASTE)
            if c: pale[v] = c
        m = E.evaluate(PLACE); verifie(f"{th} : thème du planner suivi, blocs alignés, textes lisibles", E.evaluate("document.documentElement.dataset.theme") == th and m["bord"] == m["titre"] and m["deborde"] <= 0 and m["barre"] <= 64 and not pale, (m, pale))
    E.evaluate("localStorage.setItem('secLast','{\"rens\":\"classements\"}')"); E.reload(); E.wait_for_timeout(500); E.click('.sec[data-sec="rens"]'); pret(E); verifie("une section du menu rouvre la dernière page vue", E.evaluate("curView") == "classements", E.url)
    e = [x for pg in pages for x in pg.erreurs]; verifie("aucune erreur de page", not e, e[:5]); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
