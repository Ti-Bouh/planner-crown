"""Suppression d'une opé, formulaire de menace, villes en double, écritures en une fois et note d'une ville ennemie. Données inventées.
Usage : python tests/test_saisie.py [navigateur]"""
import copy, sys, time
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
V = lambda nom, x, y, **k: {"name": nom, "x": x, "y": y, "castle": True, "troops": ["Horseman"], "units": {"Horseman": {"home": 9, "total": 9}}, "ts": 18, "role": "off", "updatedAt": "2026-12-20T10:00:00.000Z", **k}
AFF = lambda c, v, f, ville: {"cibleId": c, "vagueId": v, "fiche": f, "villeId": ville, "heure": "", "statut": "prevu", "fake": False, "note": "", "sen": False, "senN": "", "senH": ""}
N = 40
S = {"reglages/acces": {"emails": ["zoe@exemple.fr"], "chefs": ["ana@exemple.fr"], "maj": "x"},
     "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01"}, "fiches/zoe": {"nom": "Zoé", "creeLe": "2026-01-02"}, "fiches/max": {"nom": "Max", "creeLe": "2026-01-03", "membre": True},
     "fiches/ana/villes/main": V("Tapée", 250, 440), "fiches/ana/villes/251-440": V("Connue", 251, 440), "fiches/ana/villes/sansxy": V("Mystère", "", "", cont=42), "fiches/max/villes/libre": V("Fort", 270, 440),
     "operations/o": {"nom": "Opé Été", "date": "2099-01-01", "conts": [42], "contsCibles": [42], "creeLe": "2026-12-06"}, "operations/p": {"nom": "autre", "date": "2099-01-02", "creeLe": "2026-12-05"},
     "operations/o/vagues/w1": {"type": "assaut", "unite": "Horseman", "heure": "10:00:00", "ordre": 0}, "operations/o/vagues/w2": {"type": "assaut", "unite": "Horseman", "heure": "11:00:00", "ordre": 1},
     **{f"operations/o/cibles/c{i}": {"joueur": "Diego", "x": 200 + i, "y": 449, "ordre": i} for i in range(N)}, **{f"operations/o/affectations/c{i}__w1": AFF(f"c{i}", "w1", "ana", "main") for i in range(N)}, "operations/o/affectations/c0__w2": AFF("c0", "w2", "ana", "251-440"),
     "operations/o/journal/j0": {"t": 1, "par": "Ana", "txt": "a créé", "undo": []},
     "renseignements/260_449": {"x": 260, "y": 449, "city": "Vieux", "player": "Diego", "alliance": "Eux", "castle": True, "def": ["Ranger"], "atk": [], "defDate": "2026-12-20 10:00:00", "atkDate": "", "note": ""}}
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
def attends(pg, f, ms=8000):
    t = time.time()
    while time.time() - t < ms / 1000:
        if f(): return True
        pg.wait_for_timeout(50)
    return False
villes = lambda *l: ("City,Ref,Score,Sorc,Aca,Loc,b,bh,bs,p,ph,ps,f,fh,fs,n,nh,ns,cd,ct,nd,nt\nCity,x,x,x,x,x,x,Per Hr\n" + "\n".join(f'{n},{r},5,N,N,"C42 ({x}:{y})",1,1,1,1,1,1,1,1,1,1,1,1,0,0,0,0' for n, r, x, y in l)).encode()

with sync_playwright() as p:
    base, nav = Base(), navigateur(p); erreurs = []; propre = lambda: base.remplit(copy.deepcopy(S)); propre()
    def ouvre(qui):
        pg = nav.new_context(viewport={"width": 1400, "height": 900}).new_page(); pg.on("pageerror", lambda e: erreurs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base.url) else r.abort())
        pg.add_init_script(f"window.__FB_BASE__=location.origin+'/tests/faux-firebase';window.__FB_REST__=location.origin;window.__MAIL__='{qui}@exemple.fr';if(!localStorage.moi){{localStorage.moi='{qui}';localStorage.opActive='o'}}")
        pg.goto(base.url + "/index.html"); pg.wait_for_function(f"typeof ops!=='undefined' && ops.length===2 && opCibles.length==={N} && Object.keys(opAff).length==={N + 1} && Object.keys(allCities).length===3"); return pg
    dernier = lambda pg: pg.evaluate("[...document.querySelectorAll('.toast')].map(t=>t.innerText).pop()||''")

    print("— Supprimer une opé"); Z = ouvre("zoe"); Z.evaluate("showView('attaques')"); verifie("un joueur n'a pas le bouton", Z.evaluate("$('op-del').hidden")); Z.evaluate("$('op-del').hidden=false;$('op-del').click()"); verifie("même forcé, rien ne s'ouvre", not Z.evaluate("$('opDelDlg').open")); Z.context.close()
    A = ouvre("ana"); A.evaluate("showView('attaques')"); verifie("un responsable a le bouton", attends(A, lambda: not A.evaluate("$('op-del').hidden"))); A.evaluate("$('op-del').click()")
    t = A.inner_text("#od-quoi"); verifie("la fenêtre dit ce qui va partir", all(x in t for x in ("Opé Été", "40 cibles", "2 vagues", "41 envois", "journal")), t)
    A.fill("#od-nom", "opé"); verifie("mauvais nom : bouton bloqué", A.is_disabled("#od-go")); A.keyboard.press("Enter"); A.wait_for_timeout(200); verifie("Entrée ne passe pas outre", "operations/o" in base.S)
    A.fill("#od-nom", " ope  ete "); verifie("sans accents ni majuscules : accepté", A.is_enabled("#od-go")); A.click("#od-go"); verifie("opé effacée en entier", attends(A, lambda: not any(k == "operations/o" or k.startswith("operations/o/") for k in base.S)) and "operations/p" in base.S)
    A.locator(".toastundo").last.click(); verifie("« Annuler » remet tout, journal compris", attends(A, lambda: sum(k.startswith("operations/o") for k in base.S) == 1 + N + 2 + N + 1 + 1), sum(k.startswith("operations/o") for k in base.S)); A.wait_for_function(f"curOp==='o' && opCibles.length==={N} && Object.keys(opAff).length==={N + 1}"); A.evaluate("$('op-del').click()"); A.click("#od-cancel"); verifie("« Garder l'opé » ferme sans rien toucher", "operations/o" in base.S and not A.evaluate("$('opDelDlg').open"))

    print("— Vague supprimée"); avant = {k: v for k, v in copy.deepcopy(base.S).items() if k.startswith("operations/o/") and "/journal/" not in k}
    for _ in "xx": A.evaluate("document.querySelector('[data-wdel=\"w1\"]').click()")
    verifie("la vague et ses 40 envois partent", attends(A, lambda: "operations/o/vagues/w1" not in base.S and sum("__w1" in k for k in base.S) == 0)); J = lambda: [v for k, v in base.S.items() if k.startswith("operations/o/journal/") and "ses 40 envois" in v["txt"]]
    verifie("une seule ligne au journal, écrite tout de suite", attends(A, lambda: len(J()) == 1, 1200) and len(J()[0]["undo"]) == 41, J()); verifie("l'autre vague est intacte", "operations/o/affectations/c0__w2" in base.S)
    A.wait_for_selector("[data-jrnundo]", state="attached"); A.evaluate("document.querySelector('[data-jrnundo]').click()"); net = lambda d: {k: {a: b for a, b in v.items() if a != "_maj"} for k, v in d.items()}
    verifie("« Annuler » du journal remet la vague à l'identique", attends(A, lambda: net({k: v for k, v in base.S.items() if k.startswith("operations/o/") and "/journal/" not in k}) == net(avant)))

    print("— Menace"); A.evaluate("showView('defense');$('menPanel').open=true"); A.select_option("#m-ville", "ana|main"); A.fill("#m-date", "2099-01-01"); A.fill("#m-heure", "10:00:00"); A.fill("#m-ts", "45500")
    A.evaluate("$('m-compoBox').open=true"); A.locator("[data-compo]").first.fill("12345"); u = A.locator("[data-compo]").first.get_attribute("data-compo"); A.locator("[data-compo]").nth(1).fill("-3"); A.evaluate("$('m-compoBox').open=false"); A.click("#m-save"); verifie("nombre refusé dans la composition repliée : elle se déplie", A.evaluate("$('m-compoBox').open"))
    A.locator("[data-compo]").nth(1).fill(""); A.evaluate("$('m-compoBox').open=false"); A.click("#m-save"); m = lambda: [v for k, v in base.S.items() if k.startswith("menaces/")]
    verifie("45 500 TS et 12 345 unités acceptés", attends(A, m) and m()[0]["tsVoulu"] == 45500 and m()[0]["compo"][u] == 12345, m())

    print("— Import CSV"); A.evaluate("showView('imports');selectFiche('ana')"); A.wait_for_function("cities.length===3")
    def charge(*l): A.set_input_files("#csvInput", {"name": "v.csv", "mimeType": "text/csv", "buffer": villes(*l)}); A.wait_for_function("!$('impPreview').hidden")
    charge(("Alpha", "", 250, 440), ("Connue", "", 251, 440), ("Mystère", "", 252, 440), ("Neuve", "hub", 253, 440)); t = A.inner_text("#impList"); verifie("l'aperçu reconnaît les villes saisies à la main", "3 mises à jour et 1 nouvelles" in t and "Absentes" not in t, t)
    A.click("#impApply"); vs = lambda: {k.split("/")[-1]: v for k, v in base.S.items() if k.startswith("fiches/ana/villes/")}; verifie("pas de ville en double", attends(A, lambda: len(vs()) == 4 and vs()["main"]["name"] == "Alpha"), sorted(vs()))
    v = vs(); verifie("les troupes et le rôle saisis sont gardés", v["main"]["units"]["Horseman"]["total"] == 9 and v["main"]["role"] == "off", v["main"]); verifie("la ville sans coordonnées reçoit les siennes", (v["sansxy"]["x"], v["sansxy"]["y"], v["sansxy"]["cont"]) == (252, 440, ""), v["sansxy"]); verifie("la fiche porte la date d'import", "importVilles" in base.S["fiches/ana"] and base.S["fiches/ana"]["nom"] == "Ana")
    A.wait_for_function("$('impPreview').hidden"); t0 = time.time(); charge(*[(f"V{i}", "", 100 + i % 90, 400 + i // 90) for i in range(225)]); A.click("#impApply"); ok = attends(A, lambda: len(vs()) == 229, 15000); A.wait_for_function("$('impPreview').hidden"); verifie(f"225 villes en une fois ({time.time() - t0:.1f} s)", ok and time.time() - t0 < 15, len(vs()))
    A.wait_for_function("(allCities.ana||[]).length===229"); A.evaluate("impVQ='V';(allCities.ana).filter(c=>/^V\\d/.test(c.name)).forEach(c=>impSel.add(c.id));renderImpVilles();$('impVDel').click();$('impVDel').click()"); verifie("225 villes supprimées en une fois", attends(A, lambda: len(vs()) == 4, 15000), len(vs())); A.locator(".toastundo").last.click(); verifie("puis remises", attends(A, lambda: len(vs()) == 229, 15000), len(vs()))
    base.ecris([{"op": "set", "p": "fiches/ana/villes/bis", "d": V("Bis", 251, 440)}]); A.wait_for_function("(allCities.ana||[]).some(c=>c.id==='bis')"); charge(("Connue", "", 251, 440)); t = A.inner_text("#impList"); verifie("un double déjà là est signalé", "Déjà en double dans cette fiche : 251:440" in t, t); A.click("#impCancel")

    print("— Ville saisie à la main"); A.evaluate("showView('fiche')"); n = len(vs()); remplis = "(x,y)=>{$('f-name').value='Encore';$('f-x').value=x;$('f-y').value=y;$('cityForm').requestSubmit()}"
    A.evaluate(f"({remplis})(250,440)"); A.wait_for_timeout(300); verifie("case déjà dans la fiche : refusée, avec le nom de la ville", len(vs()) == n and "Alpha" in dernier(A), dernier(A)); A.evaluate(f"({remplis})(255,440)"); verifie("autre case : ajoutée", attends(A, lambda: len(vs()) == n + 1), len(vs()))
    print("— Membres ajoutés"); A.evaluate("memSave(memGroup([{joueur:'Max',xy:'270:440',troupe:'Ram',nombre:'50',nom:'Fort'},{joueur:'Nina',xy:'271:440',troupe:'Ram',nombre:'5',nom:''}]))"); mx = lambda: {k: v for k, v in base.S.items() if k.startswith("fiches/max/villes/")}
    verifie("même case : la ville existante est mise à jour", attends(A, lambda: list(mx()) == ["fiches/max/villes/libre"] and mx()["fiches/max/villes/libre"]["troops"] == ["Ram"]), mx()); verifie("nouveau joueur créé avec son château", base.S.get("fiches/nina", {}).get("nom") == "Nina" and "fiches/nina/villes/271-440" in base.S)

    print("— Note"); A.evaluate("showView('carteatk')"); A.wait_for_function("intel['260_449']"); A.evaluate("maSelect(260,449)"); A.wait_for_selector("#ma-note", state="attached")
    A.evaluate("intel['260_449']={...intel['260_449'],city:'Périmé',def:[]};$('ma-note').value='à surveiller';$('ma-notesave').click()"); r = lambda: base.S["renseignements/260_449"]
    verifie("la note n'écrit que la note : le rapport reçu entre-temps reste", attends(A, lambda: r()["note"] == "à surveiller") and r()["city"] == "Vieux" and r()["def"] == ["Ranger"], r())
    verifie("aucune erreur de page", not erreurs, erreurs[:5]); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
