#!/usr/bin/env python3
"""Area-Evidence-Kollektor — Publisher-Seite, läuft IM Sibling-Repo.

Liest exakt die Watchpaths/Greps, die living-areas/gen-boards.py früher nach
dem Klonen per Dateisystem las, und schreibt ein kompaktes Bundle nach
area-evidence.json. Der Reuse-Workflow area-evidence.yml pusht es auf den
Branch 'dashboard' des eigenen Repos; der Konsument
(living-areas/pull-evidence.py in nimmsel23/dashboards @ engine) zieht es
von dort — ohne ein einziges Repo zu klonen.

Usage (im Root des ausgewerteten Repos):
  python3 engine/area-evidence.py --area workspace \
      --repo nimmsel23/workspace --branch master [--out area-evidence.json]

Regeln: Evidence oder "fehlt" — nie erfinden.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path

SCHEMA = 1


def run(cmd: list[str], cwd: Path | None = None) -> str:
    try:
        p = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            text=True,
            capture_output=True,
            timeout=30,
        )
        if p.returncode != 0:
            return ""
        return (p.stdout or "").strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def git_sha(root: Path) -> str:
    return run(["git", "rev-parse", "--short", "HEAD"], cwd=root) or "fehlt"


def git_sb(root: Path) -> str:
    return run(["git", "status", "-sb"], cwd=root) or "fehlt"


def git_log(root: Path, n: int = 8) -> list[str]:
    out = run(["git", "log", f"-{n}", "--oneline"], cwd=root)
    return out.splitlines() if out else []


def exists(p: Path) -> bool:
    try:
        return p.exists()
    except OSError:
        return False


def list_names(p: Path, pattern: str = "*") -> list[str]:
    if not exists(p):
        return []
    try:
        return sorted(x.name for x in p.glob(pattern) if x.is_file() or x.is_dir())
    except OSError:
        return []


def read_head(p: Path, n: int = 40) -> str:
    if not exists(p):
        return ""
    try:
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        return "\n".join(lines[:n])
    except OSError:
        return ""


def grep_file(p: Path, pattern: str, max_hits: int = 12) -> list[str]:
    if not exists(p):
        return []
    try:
        rx = re.compile(pattern, re.I)
        hits = []
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if rx.search(line):
                hits.append(f"L{i}: {line.strip()[:160]}")
                if len(hits) >= max_hits:
                    break
        return hits
    except OSError:
        return []


def collect_workspace(root: Path) -> dict:
    siblings = []
    for name in ("creator", "vitaltrainer", "business"):
        link = root / name
        ok = link.is_symlink() and link.resolve().is_dir()
        siblings.append(f"{name}: {'ok → ' + str(link.resolve()) if ok else 'fehlt/broken'}")
    return {
        "agents": list_names(root / ".claude" / "agents", "*.md"),
        "prompts": list_names(root / "team" / "prompts", "*.md"),
        "berichte": [n for n in list_names(root / "team" / "berichte", "*.md") if n != "VORLAGE.md"],
        "siblings": siblings,
        "automat_head": read_head(root / "team" / "AUTOMATISIERUNG.md", 25),
        "team_hits": grep_file(root / "team" / "TEAM.md", r"Offen|Avatarin|Automatisierung"),
    }


def collect_vitaltrainer(root: Path) -> dict:
    research = list_names(root / "docs" / "research", "*.md")
    timing = [n for n in research if "taktik-timing" in n or "b2b" in n]
    return {
        "research": research,
        "skills": list_names(root / ".skills"),
        "offers": list_names(root / "templates" / "angebote"),
        "fire_stub": exists(root / "docs" / "FIRE-BLUEPRINT-STUB.md"),
        "timing": timing,
        "timing_hits": grep_file(root / "docs" / "research" / timing[0], r"Kurzfazit|Hauptfenster|Q4|Januar", 6) if timing else [],
        "web_pipeline": exists(root / ".skills" / "vitaltrainer-web-pipeline"),
    }


def collect_creator(root: Path) -> dict:
    skill = root / ".skills" / "build-in-public" / "SKILL.md"
    return {
        "bip_hits": grep_file(skill, r"Beachhead|Influencer|40\+|Substance"),
        "elim_hits": grep_file(skill, r"FaDaRo|Elimin|dating|Hustle|Influencer-Kopie"),
        "content_kw": list_names(root / "projects" / "content") if exists(root / "projects" / "content") else [],
        "docs_spine": [n for n in ("CONTENT_STRATEGY.md", "SOCIAL_MEDIA.md", "PATREON.md") if exists(root / "docs" / n)],
    }


def collect_business(root: Path) -> dict:
    focus = [n for n in list_names(root, "FOCUS_MAP*.md")]
    broken = []
    if exists(root):
        for p in root.iterdir():
            if p.is_symlink() and not p.exists():
                broken.append(str(p.name))
    fristen = []
    scan_dirs = [root]
    for sub in ("Bewerbungen", "Schulsportcamps", "Windsurfen", "Frame", "Focus"):
        p = root / sub
        if p.is_dir():
            scan_dirs.append(p)
    for base in scan_dirs:
        for md in base.glob("**/*.md"):
            if len(md.parts) - len(root.parts) > 4:
                continue
            try:
                text = md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if re.search(r"frist:", text, re.I):
                fristen.append(str(md.relative_to(root))[:80])
                if len(fristen) >= 10:
                    break
        if len(fristen) >= 10:
            break
    return {
        "focus": focus,
        "focus_map_hits": grep_file(root / focus[0], r"Kern-Avatarin|Workshop|Audit", 5) if focus else [],
        "frame_dirs": list_names(root / "Frame") if exists(root / "Frame") else [],
        "broken": broken,
        "fristen": fristen,
    }


def collect_vitalos(root: Path) -> dict:
    mods = []
    gitmodules = root / ".gitmodules"
    if exists(gitmodules):
        try:
            names = re.findall(r"path\s*=\s*(\S+)", gitmodules.read_text(encoding="utf-8", errors="replace"))
        except OSError:
            names = []
        for path in names[:20]:
            p = root / path
            mods.append(f"{path}: `{(git_sha(p) if exists(p) else 'fehlt')}`")
    store_hits = []
    if exists(root / "docs"):
        for p in (root / "docs").glob("*.md"):
            if re.search(r"store|play|privacy|legal", p.name, re.I):
                store_hits.append(p.name)
    return {
        "gitmodules": mods,
        "store_docs": store_hits,
        "portal": exists(root / "portal" / "index.html") or exists(root / "docs" / "DEV-DASHBOARD.md"),
    }


def collect_coach(root: Path) -> dict:
    results = root / "RESULTS.md"
    return {
        "results_hits": grep_file(results, r"remaining|offen|TODO|Acceptance|preview", 8) if exists(results) else [],
    }


def collect_vosorg(root: Path) -> dict:
    org = root / "org"
    return {
        "org_exists": exists(org),
        "owner_contract": exists(org / "OWNER-CONTRACT.md"),
        "lage_json": exists(org / "LAGE.json"),
    }


COLLECTORS = {
    "workspace": collect_workspace,
    "vitaltrainer": collect_vitaltrainer,
    "creator": collect_creator,
    "business": collect_business,
    "vitalos": collect_vitalos,
    "coach": collect_coach,
    "vosorg": collect_vosorg,
}

LOG_N = {"creator": 8, "vitalos": 10, "coach": 15}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--area", required=True, choices=sorted(COLLECTORS))
    ap.add_argument("--repo", default="")
    ap.add_argument("--branch", default="")
    ap.add_argument("--root", default=".")
    ap.add_argument("--out", default="area-evidence.json")
    args = ap.parse_args()

    root = Path(args.root)
    bundle = {
        "schema": SCHEMA,
        "area": args.area,
        "repo": args.repo,
        "branch": args.branch,
        "sha": git_sha(root) if exists(root) else "fehlt",
        "git_sb": git_sb(root) if exists(root) else "fehlt",
        "log": git_log(root, LOG_N[args.area]) if args.area in LOG_N else [],
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "data": COLLECTORS[args.area](root) if exists(root) else {},
    }
    Path(args.out).write_text(json.dumps(bundle, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"area-evidence: {args.area} → {args.out} (sha {bundle['sha']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
