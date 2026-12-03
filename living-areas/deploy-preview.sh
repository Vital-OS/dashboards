#!/usr/bin/env bash
# Living-Area-Boards als PRIVATER Vercel-Preview veröffentlichen (Projekt vitalos-development, Team vitalos).
# Nie Production: ein Preview-Deployment liegt hinter Vercel-SSO (ssoProtection "all"), ist also nur für
# eingeloggte Teammitglieder sichtbar. Nicht nach gh-pages, nicht öffentlich.
# Aufruf: living-areas/deploy-preview.sh        (rendert zuerst, deployt dann)
set -euo pipefail
for a in "$@"; do
  case "$a" in --prod|--production|--target=production) echo "Abbruch: nur Preview erlaubt" >&2; exit 1 ;; esac
done
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEAM_ID="team_zmXB1ZDzqp7AgDOueX241Dav"
PROJECT_ID="prj_O8VzlvYAAGczQgAtWzeL7zeXzGbT"   # vitalos-development
python3 -I "$HERE/render-html.py"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
# Das Projekt hat Root Directory development/source (Vite, Ausgabe dist). Statische Seite dort ablegen und
# Framework/Build per vercel.json überschreiben (kein Build, Ausgabe = Ordner selbst).
ROOT_DIR="development/source"
mkdir -p "$tmp/$ROOT_DIR"
cp -r "$HERE/site/." "$tmp/$ROOT_DIR/"
printf '{"framework":null,"buildCommand":"","installCommand":"","outputDirectory":"."}\n' > "$tmp/$ROOT_DIR/vercel.json"
mkdir -p "$tmp/.vercel"
printf '{"orgId":"%s","projectId":"%s"}\n' "$TEAM_ID" "$PROJECT_ID" > "$tmp/.vercel/project.json"
cd "$tmp"
# kein --prod: Vercel legt ein Preview-Deployment an
vercel deploy --yes --scope "$TEAM_ID" --meta source=living-areas-boards
