"""Bilingual page layouts. Public paths always come from the saved route map."""

from html import escape as esc
from ui import icon, action, call, kicker, listing, logo, picture
from inquiry import inquiry, ENDPOINT

GALLERY = {
    "loader": ("A wheel loader pouring road salt onto a stockpile", "Chargeuse déversant du sel de voirie"),
    "crystals": ("A scoop of coarse salt crystals", "Pelle de gros cristaux de sel"),
    "delivery": (
        "A bulk trailer crossing the Canadian Rockies",
        "Camion de transport en vrac dans les Rocheuses canadiennes",
    ),
}


class Site:
    def __init__(self, route, routes, pages, production):
        self.route, self.routes, self.pages = route, routes, pages
        self.production = production
        self.fr = routes[route]["language"] == "fr"
        self.lang = "fr" if self.fr else "en"
        self.pair = routes[route]["switch"]
        self.page = pages[route]
        self.key = self.english(route).lstrip("/") or "home"
        self.group = self.key.split("/")[0]
        self.detail = "/" in self.key
        self.form = self.key in ("contact", "request-a-quote")
        self.home = self.url("")
        self.phone = "1-833-402-4567"
        self.email = self.t("sales@chloride.ca", "ventes@chloride.ca")
        self.labels = {
            "products": self.t("Products", "Produits"),
            "applications": "Applications",
            "industries": self.t("Industries", "Secteurs"),
            "guides": "Guides",
            "cities": self.t("Cities", "Villes"),
            "about": self.t("About us", "À propos"),
            "faq": "FAQ",
            "contact": "Contact",
            "service-areas": self.t("Delivery", "Livraison"),
            "request-a-quote": self.t("Request a quote", "Soumission"),
            "privacy": self.t("Privacy policy", "Confidentialité"),
            "terms": self.t("Terms of service", "Conditions d’utilisation"),
        }

    def t(self, en, fr):
        return fr if self.fr else en

    def english(self, path):
        return self.routes[path]["switch"] if self.fr else path

    def url(self, key):
        return self.routes["/" + key]["switch"] if self.fr else "/" + key

    def items(self, key):
        return self.pages[self.url(key)]["items"]

    def quote(self, product=None, label=None, style="gold"):
        product = product or self.page.get("slug")
        href = self.url("request-a-quote")
        if product:
            href += "?product=" + product + "#quote-form"
        extra = "data-quote"
        if self.group == "cities" and self.detail:
            extra += ' data-city="' + esc(self.page["name"]) + '"'
        return action(
            href, label or self.t("Request a quote", "Demander une soumission"), style, "arrow", extra
        )

    def switch(self):
        return (
            f'<a class="language" hreflang="{self.t("fr","en")}-CA" lang="{self.t("fr","en")}" '
            f'aria-label="{self.t("FR – Français","EN – English")}" data-switch href="{self.pair}">'
            f'{icon("globe")}{self.t("FR","EN")}</a>'
        )

    def header(self):
        t = self.t
        nav = ""
        for key in ["products", "applications", "industries", "service-areas", "guides", "contact"]:
            path = self.url(key)
            name = self.labels[key]
            current = " current" if key == self.group else ""
            if key in ("service-areas", "contact"):
                nav += f'<a class="nav-main{current}" href="{path}">{name}</a>'
                continue
            entries = ""
            for url in self.items(key):
                item = self.pages[url]
                entries += (
                    f'<a href="{url}">{picture(item["image"],"","64px")}'
                    f'<span>{esc(item["name"])}</span>{icon("out")}</a>'
                )
            nav += f"""<details class="nav-group">
            <summary class="nav-main{current}">{name}{icon("chevron")}</summary>
            <div class="dropdown"><div class="wrap menu-inner">
              <div class="menu-title">{kicker(name)}<a href="{path}">{t('View all','Tout voir')}{icon('arrow')}</a></div>
              <div class="menu-items">{entries}</div></div></div></details>"""
        return f"""<a class="skip" href="#main-content">{t('Skip to content','Aller au contenu')}</a>
        <header class="mast"><div class="wrap mast-line">
          {logo(self.home)}
          <nav id="site-nav" aria-label="{t('Main navigation','Navigation principale')}">{nav}
          <div class="mobile-call">{call()}</div></nav>
          <div class="tools">{self.switch()}{self.quote(label=self.labels['request-a-quote'])}
          <button type="button" class="menu-toggle" aria-expanded="false" aria-controls="site-nav"
                  aria-label="Menu">{icon('menu')}{icon('close')}</button></div>
        </div></header>
        <noscript><nav class="wrap simple-nav">{''.join(f'<a href="{self.url(k)}">{self.labels[k]}</a>' for k in ['products','applications','industries','service-areas','guides','contact'])}</nav></noscript>"""

    def footer(self):
        t = self.t
        links = ""
        for section, targets in [
            ("products", self.items("products")),
            ("applications", self.items("applications")),
        ]:
            items = "".join(f'<a href="{url}">{esc(self.pages[url]["name"])}</a>' for url in targets)
            links += f'<div><h3><a href="{self.url(section)}">{self.labels[section]}</a></h3>{items}</div>'
        extra = "".join(
            f'<a href="{self.url(k)}">{self.labels[k]}</a>'
            for k in (
                "about",
                "industries",
                "service-areas",
                "cities",
                "guides",
                "faq",
                "contact",
                "request-a-quote",
            )
        )
        return f"""<footer><div class="wrap">
          <div class="footer-grid"><div>{logo(self.home)}
          <p>{t('Bulk, liquid and bagged chloride supply across Canada.','Approvisionnement en chlorures en vrac, en solution et en sacs partout au Canada.')}</p>
          {call()}<a href="mailto:{self.email}">{self.email}</a></div>{links}
          <div><h3>Chloride.ca</h3>{extra}</div></div>
          <div class="legal"><span>© 2026 Chloride.ca</span>
          <a href="{self.url('privacy')}">{self.labels['privacy']}</a>
          <a href="{self.url('terms')}">{self.labels['terms']}</a>{self.switch()}</div>
          <small>{t('Images are illustrative. Equipment, materials and packaging may vary.',
          'Images à titre indicatif. L’équipement, les produits et les emballages peuvent varier.')}</small>
        </div></footer>"""

    def head(self, meta, ld):
        enable = self.production and self.form
        policy = ENDPOINT if enable else "'none'"
        script = '<script src="/vendor/formspree-ajax-1.1.5.js" defer></script>' if enable else ""
        if self.form:
            script += '<script src="/inquiry.js" defer></script>'
        return f"""<!doctype html>
<html lang="{self.lang}-CA"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; base-uri 'none'; object-src 'none'; form-action {policy}; connect-src {policy}; style-src 'self' 'unsafe-inline'">
{meta}
<link rel="preload" as="font" type="font/woff2" crossorigin href="/_next/static/media/75affa71d1e2f6a7-s.p.0e5c5_wyqqx75.woff2">
<link rel="stylesheet" href="/style.css">
<script src="/interface.js" defer></script>{script}
{ld}</head>"""

    def hero_image(self, key, first=False):
        return picture("/media/" + key + ".webp", self.t(*GALLERY[key]), "100vw", first)

    def hero(self):
        t = self.t
        pictures = "".join(
            f'<div class="scene" {"hidden" if i else ""}>{self.hero_image(key,i==0)}</div>'
            for i, key in enumerate(GALLERY)
        )
        first, second = self.page["heading"]
        title = esc(first) + "<br><em>" + esc(second) + "</em>"
        return f"""<section class="hero">
        <div class="scenes">{pictures}</div>
        <div class="wrap hero-inner"><div class="hero-copy">
          <p class="overline">{icon('leaf')}{t('Bulk, liquid & bagged','En vrac, en solution et en sacs')}</p>
          <h1>{title}</h1>
          <p class="deck">{t('Calcium, magnesium, sodium and potassium chloride for de-icing, dust control and water treatment.',
          'Chlorures de calcium, de magnésium, de sodium et de potassium pour le déglaçage, les abat-poussière et le traitement des eaux.')}</p>
          <div class="buttons">{action('#products',t('Explore products','Voir les produits'),'gold','down')}{call('btn ghost')}</div>
        </div>
        <div class="slides" hidden role="group" aria-label="{t('Supply gallery','Galerie')}">
           <span class="counter" aria-live="polite"><b>01</b><span></span>03</span>
           <button type="button" data-step="-1" aria-label="{t('Previous photo','Photo précédente')}">{icon('back')}</button>
           <button type="button" data-step="1" aria-label="{t('Next photo','Photo suivante')}">{icon('arrow')}</button>
        </div></div></section>"""

    def benefits(self):
        t = self.t
        facts = [
            (
                "truck",
                "service-areas",
                t("Nationwide delivery", "Livraison nationale"),
                t("10 provinces & 3 territories", "10 provinces et 3 territoires"),
            ),
            (
                "layers",
                "products",
                t("Flexible formats", "Formats variés"),
                t("Bulk, liquid, totes & bags", "Vrac, liquide, bacs et sacs"),
            ),
            (
                "document",
                "contact",
                t("Product documentation", "Documentation"),
                t("SDS & spec sheets", "FDS et fiches techniques"),
            ),
            (
                "headset",
                "request-a-quote",
                t("Volume pricing", "Prix de volume"),
                t("Spot & contract orders", "À la carte ou sur contrat"),
            ),
        ]
        links = "".join(
            f'<a href="{self.url(key)}">{icon(ic)}<span><strong>{esc(top)}</strong>{esc(sub)}</span></a>'
            for ic, key, top, sub in facts
        )
        return f'<div class="benefits"><div class="wrap">{links}</div></div>'

    def card(self, url, filters=None):
        p = self.pages[url]
        name = esc(p["name"])
        picture_html = picture(p["image"], p["alt"])
        heading = "h2" if self.key in ("industries", "applications", "guides") else "h3"
        label = ""
        if p.get("slug"):
            label = f'<span class="chem">{esc(p["sub"])}</span>'
        desc = p.get("use") if label else p.get("sub")
        copy = f"<p>{esc(desc)}</p>" if desc else ""
        attr = f' data-uses="{" ".join(filters)}"' if filters is not None else ""
        return f"""<a class="card" href="{url}"{attr}>
        <div class="photo">{picture_html}{label}</div>
        <div class="card-body"><{heading}>{name}{icon("out")}</{heading}>{copy}</div></a>"""

    def products(self):
        t = self.t
        filters = [
            ("de-icing", t("De-icing", "Déglaçage")),
            ("dust-control", t("Dust control", "Abat-poussière")),
            ("water-treatment", t("Water treatment", "Traitement des eaux")),
            ("industrial", t("Industrial", "Industrie")),
        ]
        options = f'<option value="all">{t("All applications","Toutes les applications")}</option>'
        membership = {}
        for key, label in filters:
            options += f'<option value="{key}">{label}</option>'
            membership[key] = set(self.pages[self.url("applications/" + key)]["related"])
        for k in ("sodium-chloride", "ice-melt-blend"):
            membership["de-icing"].add(self.url("products/" + k))
        cards = rows = ""
        for url in self.items("products"):
            p = self.pages[url]
            uses = [key for key, m in membership.items() if url in m]
            cards += self.card(url, uses)
            cta = self.quote(p["slug"], t("Get a quote", "Soumission"), "text-btn")
            rows += f"""<tr data-uses="{" ".join(uses)}"><th scope="row"><a href="{url}">{esc(p['name'])}</a></th>
                <td class="formula">{esc(p['sub'])}</td><td class="usage">{esc(p['use'])}</td>
                <td class="formats">{esc(p['forms'])}</td><td class="price">{cta}</td></tr>"""
        headings = "".join(
            f'<th scope="col">{x}</th>'
            for x in t(
                ["Product", "Formula", "Typical use", "Available forms", "Pricing"],
                ["Produit", "Formule", "Usage courant", "Formats", "Prix"],
            )
        )
        compare = t("Compare products", "Comparer")
        title = (
            t("Our products", "Nos produits")
            if self.key == "home"
            else t("Compare by application", "Comparer par usage")
        )
        return f"""<section id="products" class="block catalog"><div class="wrap">
        <div class="section-head"><h2>{title}</h2>
        <div class="filters" hidden>
          <label class="pick">{icon('filter')}<select aria-label="{t('Filter by application','Filtrer par usage')}">{options}</select>{icon('chevron')}</label>
          <button class="compare" aria-expanded="false" aria-controls="comparison" data-compare="{compare}" data-grid="{t('Show photos','Voir les photos')}">
          {icon('compare')}<span>{compare}</span></button>
        </div></div>
        <div class="sr" role="status" id="matches"></div>
        <div class="grid cards">{cards}</div>
        <div id="comparison" class="scroll" role="region" aria-label="{compare}" tabindex="0" hidden>
          <table><thead><tr>{headings}</tr></thead><tbody>{rows}</tbody></table>
        </div>
        <div class="catalog-end"><a href="{self.url('products') if self.key=='home' else '#section-1'}">
        {t('Full product catalogue','Catalogue complet') if self.key=='home' else t('How to choose','Comment choisir')}{icon('arrow')}</a></div>
        </div></section>"""

    def applications(self):
        t = self.t
        links = ""
        for path in self.items("applications"):
            p = self.pages[path]
            links += f'<a class="tile" href="{path}">{picture(p["image"],p["alt"])}<h3>{esc(p["name"])}{icon("out")}</h3></a>'
        return f"""<section class="block tinted"><div class="wrap">
        <div class="section-head"><h2>{t('Applications','Applications')}</h2>
        {action(self.url('applications'),t('View all applications','Voir toutes les applications'),'text-btn')}</div>
        <div class="tiles">{links}</div></div></section>"""

    def coverage(self):
        t = self.t
        cities = self.pages[self.url("service-areas")]["cities"]
        city_links = "".join(f'<a href="{u}">{esc(self.pages[u]["name"])}</a>' for u in cities)
        pins = ""
        for slug, x, y in [
            ("whitehorse", 16, 46),
            ("vancouver", 16, 77),
            ("calgary", 28, 75),
            ("winnipeg", 46, 81),
            ("toronto", 66, 94),
            ("montreal", 74, 84),
            ("halifax", 84, 83),
            ("st-johns", 94, 74),
        ]:
            href = self.url("cities/" + slug)
            city = esc(self.pages[href]["name"])
            pins += f'<a href="{href}" class="map-link" style="left:{x}%;top:{y}%"><span>{city}</span></a>'
        return f"""<section class="coverage"><div class="wrap split">
          <div>{kicker(t('Service areas','Zones desservies'))}
          <h2>{t('From the yard to your site.','Du dépôt à votre site.')}</h2>
          <p>{t('Find local product options and delivery details for 48 Canadian cities. For remote or seasonal routes, tell us about access and timing so we can check the schedule.',
          'Consultez les produits et les options de livraison dans 48 villes canadiennes. Pour les régions éloignées ou les routes saisonnières, précisez les accès et les délais à prévoir.')}</p>
          <div class="buttons">{action(self.url('cities'),t('Find your city','Trouver votre ville'))}
          {action(self.url('service-areas'),t('Delivery options','Options de livraison'),'light-link') if self.key=='home' else self.quote(style='light-link')}</div>
          <details class="city-shortcuts"><summary>{t("Popular cities","Villes principales")}{icon("chevron")}</summary><div>{city_links}</div></details></div>
          <div class="map"><img src="/images/canada-map.webp" loading="lazy" alt="Canada">{pins}</div>
        </div></section>"""

    def faq(self):
        t = self.t
        if not self.page.get("faq"):
            return ""
        panels = ""
        for i, (q, a) in enumerate(self.page["faq"], 1):
            panels += f'<details id="question-{i}"><summary>{esc(q)}{icon("plus")}</summary><p>{esc(a)}</p></details>'
        more = (
            action(self.url("faq"), t("View all FAQs", "Toutes les questions"), "text-btn")
            if self.key != "faq"
            else action(self.url("contact"), t("Contact us", "Nous joindre"), "text-btn")
        )
        return f"""<section class="block faq" id="faq"><div class="wrap ask">
        <div>{kicker(t('Questions','Questions'))}<h2>{t('Frequently asked questions','Questions fréquentes') if self.key!='faq' else t('Product & delivery help','Produits et livraison')}</h2>{more}</div>
        <div class="panels">{panels}</div></div></section>"""

    def home_articles(self):
        t = self.t
        data = self.page["sections"]
        panels = "".join(
            f'<details><summary>{esc(s["title"])}{icon("plus")}</summary><p>{s["body"][0]}</p></details>'
            for s in data[1:]
        )
        return f"""<section class="block"><div class="wrap supply">
          <div>{kicker(t('Supply guide','Approvisionnement'))}
          <h2>{esc(data[0]["title"])}</h2><p>{data[0]['body'][0]}</p>
          {action(self.url('guides'),t('Browse guides','Voir les guides'),'text-btn')}</div>
          <div class="panels">{panels}</div></div></section>"""

    def cta(self):
        t = self.t
        return f"""<section class="bottom-cta"><div class="wrap">
        <div><h2>{t('Need a delivered price?','Besoin d’un prix livré ?')}</h2>
        <p>{t('Share your product, volume and delivery location.','Indiquez le produit, la quantité et le lieu de livraison.')}</p></div>
        {self.quote(style="navy")}</div></section>"""

    def crumbs(self):
        links = f'<a href="{self.home}">{self.t("Home","Accueil")}</a>'
        if self.detail:
            links += icon("right") + f'<a href="{self.url(self.group)}">{self.labels[self.group]}</a>'
        last = self.page.get("name", self.labels[self.group])
        return f'<nav class="crumbs" aria-label="{self.t("Breadcrumb","Fil d’Ariane")}">{links}{icon("right")}<span>{esc(last)}</span></nav>'

    def intro(self):
        t, p = self.t, self.page
        content = f'<h1>{esc(p["heading"])}</h1>'
        if self.detail:
            if self.group == "products":
                content = f'<div class="element">{p["sub"]}</div>' + content
                content += f'<p>{esc(p["use"])}<br>{esc(p["forms"])}</p>'
            elif self.group in ("guides", "applications"):
                content += f'<p>{esc(p["sub"])}</p>'
            elif self.group == "cities":
                content += f'<p>{t("Local products and delivery options for","Produits et options de livraison pour")} {esc(p["name"])}.</p>'
            else:
                content += f'<p>{p["intro"]}</p>'
            if self.group == "guides":
                buttons = action("#article", t("Read the guide", "Lire le guide"), "gold", "down")
            else:
                buttons = self.quote()
                if self.group == "products":
                    buttons += action("#faq", "FAQ", "light-link", "down")
                if self.group in ("applications", "cities"):
                    buttons += action("#recommended", t("Products", "Produits"), "light-link", "down")
            media = picture(p["image"], p["alt"], "(max-width: 780px) 100vw, 50vw", True)
            return f"""<section class="interior detail"><div class="wrap split">
             <div>{self.crumbs()}{content}<div class="buttons">{buttons}</div></div>
             <div class="feature">{media}</div></div></section>"""
        image = {
            "products": "crystals",
            "applications": "loader",
            "cities": "delivery",
            "about": "loader",
            "service-areas": "delivery",
            "industries": "loader",
            "guides": "crystals",
            "faq": "crystals",
        }.get(self.key)
        photo = f'<div class="scene">{self.hero_image(image,True)}</div>' if image else ""
        return f"""<section class="interior hub">{photo}<div class="wrap">
        {self.crumbs()}{content}<p>{p["intro"]}</p></div></section>"""

    def prose(self):
        sections = self.page.get("sections", [])
        if not sections:
            return ""
        p = self.page
        t = self.t
        toc = copy = ""
        if self.detail and self.group in ("guides", "cities", "applications"):
            copy += f'<p class="lead">{p["intro"]}</p>'
        if p.get("takeaways"):
            copy += f'<div class="takeaways">{kicker(t("Key takeaways","À retenir"))}{listing(p["takeaways"])}</div>'
        for i, block in enumerate(sections, 1):
            title = esc(block["title"])
            toc += f'<a href="#section-{i}">{title}{icon("down")}</a>'
            copy += f'<h2 id="section-{i}">{title}</h2>'
            for paragraph in block["body"]:
                copy += "<p>" + paragraph + "</p>"
            if block.get("points"):
                copy += listing(block["points"])
            if block.get("table"):
                copy += f'<table aria-label="{title}"><tbody>'
                for key, value in block["table"]:
                    copy += f'<tr><th scope="row">{esc(key)}</th><td>{esc(value)}</td></tr>'
                copy += "</tbody></table>"
        if self.group == "products" and self.detail:
            copy += f'<h2>{t("Available across Canada","Disponibilité au Canada")}</h2>{self.provinces()}'
            copy += action(
                self.url("service-areas"), t("Check delivery options", "Options de livraison"), "text-btn"
            )
        sidebar = ""
        if len(sections) > 1:
            sidebar = f'<nav class="index">{kicker(t("On this page","Sur cette page"))}{toc}</nav>'
        if self.group not in ("terms", "privacy"):
            sidebar += f"""<aside class="help">{icon("headset")}<h3>{t('Questions about supply?','Besoin de conseils ?')}</h3>
            <p>{t('Talk to us about your application, quantities and delivery schedule.',
                  'Parlons de vos besoins, des quantités et du calendrier de livraison.')}</p>{call()}
            {action(self.url('contact'),t('Send a message','Écrire à l’équipe'),'text-btn')}</aside>"""
        return f"""<section class="block" id="article"><div class="wrap reading"><article>{copy}</article>
               <div class="side"><div>{sidebar}</div></div></div></section>"""

    def related(self):
        t = self.t
        result = ""
        for key, title in [
            ("products", t("Recommended products", "Produits recommandés")),
            ("applications", t("Related applications", "Applications connexes")),
            ("guides", t("More guides", "Autres guides")),
            ("industries", t("Other industries", "Autres secteurs")),
            ("cities", t("Other cities in the region", "Autres villes de la région")),
        ]:
            group = [path for path in self.page.get("related", []) if path in self.items(key)]
            if not group:
                continue
            if key == "products":
                cards = "".join(self.card(x) for x in group)
                result += f'<div class="related-cards" id="recommended"><h2>{title}</h2><div class="grid">{cards}</div></div>'
            else:
                links = "".join(
                    f'<a href="{x}">{esc(self.pages[x]["name"])}{icon("out")}</a>' for x in group
                )
                result += f'<div class="related-links"><h3>{title}</h3><div>{links}</div></div>'
        return f'<section class="block tinted"><div class="wrap">{result}</div></section>' if result else ""

    def directory(self):
        cards = "".join(self.card(path) for path in self.page["items"])
        return f'<section class="block tinted"><div class="wrap grid">{cards}</div></section>'

    def cities(self):
        t = self.t
        blocks = ""
        for name, paths in self.page["regions"].items():
            links = ""
            for path in paths:
                city = self.pages[path]
                links += f"""<a href="{path}">{picture(city["image"],"","64px")}<span>{esc(city["name"])}</span>{icon("out")}</a>"""
            blocks += (
                f'<section data-region><h2>{esc(name)}</h2><div class="city-grid">{links}</div></section>'
            )
        return f"""<section class="block tinted"><div class="wrap directory">
            <label class="search" hidden>{icon("search")}<input type="search" autocomplete="off" aria-label="{t('Find a city or province','Trouver une ville ou province')}" placeholder="{t('Search by city or province','Rechercher une ville ou une province')}"></label>
            <div role="status" class="city-result"></div>{blocks}
            <a class="text-btn btn" href="{self.url('contact')}">{t('Another destination? Contact us','Autre destination ? Écrivez-nous')}{icon('arrow')}</a>
        </div></section>"""

    def provinces(self):
        names = list(self.pages[self.url("cities")]["regions"])
        names += self.t(["Northwest Territories", "Nunavut"], ["Territoires du Nord-Ouest", "Nunavut"])
        return '<ul class="regions">' + "".join(f"<li>{esc(name)}</li>" for name in names) + "</ul>"

    def delivery(self):
        t = self.t
        modes = "".join(
            f"<div>{icon(ic)}<h3>{esc(title)}</h3><p>{esc(body)}</p></div>"
            for ic, (title, body) in zip(["truck", "box", "clock"], self.page["formats"])
        )
        return (
            f"""<section class="block"><div class="wrap"><h2>{t('How delivery works','Modes de livraison')}</h2>
          <div class="grid modes">{modes}</div><h3>{t('Provinces and territories','Provinces et territoires')}</h3>
          {self.provinces()}</div></section>"""
            + self.coverage()
        )

    def body(self):
        if self.key == "home":
            return (
                self.hero()
                + self.benefits()
                + self.products()
                + self.applications()
                + self.home_articles()
                + self.coverage()
            )
        if self.form:
            return inquiry(self)
        start = self.intro()
        if self.detail:
            return start + self.prose() + self.related()
        if self.key == "products":
            start += self.products()
        if self.key in ("applications", "industries", "guides"):
            start += self.directory()
        if self.key == "cities":
            start += self.cities()
        if self.key == "service-areas":
            start += self.delivery()
        if self.key == "about":
            start += self.benefits()
        return start + self.prose()

    def document(self, meta, ld):
        cta = "" if self.form or self.key in ("privacy", "terms") else self.cta()
        return f"""{self.head(meta,ld)}<body>{self.header()}
         <main id="main-content">{self.body()}{self.faq()}{cta}</main>{self.footer()}</body></html>"""

    def error_page(self):
        t = self.t
        title = t("Page not found", "Page introuvable")
        meta = f'<title>404 | {title} | Chloride.ca</title><meta name="robots" content="noindex">'
        return f"""{self.head(meta,'')}<body>{self.header()}<main class="interior hub" id="main-content">
        <div class="scene">{self.hero_image('crystals',True)}</div><div class="wrap">{kicker("404")}
        <h1>{title}</h1><div class="buttons">{action(self.home,t('Return home','Accueil'))}
        {action(self.url('products'),self.labels['products'],'light-link')}</div></div></main>
        {self.footer()}</body></html>"""
