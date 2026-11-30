# Pending Workflows — Installation durch lokalen Agenten (mit gh)

Diese Dateien konnten nicht direkt committed werden: Das Token des
Remote-Agenten hat keine "Workflows"-Berechtigung (Schreiben unter
`.github/workflows/` → 403 insufficient scopes). Alle anderen Dateien des
Publisher-Patterns liegen bereits an ihrem Zielort (siehe
`living-areas/README.md`).

**Aufgabe für den nächste lokalen Agenten:** Die folgenden Dateien an den
jeweiligen Zielorten per `gh` installieren (Web-UI "Add file" geht genauso).
Danach diesen Ordner löschen und `living-areas/README.md` ggf. aktualisieren.

## Zielorte

| Quelle hier | Ziel |
| --- | --- |
| `dashboards/.github/workflows/area-evidence.yml` | `nimmsel23/dashboards` @ `engine` → `.github/workflows/area-evidence.yml` (NEU) |
| `dashboards/.github/workflows/living-areas.yml` | `nimmsel23/dashboards` @ `engine` → `.github/workflows/living-areas.yml` (ersetzt Altversion komplett) |
| `callers/workspace/...` | `nimmsel23/workspace` @ `master` |
| `callers/business-vitaltraining/...` | `nimmsel23/business-vitaltraining` @ `master` |
| `callers/business-creator/...` | `nimmsel23/business-creator` @ `master` |
| `callers/obsidian-business/...` | `nimmsel23/obsidian-business` @ `master` |
| `callers/vitalos/...` | `nimmsel23/vitalos` @ `master` |
| `callers/coach-dev/...` | `nimmsel23/coach-dev` @ `dev` |
| `callers/vos/...` | `nimmsel23/vos` @ `main` |
| `vos-pm-apps.yml` | `nimmsel23/vos` @ `main` → `.github/workflows/pm-apps.yml` (ersetzt Altversion; Guard auf `endsWith(github.repository, '/vos')` umgestellt) |

Caller-Dateien heißen im Ziel immer `.github/workflows/area-evidence.yml`
(je Repo, auf dem Default-Branch).

## Installation mit gh (Idempotent, SHA-sicher)

Aus dem Repo-Root (`nimmsel23/dashboards`, Branch `engine`) ausgeführt:

```sh
#!/usr/bin/env bash
set -euo pipefail
BASE=living-areas/pending-workflows

put() { # put <local-file> <owner/repo> <branch> <target-path> <message>
  local file=$1 repo=$2 branch=$3 path=$4 msg=$5
  local sha=""
  sha=$(gh api "repos/$repo/contents/$path?ref=$branch" --jq '.sha // empty' 2>/dev/null || true)
  local args=(-X PUT --field branch="$branch" --field message="$msg"
              --field content="$(base64 -w0 "$file")")
  [ -n "$sha" ] && args+=(--field sha="$sha")
  gh api "repos/$repo/contents/$path" "${args[@]}" --jq '.commit.sha // .content.path'
  echo "OK  $repo@$branch:$path"
}

# 1) Publisher + Konsument in dashboards@engine
put "$BASE/dashboards/.github/workflows/area-evidence.yml" nimmsel23/dashboards engine .github/workflows/area-evidence.yml "ci: area-evidence Publisher (workflow_call)"
put "$BASE/dashboards/.github/workflows/living-areas.yml"  nimmsel23/dashboards engine .github/workflows/living-areas.yml  "ci: living-areas Konsument ohne Repo-Klone"

# 2) Caller je Sibling-Repo (Default-Branches!)
put "$BASE/callers/workspace/.github/workflows/area-evidence.yml"              nimmsel23/workspace              master .github/workflows/area-evidence.yml "ci: area-evidence Caller (Mo 05:03 UTC)"
put "$BASE/callers/business-vitaltraining/.github/workflows/area-evidence.yml" nimmsel23/business-vitaltraining master .github/workflows/area-evidence.yml "ci: area-evidence Caller (Mo 05:05 UTC)"
put "$BASE/callers/business-creator/.github/workflows/area-evidence.yml"       nimmsel23/business-creator       master .github/workflows/area-evidence.yml "ci: area-evidence Caller (Mo 05:07 UTC)"
put "$BASE/callers/obsidian-business/.github/workflows/area-evidence.yml"      nimmsel23/obsidian-business      master .github/workflows/area-evidence.yml "ci: area-evidence Caller (Mo 05:09 UTC)"
put "$BASE/callers/vitalos/.github/workflows/area-evidence.yml"                nimmsel23/vitalos                master .github/workflows/area-evidence.yml "ci: area-evidence Caller (Mo 05:11 UTC)"
put "$BASE/callers/coach-dev/.github/workflows/area-evidence.yml"              nimmsel23/coach-dev              dev    .github/workflows/area-evidence.yml "ci: area-evidence Caller (Mo 05:13 UTC)"
put "$BASE/callers/vos/.github/workflows/area-evidence.yml"                    nimmsel23/vos                    main   .github/workflows/area-evidence.yml "ci: area-evidence Caller (Mo 05:15 UTC)"

# 3) pm-apps.yml Guard-Fix (vos)
put "$BASE/vos-pm-apps.yml" nimmsel23/vos main .github/workflows/pm-apps.yml "ci: pm-apps Guard endsWith /vos (transfer-safe)"
```

## Danach

1. Einen Caller manuell triggern (Actions → "Area Evidence" → Run workflow) →
   im jeweiligen Repo Branch `dashboard` mit `area-evidence.json` prüfen.
2. In `nimmsel23/dashboards` Actions → "Living Areas (Boards)" manuell triggern
   → `living-areas/boards/` + `BOARDS.md` entstehen.
3. Erst wenn alles läuft: diesen Ordner `living-areas/pending-workflows/`
   löschen (Commit auf `engine`).

## Hinweise

- `SYNC_TOKEN` in dashboards bleibt nötig (privates Sibling-Repo lesen), wird
  aber nicht mehr zum Klonen verwendet.
- Nach dem Repo-Umzug (vos/coach-dev → Vital-OS): nur `living-areas/repos.json`
  anpassen (`repo`-Felder), Caller-Workflows bleiben unverändert gültig
  (Publisher-Referenz `nimmsel23/dashboards@engine` ist öffentlich).
- Cron-Zeiten UTC: Publisher 05:03–05:15 gestaffelt, Konsument 05:25 (Mo).
