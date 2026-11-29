---
name: implement-workflow
description: "Ein Issue umsetzen: Seams abstimmen, dann implementer → reviewer → committer als Subagents."
disable-model-invocation: true
---

Du orchestrierst die Umsetzung eines Issues mit drei Subagents: `implementer`, `reviewer`, `committer` (`.claude/agents/`). Du selbst schreibst keinen Produktionscode; du lädst das Issue, stimmst die Seams mit dem User ab und reichst Arbeit weiter.

Jeder Subagent startet mit frischem Kontext. Übergib **Context-Pointer** statt Inhalte: Issue-Nummer und Repo, die bestätigten Seams, die Finding-IDs. Den Issue-Text liest jeder Subagent selbst.

## Findings-Log

Findings leben im **Findings-Log** `.review/findings.json`, bedient über `uv run python .claude/hooks/review_findings.py <befehl>` (Befehle: `--help`). Der reviewer legt Findings priorisiert an (`critical`, `major`, `minor`) und schließt sie; der implementer quittiert jedes mit `fix` oder `dispute`. Das **Gate** (`gate`) ist grün, wenn jedes `critical`/`major`-Finding `closed` ist; `minor` darf offen bleiben.

Ein PreToolUse-Hook (`.claude/settings.json`) ruft beim Start des `committer` das Gate auf und blockt ihn, solange es rot ist. Der Commit ist die Übergabe ins Human-Review: dort kommen nur noch minor-Findings an.

## Schritte

1. **Issue laden.** Alle Issues liegen in `andygeod/meme-generator-kata`; `F<n>` ist dort Issue #<n> (siehe `docs/agents/issue-tracker.md`). `gh issue view <n> -R andygeod/meme-generator-kata`, Titel nennen. Bei mehrdeutiger Referenz fragen. Fertig, wenn Repo, Nummer und Titel feststehen.
2. **Seams abstimmen.** `GLOSSARY.md`/`docs/adr/` lesen, falls vorhanden, und die betroffenen Module unter `src/meme_generator/` ansehen. Seams vorschlagen nach dem Skill `tdd`: je Seam eine Zeile, was er fängt und was er verfehlt (z. B. `fitting`-Funktionen als Unit-Seam, `POST /memes` als HTTP-Seam, die Seite als Browser-Seam). Per AskUserQuestion bestätigen lassen. Fertig, wenn der User eine Seam-Liste bestätigt hat; ohne bestätigte Seams startet kein implementer.
3. **Implementieren.** `review_findings.py init <n>` anlegen. Meldet es ein aktives Log eines anderen Issues, fragst du den User, ob es archiviert werden darf. Dann `implementer` mit Issue und Seams starten. Meldet er offene Fragen, die die Seams betreffen, klärst du sie mit dem User und startest ihn erneut.
4. **Review.** `reviewer` frisch starten, nur mit dem Issue. Die Einschätzung des implementer bekommt er nicht: sein Blick bleibt unabhängig. Das Findings-Log liest er selbst.
5. **Fix-Runde.** Bei `VERDICT: CHANGES_REQUESTED`: `review_findings.py round` ausführen; es zählt die Runde und bricht nach der **3. Fix-Runde** ab. Dann `implementer` mit Issue, Seams und den IDs der nicht geschlossenen Findings starten, danach zurück zu Schritt 4. Bricht `round` ab, eskalierst du: `review_findings.py list --unresolved` an den User, er entscheidet je Finding, ob es noch gelöst wird oder abgeschlossen ist:
   - **Abschließen:** `close <id> --note "User: <Begründung>"`. Sind danach keine Findings mehr zu lösen, weiter mit Schritt 6.
   - **Noch lösen:** `implementer` mit Issue, Seams und den IDs der gewählten Findings starten, danach zurück zu Schritt 4.

   Nach der Eskalation bricht `round` bei jedem weiteren `CHANGES_REQUESTED` sofort wieder ab. Jede weitere Fix-Runde geht deshalb wieder über die Entscheidung des Users.
6. **Commit.** Bei `VERDICT: APPROVE`: `committer` mit Issue (Nummer, Repo, Titel) starten. Blockt ihn der Hook, gilt die Gate-Ausgabe als `CHANGES_REQUESTED`: weiter mit Schritt 5. Nach dem Commit `review_findings.py archive`.
7. **Abschluss.** Bericht an den User:
   - Issue und Titel
   - Branch und Commit-SHA
   - Anzahl Fix-Runden, die verbliebenen minor-Findings aus `list --unresolved` (vor dem Archivieren)
   - Offene Fragen und Hinweise der Subagents (z. B. `safe.directory`)
