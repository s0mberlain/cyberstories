CYBERSTORIES - Server-Paket
===========================

Inhalt
  index.html                   Startseite (Deutsch/Englisch)
  Cyberstories_Game.html      Webspiel fuer die Spielleitung
  Cyberstories_Cards_DE.pdf   Karten zum Drucken, Deutsch
  Cyberstories_Cards_EN.pdf    Karten zum Drucken, Englisch

Installation
  Den Inhalt des Zips in ein Verzeichnis des Webservers entpacken,
  z. B. /var/www/html/cyberstories/ . Fertig.

  Es ist rein statisch: keine Datenbank, kein PHP, kein Node, keine
  Verbindung ins Internet. Schriften und Bilder sind eingebettet.
  Jeder Webserver passt (Apache, nginx, IIS, SharePoint-/Intranet-
  Bibliothek, GitHub Pages, ...).

  Kurztest lokal:  python3 -m http.server 8000   ->  http://localhost:8000

Hinweise
  - Die Startseite verlinkt alle Dateien relativ. Die vier Dateien
    muessen im selben Verzeichnis liegen.
  - Das Webspiel funktioniert auch ohne Server: Cyberstories_Game.html
    einfach per Doppelklick im Browser oeffnen.
  - Sprache, Fortschritt usw. speichert der Browser lokal. Es werden
    keine Daten an den Server gesendet.

-------------------------------------------------------------------

CYBERSTORIES - server package

Unzip into any folder of a web server (e.g. /var/www/html/cyberstories/).
Fully static: no database, no server-side code, no internet connection
needed. Fonts and images are embedded. Keep all four files in the same
folder. Local test: python3 -m http.server 8000 -> http://localhost:8000
