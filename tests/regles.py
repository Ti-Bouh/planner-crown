"""Lecteur minimal de firestore.rules, limité à ce que ce fichier utilise, pour essayer les droits sans Firebase.
Ce n'est pas l'interprète officiel : la syntaxe est contrôlée par Firebase au moment de publier."""
import pathlib, re

def du_site(*chefs):
    """les règles de firestore.rules, avec ces joueurs inventés comme responsables"""
    return Regles((pathlib.Path(__file__).resolve().parent.parent / "firestore.rules").read_text("utf-8"), [f"{c}@exemple.fr" for c in chefs])

class Objet(dict):
    __getattr__ = dict.__getitem__

class Regles:
    def __init__(self, texte, responsables):
        texte = re.sub(r"//[^\n]*", "", texte)
        liste = "[" + ", ".join(f"'{m}'" for m in responsables) + "]"
        texte, n = re.subn(r"\['responsable-1@gmail\.com', 'responsable-2@gmail\.com'\]", liste, texte); assert n == 1, "liste des responsables introuvable"
        self.fonctions, self.regles = {}, []
        self._bloc(texte[texte.index("match /databases"):], ())
        assert self.fonctions and self.regles
    @staticmethod
    def _py(e):
        e = re.sub(r"/databases/\$\(database\)/documents/([\w/]+)", r"'\1'", e.strip())
        for a, b in ((r"&&", " and "), (r"\|\|", " or "), (r"!(?!=)", " not "), (r"\bnull\b", "None"), (r"\btrue\b", "True"), (r"\bfalse\b", "False")): e = re.sub(a, b, e)
        return " ".join(e.split())
    def _bloc(self, t, chemin):
        i = 0
        while i < len(t):
            m = re.compile(r"\s*(?:match\s+(\S+)\s*\{|function\s+(\w+)\(([^)]*)\)\s*\{\s*return\s+(.*?);\s*\}|allow\s+([\w, ]+):\s*if\s+(.*?);|\})", re.S).match(t, i)
            if not m: assert not t[i:].strip(" \n}"), "règle non comprise : " + t[i:i + 80]; return
            if m[1]:
                p, j = 1, m.end()
                while p: p += {"{": 1, "}": -1}.get(t[j], 0); j += 1
                self._bloc(t[m.end():j - 1], chemin + tuple(m[1].strip("/").split("/"))); i = j; continue
            if m[2]: self.fonctions[m[2]] = ([a.strip() for a in m[3].split(",") if a.strip()], self._py(m[4]))
            elif m[5]: self.regles.append((chemin[3:], {x.strip() for x in m[5].split(",")}, self._py(m[6])))
            i = m.end()
    @staticmethod
    def _lie(motif, segs):
        v = {}
        for k, s in enumerate(motif):
            if s.endswith("=**}"): v[s[1:-4]] = "/".join(segs[k:]); return v
            if k >= len(segs): return None
            if s.startswith("{"): v[s[1:-1]] = segs[k]
            elif s != segs[k]: return None
        return v if len(motif) == len(segs) else None
    def permis(self, S, mail, action, chemin, verifie=True, donnees=None):
        """action : read, create, update ou delete ; mail None : pas connecté ; donnees : le document tel qu'il sera après l'écriture"""
        def lit(p):
            if p not in S: raise KeyError(p)
            return Objet(data=S[p])
        ctx = {"request": Objet(auth=None if mail is None else Objet(token=Objet(email=mail, email_verified=verifie)), resource=Objet(data=Objet(donnees or {})), time={"§maintenant": 1}), "get": lit}
        for nom, (args, corps) in self.fonctions.items():
            ctx[nom] = lambda *a, _n=args, _c=corps: eval(_c, {**ctx, **dict(zip(_n, a))})
        genre = {"read": {"read"}, "create": {"write", "create"}, "update": {"write", "update"}, "delete": {"write", "delete"}}[action]
        for motif, ops, corps in self.regles:
            v = self._lie(motif, chemin.split("/"))
            if v is None or not ops & genre: continue
            try:
                if eval(corps, {**ctx, **v}): return True
            except (KeyError, AttributeError): pass   # une erreur refuse, comme chez Firebase
        return False
