"""Local icons and image markup shared by every route."""

from html import escape as esc

# Each path fits a 24-unit square. Use currentColor for regular UI glyphs.
ICONS = {
    "arrow": "M4 12h16m-7-7 7 7-7 7",
    "back": "M20 12H4m7-7-7 7 7 7",
    "down": "M12 4v16m-7-7 7 7 7-7",
    "out": "M5 19 19 5M6 5h13v13",
    "chevron": "m6 9 6 6 6-6",
    "right": "m9 6 6 6-6 6",
    "menu": "M3 6h18M3 12h18M3 18h18",
    "close": "M5 5l14 14M5 19 19 5",
    "plus": "M5 12h14M12 5v14",
    "check": "m4 12 5 5L20 6",
    "phone": "M5 3h3l2 5-2.3 2.3c1.3 2.7 3.3 4.7 6 6L16 14l5 2v3c0 1.1-.9 2-2 2C10 21 3 14 3 5c0-1.1.9-2 2-2Z",
    "mail": "M3 5h18v14H3zM3 6l9 7 9-7",
    "globe": "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM2 12h20M12 2c5 5 5 15 0 20-5-5-5-15 0-20Z",
    "leaf": "m12 1 2.1 4.4 2.2-1-1 7 3.2-3.5.6 1.9 3.7-.8-1.4 4 1.6.8-6.1 4.8.6 2-5-1 .2 3.3h-1.4l.2-3.3-5 1 .6-2L1 13.8l1.6-.8-1.4-4 3.7.8.6-1.9 3.2 3.5-1-7 2.2 1Z",
    "truck": "M1.5 17.5V5h13v12.5H9m6-9H19l3.5 5v4h-1.8m-5.7 0h1.3m-14.8 0H4m0 0a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0Zm12 0a2.4 2.4 0 1 0 4.8 0 2.4 2.4 0 1 0-4.8 0ZM18 11v2.5h4",
    "box": "m2.5 7 9.5-5 9.5 5v10L12 22l-9.5-5ZM12 22V12L2.5 7M12 12l9.5-5M7 4.7l9.5 5v4.2",
    "document": "M5 2h9l5 5v15H5zM14 2v6h5m-11 3h7m-7 3h7m-7 3h4",
    "clock": "M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0ZM12 6v6l4 2",
    "pin": "M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Zm-5 0a3 3 0 1 1-6 0 3 3 0 1 1 6 0Z",
    "search": "M17 10a7 7 0 1 0-14 0 7 7 0 1 0 14 0Zm-2 5 6 6",
    "filter": "M3 7h5m5 0h8M3 17h10m5 0h3M8 7a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0Zm5 10a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0Z",
    "compare": "M3 4h7v16H3zM14 4h7v16h-7z",
    "layers": "m2 7 10-5 10 5-10 5ZM2 12l10 5 10-5M2 17l10 5 10-5",
    "snow": "M12 2v20M3.34 7l17.32 10M3.34 17 20.66 7M9 3l3 3 3-3M9 21l3-3 3 3M3 10l4-1-1-4m15 9-4 1 1 4M6 19l1-4-4-1M21 10l-4-1 1-4",
    "headset": "M3 14v-3a9 9 0 0 1 18 0v5a5 5 0 0 1-5 5h-4M6 10H4a1.5 1.5 0 0 0-1.5 1.5V16A1.5 1.5 0 0 0 4 17.5h2ZM18 10h3v7.5h-3z",
}


def icon(name):
    fill = "currentColor" if name == "leaf" else "none"
    stroke = "0" if name == "leaf" else "1.8"
    return (
        f'<svg class="icon i-{name}" aria-hidden="true" viewBox="0 0 24 24" '
        f'fill="{fill}" stroke="currentColor" stroke-width="{stroke}" stroke-linecap="round" '
        f'stroke-linejoin="round"><path d="{ICONS[name]}"/></svg>'
    )


def picture(src, alt="", sizes="(max-width: 680px) 95vw, (max-width: 960px) 46vw, 410px", priority=False):
    if src.startswith("/media/"):
        sizeset = f"{src[:-5]}-1200.webp 1200w, {src} 1983w"
        dims = 'width="1983" height="793"'
    else:
        sizeset = ", ".join(f"/resized/{w}{src} {w}w" for w in [128, 256, 384, 640, 828, 1080, 1200])
        sizeset += f", {src} 1400w"
        dims = 'width="1400" height="934"'
    load = 'fetchpriority="high"' if priority else 'loading="lazy"'
    return (
        f'<img src="{src}" srcset="{sizeset}" sizes="{sizes}" {dims} '
        f'alt="{esc(alt)}" {load} decoding="async">'
    )


def logo(home):
    return (
        f'<a class="logo" href="{home}">'
        '<span class="symbol" aria-hidden="true"></span>'
        '<span>Chloride<span class="suffix">.ca</span></span></a>'
    )


def action(url, label, style="gold", glyph="arrow", attrs=""):
    return (
        f'<a class="btn {style}" href="{esc(url)}" {attrs}>'
        f'{esc(label)}{icon(glyph) if glyph else ""}</a>'
    )


PHONE = "18334024567"
VANITY = "1-833-40-CHLOR"
CHLOR_DIGITS = PHONE[-5:]


def call(extra=""):
    label = f'<span>{VANITY} <span class="call-digits">({CHLOR_DIGITS})</span></span>'
    return f'<a class="call {extra}" href="tel:{PHONE}">{icon("phone")}{label}</a>'


def link_phone(text):
    """Link the number in prose without adding markup to FAQ structured data."""
    label = f"{VANITY} ({CHLOR_DIGITS})"
    return text.replace(label, f'<a class="inline-call" href="tel:{PHONE}">{label}</a>')


def kicker(label):
    return f'<div class="kicker">{esc(label)}</div>'


def listing(items):
    return (
        '<ul class="list">' + "".join(f'<li>{icon("check")}<span>{x}</span></li>' for x in items) + "</ul>"
    )
