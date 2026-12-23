"""Bilingual HTML POST, progressively enhanced with a local copy of Formspree AJAX."""

from html import escape as esc
from ui import icon, action, call, kicker, picture

ENDPOINT = "https://formspree.io/f/xwlbwrzy"


def inquiry(site):
    t = site.t
    quote = site.key == "request-a-quote"
    kind = "quote" if quote else "contact"
    heading = (
        t("Quote details", "Détails de la demande") if quote else t("Send a message", "Envoyer un message")
    )
    subject = (
        t("Quote request", "Demande de soumission")
        if quote
        else t("Contact inquiry", "Demande de renseignements")
    )
    submit = (
        t("Request a quote", "Envoyer la demande") if quote else t("Send message", "Envoyer le message")
    )
    if site.production:
        delivery = ENDPOINT
        info = t(
            "Formspree processes your submission for delivery to our team.",
            "Formspree transmet votre demande à notre équipe.",
        )
    else:
        delivery = "#" + kind + "-form"
        info = t(
            "Local preview. Test entries stay on this device and are never sent.",
            "Aperçu local. Les données de test restent sur cet appareil et ne sont jamais envoyées.",
        )

    def field(
        key, label, required=False, autocomplete="", placeholder="", typ="text", wide=False, options=None
    ):
        fid = kind + "-" + key
        attrs = f'id="{fid}" name="{key}" data-fs-field aria-describedby="{fid}-error"'
        if required:
            attrs += " required"
        if autocomplete:
            attrs += f' autocomplete="{autocomplete}"'
        if placeholder:
            attrs += f' placeholder="{esc(placeholder)}"'
        if options:
            control = f'<select {attrs}><option value="">{esc(t("Select a product","Choisir un produit"))}</option>{options}</select>'
        elif typ == "textarea":
            control = f'<textarea {attrs} rows="4" minlength="10" maxlength="5000"></textarea>'
        else:
            attrs += ' maxlength="254"'
            control = f'<input type="{typ}" {attrs}>'
        note = "" if required else "<small>" + t("optional", "facultatif") + "</small>"
        return f"""<div class="field {"wide" if wide else ""}"><label for="{fid}">{esc(label)} {note}</label>
        {control}<small id="{fid}-error" data-fs-error="{key}"></small></div>"""

    fields = ""
    if quote:
        options = ""
        for path in site.items("products"):
            p = site.pages[path]
            options += f'<option value="{esc(p["name"])}" data-slug="{p["slug"]}">{esc(p["name"])}</option>'
        options += f'<option value="{t("Advice requested","Conseils demandés")}" data-slug="advice">{t("Help me choose","Aidez-moi à choisir")}</option>'
        fields += field("product", t("Product", "Produit"), True, wide=True, options=options)
        fields += field(
            "volume",
            t("Estimated volume", "Quantité estimée"),
            placeholder=t("e.g. 10 tonnes", "Ex. 10 tonnes"),
        )
        fields += field(
            "deliveryPoint",
            t("Delivery city or postal code", "Ville ou code postal"),
            True,
            "shipping address-level2",
        )
    fields += field("name", t("Full name", "Nom complet"), True, "name")
    fields += field(
        "company", t("Company or organization", "Entreprise ou organisme"), False, "organization"
    )
    fields += field("email", t("Email address", "Courriel"), True, "email", typ="email")
    fields += field("phone", t("Phone", "Téléphone"), False, "tel", typ="tel")
    hint = (
        t("Application, preferred format and timing…", "Usage, format et dates souhaitées…")
        if quote
        else t("How can we help?", "Comment pouvons-nous vous aider ?")
    )
    fields += field(
        "message",
        t("Message (10 characters minimum)", "Message (10 caractères minimum)"),
        True,
        placeholder=hint,
        typ="textarea",
        wide=True,
    )
    contact_note = t("Mon–Fri, 7 am–6 pm local time", "Lun–ven, de 7 h à 18 h, heure locale")
    if quote:
        side = t(
            "Include any site access or unloading restrictions in your message. We’ll check the grade, format, freight and availability before confirming a price.",
            "Précisez les contraintes d’accès et de déchargement. Nous vérifierons le grade, le format, le transport et la disponibilité avant de confirmer le prix.",
        )
        redirect = action(site.url("contact"), t("General questions", "Autres questions"), "text-btn")
    else:
        side = t(
            "For an SDS, technical specifications or a certificate of analysis, include the product and grade in your message.",
            "Pour une FDS, une fiche technique ou un certificat d’analyse, précisez le produit et le grade dans votre message.",
        )
        redirect = site.quote(style="text-btn")
    privacy = site.url("privacy")
    image = "delivery" if quote else "crystals"
    return f"""<section class="inquiry"><div class="wrap inquiry-inner">
      <div class="inquiry-intro">{site.crumbs()}{kicker(t('Sales team','Équipe des ventes'))}
        <h1>{esc(site.page['heading'])}</h1><p>{site.page['intro']}</p>
        <div class="channels">{call()}<span>{contact_note}</span>
        <a href="mailto:{site.email}">{icon("mail")}{site.email}</a></div>
      </div>
      <div class="sheet" id="{kind}-form">
        <form method="POST" action="{delivery}" data-kind="{kind}" data-live="{int(site.production)}" id="inquiry">
          <h2>{heading}</h2>
          <input type="hidden" name="subject" value="Chloride.ca • {subject} ({site.lang.upper()})">
          <input type="hidden" name="type" value="{kind}">
          <input type="hidden" name="language" value="{site.lang}-CA">
          <input type="text" hidden tabindex="-1" aria-hidden="true" autocomplete="off" name="_gotcha">
          <div class="fields">{fields}</div>
          <p class="notice">{info} <a href="{privacy}">{site.labels['privacy']}</a></p>
          <div data-fs-error="" tabindex="-1" role="alert"></div>
          <button type="submit" class="btn gold" data-fs-submit-btn><span>{submit}</span>{icon("arrow")}</button>
          {'' if site.production else '<noscript>'+t('Turn on JavaScript to test this preview.','Activez JavaScript pour tester cet aperçu.')+'</noscript>'}
        </form>
        <div class="confirmation" tabindex="-1" data-fs-success hidden>{icon("check")}
          <h2>{t("Thank you for your message","Merci pour votre message") if site.production else t("Preview complete","Test terminé")}</h2>
          <p>{t("Your request has been submitted to the sales team.","Votre demande a été transmise à l’équipe des ventes.") if site.production else info}</p>
          <button class="btn navy" type="button">{t("Start another message","Nouveau message")}{icon("arrow")}</button>
        </div>
      </div>
      <div class="inquiry-side">{picture('/media/'+image+'.webp','','(max-width: 740px) 100vw, 440px')}
        <p>{side}</p>{redirect}</div>
    </div></section>"""
