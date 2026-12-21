# Cyberstories

**Ein Rätselkartenspiel für Cyber Security Awareness, auf Deutsch und Englisch.**

Cyberstories funktioniert wie das bekannte Black Stories: Jede Karte beschreibt das seltsame Ende eines Sicherheitsvorfalls. Die Spielleitung kennt die Lösung, die Gruppe darf nur Fragen stellen, die sich mit Ja oder Nein beantworten lassen. Stück für Stück kommt heraus, was passiert ist und welcher Fehler es möglich gemacht hat. In der Nachbesprechung geht es dann um die eigentliche Frage: Könnte das bei uns auch passieren?

Das Spiel richtet sich an alle Mitarbeitenden eines Unternehmens, mit und ohne IT-Hintergrund. Die Geschichten spielen überwiegend in einem Maschinenbauunternehmen, sind aber auf jede Branche übertragbar.

![Kartenübersicht der Webapp](docs/screenshot-overview.png)

## Inhalt

- **60 Karten** mit Rätsel, zwei gestuften Tipps, Lösung und Merksatz, jeweils auf Deutsch und Englisch
- **Webapp für die Spielleitung:** Rätsel groß am Beamer zeigen, Fragen zählen, Zeit stoppen, Tipps und Lösung per Klick aufdecken. Läuft als einzelne HTML-Datei im Browser, ohne Server und ohne Internet. Die Schriften sind eingebettet, die App baut keine externen Verbindungen auf.
- **Druckvorlagen** als PDF zum beidseitigen Drucken und Ausschneiden
- **Spielregeln** auf [Deutsch](docs/Rules_DE.md) und [Englisch](docs/Rules_EN.md)

Die Themen reichen von Phishing, Rechnungsbetrug und Deepfakes über Passwörter, Updates und Datensicherung bis zu Fernwartung in der Produktion, Zutritt zum Gebäude und dem Umgang mit Firmengeräten im Homeoffice. Neun Karten beruhen auf öffentlich bekannten Vorfällen (Nr. 5, 17, 24, 33, 38, 41, 42, 54 und 56).

## Schnellstart

### Im Browser spielen

[`dist/Cyberstories_Game.html`](dist/Cyberstories_Game.html) herunterladen und per Doppelklick öffnen. Oben rechts lässt sich zwischen Deutsch und Englisch umschalten.

![Spielansicht mit Fragezähler, Timer und Tipps](docs/screenshot-game.png)

**Tastenkürzel in der Spielansicht:** `F` Frage zählen · `T` Tipp zeigen · `L` Lösung aufdecken · `Leertaste` Timer · `←` `→` Karte wechseln

Der Spickzettel im Bedienfeld zeigt der Spielleitung die Lösung vorab. Er sollte nur geöffnet werden, solange der Bildschirm nicht für alle sichtbar ist.

### Karten drucken

- [`dist/Cyberstories_Cards_DE.pdf`](dist/Cyberstories_Cards_DE.pdf) (Deutsch)
- [`dist/Cyberstories_Cards_EN.pdf`](dist/Cyberstories_Cards_EN.pdf) (Englisch)

Beidseitig drucken, Wenden an der langen Kante, in Originalgröße. Die Rückseiten sind bereits passend gespiegelt. An den Schnittmarken ausschneiden, eine Karte ist 95 × 138 mm groß. Am besten zuerst ein Blatt testen, da manche Drucker beim Duplexdruck leicht versetzen.

![Druckbogen mit vier Karten](docs/screenshot-print-sheet.png)

### Im Intranet bereitstellen

Der Ordner `dist/` ist ein fertiges Server-Paket: [`index.html`](dist/index.html) ist eine zweisprachige Startseite mit Spielanleitung, Link zur Webapp und den Druck-PDFs zum Herunterladen. Den Inhalt des Ordners in ein beliebiges Verzeichnis eines Webservers kopieren (Apache, nginx, IIS, SharePoint-Bibliothek, GitHub Pages). Alles ist statisch, ohne Datenbank, ohne serverseitigen Code und ohne Verbindung ins Internet. Die Dateien müssen im selben Ordner liegen, Details stehen in [`dist/README.txt`](dist/README.txt).

## Projektstruktur

```
cyberstories/
├── stories/              Eine Datei pro Karte (Deutsch und Englisch)
│   ├── _template.md      Vorlage für neue Geschichten
│   └── images/           Ein SVG-Motiv pro Karte und ein Platzhalter
├── tools/                Build-Skript, Vorlagen für App, Startseite und Druck
│   └── fonts/            Eingebettete Schriften mit Lizenzen
├── dist/                 Startseite, fertige Webapp und Druck-PDFs (werden erzeugt)
└── docs/                 Spielregeln, Anleitung und Screenshots
```

Maßgeblich sind allein die Dateien in `stories/`. Alles in `dist/` wird daraus erzeugt und sollte nicht von Hand bearbeitet werden.

## Eine neue Geschichte hinzufügen

1. `stories/_template.md` kopieren, zum Beispiel als `stories/061-the-fake-courier.md`
2. Kopfbereich ausfüllen und die Texte unter `# German` und `# English` schreiben
3. Optional ein Motiv als SVG in `stories/images/` ablegen
4. `python3 tools/build.py` ausführen

So sieht eine Geschichten-Datei aus (gekürzt):

```markdown
---
number: 21
difficulty: easy                 # easy, medium oder hard
departments: office, purchasing  # Filter in der Webapp
image: 021-the-urgent-invoice.svg
---

# German

## Title
Die dringende Rechnung

## Riddle
Montagmorgen: In der Buchhaltung öffnet jemand eine Rechnung. Am Mittwoch stehen im ganzen Werk die Bänder still.

## Hint 1
…

# English

## Title
The Urgent Invoice
…
```

Fehlt die englische Fassung noch, erscheint die Karte in der englischen App auf Deutsch mit einem Hinweis. Ohne eigenes Motiv bekommt sie ein Platzhalter-Bild. Alle Details stehen in [docs/NEW_STORY.md](docs/NEW_STORY.md).

## Bauen

Voraussetzungen:

- **Python 3** (ohne zusätzliche Pakete) für die Prüfung und die Webapp
- **Node.js** mit Playwright für die Druck-PDFs

```bash
npm install                       # einmalig, installiert Playwright
npx playwright install chromium   # einmalig, lädt den Browser für den PDF-Export

python3 tools/build.py            # alles prüfen und bauen   (npm run build)
python3 tools/build.py --check    # nur prüfen               (npm run check)
python3 tools/build.py --no-pdf   # ohne PDFs bauen          (npm run build:no-pdf)
```

Das Skript prüft vor dem Bauen jede Geschichte und meldet Fehler mit Dateinamen, etwa ein fehlendes Feld, eine ungültige Schwierigkeit oder eine doppelt vergebene Nummer.

## Gestaltung

Ruhige helle Flächen (in der Webapp auch dunkel) mit einem blauen Akzent, auf den Karten wie in der Webapp und auf der Startseite. Die Motive sind schlichte Strichgrafiken im Format 120 × 120 und nutzen wenige CSS-Klassen (`k` Linie in Textfarbe, `r` Linie in Akzentfarbe, `kf` und `rf` gefüllt, `w` Flächenfarbe), damit neue Motive automatisch zum Stil passen. Die Schriften sind Inter und JetBrains Mono (beide SIL Open Font License 1.1). Sie liegen als WOFF2 mit Lizenztext in `tools/fonts/` und werden beim Bauen in Webapp und PDFs eingebettet, es werden also keine Schriften von Google Fonts oder anderen Servern geladen.

## Lizenz

Geschichten, Bilder und Texte: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/deed.de), Namensnennung „Cyberstories contributors“, nicht kommerziell. Code und Vorlagen: MIT. Schriften: SIL Open Font License 1.1. Details in [LICENSE.md](LICENSE.md).

---

## English

**Cyberstories is a riddle card game for cyber security awareness, in German and English.** It works like Black Stories: each card describes the strange outcome of a security incident, and the group finds out what happened by asking yes-or-no questions. The debrief afterwards asks the real question: could this happen here too?

- Play in the browser: open [`dist/Cyberstories_Game.html`](dist/Cyberstories_Game.html) and switch to EN at the top right. Works offline; fonts are embedded, so the app makes no external requests.
- Print the cards: [`dist/Cyberstories_Cards_EN.pdf`](dist/Cyberstories_Cards_EN.pdf), double-sided, flip on the long edge, actual size.
- Host it on your intranet: copy the contents of `dist/` to any web server. [`index.html`](dist/index.html) is a bilingual start page linking the web app and the print PDFs. Everything is static and needs no internet connection.
- Rules: [docs/Rules_EN.md](docs/Rules_EN.md)
- Add a story: copy `stories/_template.md`, fill in the front matter (`number`, `difficulty`: easy/medium/hard, optional `departments` and `image`) and the `# English` section (and `# German` if you can), then run `python3 tools/build.py` or `npm run build`. Both language sections use the same headings: `Title`, `Topic`, `Riddle`, `Hint 1`, `Hint 2`, `Solution` and `Key takeaway`.
- License: stories, images and texts under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) (credit "Cyberstories contributors", non-commercial), code and templates under MIT, fonts under SIL OFL 1.1. See [LICENSE.md](LICENSE.md).
