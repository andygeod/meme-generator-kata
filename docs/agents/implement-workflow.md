# /implement-workflow

Ablauf des Skills `.claude/skills/implement-workflow/SKILL.md`, reduziert auf das Wesentliche.

```mermaid
flowchart TD
  issue["Issue laden"] --> seams{"User bestätigt Seams?"}
  seams -- nein --> seams
  seams -- ja --> impl[["implementer"]]
  impl --> rev[["reviewer"]]
  rev --> gate{"Gate grün?"}
  gate -- nein --> runde{"Fix-Runde ≤ 3?"}
  runde -- ja --> impl
  runde -- nein --> human
  gate -- ja --> human{"Human Review<br/>(User)"}
  human -- "Änderungen nötig" --> impl
  human -- "freigegeben" --> com[["committer"]]
  com --> pr["Push, Pull Request<br/>Status Review"]
  pr --> accept(["Abnahme: User merged PR<br/>Status Done"])
```

- `[[…]]`: Subagent, `{…}`: Entscheidung
- Gate: grün, wenn kein `critical`/`major`-Finding mehr offen ist. Ein SubagentStop-Hook wertet es aus, sobald der reviewer fertig ist (PostToolUse würde schon beim Start des Hintergrund-Agents feuern). Entscheidend ist der Exit-Code von `review_findings.py gate`, den der Orchestrator danach selbst prüft. Ein PreToolUse-Hook vor dem committer prüft es noch einmal.
- Issue: Der Orchestrator setzt im Project `meme-generator-kata` den Status `In Progress` (ab Implementierung) und `Review` (ab PR) und kommentiert jeden Meilenstein kurz im Issue. `Done` setzt nur der User, indem er den PR merged.
- Human Review: Der User sieht Diff, Checks und die offenen Findings. Nach 3 Fix-Runden entscheidet er hier auch über noch offene critical/major-Findings: lösen lassen oder mit Begründung schließen. Neue Punkte landen als Findings (`--axis human`) im Findings-Log.
