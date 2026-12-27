# Takt der Living Dashboards und Stand der KI-Teile (Stand 2026-12-27)

## Entscheidung: wöchentlich statt täglich

Die Aufrufer-Workflows (`.github/workflows/dashboard.yml` in jedem Dev-Repo) liefen bisher täglich
(`40 4 * * 0,2-6`), montags zusätzlich mit Tiefenanalyse (`40 4 * * 1`), außerdem bei Push auf `master`.
Jeder Lauf schreibt einen Bot-Commit auf den Branch `dashboard`. In `fuel-dev` waren das bis Ende
2026 **115 Commits** (13.11.–27.12.). Das war die gewollte Testphase und ist abgeschlossen.

**Neu:** nur noch der Montagslauf (mit Tiefenanalyse) plus der Lauf bei Push auf `master`.
Die Zeile `0,2-6` fällt weg. Der Zeitplan muss pro Repo geändert werden, die Engine kann ihn nicht
zentral steuern (`schedule` läuft im Aufrufer-Repo).

| Repo | Stand |
| --- | --- |
| `fuel-dev` | umgestellt (Branch `chore/dashboard-weekly`, PR offen/zu mergen) |
| `coach-dev`, `coach-review-dev`, `journal-dev-voice`, `learn-dev`, `habits-dev`, `plan-dashboard-inventory`, `vitalos` | **noch täglich** — gleiche Änderung nötig |

## Befund: die KI-Teile laufen faktisch nicht (am Beispiel fuel-dev)

Belegt aus dem Branch `dashboard` von `fuel-dev`:

- **Lagebild (Gemini, "jeder Lauf")**: bis 2026-11-25 stehen KI-Texte in den Commit-Titeln (29 Läufe),
  seit dem 2026-11-25 lauten alle 86 Läufe `… - ohne KI`. In `dashboard.json` ist `assessment.ai` leer.
  Ursache **nicht untersucht** (Verdacht: `GEMINI_API_KEY` fehlt/abgelaufen/Kontingent — unbelegt).
- **Funktionsinventur / Tiefenanalyse (Claude, montags)**: `inventory.meta.json` zeigt
  `status: failed` (Versuch 2026-12-21, Quelle `29d4c77`), **nie** ein `last_success_at`. Es gibt keine
  `inventory.md` im Branch. Die Tiefenanalyse war eine Zeit lang nicht ausführbar, wurde repariert und
  seither nicht mehr geprüft — der Erfolg ist für fuel-dev nicht belegt.
- **Ampel selbst funktioniert**: aktuell rot, weil `Check (Fuel)` auf `master` fehlschlägt (`3e440e0`).
  Das ist ein echtes Signal und kein Dashboard-Fehler.

Daraus folgt: Vor einem Rollout auf alle Repos einmal manuell prüfen
(`workflow_dispatch` mit `deep: true` in `fuel-dev`), warum die Inventur scheitert, und ob die
Gemini-Lagebilder wieder erzeugt werden.

## Ideen: die Dashboards in die agentische Arbeit einweben (Vorschläge, nichts davon gebaut)

- **Maschinenlesbar nutzen:** `dashboard.json` ist bereits strukturiert (`evidence`, `assessment`,
  `inventory`, `view_audits`). Agenten könnten es beim Session-Start lesen statt Git/Actions neu zu
  erheben (ein Aufruf statt vieler).
- **Release-Gate:** `vos-release` könnte vor dem Pin die Ampel des Moduls lesen und bei Rot warnen
  (nicht blockieren), z. B. "Check auf master rot".
- **Tiefenanalyse → Arbeitsvorrat:** Die Inventur legt Issues an (Ausbaustufen, vergessene Schätze).
  Der Org-Bot und `work_state` könnten diese Issues als Backlog für Agenten aufnehmen.
- **Wöchentlicher Bericht statt Tagesrauschen:** Der Montagslauf passt zur Sonntags-/Montagsrunde
  (Door War / Tent); Ampelwechsel der Woche als Zeile im Report.
- **Weitere Funktionen** (offen für Daniels Priorisierung): Abhängigkeits-/Pin-Drift zwischen
  Meta-Repo und coach-dev anzeigen, Dependabot-Stand, Deploy-Alter pro Hosting-Site.
