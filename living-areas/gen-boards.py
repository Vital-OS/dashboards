#!/usr/bin/env python3
"""Generate living Area-Boards from area-evidence bundles → living-areas/boards/*.md

Konsument-Seite des Publisher-Patterns: Kein Repo wird geklont. Die Sibling-Repos
publizieren area-evidence.json auf ihren Branch "dashboard" (via
.github/workflows/area-evidence.yml, reusable aus dashboards@engine);
living-areas/pull-evidence.py zieht die Bundles nach living-areas/bundles/.
Dieser Generator liest nur bundles/<id>.json.

Usage:
  python3 living-areas/gen-boards.py           # write boards + BOARDS.md
  python3 living-areas/gen-boards.py --check   # exit 1 if boards stale vs bundles

No network required. Missing bundles → "fehlt". Never invents KPIs.
Quellen-/Board-Zuordnung: living-areas/repos.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent  # living-areas/
BOARDS_DIR = ROOT / "boards"
BOARDS_INDEX = ROOT / "BOARDS.md"
BUNDLES_DIR = ROOT / "bundles"
CONFIG = ROOT / "repos.json"


def now_iso() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def md_list(items: list[str], empty: str = "fehlt") -> str:
    if not items:
        return f"- {empty}\n"
    return "".join(f"- `{x}`\n" if not x.startswith("-") and "\n" not in x and len(x) < 120 else f"- {x}\n" for x in items)


def section(title: str, body: str) -> str:
    body = body.strip() + "\n" if body.strip() else "- fehlt\n"
    return f"## {title}\n\n{body}\n"


def load_bundle(area_id: str) -> dict | None:
    p = BUNDLES_DIR / f"{area_id}.json"
    if not p.exists():
        return None
    try:
        b = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return b if "data" in b else None  # Fehler-Bundle ({"error": ...}) → None


def bundle_missing_note(area_id: str) -> str:
    p = BUNDLES_DIR / f"{area_id}.json"
    if p.exists():
        try:
            err = json.loads(p.read_text(encoding="utf-8")).get("error", "fehlt")
        except (OSError, json.JSONDecodeError):
            err = "fehlt"
        return section("Hinweis", f"- Evidence-Bundle `{area_id}`: {err}. Publisher-Workflow laeuft? (`.github/workflows/area-evidence.yml`)\n")
    return section("Hinweis", f"- Evidence-Bundle `{area_id}` fehlt (pull-evidence.py gelaufen?).\n")


def git_block(bundle: dict | None) -> str:
    if bundle is None:
        return "fehlt"
    return f"```\n{bundle.get('git_sb') or 'fehlt'}\n```\n\nSHA `{bundle.get('sha') or 'fehlt'}`\n"


def gen_workspace(b: dict, extra: dict[str, dict | None]) -> str:
    d = b["data"]
    agents = d.get("agents", [])
    prompts = d.get("prompts", [])
    berichte = d.get("berichte", [])
    parts = [
        section("1. Team", md_list(agents) + f"\nAgenten-Dateien: **{len(agents)}** (Evidence: `.claude/agents/`).\n"),
        section("2. Wochenrhythmus", md_list(prompts) + f"\nBerichte (ohne Vorlage): **{len(berichte)}** — {', '.join(berichte) or 'keine'}.\n"),
        section("3. Git / Siblings", git_block(b) + "\n" + md_list(d.get("siblings", []))),
        section("4. Automation backlog", "AUTOMATISIERUNG.md Kopf:\n\n```\n" + (d.get("automat_head") or "fehlt") + "\n```\n"),
        section("5. Owner-Offen (TEAM.md Treffer)", md_list(d.get("team_hits", []))),
        section("6. Outbound-Guard", "- Agenten nur vorbereiten; Mails/Posts/Buchungen = Owner (TEAM.md / AGENTS.md).\n"),
    ]
    return "\n".join(parts)


def gen_vitaltrainer(b: dict, extra: dict[str, dict | None]) -> str:
    d = b["data"]
    research = d.get("research", [])
    timing = d.get("timing", [])
    biz = extra.get("business")
    focus_names, focus_hits = [], []
    if biz:
        focus_names = biz["data"].get("focus", [])
        focus_hits = biz["data"].get("focus_map_hits", [])
    focus_label = focus_names[0] if focus_names else "FOCUS_MAP (business Vault)"
    parts = [
        section(
            "1. Offers",
            md_list(d.get("offers", []) or ["templates/angebote fehlt"])
            + f"- Fire Blueprint Stub: {'ja' if d.get('fire_stub') else 'fehlt'}\n",
        ),
        section("2. Research-Inbox", md_list(research)),
        section(
            "3. B2B-Direkt + Timing",
            "- Kanal: Direkt-Werkvertrag, eigene Rechnung (keine Agentur).\n"
            + md_list([f"Timing/B2B-Docs: {', '.join(timing) or 'fehlt'}"])
            + (md_list(d.get("timing_hits", [])) if timing else ""),
        ),
        section("4. Skills", md_list(d.get("skills", []))),
        section(
            "5. Website / CI",
            "- web-pipeline Skill: " + ("ja" if d.get("web_pipeline") else "fehlt")
            + "\n- Firebase-Repo-Health: fehlt (lokal nicht abgefragt)\n",
        ),
        section(
            "6. Focus-Map-Bridge",
            f"- `{focus_label}` (business Vault Bundle): {'lesbar' if biz and focus_names else 'fehlt'}\n"
            + md_list(focus_hits),
        ),
    ]
    return "\n".join(parts)


def gen_creator(b: dict, extra: dict[str, dict | None]) -> str:
    d = b["data"]
    bip = d.get("bip_hits", [])
    elim = d.get("elim_hits", [])
    kws = d.get("content_kw", [])
    docs = d.get("docs_spine", [])
    log = b.get("log", [])
    parts = [
        section("1. Avatarin / BIP", md_list(bip or ["Skill-Treffer fehlt"])),
        section("2. Content-KW", md_list(kws) if kws else "- `projects/content/`: keine KW-Ordner (fehlt)\n"),
        section("3. Docs-Spine", md_list([f"docs/{x}" for x in docs] or ["fehlt"])),
        section("4. Ship-Log", md_list(log)),
        section("5. Eliminations", md_list(elim or ["keine Treffer im Skill — Regeln trotzdem in AGENTS.md"])),
    ]
    return "\n".join(parts)


def gen_business(b: dict, extra: dict[str, dict | None]) -> str:
    d = b["data"]
    frame_dirs = d.get("frame_dirs", [])
    broken = d.get("broken", [])
    parts = [
        section("1. Focus Map", md_list(d.get("focus", []))),
        section("2. Frame", md_list(frame_dirs) if frame_dirs else "- `Frame/`: fehlt\n"),
        section("3. Vault-Links", f"- Broken top-level symlinks: {len(broken)}\n" + md_list(broken)),
        section("4. Fristen (`frist:`)", md_list(d.get("fristen", []))),
        section("5. Git-Drift", git_block(b)),
    ]
    return "\n".join(parts)


def gen_vitalos(b: dict, extra: dict[str, dict | None]) -> str:
    d = b["data"]
    org = extra.get("vosorg")
    od = org["data"] if org else {}
    log = b.get("log", [])
    parts = [
        section("1. Submodule-Pins (Kurz)", md_list(d.get("gitmodules", []))),
        section("2. Store / Legal Docs", md_list(d.get("store_docs", []))),
        section(
            "3. CI-Routing",
            "- Offene CI-Failure-Issues: fehlt (kein `gh` im Generator-Default)\n"
            "- Evidence: git log + `nimmsel23/vos` org/\n",
        ),
        section(
            "4. Org-Ritual",
            md_list(
                [
                    f"vos/org: {'ja' if od.get('org_exists') else 'fehlt'}",
                    f"OWNER-CONTRACT: {'ja' if od.get('owner_contract') else 'fehlt'}",
                    f"LAGE.json: {'ja' if od.get('lage_json') else 'fehlt'}",
                ]
            )
            if org
            else "- vosorg-Bundle: fehlt\n",
        ),
        section(
            "5. Portal-Inventar",
            f"- Dev-Dashboard / vos-portal Surface: {'ja' if d.get('portal') else 'fehlt'}\n"
            "- Living Boards Output: `nimmsel23/dashboards` `living-areas/boards/` (@engine)\n",
        ),
        section("6. Release-Train / Ship-Log", md_list(log)),
    ]
    return "\n".join(parts)


def gen_coach(b: dict, extra: dict[str, dict | None]) -> str:
    d = b["data"]
    log = b.get("log", [])
    scopes = {"auth": 0, "client": 0, "inspector": 0, "habit": 0, "insight": 0, "plan": 0, "test": 0, "ci": 0}
    for line in log:
        low = line.lower()
        for k in list(scopes):
            if k in low:
                scopes[k] += 1
    parts = [
        section("1. Auth & access (recent log hits)", f"- auth-ish commits in last 15: **{scopes['auth']}**\n" + md_list(log[:5])),
        section("2. Client scope", f"- client/habit/insight hits: **{scopes['client'] + scopes['habit'] + scopes['insight']}**\n"),
        section("3. Inspector / notes", f"- inspector hits: **{scopes['inspector']}**\n"),
        section("4. Plan integration", f"- plan hits: **{scopes['plan']}**\n"),
        section("5. CI gate", f"- test/ci hits: **{scopes['test'] + scopes['ci']}**\n"),
        section("6. Open acceptance (RESULTS.md)", md_list(d.get("results_hits", []))),
        section(
            "7. Runtime-Hinweis",
            "- coach-api typisch `:9150` (Funnel) — Status hier nicht gescraped\n"
            "- Details: `~/COACH.md`\n",
        ),
    ]
    return "\n".join(parts)


GENERATORS = {
    "workspace": gen_workspace,
    "vitaltrainer": gen_vitaltrainer,
    "creator": gen_creator,
    "business": gen_business,
    "vitalos": gen_vitalos,
    "coach": gen_coach,
}


def load_config() -> dict:
    return json.loads(CONFIG.read_text(encoding="utf-8"))


def write_board(area: dict, cfg: dict) -> Path:
    source_id = area["source"]
    b = load_bundle(source_id)
    extra = {aid: load_bundle(aid) for aid in area.get("also", [])}
    gen = GENERATORS[area["id"]]
    if b is None:
        body = bundle_missing_note(source_id)
        sha, gen_at = "fehlt", "—"
    else:
        body = gen(b, extra)
        sha = b.get("sha") or "fehlt"
        gen_at = b.get("generated_at") or "—"
    src_repo = next((s["repo"] for s in cfg["sources"] if s["id"] == source_id), "?")
    header = (
        f"# Dashboard — {area['title']}\n\n"
        f"Generated: {now_iso()} · SHA: `{sha}` · Issue: "
        f"[#{area['issue']}](https://github.com/nimmsel23/vitalos/issues/{area['issue']}) · "
        f"Repo: `{src_repo}`\n\n"
        f"Evidence: Bundle `{source_id}`, erzeugt {gen_at} "
        f"(Branch `dashboard` im Quell-Repo via `.github/workflows/area-evidence.yml`).\n\n"
        f"Refresh: `living-areas/pull-evidence.py` + `living-areas/gen-boards.py` in `nimmsel23/dashboards` @ `engine`.\n\n"
        f"---\n\n"
    )
    BOARDS_DIR.mkdir(parents=True, exist_ok=True)
    out = BOARDS_DIR / f"{area['id']}.md"
    out.write_text(header + body, encoding="utf-8")
    return out


def update_boards_index(written: list[dict], cfg: dict) -> None:
    rows = []
    for a in written:
        src_repo = next((s["repo"] for s in cfg["sources"] if s["id"] == a["source"]), "?")
        rows.append(
            f"| {a['title']} | [#{a['issue']}](https://github.com/nimmsel23/vitalos/issues/{a['issue']}) | "
            f"`{src_repo}` | generiert (`boards/{a['id']}.md`) |"
        )
    text = f"""# Living Area Boards

Anleitung für Agenten: `~/DASHBOARDS.md`.  
Epic: https://github.com/nimmsel23/vitalos/issues/27  
Heimat: `nimmsel23/dashboards` Branch `engine` → `living-areas/`.

Living Area Boards sind **keine** Ersatz-STATUS.md und **kein** Rollen-Dashboard
(vos Zentrale / CEO·CPO·CTO). Sie ergänzen die Org-Lage mit area-weiten,
selbst-aktualisierenden Kategorien.

Zuletzt generiert: {now_iso()}

## Boards

| Area | Issue | Repo | Status |
| --- | --- | --- | --- |
{chr(10).join(rows)}

## Pipeline (Publisher-Pattern)

| Schritt | Wer | Was |
| --- | --- | --- |
| Sammeln | `engine/area-evidence.py` im jeweiligen Repo (workflow_call via `dashboards/.github/workflows/area-evidence.yml@engine`) | Belege → `area-evidence.json` auf Branch `dashboard` |
| Ziehen | `living-areas/pull-evidence.py` (Mo 05:25 UTC) | Bundles → `living-areas/bundles/<id>.json` via GitHub-API, kein Klonen |
| Rendern | `living-areas/gen-boards.py` | Bundles → `boards/<id>.md` + `BOARDS.md` |
| Konfig | `living-areas/repos.json` | Quellen (`owner/repo`, Branch), Boards, Issue-Links |

## Generierte Dateien

| Datei | Zweck |
| --- | --- |
| `boards/<id>.md` | Area-Dashboard (Evidence) |
| `repos.json` | Quellen-/Board-Registry (Umzug = nur `repo`-Felder ändern) |
| `pull-evidence.py` | Bundle-Konsument (API, kein Klonen) |
| `gen-boards.py` | Generator |
| `.github/workflows/living-areas.yml` | Mo-Refresh + manuell |

## Verwandte Oberflächen

| Oberfläche | Zweck |
| --- | --- |
| [vos-zentrale](https://vos-zentrale.web.app) | Rollen-/Org-Login-Hub |
| Dev-Repo Pages | `nimmsel23.github.io/<repo>/` (engine) |
| `~/DASHBOARDS.md` | Bau-Guide |

## Regeln

- Evidence oder „fehlt“ — keine geschätzten KPIs
- Keine Klienten-PII / Secrets
- Refresh: `python3 living-areas/pull-evidence.py && python3 living-areas/gen-boards.py`
"""
    BOARDS_INDEX.write_text(text, encoding="utf-8")


def parse_ts(s: str) -> dt.datetime | None:
    try:
        return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def check_stale(cfg: dict) -> int:
    """Stale = Board fehlt oder älter als das Evidence-Bundle."""
    stale = 0
    for a in cfg["areas"]:
        out = BOARDS_DIR / f"{a['id']}.md"
        b = load_bundle(a["source"])
        if not out.exists():
            print(f"STALE missing {out}")
            stale += 1
            continue
        if b is None:
            print(f"STALE {a['id']}: Bundle {a['source']} fehlt")
            stale += 1
            continue
        gen_at = parse_ts(b.get("generated_at", ""))
        if gen_at and out.stat().st_mtime + 1 < gen_at.timestamp():
            print(f"STALE {a['id']}: board older than bundle generated_at")
            stale += 1
    return 1 if stale else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    if args.check:
        return check_stale(cfg)

    written = []
    for a in cfg["areas"]:
        path = write_board(a, cfg)
        print(f"wrote {path.relative_to(ROOT)}")
        written.append(a)
    update_boards_index(written, cfg)
    print(f"wrote {BOARDS_INDEX.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
