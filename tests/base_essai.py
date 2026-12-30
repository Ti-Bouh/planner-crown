"""Fausse base commune (aucune donnée réelle) : de quoi remplir toutes les pages du site."""
import datetime as dt
J = dt.date.today(); D = lambda n: (J + dt.timedelta(days=n)).isoformat(); T = lambda n: D(n) + "T09:12:00.000Z"; EP = lambda n: int((dt.datetime.now() + dt.timedelta(days=n)).timestamp())
U = lambda **k: {a: {"home": b, "total": b} for a, b in k.items()}
S = {
 "fiches/ana": {"nom": "Ana", "creeLe": "2026-01-01", "email": "x@y.z"}, "fiches/bob": {"nom": "Bob", "creeLe": "2026-01-02"},
 "fiches/cid": {"nom": "Cid", "creeLe": "2026-01-03", "membre": True}, "fiches/dan": {"nom": "Dan", "creeLe": "2026-01-03", "membre": True},
 "fiches/ana/villes/v1": {"x": 431, "y": 306, "name": "Alpha", "castle": "oui", "wall": 8, "units": U(Vanquisher=90000), "maj": T(-1)},
 "fiches/ana/villes/v2": {"x": "", "y": "", "cont": 34, "name": "Beta", "castle": "oui", "units": U(Druid=50000)},
 "fiches/ana/villes/v3": {"x": 422, "y": 338, "name": "Gamma", "units": U(Horseman=40000, Ranger=30000), "maj": T(-12)},
 "fiches/ana/villes/v4": {"x": 250, "y": 440, "name": "Delta", "units": U(Triari=60000, Priestess=9000), "maj": T(-1)},
 "fiches/ana/villes/v5": {"x": 415, "y": 320, "name": "Eps", "units": {}},
 "fiches/bob/villes/v9": {"x": 425, "y": 339, "name": "Zeta", "castle": "oui", "units": U(Ram=20000, Scorpion=9000, Senator=2), "maj": T(-1)},
 "fiches/bob/villes/v8": {"x": 262, "y": 447, "name": "Eta", "units": U(Praetor=30000), "maj": T(-9)},
 "fiches/cid/villes/c1": {"x": 440, "y": 310, "name": "Theta", "castle": "oui", "units": U(Sorcerer=70000), "maj": T(-9)}, "fiches/cid/villes/c2": {"x": "", "y": "", "name": "Iota", "castle": "oui", "units": U(Vanquisher=70000)},
 "reglages/classements": {"notre": {"w43": "Shadow Force"}}, "reglages/serveur": {"decalage": -5}, "reglages/annonce": {"texte": "Rdv 20h", "par": "Ana", "t": 1766000000000},
 "reglages/suivi": {"liste": {"Diego": {"col": "surv", "note": "x"}}}, "reglages/acces": {"emails": ["a@b.c"]},
 "carte/autres_C34": {"list": [{"x": 443, "y": 334, "name": "Diego", "ville": "34-356", "al": "SP", "src": "releve", "vu": D(-3) + " 21:24:39", "type": "chateau"}, {"x": 433, "y": 304, "name": "Zed", "ville": "zz", "al": "", "src": "releve"}, {"x": 436, "y": 314, "name": "Cid", "ville": "yy", "al": "Shadow Force", "src": "releve"}]},
 "operations/o": {"nom": "op 99", "conts": [34], "date": D(1), "creeLe": T(-2)},
 "operations/o/cibles/a": {"joueur": "white", "x": 443, "y": 315, "ordre": 0, "defense": "Ranger", "note": "z"}, "operations/o/cibles/b": {"joueur": "diego", "x": 443, "y": 334, "ordre": 1}, "operations/o/cibles/c": {"joueur": "", "x": 439, "y": 341, "ordre": 2},
 "operations/o/vagues/w1": {"type": "siege", "heure": "10:00:00", "unite": "Ram", "ordre": 0, "prio": True}, "operations/o/vagues/w2": {"type": "assaut", "heure": "15:00", "unite": "Vanquisher", "ordre": 1, "sen": True}, "operations/o/vagues/w3": {"type": "cata", "heure": "16:00", "unite": "", "ordre": 2},
 "operations/o/journal/j1": {"t": 1766000000000, "par": "Ana", "txt": "a mis Bob (Zeta) sur white · vague 10:00 en fake", "undo": []},
 "menaces/m1": {"fiche": "ana", "villeId": "v4", "date": D(1), "heure": "20:00:00", "type": "terre", "attaque": "40k zerk", "tsVoulu": 200000, "compo": {"Vanquisher": 40000}, "statut": "ouverte", "creeLe": T(0), "note": "n"},
 "menaces/m2": {"fiche": "", "nom": "Zoe", "x": 440, "y": 330, "date": D(2), "heure": "20:00:00", "type": "mer", "attaque": "", "compo": {}, "tsVoulu": 0, "statut": "ouverte", "creeLe": T(0)},
 "renforts/r1": {"menaceId": "m1", "fiche": "bob", "villeId": "v8", "unite": "Praetor", "nombre": 9000, "heure": "", "statut": "prevu", "maj": T(0)}, "renforts/r2": {"menaceId": "m1", "fiche": "ana", "villeId": "v3", "unite": "Ranger", "nombre": 9000, "heure": "", "statut": "envoye", "maj": T(0)},
 "barons/b1": {"x": 445, "y": 345, "fiche": "ana", "date": D(1), "heure": "10:00", "note": "", "statut": "envoye", "creeLe": T(-1)}, "barons/b2": {"x": 446, "y": 345, "fiche": "bob", "date": D(-1), "heure": "10:00", "note": "", "statut": "reussi", "creeLe": T(-1)},
 "suggestions/s1": {"texte": "Un truc", "fiche": "ana", "statut": "afaire", "creeLe": T(-1)}, "plans/p1": {"nom": "Plan A", "texte": "[ShareString.1.3];" + "B" * 40, "fiche": "ana", "note": "", "creeLe": T(-1)},
 "troupesC33/t1": {"nom": "Eve", "troupes": {"Vanquisher": 90000, "Ranger": 1000}, "note": "x", "maj": T(-1), "creeLe": T(-1)},
 "renseignements/443_334": {"x": 443, "y": 334, "player": "Diego", "alliance": "SP", "city": "34-356", "castle": True, "def": ["Ranger", "Triari"], "atk": ["Vanquisher", "Senator"], "vu": T(-2), "note": "abc", "sen": True},
 "renseignements/438_330": {"x": 438, "y": 330, "player": "Zed", "alliance": "", "city": "Zz", "def": [], "atk": ["Scout"], "vu": T(-9)},
}
def aff(c, w, f, v, n="", **k): S[f"operations/o/affectations/{c}__{w}{n}"] = {"cibleId": c, "vagueId": w, "fiche": f, "villeId": v, "statut": "prevu", "heure": "", "fake": False, "note": "", **k}
aff("a", "w1", "bob", "v9", sen=True, note="here"); aff("b", "w1", "bob", "v9", fake=True); aff("a", "w2", "ana", "v1"); aff("b", "w2", "ana", "v2", fake=True)
aff("a", "w2", "cid", "c1", "__2", statut="envoye"); aff("a", "w2", "ana", "v3", "__3"); aff("c", "w2", "ana", "v1", heure="16:30:00", fake=True); aff("c", "w1", "ana", "v3", statut="annule")
for n, al, sc in (("Diego", "SP", "p"), ("Cid", "Shadow Force", "p"), ("Fay", "Shadow Force", "p"), ("SP", "SP", "a"), ("Shadow Force", "Shadow Force", "a")):
    for c in ("34", "all"):
        S[f"classements/{n}_{c}_{sc}"] = {"w": 43, "c": c, "sc": sc, "n": n, "al": al, "maj": EP(0), "s": {k: {str(EP(-8)): 100000 * i, str(EP(-1.2)): 120000 * i, str(EP(0)): 150000 * i} for i, k in enumerate(("score", "off", "def", "mil", "kills", "orep", "members"), 1)}}
def export_attaques():
    """un export « Alliance Incoming » de maintenant : sénateur, siège, flotte, fakes et un claim en cours ; (nom du fichier, texte)"""
    import math
    m = dt.datetime.now(); base = m.hour * 3600 + m.minute * 60; arr = min(base + 7200, 86000)
    hms = lambda s: f"{s//3600:02}:{s%3600//60:02}:{s%60:02}"; c = lambda p: f"C{p[1]//100}{p[0]//100} ({p[0]}:{p[1]})"
    def l(cible, dep, j, b, bonus, mer=0, typ="-", ts=0, claim=0):
        v = arr - round((math.dist(cible, dep) * b / (1 + bonus / 100) + mer) * 60); w = hms(v) if v >= 0 else hms(v + 86400) + (dt.datetime.now() - dt.timedelta(days=1)).strftime(" %m/%d")
        return f'"","{typ}","AnaJeu","V{cible[0]}","{c(cible)}","{hms(arr)}","{j}","Ennemis","ville","{c(dep)}","{w}","1000","{ts}","{claim}"'
    A, B, C, D_, E = (250, 440), (255, 441), (258, 445), (252, 447), (247, 443)
    L = [l(A, (230, 430), "Zed", 40, 72), l(A, (232, 420), "Yan", 20, 61), l(B, (235, 431), "Zed", 30, 66), l(C, (240, 260), "Max", 5, 32, 60), *[l(p, (244, 425), "Wil", 10, 46) for p in (B, D_, E)], l(D_, (250, 451), "Zed", 8, 3), l(E, (231, 430), "Zed", 40, 72, typ="Sieging", ts=229852, claim=24)]
    return m.strftime("Alliance_Incoming-%H%M%S%d%m%Y.csv"), "\n".join(['"","Type","Defender","Target","Coordinates","Arrives","Attacker","Alliance","Source","Coordinates","Spotted","Defending TS","Attacking TS","Senator Claim"'] + L)
