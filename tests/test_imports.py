"""Attaques entrantes importées plusieurs fois de suite, par deux joueurs : rien ne se perd, rien ne traîne d'une vague à l'autre.
Données inventées ; l'état attendu est tenu à part, sans le code du site. Usage : python tests/test_imports.py [navigateur]"""
import datetime as D, os, pathlib, random, sys, tempfile
from playwright.sync_api import sync_playwright
from fausse_base import Base, navigateur
TETE = '"","Type","Defender","Target","Coordinates","Arrives","Attacker","Alliance","Source","Coordinates","Spotted","Defending TS","Attacking TS","Senator Claim"'
H, J = lambda n: D.timedelta(hours=n), lambda j, h, m=0, s=0: D.datetime(2026, 12, j, h, m, s)   # heures du serveur (UTC − 5) ; Paris = serveur + 6 h
def ligne(exp, cible, dep, joueur, arr, vu, typ="-", ts=0, claim=0):
    assert vu <= exp, "une détection ne peut pas être après l'export"
    h = lambda t: t.strftime("%H:%M:%S") + ("" if t.date() == exp.date() else t.strftime(" %m/%d")); c = lambda p: f"C{p[1]//100}{p[0]//100} ({p[0]}:{p[1]})"
    return f'"","{typ}","AnaJeu","V{cible[0]}","{c(cible)}","{h(arr)}","{joueur}","Ennemis","ville","{c(dep)}","{h(vu)}","1000","{ts}","{claim}"'
def fichier(t, exp, lignes, suffixe="", modifie=None):
    e = exp + H(6); f = pathlib.Path(t, f"Alliance_Incoming-{e.hour}{e.minute}{e:%d%m%Y}{suffixe}.csv"); f.write_text("\n".join([TETE] + lignes), encoding="utf-8"); m = ((modifie or exp) + H(5)).replace(tzinfo=D.timezone.utc).timestamp(); os.utime(f, (m, m)); return str(f)
V = lambda n, x, y: {"name": n, "x": x, "y": y, "castle": True, "units": {}, "troops": []}
S = {"reglages/acces": {"emails": ["bob@exemple.fr"], "chefs": ["ana@exemple.fr"], "maj": "x"}, "reglages/serveur": {"decalage": -5}, "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "email": "ana@exemple.fr"},
     "fiches/bob": {"nom": "Bob", "creeLe": "2026-01-02", "email": "bob@exemple.fr"}, "fiches/ana/villes/v1": V("Alpha", 250, 440), "fiches/ana/villes/v2": V("Beta", 255, 441), "fiches/ana/villes/v3": V("Gamma", 258, 447)}
A, B, C = (250, 440), (255, 441), (258, 447); P1, P2, P3 = (290, 480), (212, 440), (281, 421); rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n     {detail}")); rate.append(nom) if not ok else None
with sync_playwright() as p, tempfile.TemporaryDirectory() as t:
    base, nav = Base(), navigateur(p); base.remplit(S)
    def ouvre(qui):
        pg = base.ouvre(nav, qui, maintenant="2026-12-29T19:37:00Z"); pg.wait_for_function("(allCities.ana||[]).length===3", timeout=20000); pg.evaluate("window.__q=[];window.confirm=m=>{__q.push(m);return !!window.__oui};showView('defense')"); pg.wait_for_timeout(300); return pg
    X, Y = ouvre("ana"), ouvre("bob")
    def heure(d): [q.clock.set_fixed_time((d + H(5)).replace(tzinfo=D.timezone.utc)) for q in (X, Y)]
    def importe(pg, f): pg.set_input_files("#enFile", f); X.wait_for_timeout(750)
    etat = lambda pg: pg.evaluate("Object.fromEntries(enVilles.map(v=>[v.x+':'+v.y,v.att.map(a=>[a.joueur,new Date(a.arr*1000).toISOString().slice(0,16),a.neuf]).sort()]))"); doc = lambda: base.S["reglages/attaquesEntrantes"]
    msg = lambda pg: pg.evaluate("[...document.querySelectorAll('#toasts > *')].at(-1)?.innerText || ''"); carte = lambda k: X.inner_text(f"[data-ensel='{k}']"); menaces = lambda: [v for k, v in base.S.items() if k.startswith("menaces/")]
    imp, e = J(30, 10), J(29, 14, 37); heure(e); z = imp - H(21) - D.timedelta(minutes=33); y = imp - H(20)
    print("— Le même fichier, puis un nouveau"); f1 = fichier(t, e, [ligne(e, A, P1, "Zed", imp, z), ligne(e, B, P2, "Yan", imp, y)]); importe(X, f1); verifie("premier import vu par les deux joueurs", etat(X) == etat(Y) and len(etat(X)) == 2, (etat(X), etat(Y)))
    e = J(29, 16, 30); heure(e); L2 = [ligne(e, A, P1, "Zed", imp, z), ligne(e, A, P1, "Zed", imp + H(2), J(29, 16, 5)), ligne(e, A, P3, "Max", imp, J(29, 14)), ligne(e, B, P2, "Yan", imp, y)]; f2 = fichier(t, e, L2, " (1)"); importe(X, f2)
    r = etat(X); verifie("deux nouvelles, dont la 2e attaque d'un même château", doc()["diff"].startswith("2 nouvelles, 0 disparue") and [x[2] for x in r["250:440"]] == [True, False, True] and "2 nouv." in carte("250_440"), (doc()["diff"], r))
    avant = dict(doc()); importe(X, f2); verifie("même fichier une 2e fois : rien ne change, les « nouvelles » restent marquées", doc() == avant and "déjà affiché" in msg(X) and "2 nouv." in carte("250_440"), msg(X))
    print("— Un vieux fichier après un récent"); importe(Y, f1); q = Y.evaluate("__q"); verifie("le site demande avant de revenir en arrière, et garde la liste récente", len(q) == 1 and "29/12 20:37" in q[0] and "29/12 22:30" in q[0] and doc() == avant, (q, doc()["exp"]))
    Y.evaluate("window.__oui=true"); importe(Y, f1); verifie("si on confirme, l'ancien fichier revient", doc()["exp"].startswith("2026-12-29T19:37")); Y.evaluate("window.__oui=false"); importe(X, f2); verifie("et le récent se remet sans question", doc()["exp"].startswith("2026-12-29T21:30") and X.evaluate("__q.length") == 0)
    e = J(29, 16, 40); heure(e); importe(Y, fichier(t, e, L2)); X.evaluate("[...document.querySelectorAll('#toasts button')].filter(b=>/Annuler/.test(b.innerText)).at(-1)?.click()"); X.wait_for_timeout(600); verifie("« Annuler » n'efface pas l'export arrivé entre-temps d'un autre joueur", doc()["exp"].startswith("2026-12-29T21:40"), doc()["exp"])
    print("— Décisions et menaces"); X.click("[data-ensel='250_440']"); X.click("[data-endec='Ignorer']"); X.wait_for_timeout(500); X.evaluate("(()=>{const b=document.querySelector('[data-enrf]');b.click();b.click();b.click()})()"); X.wait_for_timeout(900); verifie("trois clics rapides : une seule menace", len(menaces()) == 1, menaces())
    e = J(29, 17, 45); heure(e); importe(X, fichier(t, e, L2)); verifie("décision gardée d'un import à l'autre", "Ignorer" in carte("250_440") and "à revoir" not in carte("250_440") and "Voir les renforts" in X.inner_text("[data-enrf]"), carte("250_440"))
    e = J(29, 18, 15); heure(e); importe(X, fichier(t, e, L2 + [ligne(e, A, (240, 470), "Kim", imp - D.timedelta(minutes=10), J(29, 18))])); d = X.inner_text(".ae-det"); verifie("un nouveau château attaque : décision à revoir", "Ignorer, à revoir" in carte("250_440"), carte("250_440"))
    verifie("il arrive avant l'heure de la menace : signalé", "La menace est réglée sur 16:00, mais une attaque arrive avant" in d, d); X.click("[data-enavance]"); X.wait_for_timeout(700); m = menaces()[0]; verifie("menace avancée en un clic", (m["date"], m["heure"], m["impactCle"]) == ("2026-12-30", "09:50:00", "2026-12-30T09:50:00") and "réglée sur" not in X.inner_text(".ae-det") and len(menaces()) == 1, m)
    X.click("[data-endec='Ignorer']"); X.wait_for_timeout(500); verifie("la même décision, confirmée : plus « à revoir »", "Ignorer" in carte("250_440") and "à revoir" not in carte("250_440"), carte("250_440")); X.click("[data-endec='Ignorer']"); X.wait_for_timeout(500); verifie("un clic de plus l'enlève", "Ignorer" not in carte("250_440")); X.click("[data-endec='Ignorer']"); X.wait_for_timeout(500)
    print("— Les vagues tombent"); K = [(A, P1, "Zed", imp, z), (A, P3, "Max", imp, J(29, 14)), (B, P2, "Yan", imp, y), (C, (300 - 1, 447), "Lou", imp + H(3), J(29, 20))]
    e = J(30, 0, 10); heure(e); importe(X, fichier(t, e, [ligne(e, *k) for k in K])); r = etat(X); verifie("après minuit du serveur : mêmes heures d'arrivée", {x[1] for v in r.values() for x in v} == {"2026-12-30T10:00", "2026-12-30T13:00"} and X.evaluate("enDoc.off") == -5, r)
    e = J(30, 10, 6); heure(e); importe(X, fichier(t, e, [ligne(e, *k) for k in K])); r = etat(X); verifie("liste du jeu pas rafraîchie, attaques tombées il y a 6 min : heures justes et masquées", X.evaluate("enDoc.off") == -5 and list(r) == ["258:447"] and X.evaluate("enP") == 3, (X.evaluate("enDoc.off"), r))
    for n, claim in enumerate((11, 24, 37)):
        e = J(30, 10 + n, 20); tic = J(30, 11 + n); heure(e); importe(X, fichier(t, e, [ligne(e, A, P1, "Zed", tic, tic - H(1), "Sieging", 90000, claim), ligne(e, C, (299, 447), "Lou", imp + H(3), J(29, 20))]))
    r = etat(X); verifie("siège importé d'heure en heure : même attaque, claim à jour, rien de « nouveau »", X.evaluate("enVilles[0].claim") == 37 and not any(x[2] for v in r.values() for x in v) and "Claim 37 %" in carte("250_440") and "0 nouvelle" in doc()["diff"], (r, doc()["diff"])); verifie("la menace suit le siège, la décision aussi", "Voir les renforts" in X.inner_text("[data-enrf]") and "Ignorer" in carte("250_440"))
    heure(J(30, 14)); X.evaluate("enCharge(enPropre())"); X.evaluate("(()=>{const b=document.querySelector('[data-entout]');if(b)b.click()})()"); verifie("« Revoir l'ancienne liste » est bien ouvert avant l'import suivant", X.evaluate("enTout") is True); n = J(31, 20)
    print("— Une autre vague, le lendemain"); e = J(31, 3); heure(e); importe(X, fichier(t, e, [ligne(e, A, (299, 470), "Kim", n, n - H(20))])); X.click("[data-ensel='250_440']")
    verifie("l'ancienne décision ne colle plus à la nouvelle vague", "Ignorer" not in carte("250_440"), carte("250_440")); verifie("l'ancienne menace non plus", X.inner_text("[data-enrf]") == "Organiser les renforts" and X.evaluate("enTout") is False); X.click("[data-enrf]"); X.wait_for_timeout(900); verifie("nouvelle menace à la bonne heure", sorted(m["date"] + m["heure"] for m in menaces()) == ["2026-12-3009:50:00", "2026-12-3120:00:00"], menaces())
    e = J(30, 20, 11); heure(J(31, 16)); X.evaluate("window.__oui=true"); importe(X, fichier(t, e, [ligne(e, A, (299, 470), "Kim", J(31, 18), J(30, 20, 5))], modifie=J(31, 15, 30))); X.evaluate("window.__oui=false")
    verifie("nom ambigu (« 211 » : 02:11 ou 21:01) et fichier récupéré 19 h après : la bonne heure", doc()["exp"].startswith("2026-12-31T01:11") and X.evaluate("enDoc.off") == -5, doc()["exp"])
    print("— Soixante imports au hasard, deux joueurs"); random.seed(7); alea, en_vol, ko, dernier = [], [], [], None; e = J(31, 4)
    X.evaluate("window.__n=0;const o=enDessine;enDessine=()=>{__n++;o()}")
    for k in range(60):
        e += D.timedelta(minutes=random.randint(7, 55)); heure(e); en_vol = [a for a in en_vol if a[3] > e and random.random() > .04]
        for _ in range(random.randint(0, 4)):
            ar = (e + H(random.randint(3, 26))).replace(minute=random.choice((0, 0, 0, 30)), second=0); en_vol.append((random.choice((A, B, C)), (random.randint(203, 299), random.randint(405, 499)), "J%d" % random.randint(1, 9), ar, e - D.timedelta(minutes=random.randint(0, 6))))
        if not en_vol: continue
        qui = random.choice((X, Y)); importe(qui, fichier(t, e, [ligne(e, *a) for a in en_vol], random.choice(("", " (1)", "(2)")))); att = {}
        for a in en_vol: att.setdefault(f"{a[0][0]}:{a[0][1]}", []).append([a[2], a[3].strftime("%Y-%m-%dT%H:%M")])
        vus = [{v: sorted(x[:2] for x in l) for v, l in etat(q).items()} for q in (X, Y)]; att = {v: sorted(l) for v, l in att.items()}; neuves = sum(x[2] for l in etat(X).values() for x in l); nv = doc()["diff"].split(" ")[0]
        if vus != [att, att] or X.evaluate("enDoc.off") != -5 or (nv and doc()["vu"] and int(nv) != neuves): ko.append((k, e, att, vus, nv, neuves))
    verifie("chaque import : bonnes villes, bonnes heures, bon nombre de nouvelles, chez les deux joueurs", not ko, ko[:2]); verifie("pas d'emballement : la page ne se redessine que quelques fois par import", X.evaluate("__n") < 60 * 6, X.evaluate("__n")); verifie("une seule liste, sans doublon de carte", X.locator(".ae-card").count() == len(etat(X)) and X.locator("#entr").count() == 1)
    X.reload(); X.wait_for_function("typeof enVilles!=='undefined' && enVilles.length>0", timeout=20000); verifie("page rechargée : même liste", {k: [x[:2] for x in v] for k, v in etat(X).items()} == {k: [x[:2] for x in v] for k, v in etat(Y).items()})
    print("— En même temps, et en grand")
    e += H(1); heure(e); f1, f2 = (fichier(t, e, [ligne(e, c, (230, 430), qui, e + H(5), e)], f" ({qui})") for c, qui in ((A, "Un"), (B, "Deux"))); X.set_input_files("#enFile", f1); Y.set_input_files("#enFile", f2); X.wait_for_timeout(1200)
    verifie("deux imports au même instant : une seule liste, la même chez les deux", etat(X) == etat(Y) and len(etat(X)) == 1, (etat(X), etat(Y)))
    e += H(1); heure(e); gros = [ligne(e, (200 + n % 40, 400 + n % 37), (241 + n % 59, 440 + n % 53), f"J{n % 60}", e + H(4 + n % 15), e - D.timedelta(minutes=n % 50)) for n in range(1500)]; X.evaluate("window.__t=0;const c=enCharge;enCharge=d=>{const t=performance.now();c(d);__t=Math.max(__t,performance.now()-t)}"); X.set_input_files("#enFile", fichier(t, e, gros)); X.wait_for_function("enN === 1500", timeout=20000); X.wait_for_timeout(900)
    poids = sum(len(str(v)) for v in doc().values()); verifie("1 500 attaques : affichées chez les deux, sous la limite de la base (1 Mo)", Y.evaluate("enN") == 1500 and poids < 7e5, (Y.evaluate("enN"), poids)); print(f"     {poids // 1000} Ko, {X.evaluate('Math.round(__t)')} ms à l'affichage")
    print("— Fichiers abîmés"); avant = dict(doc()); f = pathlib.Path(t, "vide.csv"); X.evaluate("showView('defense')")
    for nom, txt in (("vide", ""), ("coupé", TETE), ("autre fichier", "a,b\n1,2"), ("image", "\x89PNG\r\n\x00\x01")): f.write_text(txt, encoding="utf-8"); importe(X, str(f)); verifie(f"{nom} : refusé, la liste reste", doc() == avant and "Import impossible" in msg(X), msg(X))
    verifie("aucune erreur de page", not X.erreurs and not Y.erreurs, (X.erreurs, Y.erreurs)); nav.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
