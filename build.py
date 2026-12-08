#!/usr/bin/env python3
"""Build static HTML from poems/YYYY.txt source files."""

from __future__ import annotations

import html
import re
import shutil
from datetime import datetime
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

FONTS = (
    "https://fonts.googleapis.com/css2?"
    "family=Noto+Serif+Devanagari:wght@400;600&display=swap"
)


def parse_year_file(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    poems = []
    for i, match in enumerate(POEM_RE.finditer(text), start=1):
        poems.append(
            {
                "id": f"p{i}",
                "title": match.group(1).strip(),
                "date": match.group(2).strip(),
                "body": match.group(3).strip(),
            }
        )
    return poems


def stanza_html(body: str) -> str:
    paragraphs = re.split(r"\n\s*\n", body.strip())
    parts = []
    for para in paragraphs:
        lines = [html.escape(line) for line in para.splitlines()]
        parts.append("<br>\n".join(lines))
    return "<br><br>\n".join(parts)


def body_to_html(body: str) -> str:
    subs = list(SUBPOEM_RE.finditer(body))
    if not subs:
        return stanza_html(body)

    chunks = []
    for sub in subs:
        date = html.escape(sub.group(2).strip())
        text = stanza_html(sub.group(3).strip())
        chunks.append(
            f"""<p class="date">{date}</p>
<p>
{text}
</p>
<p class="sig">#BRG</p>"""
        )
    return "\n".join(chunks)


def short_date(date: str) -> str:
    raw = date.strip()
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            parsed = datetime.strptime(raw, fmt)
            return f"{parsed.day} {parsed.strftime('%b')}"
        except ValueError:
            pass
    for fmt in ("%B, %Y", "%b, %Y", "%B %Y"):
        try:
            return datetime.strptime(raw, fmt).strftime("%b")
        except ValueError:
            pass
    return raw


def poem_label(title: str) -> str:
    if title != "बिबिध/फुटकर" and not title.endswith(("…", "...")):
        return f"{title}..."
    return title


def render_poem_article(poem: dict, poem_id: str | None = None) -> str:
    body_html = body_to_html(poem["body"])
    is_collection = bool(SUBPOEM_RE.search(poem["body"]))
    id_attr = f' id="{poem_id}"' if poem_id else ""

    date_html = ""
    if poem["date"]:
        date_html = f"""      <header>
        <p class="date">{html.escape(poem["date"])}</p>
      </header>
"""

    if is_collection:
        return f"""    <article class="poem-entry"{id_attr}>
{date_html}      <div class="poem">
{body_html}
      </div>
    </article>"""

    return f"""    <article class="poem-entry"{id_attr}>
{date_html}      <div class="poem">
        <p>
{body_html}
        </p>
        <p class="sig">#BRG</p>
      </div>
    </article>"""


def nav_link(href: str | None, label: str) -> str:
    if href:
        return f'<a href="{href}">{label}</a>'
    return f'<a href="#" aria-disabled="true">{label}</a>'


def render_poem_page(
    year: str,
    poem: dict,
    prev_id: str | None,
    next_id: str | None,
) -> str:
    article = render_poem_article(poem)
    prev_href = f"{prev_id}.html" if prev_id else None
    next_href = f"{next_id}.html" if next_id else None
    return f"""<!DOCTYPE html>
<html lang="ne">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{year} — #BRG</title>
  <link rel="stylesheet" href="../../css/style.css" />
  <link href="{FONTS}" rel="stylesheet">
</head>
<body>
  <div class="wrap">
    <nav class="topbar">
      <div class="topbar-left">
        <a href="../../index.html#y{year}">#BRG</a>
        <a href="../{year}.html">all of {year}</a>
      </div>
      <div class="topbar-right">
        {nav_link(prev_href, "←")}
        {nav_link(next_href, "→")}
      </div>
    </nav>
{article}
  </div>
</body>
</html>
"""


def render_year_page(year: str, poems: list[dict]) -> str:
    joined = "\n\n".join(render_poem_article(poem, poem["id"]) for poem in poems)
    return f"""<!DOCTYPE html>
<html lang="ne">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{year} — #BRG</title>
  <link rel="stylesheet" href="../css/style.css" />
  <link href="{FONTS}" rel="stylesheet">
</head>
<body>
  <div class="wrap">
    <nav class="topbar">
      <div class="topbar-left">
        <a href="../index.html#y{year}">#BRG</a>
      </div>
      <div class="topbar-right">
        <span class="date">{year}</span>
      </div>
    </nav>
{joined}
  </div>
</body>
</html>
"""


def render_year_panel(year: str, poems: list[dict], active: bool) -> str:
    items = []
    for poem in poems:
        opening = html.escape(poem_label(poem["title"]))
        when = html.escape(short_date(poem["date"])) if poem["date"] else ""
        when_html = f'<span class="when">{when}</span>' if when else ""
        items.append(
            f'          <li><a href="collections/{year}/{poem["id"]}.html">'
            f'<span class="opening">{opening}</span>{when_html}</a></li>'
        )
    body = "\n".join(items)
    hidden = "" if active else " hidden"
    return f"""      <section class="year-panel"{hidden} id="y{year}" data-year="{year}">
        <ul class="poem-list">
{body}
        </ul>
      </section>"""


def render_index(years: list[tuple[str, list[dict]]]) -> str:
    default_year = years[0][0] if years else ""
    nav = "\n".join(
        f'        <button type="button" class="{"is-active" if year == default_year else ""}" data-year="{year}" aria-pressed="{"true" if year == default_year else "false"}">{year}</button>'
        for year, _ in years
    )
    panels = "\n\n".join(
        render_year_panel(year, poems, active=(year == default_year))
        for year, poems in years
    )

    return f"""<!DOCTYPE html>
<html lang="ne">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>#BRG</title>
  <link rel="stylesheet" href="css/index.css" />
  <link href="{FONTS}" rel="stylesheet">
</head>
<body>
  <div class="wrap">
    <h1 class="brand">#BRG</h1>

    <nav class="years" aria-label="Years">
{nav}
    </nav>

{panels}
  </div>

  <script>
    (function () {{
      const tabs = Array.from(document.querySelectorAll(".years button"));
      const panels = Array.from(document.querySelectorAll(".year-panel"));

      function showYear(year) {{
        tabs.forEach((tab) => {{
          const on = tab.dataset.year === year;
          tab.classList.toggle("is-active", on);
          tab.setAttribute("aria-pressed", on ? "true" : "false");
        }});
        panels.forEach((panel) => {{
          panel.hidden = panel.dataset.year !== year;
        }});
        history.replaceState(null, "", "#y" + year);
      }}

      tabs.forEach((tab) => {{
        tab.addEventListener("click", () => showYear(tab.dataset.year));
      }});

      const fromHash = (location.hash || "").replace(/^#y/, "");
      if (fromHash && panels.some((p) => p.dataset.year === fromHash)) {{
        showYear(fromHash);
      }}
    }})();
  </script>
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

        year_dir = COLLECTIONS_DIR / year
        year_dir.mkdir(parents=True, exist_ok=True)
        for i, poem in enumerate(poems):
            prev_id = poems[i - 1]["id"] if i > 0 else None
            next_id = poems[i + 1]["id"] if i + 1 < len(poems) else None
            (year_dir / f"{poem['id']}.html").write_text(
                render_poem_page(year, poem, prev_id, next_id),
                encoding="utf-8",
            )
        (COLLECTIONS_DIR / f"{year}.html").write_text(
            render_year_page(year, poems), encoding="utf-8"
        )

        years.append((year, poems))
        print(f"{year}: {len(poems)} poems")

    (ROOT / "index.html").write_text(render_index(years), encoding="utf-8")
    print(f"wrote index.html ({sum(len(p) for _, p in years)} poems)")


if __name__ == "__main__":
    main()
