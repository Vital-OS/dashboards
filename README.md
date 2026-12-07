# dashboards @ engine

Engine für die **Living Dashboards** der VitalOS-Dev-Repos. Jedes Repo bekommt unter
`https://nimmsel23.github.io/<repo>/` ein Dashboard im Stil des VitalOS-CEO-Dashboards.

Dieser Branch (`engine`) ist unabhängig vom Branch `gh-pages` (Master-Dashboard) dieses Repos.

**Area Living Boards** (Epic vitalos#27–#33, früher `vitalos/prod/coordination/`):
siehe [`living-areas/`](living-areas/README.md) + Workflow `living-areas.yml`.

## Wie es läuft

| Schritt | Wer | Was |
| --- | --- | --- |
| Evidenz | `engine/collect.py` | git (dev/master-Abstand, Commits, Aktivität), Actions-Läufe, Issues, PRs, Docs-Auszüge, Firebase-Sites |
| Changelog | `engine/changelog.py` | Produkt-Commits des **aufrufenden** Dev-Repos (`GITHUB_REPOSITORY`), nicht fest vitalos |
| Ampel | `engine/assess.py` (Regeln) | rot = CI auf dev/master rot (≤14 Tage) oder dev/master divergiert · gelb = Promotion hängt >24 h, PR >7 Tage |
| Lagebild | Gemini (`GEMINI_API_KEY`), jeder Lauf | Headline, Lage, Auffälligkeiten, ≤3 nächste Schritte, offene Owner-Fragen — nur aus Evidenz |
| App-Funktionsinventur | Claude Code Action (`CLAUDE_CODE_OAUTH_TOKEN`), montags | prüft konfigurierte Views/Routes und schreibt `inventory.md` mit Belegen |
| Produktkontext und View-Audits | `engine/render.py`, bei jedem Lauf | zeigt `PRODUCT.md` sowie Links auf `src/views/**/AUDIT.md` am geprüften Commit; die Inventur gleicht beides mit Navigation und Code ab |
| Lage-Issue | `engine/issue.py` | genau ein Issue (Label `dashboard`), öffnet nur bei Regel-Rot, schließt sich bei Grün/Gelb |
| Zustand | Branch `dashboard` im Ziel-Repo | `index.html`, `dashboard.json`, `inventory.md`, `inventory.meta.json` — Gedächtnis für den nächsten Lauf. LFS-Payloads werden nicht ausgecheckt (`GIT_LFS_SKIP_SMUDGE`); ein fehlendes Objekt bricht den Lauf nicht ab |
| Pages | Jekyll über `docs/` + Dashboard als `/index.html` | eine vorhandene docs-Startseite wandert nach `/docs.html` |

## App-Funktionsinventur

Dev-Repos können `.dashboard/inventory.yml` bereitstellen. Darin stehen App-Name,
Quellwurzeln, Navigation/Router und bekannte Views/Einstiege. Die montägliche
Claude-Aktualisierung prüft diese Hinweise gegen den aktiven Code und speichert
`inventory.md` samt `inventory.meta.json` dauerhaft im `dashboard`-Zweig. Die
Dashboard-Seite zeigt die letzte erfolgreiche Inventur auch dann weiter, wenn
ein späterer Lauf übersprungen wird oder fehlschlägt. Der Bericht muss
Navigation/Routes mit existierenden Views abgleichen; eine vorhandene Datei
allein ist kein Beleg für eine erreichbare Funktion.
Aus der Inventur werden keine Feature-Issues automatisch angelegt oder geändert;
der Bericht ist zunächst eine lesbare Bestandsaufnahme im Dashboard.

Aufrufer müssen `CLAUDE_CODE_OAUTH_TOKEN` und `GEMINI_API_KEY` explizit in den
reusable workflow übergeben. Workflow-Logs zeigen nur, ob die Zugangsdaten
verfügbar sind; Werte dürfen nicht ausgegeben werden.

Die KI löst nie Alarm aus — Ampel und Issue kommen nur aus Regeln.
`dev`/`master` werden nie beschrieben (würde die Auto-Promotion blockieren).

## Neues Repo anschließen

1. `templates/dashboard.yml` nach `.github/workflows/dashboard.yml` im Ziel-Repo (auf `dev`).
2. Pages-Quelle auf „GitHub Actions“: `gh api -X POST repos/nimmsel23/<repo>/pages -f build_type=workflow`
   (bestehende Seite: `-X PUT`).
3. Environment `github-pages`: Branches `dev` und `master` erlauben.
4. Secrets: `GEMINI_API_KEY` (für Lagebild), `CLAUDE_CODE_OAUTH_TOKEN` (optional, Funktionsinventur;
   erzeugen mit `claude setup-token`).

Lokal testen (im Ziel-Repo):

```sh
python3 ~/dev/dashboards-engine/engine/collect.py --repo nimmsel23/<repo> --out /tmp/ev.json
python3 ~/dev/dashboards-engine/engine/assess.py --evidence /tmp/ev.json --state /tmp/state --out /tmp/as.json
python3 ~/dev/dashboards-engine/engine/render.py --evidence /tmp/ev.json --assessment /tmp/as.json --state /tmp/state --out /tmp/out
```
