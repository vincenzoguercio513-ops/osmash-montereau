"""Génère les parties statiques du site O'Smash à partir de data/carte.json.

Usage : python build.py

Produit :
  * l'en-tête SEO (title, description, canonical, Open Graph, JSON-LD) de index.html et carte.html
  * la carte complète en HTML statique dans carte.html (lisible sans JavaScript)
  * les 4 burgers de l'accueil en HTML statique
  * js/data.js (données pour le basculement des prix et l'état ouvert/fermé)
  * sitemap.xml, robots.txt et llms.txt
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent
DATA = json.loads((ROOT / "data" / "carte.json").read_text(encoding="utf-8"))
BASE = DATA["site"]["url"].rstrip("/")
MAJ = DATA["site"]["maj"]
PHOTOS = DATA["photos"]
CARTE = DATA["carte"]
INFO = DATA["infos"]
ITEMS = {it["name"]: it for cat in CARTE for it in cat.get("items", [])}

DAYS_FR = ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"]
DAYS_EN = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]


def e(s):
    return html.escape(str(s), quote=True)


def img(photo_key, w):
    return f"https://images.unsplash.com/{PHOTOS[photo_key]}?auto=format&fit=crop&w={w}&q=70"


def euro(n):
    return f"{n:,.2f}".replace(",", " ").replace(".", ",") + "\u00a0€"


def hhmm(m):
    h, mm = divmod(m, 60)
    return f"{h % 24}h{mm:02d}" if mm else f"{h % 24}h"


def hm24(m):
    return "23:59" if m >= 1440 else f"{m // 60:02d}:{m % 60:02d}"


def check_len(label, text, lo, hi):
    n = len(text)
    assert lo <= n <= hi, f"{label} fait {n} caractères (attendu {lo} à {hi}) : {text}"
    return text


def jsonld(obj):
    return '  <script type="application/ld+json">\n' + json.dumps(obj, ensure_ascii=False, indent=2) + "\n  </script>"


# ---------------------------------------------------------------- Schémas
RESTAURANT_ID = f"{BASE}/#restaurant"
MENU_ID = f"{BASE}/carte.html#menu"

hours_spec = []
for d in range(7):
    for o, c in INFO["hours"][str(d)]:
        hours_spec.append({"@type": "OpeningHoursSpecification", "dayOfWeek": DAYS_EN[d], "opens": hm24(o), "closes": hm24(c)})

restaurant = {
    "@type": "Restaurant",
    "@id": RESTAURANT_ID,
    "name": "O'Smash Restaurant Montereau",
    "alternateName": "O'Smash",
    "description": "Restaurant de smash burgers à Montereau-Fault-Yonne : steaks de bœuf frais écrasés à la plancha, smash tacos, tex-mex, hot-dogs et frites. Sur place, à emporter ou en livraison.",
    "url": f"{BASE}/",
    "image": [img("hero", 1200)],
    "logo": f"{BASE}/assets/favicon.svg",
    "telephone": "+33 6 65 98 64 87",
    "priceRange": "€€",
    "currenciesAccepted": "EUR",
    "paymentAccepted": "Espèces, Carte bancaire, Sans contact",
    "servesCuisine": ["Smash burger", "Burger", "Tex-Mex", "Street food"],
    "address": {
        "@type": "PostalAddress",
        "streetAddress": "15 Rue Jean Jaurès",
        "postalCode": "77130",
        "addressLocality": "Montereau-Fault-Yonne",
        "addressRegion": "Île-de-France",
        "addressCountry": "FR",
    },
    "geo": {"@type": "GeoCoordinates", "latitude": 48.3861177, "longitude": 2.9575089},
    "hasMap": INFO["maps"],
    "areaServed": "Montereau-Fault-Yonne",
    "openingHoursSpecification": hours_spec,
    "hasMenu": {"@id": MENU_ID},
    "sameAs": [INFO["tiktok"], INFO["instagram"], INFO["uber"]],
}

menu_schema = {
    "@type": "Menu",
    "@id": MENU_ID,
    "name": "Carte O'Smash Montereau",
    "url": f"{BASE}/carte.html",
    "inLanguage": "fr",
    "hasMenuSection": [],
}
for cat in CARTE:
    section = {"@type": "MenuSection", "name": cat["title"], "hasMenuItem": []}
    rows = cat.get("items") or [{"name": n, "price": p} for n, p in cat.get("list", [])]
    for it in rows:
        item = {
            "@type": "MenuItem",
            "name": it["name"],
            "offers": {"@type": "Offer", "price": f"{it['price']:.2f}", "priceCurrency": "EUR"},
        }
        if it.get("desc"):
            item["description"] = it["desc"]
        if it.get("photo"):
            item["image"] = img(it["photo"], 800)
        section["hasMenuItem"].append(item)
    menu_schema["hasMenuSection"].append(section)

website = {"@type": "WebSite", "@id": f"{BASE}/#site", "url": f"{BASE}/", "name": "O'Smash Montereau", "inLanguage": "fr"}

min_burger = min(i["price"] for i in CARTE[0]["items"])
min_menu = min(i["menu"] for i in CARTE[0]["items"] if i.get("menu"))
n_burgers = len(CARTE[0]["items"])


def head(page):
    if page == "index":
        title = check_len("title accueil", "Smash burgers à Montereau-Fault-Yonne, O'Smash", 30, 60)
        desc = check_len("description accueil",
                         "Smash burgers à Montereau-Fault-Yonne : bœuf frais écrasé à la plancha, smash tacos, tex-mex et frites. Sur place, à emporter ou en livraison.", 120, 160)
        url = f"{BASE}/"
        graph = {"@context": "https://schema.org", "@graph": [website, restaurant]}
        og_img = img("hero", 1200) + "&h=630"
    else:
        title = check_len("title carte", "Carte et prix O'Smash Montereau, burgers et tacos", 30, 60)
        desc = check_len("description carte",
                         f"Carte et prix d'O'Smash à Montereau : {n_burgers} smash burgers dès {euro(min_burger)}, menus dès {euro(min_menu)}, smash tacos, tex-mex, hot-dogs et desserts.".replace("\u00a0", " "), 120, 160)
        url = f"{BASE}/carte.html"
        crumbs = {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Accueil", "item": f"{BASE}/"},
            {"@type": "ListItem", "position": 2, "name": "La carte", "item": url}]}
        graph = {"@context": "https://schema.org", "@graph": [menu_schema, {"@type": "Restaurant", "@id": RESTAURANT_ID, "name": restaurant["name"], "hasMenu": {"@id": MENU_ID}}, crumbs]}
        og_img = img("classic", 1200) + "&h=630"
    return "\n".join([
        "<!-- build:head -->",
        f"  <title>{html.escape(title, quote=False)}</title>",
        f'  <meta name="description" content="{e(desc)}">',
        f'  <link rel="canonical" href="{url}">',
        '  <meta property="og:type" content="website">',
        '  <meta property="og:locale" content="fr_FR">',
        '  <meta property="og:site_name" content="O\'Smash Montereau">',
        f'  <meta property="og:title" content="{e(title)}">',
        f'  <meta property="og:description" content="{e(desc)}">',
        f'  <meta property="og:url" content="{url}">',
        f'  <meta property="og:image" content="{e(og_img)}">',
        '  <meta name="twitter:card" content="summary_large_image">',
        jsonld(graph),
        "<!-- /build:head -->",
    ])


# ---------------------------------------------------------------- HTML statique
def tag_html(t):
    if t == "Spicy":
        return '<span class="tag tag--spicy"><svg aria-hidden="true" focusable="false"><use href="assets/icons.svg#i-flame"></use></svg>Spicy</span>'
    return f'<span class="tag">{e(t)}</span>'


def dish_html(it):
    tags = f'<div class="dish-tags">{"".join(tag_html(t) for t in it["tags"])}</div>' if it.get("tags") else ""
    price = ('<span class="price-from">dès</span>' if it.get("from") else "") + euro(it["price"])
    foot = ""
    if it.get("menu"):
        foot_txt = "Menu au même prix" if it.get("menuSame") else f"En menu : {euro(it['menu'])}"
        foot = f'\n            <div class="dish-foot" data-foot>{foot_txt}</div>'
    return f"""        <article class="dish">
          <div class="dish-media">
            <img src="{img(it['photo'], 640)}" srcset="{img(it['photo'], 420)} 420w, {img(it['photo'], 760)} 760w" sizes="(max-width: 640px) 100vw, 380px" alt="{e(it['name'])}" width="640" height="480" loading="lazy" decoding="async">
            {tags}
          </div>
          <div class="dish-body">
            <div class="dish-top">
              <h3>{e(it['name'])}</h3>
              <span class="price-tag" data-price>{price}</span>
            </div>
            <p>{e(it['desc'])}</p>{foot}
          </div>
        </article>"""


def carte_html():
    out = ["<!-- build:carte -->"]
    for cat in CARTE:
        intro = f"\n          <p>{e(cat['intro'])}</p>" if cat.get("intro") else ""
        if cat.get("list"):
            rows = "".join(f'<li><span class="n">{e(n)}</span><span class="p">{euro(p)}</span></li>' for n, p in cat["list"])
            body = f"""      <div class="drinks">
        <div class="drinks-photo"><img src="{img(cat['photoBanner'], 900)}" alt="Canettes de sodas" loading="lazy" decoding="async"></div>
        <ul class="drinks-list">{rows}</ul>
      </div>"""
        else:
            body = '      <div class="dish-grid">\n' + "\n".join(dish_html(i) for i in cat["items"]) + "\n      </div>"
        out.append(f"""    <section class="menu-cat" id="{cat['id']}" aria-labelledby="{cat['id']}-t">
      <div class="wrap">
        <div class="menu-cat-head">
          <h2 class="display" id="{cat['id']}-t">{e(cat['title'])}</h2>{intro}
        </div>
{body}
      </div>
    </section>""")
    out.append("<!-- /build:carte -->")
    return "\n".join(out)


def signatures_html():
    out = ["<!-- build:signatures -->"]
    for name, cls, line in DATA["signatures"]:
        it = ITEMS[name]
        p = f"\n            <p>{e(line)}</p>" if line else ""
        out.append(f"""          <a class="sig {cls}" href="carte.html#burgers">
            <img src="{img(it['photo'], 1000)}" srcset="{img(it['photo'], 600)} 600w, {img(it['photo'], 1100)} 1100w" sizes="(max-width: 900px) 100vw, 50vw" alt="{e(name)} : {e(it['desc'])}" loading="lazy" decoding="async">
            <span class="price-tag">{euro(it['price'])}</span>
            <h3>{e(name)}</h3>{p}
          </a>""")
    out.append("<!-- /build:signatures -->")
    return "\n".join(out)


def replace_block(path, name, content):
    p = ROOT / path
    s = p.read_text(encoding="utf-8")
    pat = re.compile(rf"<!-- build:{name} -->.*?<!-- /build:{name} -->", re.S)
    assert pat.search(s), f"marqueur build:{name} absent de {path}"
    s = pat.sub(lambda m: content, s)
    p.write_text(s, encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- Fichiers annexes
def data_js():
    return (
        "/* Fichier généré par build.py à partir de data/carte.json : ne pas modifier à la main. */\n"
        "const IMG = (id, w = 800) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&q=70`;\n"
        f"const PHOTO = {json.dumps(PHOTOS, ensure_ascii=False)};\n"
        f"const MENU = {json.dumps(CARTE, ensure_ascii=False)};\n"
        f"const INFO = {json.dumps(INFO, ensure_ascii=False)};\n"
    )


def sitemap():
    urls = [(f"{BASE}/", "1.0"), (f"{BASE}/carte.html", "0.9")]
    body = "".join(f"  <url><loc>{u}</loc><lastmod>{MAJ}</lastmod><priority>{p}</priority></url>\n" for u, p in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}</urlset>\n'


def robots():
    return f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n"


def llms():
    lines = [
        "# O'Smash Montereau",
        "",
        "> Restaurant de smash burgers au 15 rue Jean Jaurès, 77130 Montereau-Fault-Yonne (Seine-et-Marne, France). "
        "Steaks de bœuf frais écrasés à la plancha, pain potato bun, smash tacos, tex-mex, hot-dogs de bœuf et frites. "
        "Sur place, à emporter ou en livraison (Uber Eats). Viande halal. Second restaurant : 20 place Victor Hugo, 89100 Sens.",
        "",
        "## Infos pratiques",
        "",
        f"- Adresse : {INFO['address']}",
        f"- Téléphone : {INFO['phone']}",
        f"- Note Google : {INFO['rating']}/5 sur {INFO['reviews']} avis (relevé du {MAJ})",
        "- Horaires :",
    ]
    for d in [1, 2, 3, 4, 5, 6, 0]:
        s = INFO["hours"][str(d)]
        txt = ", ".join(f"{hhmm(o)} à {'minuit' if c >= 1440 else hhmm(c)}" for o, c in s) if s else "fermé"
        lines.append(f"  - {DAYS_FR[d]} : {txt}")
    lines += ["", "## Pages", "", f"- [Accueil]({BASE}/) : présentation, horaires, accès", f"- [La carte]({BASE}/carte.html) : tous les plats avec prix", "",
              "## Liens", "", f"- [TikTok]({INFO['tiktok']})", f"- [Instagram]({INFO['instagram']})", f"- [Livraison Uber Eats]({INFO['uber']})", f"- [Fiche Google Maps]({INFO['maps']})", "",
              f"## Carte et prix (relevés le {MAJ}, à confirmer au restaurant)", ""]
    for cat in CARTE:
        lines.append(f"### {cat['title']}")
        lines.append("")
        if cat.get("intro"):
            lines += [cat["intro"], ""]
        for it in cat.get("items", []):
            menu = ""
            if it.get("menu"):
                menu = ", en menu au même prix" if it.get("menuSame") else f", en menu {euro(it['menu'])}"
            frm = "dès " if it.get("from") else ""
            lines.append(f"- {it['name']} : {frm}{euro(it['price'])}{menu}. {it['desc']}".replace("\u00a0", " "))
        for n, p in cat.get("list", []):
            lines.append(f"- {n} : {euro(p)}".replace("\u00a0", " "))
        lines.append("")
    return "\n".join(lines)


def main():
    replace_block("index.html", "head", head("index"))
    replace_block("carte.html", "head", head("carte"))
    replace_block("carte.html", "carte", carte_html())
    replace_block("index.html", "signatures", signatures_html())
    (ROOT / "js" / "data.js").write_text(data_js(), encoding="utf-8", newline="\n")
    (ROOT / "sitemap.xml").write_text(sitemap(), encoding="utf-8", newline="\n")
    (ROOT / "robots.txt").write_text(robots(), encoding="utf-8", newline="\n")
    (ROOT / "llms.txt").write_text(llms(), encoding="utf-8", newline="\n")
    print(f"OK : {sum(len(c.get('items', c.get('list', []))) for c in CARTE)} produits générés pour {BASE}")


if __name__ == "__main__":
    main()
