"""Export d'une opé d'essai (fausse base, aucune donnée réelle) avec les cas pièges, puis contrôle :
1. le texte attendu, écrit à la main ci-dessous, est bien celui du site ; 2. le contrôle le déclare conforme ;
3. le contrôle détecte chaque type d'erreur, anciens bugs compris ; 4. un écart bloque vraiment la copie."""
import json, pathlib, sys
from playwright.sync_api import sync_playwright
RACINE = pathlib.Path(__file__).resolve().parent.parent
S = {
 "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "membre": True}, "fiches/bob": {"nom": "Bob", "creeLe": "2026-01-02", "membre": True},
 "fiches/ana/villes/v1": {"x": 431, "y": 306, "name": "Alpha", "units": {"Vanquisher": {"home": 9, "total": 9}}},
 "fiches/ana/villes/v2": {"x": "", "y": "", "cont": 34, "name": "chateau", "units": {"Druid": {"home": 9, "total": 9}}},
 "fiches/ana/villes/v3": {"x": 422, "y": 338, "name": "34", "units": {"Horseman": {"home": 9, "total": 9}}},
 "fiches/bob/villes/v9": {"x": 422, "y": 338, "name": "34", "units": {"Horseman": {"home": 9, "total": 9}}},
 "reglages/classements": {"notre": {"w43": "Shadow Force"}},
 "carte/autres_C34": {"list": [{"x": 443, "y": 334, "name": "Diego013", "ville": "34-356", "al": "", "src": "releve", "vu": "2026-12-17 21:24:39"}]},
 "operations/o": {"nom": "opé 99", "conts": [34], "date": "2026-12-21", "creeLe": "2026-12-06"},
 "operations/o/cibles/a": {"joueur": "white", "x": 443, "y": 315, "ordre": 0}, "operations/o/cibles/b": {"joueur": "diego", "x": 443, "y": 334, "ordre": 1},
 "operations/o/cibles/c": {"joueur": "", "x": 439, "y": 341, "ordre": 2},
 "operations/o/vagues/w1": {"type": "siege", "heure": "10:00:00", "unite": "", "ordre": 0}, "operations/o/vagues/w2": {"type": "assaut", "heure": "15:00", "unite": "", "ordre": 1},
}
def aff(c, w, v, n="", **k): S[f"operations/o/affectations/{c}__{w}{n}"] = {"cibleId": c, "vagueId": w, "fiche": "ana", "villeId": v, "statut": "prevu", "heure": "", "fake": False, "note": "", **k}
aff("a", "w1", "v1", sen=True, note="this one is siege")          # sénateur derrière un vrai siège, avec note
aff("b", "w1", "v1", sen=True, fake=True)                          # sénateur derrière un fake
aff("a", "w2", "v2"); aff("b", "w2", "v2", fake=True)              # château sans coordonnées
aff("a", "w2", "v3", "__2"); aff("b", "w2", "v3", "__2", fake=True)
aff("c", "w2", "v3", heure="16:30:00", fake=True)                  # heure propre à l'envoi, cible sans pseudo
aff("c", "w1", "v3", statut="annule")                              # annulé : ne doit pas sortir
ATTENDU = """Op 99 - Ana
Arrival date: 21 Dec 2026
9 attacks from 3 castles: 4 REAL, 5 fakes

[1/3] FROM 431:306 (Alpha)
Arrival 10:00:00 - SIEGE
  REAL: <coords>443:315</coords> (white)
  Fake: <coords>443:334</coords> (diego)
  Note for 443:315: this one is siege
  Sharestring:
{"x":["443","443"],"y":["315","334"],"type":["1","0"],"time":["10","00","00","12/21/2026"]}
Arrival 10:00:01 - SIEGE + SENATOR
  REAL: <coords>443:315</coords> (white)
  Fake: <coords>443:334</coords> (diego)
  Sharestring:
{"x":["443","443"],"y":["315","334"],"type":["1","0"],"time":["10","00","01","12/21/2026"]}

[2/3] FROM castle without coordinates (Druid)
Arrival 15:00:00 - ASSAULT
  REAL: <coords>443:315</coords> (white)
  Fake: <coords>443:334</coords> (diego)
  Sharestring:
{"x":["443","443"],"y":["315","334"],"type":["1","0"],"time":["15","00","00","12/21/2026"]}

[3/3] FROM 422:338 (34)
Arrival 15:00:00 - ASSAULT
  REAL: <coords>443:315</coords> (white)
  Fake: <coords>443:334</coords> (diego)
  Sharestring:
{"x":["443","443"],"y":["315","334"],"type":["1","0"],"time":["15","00","00","12/21/2026"]}
Arrival 16:30:00 - ASSAULT
  Fake: <coords>439:341</coords>
  Sharestring:
{"x":["439"],"y":["341"],"type":["0"],"time":["16","30","00","12/21/2026"]}
"""
SEN = "Arrival 10:00:01 - SIEGE + SENATOR\n  REAL: <coords>443:315</coords> (white)\n"
FAUTES = {  # nom : (avant, après)
 "pseudo de la carte au lieu du planner": ("(diego)", "(34-356)"),
 "sénateur REAL derrière un fake": (SEN + "  Fake: <coords>443:334</coords> (diego)", "Arrival 10:00:01 - SIEGE + SENATOR\n  REAL: <coords>443:315</coords> (white), <coords>443:334</coords> (diego)"),
 "siège écrit assaut": ("10:00:00 - SIEGE", "10:00:00 - ASSAULT"), "mauvaise heure": ("Arrival 16:30:00", "Arrival 15:30:00"),
 "mauvaises coordonnées": ("<coords>439:341</coords>", "<coords>439:342</coords>"), "mauvais château": ("FROM 431:306", "FROM 431:307"),
 "cible oubliée": ("  Fake: <coords>439:341</coords>\n", ""), "note oubliée": ("  Note for 443:315: this one is siege\n", ""),
 "sharestring real au lieu de fake": ('"type":["0"]', '"type":["1"]'), "sharestring à la mauvaise date": ("12/21/2026", "12/20/2026"),
 "sharestring absent": ('  Sharestring:\n{"x":["439"],"y":["341"],"type":["0"],"time":["16","30","00","12/21/2026"]}\n', ""), "total faux": ("4 REAL, 5 fakes", "5 REAL, 4 fakes"),
}
MOCK = "(()=>{const S=" + json.dumps(S, ensure_ascii=False) + """;const L=[];const cl=v=>JSON.parse(JSON.stringify(v));
const sd=p=>({id:p.split('/').pop(),exists:p in S,data:()=>S[p]&&cl(S[p])});const sc=p=>{const docs=Object.keys(S).filter(k=>k.startsWith(p+'/')&&k.split('/').length===p.split('/').length+1).map(sd);return{docs,size:docs.length,forEach:f=>docs.forEach(f)}};
const fire=()=>L.forEach(f=>setTimeout(f,0));const on=g=>{L.push(g);setTimeout(g,0);return()=>{}};window.__ecrit=[];
const doc=p=>({id:p.split('/').pop(),path:p,get:async()=>sd(p),set:async v=>{__ecrit.push(p);S[p]=v;fire()},update:async v=>{__ecrit.push(p);Object.assign(S[p]||(S[p]={}),v);fire()},delete:async()=>{__ecrit.push(p);delete S[p];fire()},onSnapshot:f=>on(()=>f(sd(p)))});
const col=p=>({orderBy(){return this},where(){return this},limit(){return this},get:async()=>sc(p),add:async v=>{const i='n'+Math.random();S[p+'/'+i]=v;fire();return doc(p+'/'+i)},onSnapshot:f=>on(()=>f(sc(p)))});
window.__S=S;window.claude={use:async k=>k==='db'?{doc,collection:col,email:'x@y.z'}:null};})();"""
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n{detail}")); rate.append(nom) if not ok else None
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1300, "height": 900}); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.route("**/*", lambda r: r.fulfill(body=MOCK, content_type="text/javascript; charset=utf-8") if "firebase-shim" in r.request.url else r.continue_() if r.request.url.startswith("file") else r.abort())
    pg.goto((RACINE / "index.html").as_uri()); pg.wait_for_function("opCibles.length===3 && Object.keys(opAff).length===8 && (allCities.ana||[]).length===3", timeout=20000)
    pg.evaluate("showView('attaques');intel['443_334']={x:443,y:334,player:'Diego013',city:'34-356',def:[],atk:[]};$('env-fiche').value='ana';renderEnvois()"); pg.wait_for_timeout(800)
    t = pg.evaluate("msgText('ana')"); verifie("texte identique au texte attendu", t == ATTENDU, t)
    c = pg.evaluate("msgControle('ana')"); verifie("contrôle : conforme, 9/9", c == {"attendus": 9, "justes": 9, "ecarts": []}, c)
    verifie("« conformes » affiché", "9/9 envois conformes" in pg.inner_text("#envCtl"), pg.inner_text("#envCtl"))
    al = pg.evaluate("planAlertes('ana')"); verifie("alertes du plan", len(al) == 2 and any("sans coordonnées" in a for a in al) and any("422:338" in a and "Bob" in a for a in al), al)
    for nom, (av, ap) in FAUTES.items():
        assert av in ATTENDU, nom
        e = pg.evaluate("t=>msgControle('ana',t).ecarts", ATTENDU.replace(av, ap)); verifie("détecte : " + nom, len(e) > 0, e)
    pg.evaluate("window.__dl=[];msgDownload=(n,t)=>__dl.push(t);0"); pg.click("#env-msg"); verifie("texte juste : téléchargé", pg.evaluate("__dl.length") == 1)
    pg.evaluate("window.__vrai=msgText;msgText=f=>__vrai(f).replaceAll('(diego)','(34-356)');renderEnvois()"); pg.click("#env-msg"); pg.click("#env-copy"); pg.click("#env-msgall"); pg.wait_for_timeout(300)
    verifie("texte faux : rien ne sort", pg.evaluate("__dl.length") == 1 and "Copie bloquée" in pg.inner_text("#envCtl") and pg.input_value("#msgText").startswith("Message bloqué"), pg.inner_text("#envCtl"))
    if len(sys.argv) > 1: pg.evaluate("msgText=__vrai;renderEnvois();$('envCtl').scrollIntoView({block:'center'})"); pg.screenshot(path=sys.argv[1]+"-ok.png"); pg.evaluate("msgText=f=>__vrai(f).replaceAll('(diego)','(34-356)');renderEnvois();$('envCtl').scrollIntoView({block:'center'})"); pg.screenshot(path=sys.argv[1]+"-ko.png")
    ec = pg.evaluate("__ecrit"); verifie("aucun envoi, cible ni vague modifié", not any("/affectations/" in x or "/cibles/" in x or "/vagues/" in x or "/villes/" in x for x in ec), ec); verifie("aucune erreur de page", not errs, errs); b.close()
print("écritures :", ec)
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
