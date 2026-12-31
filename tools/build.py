#!/usr/bin/env python3
"""Baut aus dem Ordner stories/ die Webapp, die Druck-PDFs (Deutsch und Englisch) und die Startseite index.html.

Aufruf aus dem Projektordner:
    python3 tools/build.py           prüfen und alles bauen
    python3 tools/build.py --check   nur prüfen, nichts bauen
    python3 tools/build.py --no-pdf  Webapp und Startseite bauen, PDFs nicht anfassen

Ergebnisse landen in dist/. Gibt es tools/imprint.json (Vorlage: tools/imprint.example.json),
entsteht zusätzlich site/: dasselbe Paket mit Impressum für die eigene öffentliche Website.
Mit tools/privacy.json (Vorlage: tools/privacy.example.json) kommt eine Datenschutzerklärung dazu.
Beide JSON-Dateien und site/ bleiben außerhalb von Git.
"""
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
STORIES = PROJECT / "stories"
IMAGES = STORIES / "images"
DIST = PROJECT / "dist"
SITE = PROJECT / "site"
IMPRINT = TOOLS / "imprint.json"
PRIVACY = TOOLS / "privacy.json"
FONTS = TOOLS / "fonts"
PLACEHOLDER = "_placeholder.svg"

# Die Karten-Daten behalten intern ihre deutschen Schlüssel und Werte (nr, stufe, abteilungen,
# titel, raetsel …), weil die Webapp sie so erwartet. Nur die Bezeichner im Skript sind englisch.
LEVELS = ("leicht", "mittel", "schwer")

# Felder im Kopfbereich der Geschichten. Dokumentiert sind die englischen Namen,
# die früheren deutschen werden weiter angenommen.
HEADER_FIELDS = {
    "number": "number", "nummer": "number",
    "difficulty": "difficulty", "schwierigkeit": "difficulty",
    "departments": "departments", "abteilungen": "departments",
    "image": "image", "bild": "image",
}
DIFFICULTY = {"easy": "leicht", "medium": "mittel", "hard": "schwer",
              "leicht": "leicht", "mittel": "mittel", "schwer": "schwer"}
# Bekannte Abteilungen und ihr interner Schlüssel. Andere Namen gehen unverändert durch
# und erscheinen in der Webapp als zusätzlicher Filter.
DEPARTMENTS = {"production": "produktion", "office": "buero", "purchasing": "einkauf",
               "sales": "vertrieb", "management": "fuehrung"}

# Überschriften in den Geschichten-Dateien und das Feld, das sie füllen.
SECTIONS = {
    "title": "title", "titel": "title",
    "topic": "topic", "thema": "topic",
    "riddle": "riddle", "rätsel": "riddle", "raetsel": "riddle",
    "hint 1": "hint1", "tipp 1": "hint1",
    "hint 2": "hint2", "tipp 2": "hint2",
    "solution": "solution", "lösung": "solution", "loesung": "solution",
    "key takeaway": "takeaway", "merksatz": "takeaway",
}
REQUIRED = {"title": "Title", "riddle": "Riddle", "hint1": "Hint 1", "hint2": "Hint 2",
            "solution": "Solution", "takeaway": "Key takeaway"}
LANGUAGES = {"german": "de", "deutsch": "de", "english": "en", "englisch": "en"}


class BuildError(Exception):
    pass


def read_story(path):
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        raise BuildError("Der Kopfbereich zwischen den beiden --- Zeilen fehlt.")
    header = {}
    for line in m.group(1).splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            if ":" not in line:
                raise BuildError(f"Zeile im Kopfbereich ohne Doppelpunkt: „{line}“")
            key, value = line.split(":", 1)
            field = HEADER_FIELDS.get(key.strip().lower())
            if not field:
                raise BuildError(f"Unbekanntes Feld „{key.strip()}“ im Kopfbereich. "
                                 "Erlaubt: number, difficulty, departments, image.")
            header[field] = value.strip()

    try:
        number = int(header.get("number", ""))
    except ValueError:
        raise BuildError("„number“ fehlt oder ist keine Zahl.")
    value = header.get("difficulty", "").lower()
    level = DIFFICULTY.get(value)
    if not level:
        raise BuildError(f"„difficulty“ muss easy, medium oder hard sein, nicht „{value}“.")
    departments = [d.strip().lower() for d in header.get("departments", "").split(",") if d.strip()]
    departments = [DEPARTMENTS.get(d, d) for d in departments]

    texts = {}
    for block in re.split(r"(?m)^# ", "\n" + m.group(2))[1:]:
        name, _, rest = block.partition("\n")
        lang = LANGUAGES.get(name.strip().lower())
        if not lang:
            raise BuildError(f"Unbekannter Sprachabschnitt „# {name.strip()}“. Erlaubt: # German, # English.")
        fields = {}
        for part in re.split(r"(?m)^## ", "\n" + rest)[1:]:
            heading, _, content = part.partition("\n")
            field = SECTIONS.get(heading.strip().lower())
            if not field:
                raise BuildError(f"Unbekannte Überschrift „## {heading.strip()}“ im Abschnitt {name.strip()}.")
            fields[field] = content.strip()
        if not any(fields.get(f) for f in REQUIRED):
            continue  # leerer Abschnitt aus der Vorlage zählt als nicht übersetzt
        missing = [label for f, label in REQUIRED.items() if not fields.get(f)]
        if missing:
            raise BuildError(f"Im Abschnitt {name.strip()} fehlen: {', '.join(missing)}.")
        texts[lang] = {
            "titel": fields["title"], "thema": fields.get("topic", ""), "raetsel": fields["riddle"],
            "tipps": [fields["hint1"], fields["hint2"]], "loesung": fields["solution"], "merksatz": fields["takeaway"],
        }
    if not texts:
        raise BuildError("Weder ein deutscher noch ein englischer Text ist ausgefüllt.")

    image_name = header.get("image", "") or PLACEHOLDER
    image = IMAGES / image_name
    warning = None
    if not image.exists():
        warning = f"Bild „{image_name}“ nicht gefunden, nehme Platzhalter."
        image = IMAGES / PLACEHOLDER
    svg = image.read_text(encoding="utf-8")
    body = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S)
    if not body:
        raise BuildError(f"„{image.name}“ ist keine gültige SVG-Datei.")
    # Die Stile kommen aus App bzw. Druckvorlage, daher den <style>-Block der Einzeldatei entfernen.
    image_svg = re.sub(r"<style.*?</style>", "", body.group(1), flags=re.S).strip()

    return {"nr": number, "stufe": level, "abteilungen": departments, "bild": image_svg,
            "de": texts.get("de"), "en": texts.get("en"), "_file": path.name, "_warning": warning}


def read_all():
    cards, errors = [], []
    for path in sorted(STORIES.glob("*.md")):
        if path.name.startswith("_"):
            continue
        try:
            cards.append(read_story(path))
        except BuildError as e:
            errors.append(f"{path.name}: {e}")
    files_by_number = {}
    for c in cards:
        files_by_number.setdefault(c["nr"], []).append(c["_file"])
    for number, files in files_by_number.items():
        if len(files) > 1:
            errors.append(f"Nummer {number} ist mehrfach vergeben: {', '.join(files)}")
    cards.sort(key=lambda c: c["nr"])
    return cards, errors


# ---------- Schriften ----------

def fonts_css():
    """Inter und JetBrains Mono als eingebettete @font-face-Regeln, damit keine externe Verbindung nötig ist."""
    rules = []
    for file in sorted(FONTS.glob("*.woff2")):
        m = re.match(r"(inter|jetbrains-mono)-latin-(\d+)-normal\.woff2", file.name)
        if not m:
            continue
        family = "Inter" if m.group(1) == "inter" else "JetBrains Mono"
        data = base64.b64encode(file.read_bytes()).decode()
        rules.append(f'@font-face{{font-family:"{family}";font-style:normal;font-weight:{m.group(2)};'
                     f'font-display:swap;src:url(data:font/woff2;base64,{data}) format("woff2")}}')
    return "\n".join(rules) + "\n"


# ---------- Webapp ----------

def build_app(cards):
    template = (TOOLS / "app_template.html").read_text(encoding="utf-8")
    data = [{k: v for k, v in c.items() if not k.startswith("_")} for c in cards]
    js = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    page = template.replace("/*DATA*/[]", js, 1).replace("/*FONTS*/", fonts_css(), 1)
    # Variante für den claude.ai-Link (ohne eigenes Grundgerüst)
    (TOOLS / ".artifact.html").write_text(page, encoding="utf-8")
    head, rest = page.split("</style>", 1)
    standalone = ('<!doctype html>\n<html lang="de">\n<head>\n<meta charset="utf-8">\n'
                  '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
                  + head + "</style>\n</head>\n<body>\n" + rest + "\n</body>\n</html>\n")
    target = DIST / "Cyberstories_Game.html"
    target.write_text(standalone, encoding="utf-8")
    return target


# ---------- Startseite ----------

# Karten im Stapel der Startseite: hinten rechts, hinten links, vorne (mit Rätseltext).
START_PAGE_CARDS = (46, 41, 21)
LEVELS_EN = {"leicht": "easy", "mittel": "medium", "schwer": "hard"}


# Angaben in tools/imprint.json. Leere freiwillige Felder erscheinen nicht auf der Seite.
IMPRINT_REQUIRED = ("name", "street", "city", "email")
IMPRINT_FIELDS = IMPRINT_REQUIRED + ("country", "represented_by", "phone", "register", "vat_id")
IMPRINT_TEXTS = {
    "de": {"impH": "Impressum", "impSub": "Angaben gemäß § 5 DDG", "impRep": "Vertreten durch",
           "impMail": "E-Mail", "impPhone": "Telefon", "impReg": "Registereintrag",
           "impVat": "Umsatzsteuer-Identifikationsnummer"},
    "en": {"impH": "Legal notice", "impSub": "Information pursuant to section 5 of the German Digital Services Act (DDG)",
           "impRep": "Represented by", "impMail": "Email", "impPhone": "Phone", "impReg": "Register entry",
           "impVat": "VAT identification number"},
}
# Angaben in tools/privacy.json. Name, Anschrift und E-Mail kommen aus tools/imprint.json.
PRIVACY_REQUIRED = ("hoster", "server_location_de", "server_location_en", "ip_logging", "authority")
PRIVACY_FIELDS = PRIVACY_REQUIRED + ("log_days",)
PRIVACY_TITLE = {"de": "Datenschutz", "en": "Privacy"}
LEGAL_BACK = {"de": "← Zur Startseite", "en": "← Back to the start page"}


def game_legal_links(privacy):
    """Links im Webspiel. In der heruntergeladenen Datei (file:) liefen sie ins Leere und werden entfernt."""
    links = [("impressum", "Impressum / Legal notice")]
    if privacy:
        links.append(("datenschutz", "Datenschutz / Privacy"))
    anchors = " · ".join(f'<a href="index.html#{i}" style="color:var(--mute)">{text}</a>' for i, text in links)
    return f"""<p id="legal-links" style="margin:0;padding:0 16px 24px;text-align:center;font-size:14px">{anchors}</p>
<script>if (location.protocol === "file:") document.getElementById("legal-links").remove();</script>
"""


def megabytes(path, lang):
    if not path.exists():
        return "–"
    value = f"{path.stat().st_size / 1_000_000:.1f}"
    return (value.replace(".", ",") if lang == "de" else value) + "\u00a0MB"  # geschütztes Leerzeichen


def enumerate_numbers(numbers, conjunction):
    parts = [str(n) for n in numbers]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + f" {conjunction} " + parts[-1]


def real_incidents(cards):
    """Karten, deren deutsches Thema „Wahre Begebenheit“ enthält, als Fußzeilen-Satz in beiden Sprachen."""
    numbers = [c["nr"] for c in cards if c["de"] and "wahre begebenheit" in c["de"]["thema"].lower()]
    if not numbers:
        return {"de": "", "en": ""}
    if len(numbers) == 1:
        return {"de": f"Karte Nr. {numbers[0]} beruht auf einem öffentlich bekannten Vorfall.",
                "en": f"Card no. {numbers[0]} is based on a publicly known incident."}
    return {"de": f"Auf öffentlich bekannten Vorfällen beruhen die Karten Nr. {enumerate_numbers(numbers, 'und')}.",
            "en": f"Cards no. {enumerate_numbers(numbers, 'and')} are based on publicly known incidents."}


def card_stack_html(cards):
    by_number = {c["nr"]: c for c in cards}
    chosen = [by_number[n] for n in START_PAGE_CARDS if n in by_number]
    if len(chosen) < 3:  # gewählte Nummern fehlen: die ersten Karten nehmen
        chosen = (chosen + [c for c in cards if c not in chosen])[:3]
    parts, en = [], {}
    for css_class, c in zip(("c3", "c2", "c1"), chosen):
        is_front = css_class == "c1"
        t = c["de"] or c["en"]
        top = (f'<div class="card-top"><span>CYBERSTORIES</span>'
               f'<span class="nr"><span data-i18n="nr">Nr.</span> {c["nr"]}</span></div>')
        art = (f'<div class="art"><svg aria-hidden="true" xmlns="http://www.w3.org/2000/svg" '
               f'viewBox="0 0 120 120">{c["bild"]}</svg></div>')
        if not is_front:
            parts.append(f'      <article class="card {css_class}" aria-hidden="true">{top}{art}</article>')
            continue
        n = LEVELS.index(c["stufe"]) + 1
        dots = "".join("<i></i>" if i < n else '<i class="off"></i>' for i in range(3))
        parts.append(
            f'      <article class="card {css_class}">{top}{art}<div class="card-body">'
            f'<p class="ct" data-i18n="heroT">{html.escape(t["titel"])}</p>'
            f'<p data-i18n="heroR">{html.escape(t["raetsel"])}</p>'
            f'<span class="lvl"><span class="dots" aria-hidden="true">{dots}</span>'
            f'<span data-i18n="heroL">{c["stufe"]}</span></span></div></article>')
        e = c["en"] or t
        en = {"heroT": e["titel"], "heroR": e["raetsel"], "heroL": LEVELS_EN[c["stufe"]]}
    return "\n".join(parts), en


def read_details(path, fields, required):
    """Angaben aus einer JSON-Datei in tools/; None, wenn die Datei fehlt."""
    name = f"tools/{path.name}"
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise BuildError(f"{name} ist kein gültiges JSON: {e}")
    if not isinstance(data, dict) or not all(isinstance(v, str) for v in data.values()):
        raise BuildError(f"{name}: alle Angaben müssen Texte in Anführungszeichen sein.")
    unknown = sorted(set(data) - set(fields))
    if unknown:
        raise BuildError(f"{name}: unbekannte Felder: {', '.join(unknown)}")
    data = {field: data.get(field, "").strip() for field in fields}
    missing = [f for f in required if not data[f]]
    missing += [f for f, value in data.items() if "EINTRAGEN" in value]
    if missing:
        raise BuildError(f"{name}: noch nicht ausgefüllt: {', '.join(missing)}")
    return data


def read_privacy():
    data = read_details(PRIVACY, PRIVACY_FIELDS, PRIVACY_REQUIRED)
    if data is None:
        return None
    if data["ip_logging"] not in ("full", "shortened", "none"):
        raise BuildError('tools/privacy.json: ip_logging muss "full", "shortened" oder "none" sein.')
    if data["ip_logging"] != "none" and not re.fullmatch(r"[1-9]\d*", data["log_days"]):
        raise BuildError("tools/privacy.json: log_days muss die Speicherdauer in ganzen Tagen sein, z. B. \"7\".")
    return data


def privacy_body(privacy, imprint, lang):
    """Text der Datenschutzerklärung in einer Sprache."""
    template = (TOOLS / f"privacy_{lang}.html").read_text(encoding="utf-8")
    # Nur den zur Protokollierung passenden Absatz behalten: <!--log:full-->…<!--/log-->
    template = re.sub(r"<!--log:(\w+)-->(.*?)<!--/log-->\n?",
                      lambda m: m[2] + "\n" if m[1] == privacy["ip_logging"] else "", template, flags=re.S)
    controller = "<br>".join(html.escape(imprint[f]) for f in ("name", "street", "city", "country") if imprint[f])
    values = {"CONTROLLER": controller, "EMAIL": html.escape(imprint["email"]),
              "HOSTER": html.escape(privacy["hoster"]), "LOG_DAYS": privacy["log_days"],
              "LOCATION": html.escape(privacy[f"server_location_{lang}"]),
              "AUTHORITY": html.escape(privacy["authority"])}
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: values[m[1]], template).strip()


def privacy_html(privacy, imprint):
    """Abschnitt, Link für die Fußzeile und englische Texte für die Datenschutzerklärung."""
    section = f"""

  <section class="block legal" id="datenschutz">
    <div class="wrap">
      <h2 data-i18n="privH">{PRIVACY_TITLE["de"]}</h2>
      <div class="imprint privacy" data-i18n-html="privBody">
{privacy_body(privacy, imprint, "de")}
      </div>
      <p class="back"><a href="#top" data-i18n="legalBack">{LEGAL_BACK["de"]}</a></p>
    </div>
  </section>"""
    link = f' · <a href="#datenschutz" data-i18n="privH">{PRIVACY_TITLE["de"]}</a>'
    return section, link, {"privH": PRIVACY_TITLE["en"], "privBody": privacy_body(privacy, imprint, "en")}


def imprint_html(data):
    """Abschnitt, Link für die Fußzeile und englische Texte für das Impressum."""
    e = {field: html.escape(value) for field, value in data.items()}
    label = lambda key: f'<span data-i18n="{key}">{IMPRINT_TEXTS["de"][key]}</span>'
    address = "<br>".join(e[f] for f in ("name", "street", "city", "country") if e[f])
    contact = [f'{label("impMail")}: <a href="mailto:{e["email"]}">{e["email"]}</a>']
    if e["phone"]:
        number = re.sub(r"[^\d+]", "", data["phone"].replace("(0)", ""))
        contact.append(f'{label("impPhone")}: <a href="tel:{number}">{e["phone"]}</a>')
    blocks = [address]
    if e["represented_by"]:
        blocks.append(f'{label("impRep")}: {e["represented_by"]}')
    blocks.append("<br>".join(contact))
    if e["register"]:
        blocks.append(f'{label("impReg")}: {e["register"]}')
    if e["vat_id"]:
        blocks.append(f'{label("impVat")}: {e["vat_id"]}')
    body = "\n".join(f"        <p>{b}</p>" for b in blocks)
    section = f"""

  <section class="block legal" id="impressum">
    <div class="wrap">
      <h2 data-i18n="impH">{IMPRINT_TEXTS["de"]["impH"]}</h2>
      <p class="sub" data-i18n="impSub">{IMPRINT_TEXTS["de"]["impSub"]}</p>
      <div class="imprint">
{body}
      </div>
      <p class="back"><a href="#top" data-i18n="legalBack">{LEGAL_BACK["de"]}</a></p>
    </div>
  </section>"""
    return section, f' · <a href="#impressum" data-i18n="impH">{IMPRINT_TEXTS["de"]["impH"]}</a>', IMPRINT_TEXTS["en"]


def build_site(cards, imprint, privacy):
    """dist/ nach site/ übernehmen und Startseite und Webspiel um Impressum und Datenschutzerklärung ergänzen."""
    SITE.mkdir(exist_ok=True)
    for name in ("Cyberstories_Cards_DE.pdf", "Cyberstories_Cards_EN.pdf"):
        if (DIST / name).exists():
            shutil.copy2(DIST / name, SITE / name)
    game = (DIST / "Cyberstories_Game.html").read_text(encoding="utf-8")
    before, end, after = game.rpartition("</body>")
    (SITE / "Cyberstories_Game.html").write_text(before + game_legal_links(privacy) + end + after, encoding="utf-8")
    build_start_page(cards, SITE / "index.html", imprint, privacy)
    return SITE


def build_start_page(cards, target=DIST / "index.html", imprint=None, privacy=None):
    page = (TOOLS / "start_page_template.html").read_text(encoding="utf-8")
    stack, cards_en = card_stack_html(cards)
    incidents = real_incidents(cards)
    section, link, imprint_en = imprint_html(imprint) if imprint else ("", "", {})
    cards_en = {**cards_en, **imprint_en, "legalBack": LEGAL_BACK["en"]} if imprint else cards_en
    if privacy:
        privacy_section, privacy_link, privacy_en = privacy_html(privacy, imprint)
        section, link = section + privacy_section, link + privacy_link
        cards_en.update(privacy_en)
    sizes = {"MB_DE": DIST / "Cyberstories_Cards_DE.pdf", "MB_EN": DIST / "Cyberstories_Cards_EN.pdf",
             "MB_GAME": DIST / "Cyberstories_Game.html"}
    replacements = {"{{STACK}}": stack, "{{COUNT}}": str(len(cards)),
                    "{{CARDS_EN}}": json.dumps(cards_en, ensure_ascii=False).replace("</", "<\\/"),
                    "{{INCIDENTS:de}}": incidents["de"], "{{INCIDENTS:en}}": incidents["en"],
                    "{{IMPRINT}}": section, "{{IMPRINT_LINK}}": link}
    for placeholder, path in sizes.items():
        for lang in ("de", "en"):
            replacements[f"{{{{{placeholder}:{lang}}}}}"] = megabytes(path, lang)
    for placeholder, value in replacements.items():
        page = page.replace(placeholder, value)
    page = page.replace("/*FONTS*/", fonts_css(), 1)
    left = re.findall(r"\{\{[A-Z_:a-z]+\}\}", page)
    if left:
        raise BuildError(f"Platzhalter in start_page_template.html nicht ersetzt: {', '.join(sorted(set(left)))}")
    target.write_text(page, encoding="utf-8")
    return target


# ---------- Druck ----------

PRINT_TEXTS = {
    "de": dict(riddle="RÄTSEL", question="Fragen nur mit Ja oder Nein", solution="LÖSUNG", hints="Tipps",
               solution_label="Lösung", takeaway="Merksatz", master_only="NUR FÜR DIE SPIELLEITUNG",
               levels={"leicht": "leicht", "mittel": "mittel", "schwer": "schwer"}),
    "en": dict(riddle="RIDDLE", question="Yes-or-no questions only", solution="SOLUTION", hints="Hints",
               solution_label="Solution", takeaway="Key takeaway", master_only="FOR THE GAME MASTER ONLY",
               levels={"leicht": "easy", "mittel": "medium", "schwer": "hard"}),
}
X0, Y0, W, H = 10, 10.5, 95, 138  # Ränder und Kartengröße in mm
FRONT_SLOTS = [(0, 0), (1, 0), (0, 1), (1, 1)]
BACK_SLOTS = [(1, 0), (0, 0), (1, 1), (0, 1)]  # gespiegelt für Duplex über die lange Kante


def md(s):
    s = html.escape(s, quote=False)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)
    return "".join(f"<p>{p.strip()}</p>" for p in s.split("\n\n"))


def card_front(c, t, labels):
    return f'''<div class="card front" data-nr="{c["nr"]}">
  <div class="bar"><span class="brand">CYBER<span class="red">STORIES</span></span><span class="no">#{c["nr"]:02d}</span></div>
  <div class="art"><div class="grid"></div><svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg">{c["bild"]}</svg></div>
  <h1>{html.escape(t["titel"])}</h1>
  <div class="rule"></div>
  <div class="txt fit">{md(t["raetsel"])}</div>
  <div class="foot"><span>{labels["riddle"]}</span><span>{labels["question"]}</span></div>
</div>'''


def card_back(c, t, labels):
    n = LEVELS.index(c["stufe"]) + 1
    # Quadrate per CSS statt Zeichen „■“: das fehlt in den eingebetteten Schriften und hinge sonst von den Systemschriften ab.
    stars = f'<span class="stars s{n}"><i></i></span> <span class="lvl">{labels["levels"][c["stufe"]]}</span>'
    hints = "".join(f"<li>{html.escape(x)}</li>" for x in t["tipps"])
    return f'''<div class="card back" data-nr="{c["nr"]}">
  <div class="bar"><span class="brand">{labels["solution"]}</span><span class="no">#{c["nr"]:02d}</span></div>
  <div class="fit">
    <div class="head"><h2>{html.escape(t["titel"])}</h2>{stars}</div>
    <div class="lbl">{labels["hints"]}</div><ol class="tips">{hints}</ol>
    <div class="lbl">{labels["solution_label"]}</div><div class="txt">{md(t["loesung"])}</div>
    <div class="merk"><div class="lbl red">{labels["takeaway"]}</div>{md(t["merksatz"])}</div>
  </div>
  <div class="foot"><span>{labels["master_only"]}</span><span>CYBERSTORIES</span></div>
</div>'''


def crop_marks():
    out, length = [], 6
    for x in (X0, X0 + W, X0 + 2 * W):
        out.append(f'<div class="crop" style="left:{x-0.1}mm;top:{Y0-length-1}mm;width:.2mm;height:{length}mm"></div>')
        out.append(f'<div class="crop" style="left:{x-0.1}mm;top:{Y0+2*H+1}mm;width:.2mm;height:{length}mm"></div>')
    for y in (Y0, Y0 + H, Y0 + 2 * H):
        out.append(f'<div class="crop" style="top:{y-0.1}mm;left:{X0-length-1}mm;height:.2mm;width:{length}mm"></div>')
        out.append(f'<div class="crop" style="top:{y-0.1}mm;left:{X0+2*W+1}mm;height:.2mm;width:{length}mm"></div>')
    return "".join(out)


def sheet(group, render, slots, lang):
    labels = PRINT_TEXTS[lang]
    cells = "".join(f'<div class="slot" style="left:{X0+slots[i][0]*W}mm;top:{Y0+slots[i][1]*H}mm">{render(c, c[lang], labels)}</div>'
                    for i, c in enumerate(group))
    return f'<div class="sheet">{crop_marks()}{cells}</div>'


# Erst alle eingebetteten Schriften ausdrücklich laden, dann messen. document.fonts.ready allein kann
# erfüllt sein, bevor die Schriften angefordert wurden; dann würde mit einer Ersatzschrift gemessen.
FIT_JS = """
Promise.all([...document.fonts].map(f => f.load().catch(() => {}))).then(() => document.fonts.ready).then(() => {
  for (const el of document.querySelectorAll('.fit')) {
    let fs = parseFloat(getComputedStyle(el).fontSize);
    while (el.scrollHeight > el.clientHeight + 1 && fs > 6) { fs -= 0.2; el.style.fontSize = fs + 'px'; }
    if (el.scrollHeight > el.clientHeight + 1) el.dataset.overflow = '1';
  }
  document.body.dataset.ready = '1';
});
"""


def build_print_html(cards, lang):
    cards = [c for c in cards if c[lang]]
    pages = []
    for i in range(0, len(cards), 4):
        group = cards[i:i + 4]
        pages.append(sheet(group, card_front, FRONT_SLOTS, lang))
        pages.append(sheet(group, card_back, BACK_SLOTS, lang))
    css = (TOOLS / "print.css").read_text(encoding="utf-8")
    target = TOOLS / f".print_{lang}.html"
    target.write_text(
        f'<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><title>Cyberstories</title>'
        f'<style>{fonts_css()}{css}</style></head><body>{"".join(pages)}<script>{FIT_JS}</script></body></html>',
        encoding="utf-8")
    return target, len(cards)


def build_pdf(source, target):
    node = shutil.which("node")
    if not node:
        print("  Node.js nicht gefunden, PDF übersprungen.")
        return False
    env = dict(os.environ)
    npm = shutil.which("npm")
    if npm:  # global installiertes Playwright ebenfalls finden
        global_root = subprocess.run([npm, "root", "-g"], text=True, capture_output=True).stdout.strip()
        env["NODE_PATH"] = os.pathsep.join(x for x in (env.get("NODE_PATH"), global_root) if x)
    r = subprocess.run([node, str(TOOLS / "pdf.js"), str(source), str(target)], text=True, capture_output=True, env=env)
    if r.stdout.strip():
        print(r.stdout.rstrip())
    if r.returncode != 0:
        print("  PDF konnte nicht erzeugt werden (braucht Node.js mit Playwright):", r.stderr.strip().splitlines()[-1:] or "")
        return False
    return True


def main():
    check_only = "--check" in sys.argv or "--pruefen" in sys.argv
    skip_pdf = "--no-pdf" in sys.argv or "--ohne-pdf" in sys.argv
    cards, errors = read_all()
    print(f"{len(cards)} Geschichten gelesen.")
    for c in cards:
        if c["_warning"]:
            print(f"  Hinweis {c['_file']}: {c['_warning']}")
        if not c["en"]:
            print(f"  Hinweis {c['_file']}: noch keine englische Fassung.")
        if not c["de"]:
            print(f"  Hinweis {c['_file']}: noch keine deutsche Fassung.")
    if errors:
        print("\nFEHLER, bitte korrigieren:")
        for e in errors:
            print("  " + e)
        sys.exit(1)
    if check_only:
        print("Alles in Ordnung.")
        return
    DIST.mkdir(exist_ok=True)
    print("Webapp:", build_app(cards).relative_to(PROJECT))
    if not skip_pdf:
        for lang, name in (("de", "Cyberstories_Cards_DE.pdf"), ("en", "Cyberstories_Cards_EN.pdf")):
            source, n = build_print_html(cards, lang)
            target = DIST / name
            if build_pdf(source, target):
                print(f"Druck {lang.upper()}: {target.relative_to(PROJECT)} ({n} Karten)")
    # Zuletzt, damit die Dateigrößen der frisch gebauten Dateien stimmen.
    try:
        print("Startseite:", build_start_page(cards).relative_to(PROJECT))
        imprint = read_details(IMPRINT, IMPRINT_FIELDS, IMPRINT_REQUIRED)
        privacy = read_privacy()
        if privacy and not imprint:
            raise BuildError("tools/privacy.json braucht auch tools/imprint.json (Name, Anschrift, E-Mail).")
        if imprint:
            print("Website mit Impressum" + (" und Datenschutzerklärung:" if privacy else ":"),
                  build_site(cards, imprint, privacy).relative_to(PROJECT))
    except BuildError as e:
        print("FEHLER:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
