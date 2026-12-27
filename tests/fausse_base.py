"""Fausse base partagée par plusieurs navigateurs, pour essayer le site avec sa vraie couche d'accès (src/firebase-shim.js).
Aucune donnée réelle. Les règles d'écriture de Firestore sont reproduites ici et dans tests/faux-firebase/."""
import copy, json, pathlib, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse
RACINE = pathlib.Path(__file__).resolve().parent.parent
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
                u = urlparse(self.path); q = parse_qs(u.query); mail = q.get("mail", [None])[0]
                with base.verrou:
                    if u.path == "/fs/tout": return self.rep({"S": base.S, "n": len(base.ev), "regles": bool(base.regles)})
                    if u.path == "/fs/droit": return self.rep({"ok": base.permis(mail, "read", q["p"][0])})
                    if u.path == "/fs/depuis": n = int(q["n"][0]); return self.rep({"n": len(base.ev), "ev": [[p, base.S.get(p)] for p in dict.fromkeys(base.ev[n:])]})
                    if u.path == "/fs/col": c = q["p"][0]; return self.rep({"docs": [[p, base.S[p]] for p in base.S if p.rsplit("/", 1)[0] == c]} if base.permis(mail, "read", c + "/x") else {"err": "permission-denied"})
                    if u.path == "/fs/doc": p = q["p"][0]; return self.rep({"v": base.v.get(p, 0), "d": base.S.get(p)} if base.permis(mail, "read", p) else {"err": "permission-denied"})
                f = RACINE / ("index.html" if u.path == "/" else unquote(u.path).lstrip("/"))
                return self.rep(f.read_bytes(), mime=MIME.get(f.suffix, "application/octet-stream")) if f.is_file() else self.rep(b"", 404)
            def do_POST(self):
                ops = json.loads(self.rfile.read(int(self.headers["content-length"])))
                with base.verrou: self.rep(base.ecris(ops, parse_qs(urlparse(self.path).query).get("mail", [None])[0]))
        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), H); self.srv.daemon_threads = True; self.url = f"http://localhost:{self.srv.server_port}"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
    def remplit(self, S):
        self.S = copy.deepcopy(S); self.v = {p: 1 for p in S}; self.ev = []
    def permis(self, mail, action, p):
        return not self.regles or mail == "*" or self.regles.permis(self.S, mail, action, p)
    def ecris(self, ops, mail="*"):
        """un lot est écrit en entier ou pas du tout ; {lus} : versions lues par une transaction ; mail « * » : le test lui-même, sans règles"""
        neuf, touches = {}, []
        for o in ops:
            if "lus" not in o and not self.permis(mail, "delete" if o["op"] == "delete" else "update" if o["p"] in self.S else "create", o["p"]): return {"err": "permission-denied"}
        def fusion(a, b):
            for k, x in b.items(): a[k] = fusion(a[k], x) if isinstance(x, dict) and x and isinstance(a.get(k), dict) else x
            return a
        for o in ops:
            if "lus" in o:
                if any(self.v.get(p, 0) != v for p, v in o["lus"].items()): return {"err": "aborted"}
                continue
            p = o["p"]; d = neuf[p] if p in neuf else copy.deepcopy(self.S.get(p))
            if o["op"] == "set": d = fusion(d, o["d"]) if o.get("merge") and d is not None else o["d"]
            elif o["op"] == "delete": d = None
            else:
                if d is None: return {"err": "not-found"}
                for seg, x in o["champs"]:
                    t = d
                    for s in seg[:-1]: t[s] = t[s] if isinstance(t.get(s), dict) else {}; t = t[s]
                    t[seg[-1]] = x
            neuf[p] = d; touches.append(p)
        for p in dict.fromkeys(touches):
            self.v[p] = self.v.get(p, 0) + 1; self.ev.append(p)
            if neuf[p] is None: self.S.pop(p, None)
            else: self.S[p] = neuf[p]
        return {"docs": [[p, neuf[p]] for p in dict.fromkeys(touches)]}
    def ouvre(self, nav, moi, fuseau="Europe/Paris", maintenant=None, page="index.html"):
        """un joueur : son navigateur, son fuseau et, au besoin, une heure figée"""
        c = nav.new_context(viewport={"width": 1500, "height": 950}, timezone_id=fuseau, locale="fr-FR"); pg = c.new_page(); pg.erreurs = []
        c.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.url) else r.abort())
        pg.on("pageerror", lambda e: pg.erreurs.append(str(e)))
        pg.add_init_script(f"window.__FB_BASE__=location.origin+'/tests/faux-firebase';window.__MAIL__='{moi}@exemple.fr';try{{localStorage.setItem('moi','{moi}');localStorage.setItem('accueilVu','1');}}catch{{}}")
        if maintenant: pg.clock.set_fixed_time(maintenant)
        pg.goto(f"{self.url}/{page}"); return pg

def navigateur(p):
    """Chromium de Playwright, ou le navigateur donné en argument"""
    return p.chromium.launch(**({"executable_path": sys.argv[1], "args": ["--no-sandbox"]} if len(sys.argv) > 1 else {}))
