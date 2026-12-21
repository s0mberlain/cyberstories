# Neue Geschichte anlegen

Jede Karte ist eine eigene Datei im Ordner `stories/`. Eine neue Datei erscheint nach dem Bauen automatisch in der Webapp und im Druck-PDF.

## In vier Schritten

1. **Vorlage kopieren:** `stories/_template.md` kopieren und umbenennen, zum Beispiel in `061-the-fake-courier.md`. Die Nummer vorne sorgt für die Sortierung im Ordner.
2. **Kopfbereich ausfüllen:** `number` (fortlaufend, nicht doppelt), `difficulty` (`easy`, `medium` oder `hard`), optional `departments` (Zielgruppen, siehe unten) und `image` (Dateiname des Bildes).
3. **Texte schreiben:** Unter `# German` und `# English` jeweils die Abschnitte `## Title`, `## Topic`, `## Riddle`, `## Hint 1`, `## Hint 2`, `## Solution` und `## Key takeaway` (Titel, Thema, Rätsel, zwei Tipps, Lösung, Merksatz). Die Überschriften sind in beiden Sprachen gleich, nur der Text darunter ist deutsch oder englisch. `Topic` ist optional. Fehlt die englische Fassung noch, den Abschnitt einfach leer lassen: Die Karte erscheint dann in der englischen App auf Deutsch mit dem Hinweis „Only available in German“ und fehlt im englischen Druck-PDF.
4. **Bauen:** Im Hauptordner des Projekts `python3 tools/build.py` ausführen. Der Befehl prüft zuerst alle Geschichten und nennt Fehler mit Dateiname, zum Beispiel ein fehlendes Feld oder eine doppelte Nummer. Danach entstehen in `dist/`:
   - `Cyberstories_Game.html`, die Webapp als einzelne Datei
   - `Cyberstories_Cards_DE.pdf` und `Cyberstories_Cards_EN.pdf`, die Druckbögen
   - `index.html`, die Startseite des Server-Pakets mit Kartenzahl, Beispielkarten und Downloads

Nur prüfen ohne zu bauen: `python3 tools/build.py --check` (oder `npm run check`). Webapp und Startseite bauen, PDFs nicht anfassen: `python3 tools/build.py --no-pdf` (oder `npm run build:no-pdf`).

## Bilder

Bilder liegen als SVG-Dateien in `stories/images/`, Format 120 × 120 (`viewBox="0 0 120 120"`). Damit sie zum Stil passen, nutzen sie diese Klassen:

| Klasse | Wirkung |
|---|---|
| `k` | Linie in Textfarbe |
| `r` | Linie in Akzentfarbe (blau) |
| `kf` | in Textfarbe gefüllt |
| `rf` | in Akzentfarbe gefüllt |
| `w` | in Flächenfarbe gefüllt (zum Abdecken) |

Am einfachsten eine vorhandene Datei kopieren und anpassen. Ohne eigenes Bild nimmt die Karte das Platzhalter-Bild (Schild mit Fragezeichen).

## Gut zu wissen

- **Hervorhebungen:** `*kursiv*` und `**fett**` funktionieren in allen Texten. Ein Absatz entsteht durch eine Leerzeile.
- **Abteilungen:** Bekannt sind `production` (Produktion), `office` (Büro), `purchasing` (Einkauf und Buchhaltung), `sales` (Vertrieb und Außendienst) und `management` (Führung und IT). Mehrere werden mit Komma getrennt. Eine neue Abteilung (zum Beispiel `logistics`) erscheint automatisch als zusätzlicher Filter in der App, dort mit ihrem Namen aus der Datei.
- **Voraussetzungen:** Python 3 für die Webapp. Für die PDFs zusätzlich Node.js mit Playwright: im Hauptordner `npm install` und danach `npx playwright install chromium`.
