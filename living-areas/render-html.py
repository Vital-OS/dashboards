#!/usr/bin/env python3
"""Rendert die Living-Area-Boards (boards/*.md) als statische HTML-Seite.

Nur Standardbibliothek. Ausgabe: living-areas/site/ (index.html + <id>.html), nicht eingecheckt.
Aufruf:  python3 living-areas/render-html.py [--out DIR]
Veröffentlichen (nur Preview, nie Production):  living-areas/deploy-preview.sh
"""
import argparse
import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARDS = HERE / "boards"

CSS = """
:root{--bg:#fbfaf7;--fg:#1c1b19;--mut:#6b675f;--line:#e3dfd6;--acc:#b4531a;--code:#f1eee7}
@media (prefers-color-scheme:dark){:root{--bg:#161513;--fg:#eceae4;--mut:#9a958b;--line:#2c2a26;--acc:#e8894d;--code:#1f1d1a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,sans-serif}
main{max-width:46rem;margin:0 auto;padding:1.25rem 1rem 4rem}
a{color:var(--acc)}h1{font-size:1.5rem;margin:.5rem 0 1rem}h2{font-size:1.1rem;margin:2rem 0 .5rem;border-top:1px solid var(--line);padding-top:1rem}
code{background:var(--code);padding:.1em .35em;border-radius:4px;font-size:.9em;word-break:break-word}
pre{background:var(--code);padding:.75rem;border-radius:6px;overflow-x:auto;font-size:.85rem}pre code{background:none;padding:0}
table{border-collapse:collapse;width:100%;font-size:.92rem;display:block;overflow-x:auto}th,td{border:1px solid var(--line);padding:.35rem .5rem;text-align:left;vertical-align:top}
nav{display:flex;flex-wrap:wrap;gap:.5rem 1rem;font-size:.9rem;margin-bottom:.5rem;color:var(--mut)}
.mut{color:var(--mut);font-size:.9rem}
"""


def inline(text: str) -> str:
    codes: list[str] = []

    def stash(m: re.Match) -> str:
        codes.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)

    def link(m: re.Match) -> str:
        url = m.group(2)
        if not re.match(r"^(https?://|#|\./|[\w./-]+\.md$)", url):
            return m.group(0)  # keine javascript:-URLs: als Text lassen
        return f'<a href="{html.escape(url, quote=True)}" rel="noopener">{m.group(1)}</a>'

    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def render_md(src: str) -> tuple[str, str]:
    """Gibt (Titel, HTML-Body) zurück. Unterstützt: #-Überschriften, Listen, Tabellen, Codeblöcke, Absätze."""
    out: list[str] = []
    title = ""
    lines = src.splitlines()
    i = 0
    para: list[str] = []
    in_list = False

    def flush_para() -> None:
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()

    def close_list() -> None:
        nonlocal in_list
        if in_list:
            out.append("</ul>")
            in_list = False

    bullet = re.compile(r"^\s*[-*]\s+")
    while i < len(lines):
        ln = lines[i]
        if ln.startswith("```"):
            flush_para()
            close_list()
            buf = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(buf))}</code></pre>")
        elif m := re.match(r"^(#{1,3})\s+(.*)$", ln):
            flush_para()
            close_list()
            lvl = len(m.group(1))
            if lvl == 1 and not title:
                title = re.sub(r"[`*]", "", m.group(2))
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
        elif ln.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            flush_para()
            close_list()
            head = [c.strip() for c in ln.strip().strip("|").split("|")]
            rows = []
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            i -= 1
            t = "<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            for r in rows:
                t += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
            out.append(t + "</tbody></table>")
        elif bullet.match(ln):
            flush_para()
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(bullet.sub('', ln))}</li>")
        elif ln.strip() in ("", "---"):
            flush_para()
            close_list()
        else:
            close_list()
            para.append(ln.strip())
        i += 1
    flush_para()
    close_list()
    return title, "\n".join(out)


def page(title: str, body: str, back: bool) -> str:
    nav = '<nav><a href="index.html">Alle Boards</a></nav>' if back else ""
    return (
        '<!doctype html><html lang="de"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="noindex,nofollow">'
        f"<title>{html.escape(title)}</title><style>{CSS}</style></head>"
        f"<body><main>{nav}{body}</main></body></html>"
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "site"))
    args = ap.parse_args()
    out = Path(args.out)
    files = sorted(BOARDS.glob("*.md"))
    if not files:
        print("keine boards/*.md gefunden", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.html"):
        old.unlink()
    items = []
    for f in files:
        title, body = render_md(f.read_text(encoding="utf-8"))
        title = title or f.stem
        (out / f"{f.stem}.html").write_text(page(title, body, True), encoding="utf-8")
        items.append((f.stem, title))
    idx = "<h1>Living Area Boards</h1><p class='mut'>Nur lesen. Quelle: boards/*.md, Stand siehe jeweiliges Board.</p><ul>"
    idx += "".join(f'<li><a href="{s}.html">{html.escape(t)}</a></li>' for s, t in items) + "</ul>"
    (out / "index.html").write_text(page("Living Area Boards", idx, False), encoding="utf-8")
    print(f"{len(items)} Boards -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
