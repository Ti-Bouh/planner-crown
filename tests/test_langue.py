"""Français / anglais (fausse base) : 1. toutes les pages en anglais, sans texte français oublié ; 2. en français, rien ne change ;
3. export pour le jeu et valeurs des listes identiques dans les deux langues ; 4. le bouton sous « Planner Crown » marche."""
import re, sys
from playwright.sync_api import sync_playwright
from base_essai import S, export_attaques
from fausse_base import Base, navigateur
rate = []
def verifie(nom, ok, detail=""):
    print(("ok   " if ok else "RATÉ ") + nom + ("" if ok else f"\n{detail}")); rate.append(nom) if not ok else None
VUES = "maintenant fiche rech attaques carteatk defense binome classements ennemis fichesv alliance allvue allvilles plans imports outils".split()
FR = re.compile(r"[éèêàçùûôîœ]|\b(le|la|les|des|du|une|aux?|pour|par|sur|dans|avec|sans|villes?|joueurs?|cibles?|vagues?|envois?|aucune?|depuis|pas|ton|tes|est|sont|mixte|trajet|troupes?|vers|et|ou|chez|vu|toutes?|tous|jours?|heure|terre|mer|oui|non|dont|puis|niv|lun|mar|jeu|ven|sam|dim)\b", re.I)
PERMIS = re.compile(r"Player / Joueur|“(Tout relever|Base unités|Base de données des unités|Château à préciser|Un truc)”|Coordonnées \(X:Y\), Troupes, Nombre|columns? Ville, Joueur, Alliance|a Joueur \(player\)|Player / Joueur|columns? (Joueur|Player, Coordonnées, Troupes, Nombre)|«Langue»|\bUn truc\b|^Français$|non-\w+")   # noms français cités, données d'essai
TEXTES = """()=>{const o=new Set(),w=document.createTreeWalker(document.body,5);for(let n=w.currentNode;n;n=w.nextNode()){if(n.nodeType===3){const p=n.parentElement;if(p&&!p.matches('script,style,textarea,.pn,[data-fp]')&&n.data.trim())o.add(n.data.trim().replace(/\\s+/g,' '))}else for(const a of ['title','placeholder','aria-label']){const v=n.getAttribute&&n.getAttribute(a);if(v)o.add(v)}}return[...o]}"""
BTN = "[...document.querySelectorAll('#view-'+v+' button')].filter(b=>b.offsetParent&&!b.matches('.danger,[id*=del],[id*=raz],[id*=msg],[id*=reset]')&&!/^(Delete|Remove|Reset|Clear|Download|All players|Unlink|Export|Save|Rename)/.test(b.textContent.trim()))"
with sync_playwright() as p:
    b = navigateur(p); base = Base(); base.remplit(S); pages = []
    def page(lg):
        pg = base.ouvre(b, "ana"); pages.append(pg); pg.on("dialog", lambda d: d.dismiss()); pg.wait_for_function("(allCities.ana||[]).length>3", timeout=20000)
        if lg: pg.evaluate("l=>{localStorage.setItem('langue',l);location.reload()}", lg); pg.wait_for_function("l=>document.documentElement.lang===l&&typeof allCities==='object'&&(allCities.ana||[]).length>3", arg=lg, timeout=20000)
        pg.wait_for_timeout(800); return pg
    en = page("en"); oublis = {}
    def lit(v):
        for t in en.evaluate(TEXTES):
            if FR.search(PERMIS.sub("", t)): oublis.setdefault(t, v)
    for v in VUES:
        en.evaluate("v=>showView(v)", v); en.wait_for_timeout(350)
        if v == "defense":
            n, t = export_attaques(); en.set_input_files("#enFile", {"name": n, "mimeType": "text/csv", "buffer": t.encode()}); en.wait_for_timeout(800)
        en.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)"); lit(v)
        for i in range(min(en.evaluate("v=>" + BTN + ".length", v), 70)):
            en.evaluate("([v,i])=>{showView(v);const b=" + BTN + "[i];b&&b.click()}", [v, i]); en.wait_for_timeout(40)
            if i % 2: lit(v)
        en.wait_for_timeout(150); lit(v)
    if len(sys.argv) > 2: print("restés tels quels :", " ¦ ".join(sorted(set(en.evaluate("nonTraduits()")))))
    verifie("aucun texte français oublié en anglais (à ajouter dans src/en.js)", not oublis, "\n".join(f"  [{v}] {t[:200]}" for t, v in oublis.items()))
    base.remplit(S); fr = page(""); verifie("français par défaut, dictionnaire non chargé", fr.evaluate("document.documentElement.lang+typeof LG_EN") == "frundefined" and fr.locator(".sec").first.inner_text() == "Accueil")
    a2 = page("en"); sorties = []
    for pg in (fr, a2):
        sorties.append(pg.evaluate("""async()=>{showView('attaques');await new Promise(r=>setTimeout(r,400));const m=['ana','bob','cid'].map(f=>msgText(f));
          showView('fiche');await new Promise(r=>setTimeout(r,400));const e=[...document.querySelectorAll('select')].map(s=>[s.id,[...s.options].map(o=>o.value)]);return{m,e}}"""))
    verifie("messages exportés identiques", sorties[0]["m"] == sorties[1]["m"] and len(sorties[0]["m"][0]) > 80, sorties[0]["m"])
    d = [(x[0], x, y) for x, y in zip(sorties[0]["e"], sorties[1]["e"]) if x != y]; verifie("valeurs des listes déroulantes identiques", not d, d[:3])
    fr.click('[data-lg="en"]'); fr.wait_for_function("document.documentElement.lang==='en'&&document.readyState==='complete'&&typeof curView==='string'"); fr.wait_for_timeout(1200); fr.evaluate("showView('defense')")
    verifie("bouton English", fr.evaluate("document.documentElement.lang") == "en" and fr.locator(".sec").nth(2).inner_text() == "War" and fr.get_attribute('[data-lg="en"]', "aria-pressed") == "true", fr.evaluate("[document.documentElement.lang,document.querySelectorAll('.sec')[2].textContent,document.querySelector('.lgs').outerHTML]"))
    fr.click('[data-lg="fr"]'); fr.wait_for_function("document.documentElement.lang==='fr'&&document.readyState==='complete'&&typeof curView==='string'"); fr.wait_for_timeout(1200); verifie("retour en français, même page", fr.locator(".sec").nth(2).inner_text() == "Guerre" and fr.evaluate("curView") == "defense")
    verifie("aucune erreur de page", not any(x.erreurs for x in pages), [x.erreurs[:5] for x in pages]); b.close()
print(f"\n{len(rate)} échec(s)"); sys.exit(1 if rate else 0)
