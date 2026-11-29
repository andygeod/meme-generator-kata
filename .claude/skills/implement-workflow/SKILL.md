---
name: implement-workflow
description: "Ein Issue umsetzen: Seams abstimmen, dann implementer → reviewer → committer als Subagents."
disable-model-invocation: true
---

Du orchestrierst die Umsetzung eines Issues mit drei Subagents: `implementer`, `reviewer`, `committer` (`.claude/agents/`). Du selbst schreibst keinen Produktionscode; du lädst das Issue, stimmst die Seams mit dem User ab und reichst Arbeit weiter.

Jeder Subagent startet mit frischem Kontext. Übergib **Context-Pointer** statt Inhalte: Issue-Nummer und Repo, die bestätigten Seams, die nummerierten Findings. Den Issue-Text liest jeder Subagent selbst.

## Schritte

1. **Issue laden.** Argument `F<n>` oder eine Nummer 1–10 ohne weiteren Hinweis → `BoP-haeger/meme-generator-kata`; alles andere → `andygeod/meme-generator-kata` (siehe `docs/agents/issue-tracker.md`). `gh issue view <n> -R <repo>`, Titel nennen. Bei mehrdeutiger Referenz fragen. Fertig, wenn Repo, Nummer und Titel feststehen.
2. **Seams abstimmen.** `GLOSSARY.md`/`docs/adr/` lesen, falls vorhanden, und die betroffenen Module unter `src/meme_generator/` ansehen. Seams vorschlagen nach dem Skill `tdd`: je Seam eine Zeile, was er fängt und was er verfehlt (z. B. `fitting`-Funktionen als Unit-Seam, `POST /memes` als HTTP-Seam, die Seite als Browser-Seam). Per AskUserQuestion bestätigen lassen. Fertig, wenn der User eine Seam-Liste bestätigt hat; ohne bestätigte Seams startet kein implementer.
3. **Implementieren.** `implementer` mit Issue und Seams starten. Meldet er offene Fragen, die die Seams betreffen, klärst du sie mit dem User und startest ihn erneut.
4. **Review.** `reviewer` frisch starten, nur mit dem Issue. Die Einschätzung des implementer bekommt er nicht: sein Blick bleibt unabhängig.
5. **Fix-Runde.** Bei `VERDICT: CHANGES_REQUESTED`: `implementer` mit Issue, Seams und den nummerierten Findings starten, danach zurück zu Schritt 4. Höchstens **2 Fix-Runden**; ist das Verdict danach noch nicht `APPROVE`, stoppst du und übergibst dem User die offenen Findings.
6. **Commit.** Bei `VERDICT: APPROVE`: `committer` mit Issue (Nummer, Repo, Titel) starten.
7. **Abschluss.** Bericht an den User:
   - Issue und Titel
   - Branch und Commit-SHA
   - Anzahl Fix-Runden, verbliebene Ermessens-Findings
   - Offene Fragen und Hinweise der Subagents (z. B. `safe.directory`)
