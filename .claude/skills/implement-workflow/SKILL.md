---
name: implement-workflow
description: "Ein Issue umsetzen: Seams abstimmen, dann implementer → reviewer → Gate → Human Review → committer → Pull Request; Status und Fortschritt im Issue."
disable-model-invocation: true
---

Du orchestrierst die Umsetzung eines Issues mit drei Subagents: `implementer`, `reviewer`, `committer` (`.claude/agents/`). Du selbst schreibst keinen Produktionscode; du lädst das Issue, stimmst Seams und Human Review mit dem User ab und reichst Arbeit weiter.

Jeder Subagent startet mit frischem Kontext. Übergib **Context-Pointer** statt Inhalte: Issue-Nummer und Repo, die bestätigten Seams, die Finding-IDs. Den Issue-Text liest jeder Subagent selbst.

## Findings-Log und Gate

Findings leben im **Findings-Log** `.review/findings.json`, bedient über `uv run python .claude/hooks/review_findings.py <befehl>` (Befehle: `--help`). Der reviewer legt Findings priorisiert an (`critical`, `major`, `minor`) und schließt sie; der implementer quittiert jedes mit `fix` oder `dispute`. Das **Gate** (`gate`) ist grün, wenn jedes `critical`/`major`-Finding `closed` ist; `minor` darf offen bleiben.

Das Gate steht zwischen maschinellem und Human Review. Ein SubagentStop-Hook (`.claude/settings.json`) wertet es aus, sobald der `reviewer` wirklich fertig ist, und lässt ihn den Bericht an seine Rückgabe hängen: `GATE: PASS` oder `GATE: FAIL` mit den offenen Findings. Weil der reviewer im Hintergrund läuft, kommt seine Rückgabe erst mit der Benachrichtigung, dass er fertig ist; die Antwort beim Start („async launched“) ist noch kein Ergebnis. Was weitergeht, entscheidet der Exit-Code von `review_findings.py gate`, nicht das `VERDICT` des reviewer. Ins Human Review kommen so nur Änderungen ohne offene critical/major-Findings. Ein PreToolUse-Hook blockt zusätzlich den `committer`, solange das Gate rot ist.

## Issue: Status und Fortschrittskommentare

Das Issue spiegelt den Stand der Arbeit, ohne dass der User fragen muss. Beides erledigst du selbst, ohne Rückfrage; Befehle und IDs: **Project board (Status)** in `docs/agents/issue-tracker.md`.

- **Status** im Project `meme-generator-kata`: `In Progress` ab Schritt 3, `Review` ab dem Pull Request (Schritt 8). `Done` ist die Abnahme und gehört dem User: Er merged den PR und schließt damit das Issue. Du lässt `Done`, das Schließen des Issues und den Merge stets dem User.
- **Fortschrittskommentar** per `gh issue comment <n> -R andygeod/meme-generator-kata`: Deutsch, 1–4 Zeilen, beginnt mit `**implement-workflow:**`, sagt was passiert ist und was als Nächstes kommt. Findings nur als ID mit Priorität, keine Diffs. Je Meilenstein genau ein Kommentar; die Schritte unten nennen sie.
- Schlägt ein `gh`-Aufruf fehl, läuft der Workflow weiter; den Fehler nennst du im Abschluss.

## Schritte

1. **Issue laden.** Alle Issues liegen in `andygeod/meme-generator-kata`; `F<n>` ist dort Issue #<n> (siehe `docs/agents/issue-tracker.md`). `gh issue view <n> -R andygeod/meme-generator-kata`, Titel nennen. Bei mehrdeutiger Referenz fragen. Fertig, wenn Repo, Nummer und Titel feststehen.
2. **Seams abstimmen.** `GLOSSARY.md`/`docs/adr/` lesen, falls vorhanden, und die betroffenen Module unter `src/meme_generator/` ansehen. Seams vorschlagen nach dem Skill `tdd`: je Seam eine Zeile, was er fängt und was er verfehlt (z. B. `fitting`-Funktionen als Unit-Seam, `POST /memes` als HTTP-Seam, die Seite als Browser-Seam). Per AskUserQuestion bestätigen lassen. Fertig, wenn der User eine Seam-Liste bestätigt hat; ohne bestätigte Seams startet kein implementer.
3. **Implementieren.** `review_findings.py init <n>` anlegen. Meldet es ein aktives Log eines anderen Issues, fragst du den User, ob es archiviert werden darf. Status `In Progress`, Fortschrittskommentar mit den bestätigten Seams. Dann `implementer` mit Issue und Seams starten. Meldet er offene Fragen, die die Seams betreffen, klärst du sie mit dem User und startest ihn erneut.
4. **Maschinelles Review.** `reviewer` frisch starten, nur mit dem Issue. Die Einschätzung des implementer bekommt er nicht: sein Blick bleibt unabhängig. Das Findings-Log liest er selbst.
5. **Gate.** Erst wenn die Benachrichtigung kommt, dass der reviewer fertig ist, `review_findings.py gate` ausführen. Fortschrittskommentar: Runde, `PASS`/`FAIL`, offene Findings je Priorität. Exit 1 (`GATE: FAIL`) → Schritt 6, Exit 0 (`GATE: PASS`) → Schritt 7. Der `GATE:`-Block in der Rückgabe des reviewer dient nur zur Kontrolle; weicht er ab, gilt der eigene Aufruf.
6. **Fix-Runde.** `review_findings.py round` ausführen; es zählt die Runde und bricht nach der **3. Fix-Runde** ab. Dann `implementer` mit Issue, Seams und den IDs der nicht geschlossenen Findings starten, danach zurück zu Schritt 4. Bricht `round` ab, geht es mit dem roten Gate ins Human Review (Schritt 7). Weil `round` danach bei jedem weiteren `GATE: FAIL` sofort wieder abbricht, geht jede weitere Fix-Runde über den User.
7. **Human Review.** Der User ist der Human Reviewer; er entscheidet hier auch über Findings, die nach 3 Fix-Runden noch offen sind. Ihm vorlegen: `git diff --stat HEAD` mit den untracked Dateien, die Checks aus dem Bericht des reviewer und `list --unresolved` (nach grünem Gate nur minor-Findings, nach abgebrochenem `round` auch critical/major). Per AskUserQuestion: **Freigeben** oder **Änderungen nötig**.
   - **Freigeben:** Jedes noch offene critical/major-Finding mit `close <id> --note "User: <Begründung>"` schließen, die Begründung kommt vom User. Dann weiter mit Schritt 8.
   - **Änderungen nötig:** Der User nennt, welche offenen Findings gelöst werden; für den Rest gilt `close <id> --note "User: …"`. Neue Punkte des Users mit `add --axis human --severity <critical|major|minor> --where <ort> --text "<Punkt>"` anlegen; die Priorität legt der User fest, ohne Angabe `major`. Fortschrittskommentar: Human Review verlangt Änderungen, mit den IDs. Dann `implementer` mit Issue, Seams und diesen IDs starten (ohne `round`), danach zurück zu Schritt 4.
8. **Commit und Pull Request.** `committer` mit Issue (Nummer, Repo, Titel) starten. Blockt ihn der PreToolUse-Hook, weiter mit Schritt 6. Nach dem Commit `review_findings.py list --unresolved` für den Abschluss festhalten, dann `review_findings.py archive`. Danach selbst:
   - `git push -u origin <branch>`
   - `gh pr create -R andygeod/meme-generator-kata --base main --head <branch>`: Titel = Commit-Betreff, Body nach Skill `pr` mit den Checks aus dem Bericht des reviewer, darunter `Closes #<n>` und die Attribution-Zeile für PRs. `-R` und `--base` sind Pflicht, sonst zielt `gh` auf das Upstream-Repo.
   - Status `Review`, Fortschrittskommentar mit PR-Link: wartet auf Abnahme durch den User.

   Fertig, wenn der PR existiert und das Issue auf `Review` steht.
9. **Abschluss.** Bericht an den User:
   - Issue und Titel
   - Branch, Commit-SHA und PR-Link; Abnahme heißt: PR mergen (setzt das Issue auf `Done`)
   - Anzahl Fix-Runden, die verbliebenen minor-Findings aus `list --unresolved` (vor dem Archivieren)
   - Offene Fragen und Hinweise der Subagents (z. B. `safe.directory`), fehlgeschlagene `gh`-Aufrufe
