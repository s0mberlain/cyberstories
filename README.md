# Cyberstories

**A riddle card game for cyber security awareness, in German and English.**

Cyberstories works like the well-known Black Stories: each card describes the strange outcome of a security incident. The game master knows the solution; the group may only ask questions that can be answered with yes or no. Step by step, they work out what happened and which mistake made it possible. The debrief afterwards asks the real question: could this happen here too?

The game is meant for every employee in a company, with or without an IT background. Most stories take place in an engineering and manufacturing company, but they carry over to any industry.

![Card overview in the web app](docs/screenshot-overview.png)

## What's included

- **60 cards**, each with a riddle, two graded hints, a solution and a key takeaway, in German and English
- **Web app for the game master:** show the riddle large on a projector, count questions, run a timer, reveal hints and the solution with a click. It is a single HTML file that runs in the browser without a server or internet connection. Fonts are embedded, so the app makes no external requests.
- **Print templates** as PDF for double-sided printing and cutting out
- **Rules** in [English](docs/Rules_EN.md) and [German](docs/Rules_DE.md)

Topics range from phishing, invoice fraud and deepfakes to passwords, updates and backups, remote maintenance in production, building access and handling company devices when working from home. Nine cards are based on publicly known incidents (nos. 5, 17, 24, 33, 38, 41, 42, 54 and 56).

## Quick start

### Hosted Version
A hosted version can be found at [Cyberstories](https://cyberstories.eu)

### Play in the browser

Download [`dist/Cyberstories_Game.html`](dist/Cyberstories_Game.html) and open it with a double-click. Switch between German and English with DE / EN at the top right.

![Game view with question counter, timer and hints](docs/screenshot-game.png)

**Keyboard shortcuts in the game view:** `F` count a question · `T` show a hint · `L` reveal the solution · `Space` timer · `←` `→` previous / next card

"Peek at the solution" shows the game master the solution in advance. Only use it while the screen is not visible to the group.

### Print the cards

- [`dist/Cyberstories_Cards_EN.pdf`](dist/Cyberstories_Cards_EN.pdf) (English)
- [`dist/Cyberstories_Cards_DE.pdf`](dist/Cyberstories_Cards_DE.pdf) (German)

Print double-sided, flip on the long edge, at actual size. The backs are already mirrored to match. Cut along the crop marks; each card is 95 × 138 mm. Print a test sheet first, since some printers shift slightly in duplex mode.

![Print sheet with four cards](docs/screenshot-print-sheet.png)

### Host it on your intranet

The `dist/` folder is a ready-made server package: [`index.html`](dist/index.html) is a bilingual start page with instructions, a link to the web app and the print PDFs for download. Copy the contents of the folder into any directory on a web server (Apache, nginx, IIS, a SharePoint library). Everything is static: no database, no server-side code, no internet connection. Keep the files together in the same folder; details are in [`dist/README.txt`](dist/README.txt).

### Host it publicly with a legal notice and privacy policy

The package in `dist/` contains no legal notice (Impressum). If your public site needs one, copy `tools/imprint.example.json` to `tools/imprint.json`, fill it in and run `python3 tools/build.py --no-pdf`. This creates `site/`, the same package with your legal notice on the start page and a link to it in the web app. Upload the contents of `site/`.

To add a privacy policy as well, copy `tools/privacy.example.json` to `tools/privacy.json` and fill it in before building. `ip_logging` is `full`, `shortened` or `none`; `log_days` is how long the server keeps its logs. The texts are in `tools/privacy_de.html` and `tools/privacy_en.html`. They assume a static site on a host within the EU/EEA, without a CDN or analytics, so check that they match your setup.

`tools/imprint.json`, `tools/privacy.json` and `site/` are ignored by Git, so your details stay out of the repository.

## Project structure

```
cyberstories/
├── stories/              One file per card (German and English)
│   ├── _template.md      Template for new stories
│   └── images/           One SVG illustration per card, plus a placeholder
├── tools/                Build script, templates for app, start page and print
│   └── fonts/            Embedded fonts with their licenses
├── dist/                 Start page, web app and print PDFs (generated)
└── docs/                 Rules, authoring guide and screenshots
```

The files in `stories/` are the single source of truth. Everything in `dist/` is generated from them and should not be edited by hand.

## Adding a story

1. Copy `stories/_template.md`, for example to `stories/061-the-fake-courier.md`
2. Fill in the front matter and write the texts under `# German` and `# English`
3. Optionally add an SVG illustration to `stories/images/`
4. Run `python3 tools/build.py`

A story file looks like this (shortened):

```markdown
---
number: 21
difficulty: easy                 # easy, medium or hard
departments: office, purchasing  # filters in the web app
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

## Riddle
Monday morning: someone in accounting opens an invoice. By Wednesday, every production line in the plant has stopped.

## Hint 1
…
```

Both language sections use the same headings: `Title`, `Topic` (optional), `Riddle`, `Hint 1`, `Hint 2`, `Solution` and `Key takeaway`. The known departments are `production`, `office`, `purchasing`, `sales` and `management`; any other name appears as an extra filter in the app.

If a language section is left empty, the app shows the card in the other language with a notice, and the card is left out of that language's print PDF. Cards without their own illustration get a placeholder. The full authoring guide is in [docs/NEW_STORY.md](docs/NEW_STORY.md) (German).

## Building

Requirements:

- **Python 3** (no extra packages) for checking the stories and building the web app
- **Node.js** with Playwright for the print PDFs

```bash
npm install                       # once, installs Playwright
npx playwright install chromium   # once, downloads the browser for the PDF export

python3 tools/build.py            # check and build everything   (npm run build)
python3 tools/build.py --check    # check only                   (npm run check)
python3 tools/build.py --no-pdf   # build without the PDFs       (npm run build:no-pdf)
```

Before building, the script checks every story and reports problems with the file name, such as a missing section, an invalid difficulty or a duplicate number. Its messages are in German.

## Design

Calm light surfaces (the web app also has a dark mode) with a blue accent, consistent across the cards, the web app and the start page. The illustrations are simple line drawings on a 120 × 120 canvas and use a handful of CSS classes (`k` line in text colour, `r` line in accent colour, `kf` and `rf` filled, `w` surface colour), so new illustrations match the style automatically. The fonts are Inter and JetBrains Mono (both SIL Open Font License 1.1). They are stored as WOFF2 with their license texts in `tools/fonts/` and embedded into the web app and PDFs at build time, so no fonts are loaded from Google Fonts or any other server.

## License

Stories, images and texts: [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), credit "Cyberstories contributors", non-commercial. Code and templates: MIT. Fonts: SIL Open Font License 1.1. Details in [LICENSE.md](LICENSE.md).
