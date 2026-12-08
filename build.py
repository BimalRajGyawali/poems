#!/usr/bin/env python3
"""Build static HTML from poems/YYYY.txt source files.

Poem order in each year file is preserved (no automatic date sorting).
"""

from __future__ import annotations

import html
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
POEMS_DIR = ROOT / "poems"
COLLECTIONS_DIR = ROOT / "collections"

POEM_RE = re.compile(
    r"^===\s*\n"
    r"title:\s*(.+?)\s*\n"
    r"date:\s*([^\n]*)\n"
    r"\n"
    r"(.*?)"
    r"(?=^===|\Z)",
    re.M | re.S,
)

SUBPOEM_RE = re.compile(
    r"^##\s+(.+?)\s*\n"
    r"date:\s*(.+?)\s*\n"
    r"\n"
    r"(.*?)(?=^##\s+|\Z)",
    re.M | re.S,
)


def parse_year_file(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    poems = []
    for i, match in enumerate(POEM_RE.finditer(text), start=1):
        title = match.group(1).strip()
        date = match.group(2).strip()
        body = match.group(3).strip()
        poems.append({"id": f"p{i}", "title": title, "date": date, "body": body})
    return poems


def stanza_html(body: str) -> str:
    paragraphs = re.split(r"\n\s*\n", body.strip())
    parts = []
    for para in paragraphs:
        lines = [html.escape(line) for line in para.splitlines()]
        parts.append("<br>\n".join(lines))
    return "<br><br>\n".join(parts)


def body_to_html(body: str) -> str:
    """Render plain stanzas, or ## sub-poems (बिबिध style)."""
    subs = list(SUBPOEM_RE.finditer(body))
    if not subs:
        return stanza_html(body)

    chunks = []
    for sub in subs:
        title = html.escape(sub.group(1).strip())
        date = html.escape(sub.group(2).strip())
        text = stanza_html(sub.group(3).strip())
        chunks.append(
            f"""<h2>{title}</h2>
<p class="date">{date}</p>
<p>
{text}

<br><br>
#BRG
</p>"""
        )
    return "\n".join(chunks)


def render_poem(poem: dict) -> str:
    body_html = body_to_html(poem["body"])
    is_collection = bool(SUBPOEM_RE.search(poem["body"]))

    date_html = ""
    if poem["date"]:
        date_html = f'\n    <p class="date">{html.escape(poem["date"])}</p>'

    if is_collection:
        # बिबिध-style: title only, sub-poems carry their own dates/signatures
        return f"""  <section id="{poem['id']}">
  <header>
    <h1>{html.escape(poem['title'])}</h1>{date_html}
  </header>

  <main>
    <div class="poem">
{body_html}
    </div>
  </main>
  </section>"""

    return f"""  <section id="{poem['id']}">
  <header>
    <h1>{html.escape(poem['title'])}</h1>{date_html}
  </header>

  <main>
    <div class="poem">
<p>
{body_html}



<br><br>

#BRG

      </p>
    </div>
  </main>
  </section>"""


def render_year_page(year: str, poems: list[dict]) -> str:
    joined = "\n\n".join(render_poem(poem) for poem in poems)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Bimal Raj Gyawali Poems</title>
  <link rel="stylesheet" href="../css/style.css" />
  <link href="https://fonts.googleapis.com/css2?family=Playfair+Display&family=Great+Vibes&display=swap" rel="stylesheet">
</head>
<body>
{joined}
</body>
</html>
"""


def render_index(years: list[tuple[str, list[dict]]]) -> str:
    sections = []
    for year, poems in years:
        items = "\n".join(
            f'        <li><a href="collections/{year}.html#{poem["id"]}">{html.escape(poem["title"])}</a></li>'
            for poem in poems
        )
        sections.append(
            f"""    <section>
      <h2>{year}</h2>
      <ul class="poem-list">
{items}
      </ul>
    </section>"""
        )

    joined = "\n\n".join(sections)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>Bimal Raj Gyawali Poems</title>
  <link rel="stylesheet" href="css/index.css" />
  <link href="https://fonts.googleapis.com/css2?family=Playfair+Display&family=Great+Vibes&display=swap" rel="stylesheet">
</head>
<body>
  <header>
    <h1>#BRG</h1>
  </header>

  <main>
{joined}
  </main>
</body>
</html>
"""


def main() -> None:
    year_files = sorted(POEMS_DIR.glob("*.txt"), reverse=True)
    if not year_files:
        raise SystemExit(f"No poem files found in {POEMS_DIR}")

    COLLECTIONS_DIR.mkdir(exist_ok=True)

    for child in COLLECTIONS_DIR.iterdir():
        if child.is_dir() and child.name.isdigit():
            shutil.rmtree(child)
        elif child.suffix == ".html" and child.stem.isdigit():
            child.unlink()

    years: list[tuple[str, list[dict]]] = []
    for path in year_files:
        year = path.stem
        poems = parse_year_file(path)
        if not poems:
            print(f"warning: no poems parsed from {path.name}")
            continue
        (COLLECTIONS_DIR / f"{year}.html").write_text(
            render_year_page(year, poems), encoding="utf-8"
        )
        years.append((year, poems))
        print(f"{year}: {len(poems)} poems -> collections/{year}.html")

    (ROOT / "index.html").write_text(render_index(years), encoding="utf-8")
    print(f"wrote index.html ({sum(len(p) for _, p in years)} poems)")


if __name__ == "__main__":
    main()
