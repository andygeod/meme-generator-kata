# Meme Generator

Web-App, die eine Caption (Top text, Bottom text) im Meme-Stil auf ein hochgeladenes Bild schreibt. Python 3.13, FastAPI, Pillow, verwaltet mit uv. Alle Befehle laufen in diesem Ordner. Offene Anforderungen F1–F10 stehen als [Issues](https://github.com/andygeod/meme-generator-kata/issues) im Fork `andygeod/meme-generator-kata`, Issue-Nummer = F-Nummer: `gh issue view <n> -R andygeod/meme-generator-kata`. Es sind Kopien der Issues aus `BoP-haeger/meme-generator-kata`.

## Aufbau

| Pfad | Inhalt |
| ---- | ------ |
| `src/meme_generator/app.py` | FastAPI-App: `GET /` (Seite), `POST /memes`, `GET /health` |
| `src/meme_generator/index.html` | Die Seite: eine Datei mit HTML, CSS und JavaScript, ohne Build-Schritt |
| `src/meme_generator/rendering.py` | Zeichnet die Caption auf das Bild |
| `src/meme_generator/caption_rules.py` | Regeln für Top text und Bottom text: Zeichen des Fonts, Steuerzeichen, Länge |
| `src/meme_generator/fitting.py` | Schriftgröße und Randbreite |
| `src/meme_generator/limits.py` | Grenzwerte; angewendet werden bisher `MULTIPART_SPOOL_BYTES` und `MAX_TEXT_CHARS` |
| `src/meme_generator/logs.py` | Logger, bisher unbenutzt |
| `assets/fonts/` | Font Anton und seine Lizenz |
| `tests/` | Unit-Tests, ohne Server und Browser |
| `e2e/` | Tests gegen einen echten Server, über HTTP und im Browser (pytest-playwright) |
| `e2e/fixtures/` | Testbilder |

## Aufsetzen

```sh
uv sync
uv run playwright install chromium
```

## Start

```sh
uv run python -m meme_generator
```

Läuft auf <http://127.0.0.1:8000>. Umgebungsvariablen: `MEME_PORT`, `MEME_HOST`, `MEME_DOCS_ENABLED=false` schaltet die Swagger UI unter `/docs` ab.

## Tests

| Befehl | Was |
| ------ | --- |
| `uv run pytest` | Unit-Tests in `tests/` |
| `uv run pytest e2e` | Startet den Server selbst auf einem freien Port, dann HTTP- und Browser-Tests (Chromium, headless) |
| `uv run pytest e2e --video on --output videos --slowmo 500` | Dasselbe, mit einem Video je Browser-Test in `videos/<test>/video.webm`; ohne `--slowmo` fehlt das Ergebnis oft im Video |
| `uv run pytest e2e --headed --slowmo 500` | Browser sichtbar und verlangsamt |
| `uv run ruff check .`, `uv run ruff format --check .`, `uv run pyright` | Lint, Formatierung, Typen (strict) |

- Jeder pytest-Lauf leert zuerst sein Ausgabeverzeichnis (`--output`, Standard `test-results/`), auch `uv run pytest`. Videos deshalb immer mit `--output videos` aufnehmen, sonst löscht der nächste Testlauf sie.
- Die Fixture `base_url` in `e2e/conftest.py` startet den Server. In Browser-Tests öffnet `page.goto("/")` deshalb diesen Server.
- Browser-Tests und Videos haben 800 × 1000 px (`VIEWPORT` in `e2e/conftest.py`): Formular und ein quadratisches Meme passen ohne Scrollen ins Bild.

## Agent skills

### Implementierung

Issues setzt `/implement-workflow <n>` um: Seams mit dem User abstimmen, dann `implementer` → `reviewer` → Gate → Human Review → `committer` (Commit auf `f<n>-…`-Branch) → Push und Pull Request. Status (Project `meme-generator-kata`: `In Progress`, `Review`) und kurze Fortschrittskommentare im Issue setzt der Workflow selbst; `Done` setzt nur der User, indem er den PR merged. Findings laufen über das Findings-Log (`.claude/hooks/review_findings.py`); ein Hook wertet nach jedem reviewer das Gate aus, ins Human Review kommt nur, wer keine offenen `critical`/`major`-Findings hat. Nach höchstens 3 Fix-Runden entscheidet der User. Ablauf als Diagramm: `docs/agents/implement-workflow.md`. See `.claude/skills/implement-workflow/SKILL.md`.

### Issue tracker

GitHub Issues im Fork `andygeod/meme-generator-kata` (per `gh`), auch die Anforderungen F1–F10 (#1–#10). In `BoP-haeger/meme-generator-kata` wird nie geschrieben. See `docs/agents/issue-tracker.md`.

### Triage labels

Die fünf Standard-Labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` und `docs/adr/` im Projektordner, werden bei Bedarf angelegt. See `docs/agents/domain.md`.
