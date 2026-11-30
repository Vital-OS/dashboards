#!/usr/bin/env python3
"""pull-evidence.py — zieht area-evidence.json-Bundles der Living-Areas-Repos.

Ersetzt das fruehere Klonen aller Sibling-Repos in der Board-Pipeline:
Jedes Quell-Repo publiziert sein Bundle selbst ueber .github/workflows/area-evidence.yml
(reusable, dashboards@engine) auf seinen Branch "dashboard". Hier holen wir
nur diese eine Datei pro Repo ueber die GitHub-API.

Aufruf:  python3 pull-evidence.py [--config living-areas/repos.json] [--out living-areas/bundles]

Laueuft bewusst gnadenlos-weiter: Fehlt ein Bundle, wird bundles/<id>.json als
{"error": "fehlt (HTTP <code>)"} geschrieben und der Exit-Code bleibt 0 —
gen-boards.py rendert dafuer "fehlt"-Zeilen statt abzubrechen.
Authentifizierung optional via GH_TOKEN (bei privaten Repos noetig).
"""
import argparse
import json
import os
import sys
import urllib.request
import urllib.error

UA = "living-areas-pull"


def fetch(repo: str, out_path: str, token: str | None) -> str:
    url = f"https://api.github.com/repos/{repo}/contents/area-evidence.json?ref=dashboard"
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github.raw+json")
    req.add_header("User-Agent", UA)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return f"fehlt (HTTP {e.code})"
    except Exception as e:  # Netzfehler etc. — Bundle gilt als fehlend
        return f"fehlt ({type(e).__name__})"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(data)
    return "ok"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="living-areas/repos.json")
    ap.add_argument("--out", default="living-areas/bundles")
    args = ap.parse_args()

    cfg = json.load(open(args.config, encoding="utf-8"))
    os.makedirs(args.out, exist_ok=True)
    token = os.environ.get("GH_TOKEN")

    failed = False
    for src in cfg["sources"]:
        out_path = os.path.join(args.out, f"{src['id']}.json")
        status = fetch(src["repo"], out_path, token)
        if status != "ok":
            failed = True
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump({"error": status}, f, ensure_ascii=False)
        print(f"{src['id']:12s} {src['repo']:40s} {status}", file=sys.stderr)

    if failed:
        print("Hinweis: fehlende Bundles werden im Board als 'fehlt' angezeigt.", file=sys.stderr)
    return 0  # gnadenlos weitermachen; Boards sollen trotzdem entstehen


if __name__ == "__main__":
    sys.exit(main())
