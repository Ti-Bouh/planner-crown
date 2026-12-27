"""Fausse base partagée par plusieurs navigateurs, pour essayer le site avec sa vraie couche d'accès (src/firebase-shim.js).
Aucune donnée réelle. Les règles de Firestore sont reproduites ici et dans tests/faux-firebase/.
S : les documents, sans leur champ « _maj » (rangé dans maj) ni les traces de suppression (rangées dans traces)."""
import copy, json, pathlib, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse
RACINE = pathlib.Path(__file__).resolve().parent.parent
LEGER = re.compile((RACINE / "src/firebase-shim.js").read_text("utf-8").split("const LEGER = /^", 1)[1].split("$/;", 1)[0].replace("\\/", "/"))
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css", ".webp": "image/webp"}

class Base:
    def __init__(self):
        self.verrou = threading.Lock(); self.regles = None; self.remplit({})   # regles : tests/regles.py, ou None pour tout laisser passer
        base = self
        class H(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def rep(self, corps, code=200, mime="application/json"):
                corps = corps if isinstance(corps, bytes) else json.dumps(corps, ensure_ascii=False).encode()
                self.send_response(code); self.send_header("content-type", mime); self.send_header("cache-control", "no-store"); self.send_header("content-length", str(len(corps))); self.end_headers()
                try: self.wfile.write(corps)
                except OSError: pass
            def do_GET(self):
                u = urlparse(self.path)
                if u.path == "/fs/depuis":
                    n = int(parse_qs(u.query)["n"][0])
                    with base.verrou: return self.rep({"n": len(base.ev), "ev": [[p, base.doc(p)] for p in dict.fromkeys(base.ev[n:])]})
                if u.path.startswith("/v1/"): return self.rep({"error": {"code": base.rest}}, base.rest)   # l'essai direct que fait le site quand la base ne répond plus
                f = RACINE / ("index.html" if u.path == "/" else unquote(u.path).lstrip("/"))
                return self.rep(f.read_bytes(), mime=MIME.get(f.suffix, "application/octet-stream")) if f.is_file() else self.rep(b"", 404)
            def do_POST(self):
                u = urlparse(self.path); mail = parse_qs(u.query).get("mail", [None])[0]; j = json.loads(self.rfile.read(int(self.headers["content-length"])))
                with base.verrou:
                    if u.path == "/fs/ecris": return self.rep(base.ecris(j, mail))
                    ok = base.permis(mail, "read", j["path"] + ("" if j.get("doc") else "/x"))
                    if u.path == "/fs/droit": return self.rep({"ok": ok})
                    if not ok: return self.rep({"err": "permission-denied"})
                    if base.rest == 429 or (base.quota and (j.get("rest") or u.path == "/fs/combien")): return self.rep({"err": "resource-exhausted"})
                    l = base.cherche(j); return self.rep({"docs": len(l) if u.path == "/fs/combien" else [[p, base.doc(p)] for p in l], "n": len(base.ev), "v": base.v.get(j["path"], 0)})
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H); self.srv.daemon_threads = True; self.url = f"http://localhost:{self.srv.server_port}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
    def remplit(self, S):
        self.S = copy.deepcopy(S); self.v = {p: 1 for p in S}; self.ev = []; self.maj = {}; self.traces = {}; self.rest = 200; self.quota = False; self.der = 0   # rest 429 : plus rien ne répond ; quota : comme la vraie base une fois le quota de lectures dépassé, transactions et comptes refusés, écoutes et écritures servies
    def heure(self):
        self.der = max(self.der + 1000, time.time_ns() // 1000 * 1000); return {"§t": [self.der // 10**9, self.der % 10**9]}
    def doc(self, p):
        """le document comme Firestore le rend, avec son _maj"""
        d = self.traces.get(p) if p.startswith("supprimes/") else self.S.get(p); return None if d is None else {**d, **({"_maj": self.maj[p]} if p in self.maj else {})}
    def cherche(self, q):
        if q.get("doc"): return [q["path"]] if self.doc(q["path"]) is not None else []
        rang = lambda v: v["§t"][0] + v["§t"][1] / 1e9 if isinstance(v, dict) and "§t" in v else v; l = []
        for p in [*self.S, *self.traces]:
            if p.rsplit("/", 1)[0] != q["path"]: continue
            d = self.doc(p)
            if q.get("filtre"):
                f, op, v = q["filtre"]; x = p.rsplit("/", 1)[1] if f == "__name__" else d.get(f)
                if x is None or not (rang(x) > rang(v) if op == ">" else rang(x) >= rang(v) if op == ">=" else rang(x) < rang(v) if op == "<" else x == v): continue
            if q.get("tri") and q["tri"] not in d: continue
            l.append(p)
        l.sort(key=lambda p: rang(self.doc(p)[q["tri"]]) if q.get("tri") else p, reverse=q.get("sens") == "desc"); return l[:q["max"]] if q.get("max") else l
    def permis(self, mail, action, p, donnees=None):
        return not self.regles or mail == "*" or self.regles.permis(self.S, mail, action, p, donnees=donnees)
    def comme_la_page(self, ops):
        """le test joue un autre joueur : mêmes dates et mêmes traces que src/firebase-shim.js"""
        date, leger = {"§maintenant": 1}, lambda p: LEGER.fullmatch(p.rsplit("/", 1)[0]); l = []
        for o in ops:
            if o["op"] == "set" and leger(o["p"]): o = {**o, "d": {**o["d"], "_maj": date}}
            elif o["op"] == "update" and leger(o["p"]): o = {**o, "champs": [*o["champs"], [["_maj"], date]]}
            l.append(o)
        otes = [o["p"] for o in ops if o["op"] == "delete" and leger(o["p"])]
        return l + ([{"op": "set", "p": f"supprimes/test{len(self.ev)}", "d": {"l": otes, "_maj": date}}] if otes else [])
    def ecris(self, ops, mail="*"):
        """un lot est écrit en entier ou pas du tout ; {lus} : versions lues par une transaction ; mail « * » : le test lui-même, sans règles"""
        neuf, touches = {}, []; ops = self.comme_la_page(ops) if mail == "*" else ops
        def fusion(a, b):
            for k, x in b.items(): a[k] = fusion(a[k], x) if isinstance(x, dict) and x and isinstance(a.get(k), dict) else x
            return a
        for o in ops:
            if "lus" in o:
                if any(self.v.get(p, 0) != v for p, v in o["lus"].items()): return {"err": "aborted"}
                continue
            p = o["p"]; d = neuf[p] if p in neuf else copy.deepcopy(self.doc(p))
            if o["op"] == "set": d = fusion(d, o["d"]) if o.get("merge") and d is not None else o["d"]
            elif o["op"] == "delete": d = None
            else:
                if d is None: return {"err": "not-found"}
                for seg, x in o["champs"]:
                    t = d
                    for s in seg[:-1]: t[s] = t[s] if isinstance(t.get(s), dict) else {}; t = t[s]
                    t[seg[-1]] = x
            if not self.permis(mail, "delete" if d is None else "update" if p in self.S else "create", p, d): return {"err": "permission-denied"}
            neuf[p] = d; touches.append(p)
        t = self.heure()
        for p in dict.fromkeys(touches):
            self.v[p] = self.v.get(p, 0) + 1; self.ev.append(p); ou = self.traces if p.startswith("supprimes/") else self.S; self.maj.pop(p, None)
            if neuf[p] is None: ou.pop(p, None); continue
            m = neuf[p].pop("_maj", None); ou[p] = neuf[p]
            if m is not None: self.maj[p] = t if "§maintenant" in m else m
        return {"docs": [[p, self.doc(p)] for p in dict.fromkeys(touches)]}
    def ouvre(self, nav, moi, fuseau="Europe/Paris", maintenant=None, page="index.html"):
        """un joueur : son navigateur, son fuseau et, au besoin, une heure figée"""
        c = nav.new_context(viewport={"width": 1500, "height": 950}, timezone_id=fuseau, locale="fr-FR"); pg = c.new_page(); pg.erreurs = []
        c.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.url) else r.abort())
        pg.on("pageerror", lambda e: pg.erreurs.append(str(e)))
        c.add_init_script(f"window.__FB_BASE__=location.origin+'/tests/faux-firebase';window.__FB_REST__=location.origin;window.__MAIL__='{moi}@exemple.fr';try{{localStorage.setItem('moi','{moi}');localStorage.setItem('accueilVu','1');}}catch{{}}")
        if maintenant: pg.clock.set_fixed_time(maintenant)
        pg.goto(f"{self.url}/{page}"); return pg

def navigateur(p):
    """Chromium de Playwright, ou le navigateur donné en argument"""
    return p.chromium.launch(**({"executable_path": sys.argv[1], "args": ["--no-sandbox"]} if len(sys.argv) > 1 else {}))
