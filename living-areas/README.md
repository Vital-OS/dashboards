# Living Area Boards

Area-Boards für Epic [vitalos#27](https://github.com/nimmsel23/vitalos/issues/27)
(Child-Issues #28–#33). Früher unter `vitalos/prod/coordination/`; seit 2026-11-24
hier im Repo `nimmsel23/dashboards`, Branch **`engine`**.

Das ist **nicht** die Dev-Repo-Engine (`engine/*.py` → Pages je Repo) und **nicht**
die vos-Zentrale (Rollen-Dashboards).

Seit 2026-11-30 Publisher-Pattern: Kein Klonen der Sibling-Repos mehr.
Jedes Quell-Repo publiziert sein Evidence selbst (wiederverwendbarer Workflow
`nimmsel23/dashboards/.github/workflows/area-evidence.yml@engine`, Caller je Repo
unter dessen `.github/workflows/area-evidence.yml`) und schreibt
`area-evidence.json` auf den eigenen Branch `dashboard`. Der Konsument zieht
nur diese Dateien via GitHub-API.

## Lokal

```sh
cd ~/dev/dashboards-engine   # oder Clone von nimmsel23/dashboards @ engine
python3 living-areas/pull-evidence.py   # Bundles → living-areas/bundles/ (GH_TOKEN optional)
python3 living-areas/gen-boards.py     # Bundles → boards/*.md + BOARDS.md
```

Keine Sibling-Pfade, kein `BOARDS_HOME`/`VITALOS_ROOT` mehr. Quellen (Repo,
Branch, Board-Zuordnung, Issue-Links) stehen zentral in
[`repos.json`](repos.json) — beim Umzug eines Repos nur das `repo`-Feld ändern.

## CI

Workflow: [`.github/workflows/living-areas.yml`](../.github/workflows/living-areas.yml)
(Mo 05:25 UTC + `workflow_dispatch`, nach den Publisher-Läufen :03–:15).
Repo-Secret **`SYNC_TOKEN`** weiter nötig, aber nur noch für `pull-evidence.py`
(private Sibling-Repos lesen) — es wird nichts geklont und nichts in den
Sibling-Repos geschrieben.

## HTML-Ansicht (privat, Vercel-Preview)

```sh
python3 living-areas/render-html.py          # -> living-areas/site/ (nur Standardbibliothek, nicht eingecheckt)
living-areas/deploy-preview.sh               # rendert und legt einen Preview auf vitalos-development an
```

Der Preview liegt hinter Vercel-SSO (nur eingeloggte Teammitglieder), nie Production und nie `gh-pages`;
`deploy-preview.sh` verweigert `--prod`. Vercel-Hobby erlaubt 100 Deployments pro Tag, bei Überschreitung
meldet die CLI „Resource is limited - try again in 1 day“.

## Output

| Pfad | Zweck |
| --- | --- |
| `boards/*.md` | generierte Area-Boards |
| `BOARDS.md` | Index |
| `bundles/*.json` | gezogene Evidence-Bundles (Artefakt, regenerierbar) |
| `repos.json` | Quellen-/Board-Registry |
| `pull-evidence.py` | Bundle-Konsument (API) |
| `gen-boards.py` | Generator (Bundle → Board) |

Fehlende Bundles sind unkritisch: Das Board zeigt dann `fehlt` inkl. Hinweis
auf den Publisher-Workflow statt abzubrechen.
