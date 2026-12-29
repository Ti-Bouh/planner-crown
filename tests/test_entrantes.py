"""Attaques entrantes : export inventé (fausse base, aucune donnée réelle) déposé dans Défense, puis contrôle des lectures."""
import math, pathlib, re, sys, tempfile, json
from playwright.sync_api import sync_playwright
RACINE = pathlib.Path(__file__).resolve().parent.parent
MOCK = """(()=>{const S=%s,L=[],cl=v=>JSON.parse(JSON.stringify(v)),sd=p=>({id:p.split('/').pop(),exists:p in S,data:()=>S[p]&&cl(S[p])});
const sc=p=>{const docs=Object.keys(S).filter(k=>k.startsWith(p+'/')&&k.split('/').length===p.split('/').length+1).map(sd);return{docs,size:docs.length,forEach:f=>docs.forEach(f)}};
const fire=()=>L.forEach(f=>setTimeout(f,0)),on=g=>{L.push(g);setTimeout(g,0);return()=>{}},mg=(a,b)=>{for(const k in b)a[k]=b[k]&&typeof b[k]==='object'&&a[k]?mg(a[k],b[k]):b[k];return a};
const doc=p=>({id:p.split('/').pop(),path:p,get:async()=>sd(p),set:async(v,o)=>{S[p]=o&&o.merge?mg(S[p]||{},cl(v)):cl(v);fire()},update:async v=>{Object.assign(S[p]||(S[p]={}),cl(v));fire()},delete:async()=>{delete S[p];fire()},onSnapshot:f=>on(()=>f(sd(p)))});
const col=p=>({orderBy(){return this},where(){return this},limit(){return this},get:async()=>sc(p),add:async v=>{const i='n'+Math.random();S[p+'/'+i]=cl(v);fire();return doc(p+'/'+i)},onSnapshot:f=>on(()=>f(sc(p)))});
window.__S=S;window.claude={use:async k=>k==='db'?{doc,collection:col,email:'x@y.z'}:null};})();""" % json.dumps({
  "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01"}, "fiches/ana/villes/v1": {"x": 250, "y": 440, "name": "Alpha", "units": {}},
  "renseignements/230_430": {"x": 230, "y": 430, "player": "Zed", "alliance": "Ennemis", "atk": ["Vanquisher", "Senator"], "def": [], "atkDate": "2026-01-10 10:00:00"},
  "renseignements/244_425": {"x": 244, "y": 425, "player": "Wil", "alliance": "Ennemis", "atk": ["Horseman"], "def": [], "atkDate": "2025-12-20 10:00:00"}})
TETE = '"","Type","Defender","Target","Coordinates","Arrives","Attacker","Alliance","Source","Coordinates","Spotted","Defending TS","Attacking TS","Senator Claim"'
def ligne(cible, dep, joueur, base, bonus, arr=36000, typ="-", tsatt=0, claim=0, defenseur="AnaJeu", mer=False, al="Ennemis"):
    d = math.dist(cible, dep); vu = arr - round((d * base / (1 + bonus / 100) + (60 if mer else 0)) * 60)
    hms = lambda s: f"{s//3600:02}:{s%3600//60:02}:{s%60:02}"; c = lambda p: f"C{p[1]//100}{p[0]//100} ({p[0]}:{p[1]})"
    v = hms(vu) if vu >= 0 else hms(vu + 86400) + " 01/09"
    return f'"","{typ}","{defenseur}","V{cible[0]}","{c(cible)}","{hms(arr)}","{joueur}","{al}","ville","{c(dep)}","{v}","1000","{tsatt}","{claim}"'
A, B, C, D, E = (250, 440), (255, 441), (258, 445), (252, 447), (247, 443)
L1 = [ligne(A, (230, 430), "Zed", 40, 72), ligne(A, (232, 420), "Yan", 20, 61),        # sénateur (tranché) + infanterie ciblée
      ligne(B, (235, 431), "Zed", 30, 66),                                              # siège certain à un autre bonus
      ligne(C, (240, 260), "Max", 5, 32, mer=True),                                     # flotte
      *[ligne(p, (244, 425), "Wil", 10, 46) for p in (B, D, E)],                        # un château, trois villes
      ligne(D, (250, 451), "Zed", 8, 3, arr=36000),                                     # éclaireurs
      ligne((120, 110), (125, 118), "Ami", 20, 0, typ="Internal Attack", al="Nous")]
SI = dict(typ="Sieging", arr=39600)   # après l'impact : le jeu donne l'heure du prochain tic
L2 = [ligne(A, (230, 430), "Zed", 40, 72, tsatt=229852, claim=24, **SI), ligne(A, (232, 421), "Yan", 20, 61, arr=39600),
      ligne(B, (244, 425), "Wil", 10, 46, tsatt=221650, **SI), *[ligne(p, (244, 425), "Wil", 10, 46, tsatt=3000, **SI) for p in (D, E)],
      ligne((120, 110), (125, 118), "Ami", 20, 0, al="Nous", tsatt=1001, claim=23, **SI), ligne((121, 110), (125, 118), "Ami", 20, 0, typ="Internal Attack", al="Nous")]
# liste triée par claim et colonne « Prediction » d'un autre module : flèche dans le titre, milliers séparés
TETE3 = TETE.replace('"","Type"', '"","Prediction","Type"').replace("Senator Claim", "Senator Claim ▴")
L3 = ['"","229 8511",' + ligne(A, (230, 430), "Zed", 40, 72, tsatt=229852, claim=49, typ="Sieging", arr=43200)[3:].replace("229852", "229 852")]
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n{detail}")); rate.append(nom) if not ok else None
with sync_playwright() as p, tempfile.TemporaryDirectory() as t:
    f = lambda n, l: (pathlib.Path(t, n).write_text("\n".join([TETE] + l), encoding="utf-8"), str(pathlib.Path(t, n)))[1]
    f1, f2, f3 = f("Alliance_Incoming-155010012026.csv", L1), f("Alliance_Incoming-16510012026.csv", L2), f("autre.csv", [])
    f4 = str(pathlib.Path(t, "Alliance_Incoming-17410012026.csv")); pathlib.Path(f4).write_text("\n".join([TETE3] + L3), encoding="utf-8")
    pathlib.Path(f3).write_text("a,b\n1,2")
    b = p.chromium.launch(**({"executable_path": sys.argv[1]} if len(sys.argv) > 1 else {})); pg = b.new_context(viewport={"width": 1300, "height": 900}, timezone_id="Europe/Paris").new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/*", lambda r: r.fulfill(body=MOCK, content_type="text/javascript; charset=utf-8") if "firebase-shim" in r.request.url else r.continue_() if r.request.url.startswith("file") else r.abort())
    heure = lambda h: pg.clock.set_fixed_time(f"2026-01-10T{h}Z"); heure("14:55:00")   # 15:55 à Paris, avant la première arrivée
    pg.goto((RACINE / "index.html").as_uri()); pg.wait_for_function("(allCities.ana||[]).length===1", timeout=20000); pg.evaluate("moi='ana';showView('defense')")
    pg.wait_for_selector("#enBody .empty"); pg.set_input_files("#enFile", f1); pg.wait_for_function("enVilles.length===5", timeout=5000)
    k = pg.evaluate("Object.fromEntries(enVilles.map(v=>[v.x+':'+v.y,[v.sc,v.att.map(a=>a.kind+'/'+a.g).join(' ')]]))")
    verifie("sénateur + attaque ciblée", k["250:440"] == [1, "sen/sen inf/cible"], k); verifie("siège certain", "siege/cible" in k["255:441"][1], k)
    verifie("flotte : sénateur possible", k["258:445"] == [3, "mer/cible"], k); verifie("château à trois villes : dispersée", k["247:443"] == [5, "cav/disp"], k); verifie("éclaireurs reconnus", "ecl/cible" in k["252:447"][1] and k["252:447"][0] == 5, k)
    verifie("décalage du serveur déduit", pg.evaluate("enDoc.off") == -5, pg.evaluate("enDoc.off")); verifie("arrivée 16:00 à Paris", pg.evaluate("enLocal(enVilles[0].arr).toLocaleTimeString('fr-FR').slice(0,5)") == "16:00")
    pg.click("[data-ensel='250_440']"); pg.click("[data-endec=Tenir]"); pg.wait_for_timeout(200); verifie("décision enregistrée", pg.evaluate("__S['reglages/attaquesDecisions'].d['250_440']") == "Tenir")
    pg.click("[data-enrf]"); pg.wait_for_function("menaces.length===1"); m = pg.evaluate("menaces[0]")
    verifie("menace à l'heure du jeu, sur ma ville", (m["heure"], m["date"], m["villeId"]) == ("10:00:00", "2026-01-10", "v1"), m)
    pg.click("[data-enj='*']"); pg.set_input_files("#enFile", f2); pg.wait_for_function("enVilles.length===4 && enVilles[0].claim===24"); v = pg.evaluate("[enDoc.off,enDoc.diff,enLecture(enVilles[0]),enNoms(enVilles[0].att[0])]")
    verifie("2e export : comparaison et claim", v == [-5, "1 nouvelle, 4 disparues depuis l'export précédent", "Prise en cours : claim à 24 %, siège de 229\u202f852 TS.", "Senator + Vanquisher"], v)
    k = pg.evaluate("Object.fromEntries(enVilles.map(v=>[v.x+':'+v.y,[v.sc,v.att.map(a=>a.g+(a.fake?'!':'')).join(' ')]]))")
    verifie("TS réels : le vrai siège ressort, les 3 000 TS sont des fakes", k["255:441"] == [4, "cible"] and k["247:443"] == k["252:447"] == [5, "disp!"], k)
    verifie("siège interne écarté", "120:110" not in k, k); verifie("rapport ancien : à confirmer", "à confirmer" in pg.evaluate("enSource(enVilles.find(v=>v.x===255).att[0])"))
    pg.check("#enMasque"); verifie("masquer les fakes garde le vrai siège", pg.evaluate("enVu(enVilles.find(v=>v.x===255).att).length") == 1 and pg.evaluate("enVu(enVilles.find(v=>v.x===247).att).length") == 0); pg.uncheck("#enMasque")
    pg.evaluate("intel['244_425'].atkDate='2026-01-10 10:00:00';enRenseigne()"); verifie("nouveau rapport : confirmé", pg.evaluate("enSource(enVilles.find(v=>v.x===255).att[0])") == "vu en rapport")
    if len(sys.argv) > 2: pg.screenshot(path=sys.argv[2], full_page=True)
    # les attaques arrivent, l'export vieillit : 2e export de 16:05, une attaque simple à 17:00, trois sièges dont le prochain tic est à 17:00
    vu = lambda: (pg.evaluate("enCharge(enPropre())"), pg.evaluate("[enVilles.length,enP,($('enBody').querySelector('.ae-vieux')||{}).innerText||'',$('enInfo').textContent]"))[1]
    heure("15:30:00"); v = vu(); verifie("export récent, rien d'arrivé : aucun avertissement", v[:3] == [4, 0, ""], v)
    heure("16:10:00"); v = vu(); verifie("attaque arrivée : masquée et comptée, sièges gardés", v[:2] == [4, 1] and "1 attaque déjà arrivée, masquée." in v[2] and pg.evaluate("enVilles.every(v=>v.att.every(a=>a.siege))"), v)
    pg.click("[data-entout]"); v = pg.evaluate("[enTout,enVilles.flatMap(v=>v.att).length]"); verifie("on peut la revoir", v == [True, 5], v); pg.click("[data-entout]")
    heure("19:00:00"); v = vu(); verifie("plus de 2 h : on demande un nouvel export", "d'il y a 3 h" in v[2] and "Exporte de nouveau" in v[2] and v[0] == 4, v)
    heure("23:59:00"); pg.clock.set_fixed_time("2026-01-11T05:00:00Z"); v = vu(); verifie("tout est arrivé : l'ancienne liste ne s'affiche plus", v[:2] == [0, 5] and "les 5 attaques de cette liste sont déjà arrivées" in v[2] and "par un sénateur" not in pg.inner_text("#enBody"), v)
    pg.click("[data-entout]"); verifie("mais reste consultable", pg.evaluate("enVilles.length") == 4 and "par un sénateur" in pg.inner_text("#enBody"), pg.inner_text("#enBody")[:300]); pg.click("[data-entout]"); heure("15:30:00"); vu()
    pg.set_input_files("#enFile", f3); pg.wait_for_timeout(300); verifie("mauvais fichier refusé, données gardées", pg.evaluate("enVilles.length") == 4 and "Import impossible" in pg.inner_text("#toasts"))
    pg.set_input_files("#enFile", f4); pg.wait_for_function("enVilles.length===1"); v = pg.evaluate("[enVilles[0].claim,enVilles[0].att[0].attTs]"); verifie("liste triée : claim lu malgré la flèche", v == [49, 229852], v)
    v = pg.evaluate("t=>enLire(t,'Alliance_Incoming-16510012026.csv',null,null).off", pathlib.Path(f2).read_text(encoding="utf-8")); verifie("décalage retrouvé pendant un siège, sans import précédent", v == -5, v)
    # « Notre alliance » réglé par erreur sur l'alliance qui attaque : la liste s'affiche quand même, avec un avertissement
    pg.once("dialog", lambda d: d.accept())   # fichier plus ancien que la liste affichée : le site demande confirmation
    heure("14:55:00"); pg.evaluate("window.__S['reglages/classements']={notre:{w1:'Ennemis'}}"); pg.set_input_files("#enFile", f1); pg.wait_for_function("document.querySelector('.ae-al') && enDoc.nom.endsWith('155010012026.csv')", timeout=5000)
    v = pg.evaluate("[notreAl(),enDoc.nom,enVilles.length,(document.querySelector('.ae-al')||{}).textContent||'']"); verifie("mauvaise alliance réglée : liste gardée et signalée", v[0] == "Ennemis" and v[1].endswith("155010012026.csv") and v[2] == 5 and "Ennemis" in v[3], v)
    verifie("aucune erreur de page", not errs, errs); b.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
