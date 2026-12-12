"""Parsers for 3+ source types. Each returns a list of (page_or_section, text)."""
import os
import re


def parse_pdf(path):
    """Extract text per page and drop running headers/footers: a line (digits ignored) that
    appears on >=30% of pages is boilerplate, not content."""
    import pymupdf as fitz  # PyMuPDF
    from collections import Counter
    pages = []
    with fitz.open(path) as doc:
        for i, page in enumerate(doc, 1):
            pages.append((i, page.get_text("text")))
    norm = lambda l: re.sub(r"\d+", "#", l.strip().lower())
    counts = Counter(norm(l) for _, t in pages for l in set(t.splitlines()) if l.strip())
    limit = max(3, 0.3 * len(pages))
    boiler = {k for k, c in counts.items() if c >= limit}
    out = []
    for i, t in pages:
        kept = "\n".join(l for l in t.splitlines() if norm(l) not in boiler)
        if kept.strip():
            out.append((f"p.{i}", kept))
    return out


SKIP_SECTIONS = {"references", "citations", "notes", "footnotes", "external links", "further reading",
                 "bibliography", "see also", "sources", "works cited"}


def parse_html(path):
    """Keep article prose only. Wikipedia reference lists, 'See also' and 'External links'
    are removed: they are bibliography noise that otherwise outranks real evidence."""
    from bs4 import BeautifulSoup
    with open(path, encoding="utf-8", errors="ignore") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "sup", "table"]):
        tag.decompose()
    for tag in soup.select(".reflist, .references, .mw-references-wrap, .navbox, .mw-editsection, "
                           ".hatnote, .sidebar, .thumbcaption, .refbegin, #catlinks"):
        tag.decompose()
    out, section, buf, skipping = [], "intro", [], False
    for el in soup.find_all(["h1", "h2", "h3", "p", "li"]):
        if el.name in ("h1", "h2", "h3"):
            if buf and not skipping:
                out.append((section, " ".join(buf)))
            buf = []
            section = re.sub(r"\[edit\]", "", el.get_text(" ", strip=True)).strip()[:80]
            skipping = section.lower() in SKIP_SECTIONS
        elif not skipping:
            t = el.get_text(" ", strip=True)
            if len(t.split()) >= 4:          # drop menu fragments / empty list items
                buf.append(t)
    if buf and not skipping:
        out.append((section, " ".join(buf)))
    return out


def parse_csv(path, rows_per_block=25):
    """Turn tabular rows into sentences so they are searchable like text."""
    import pandas as pd
    df = pd.read_csv(path)
    out, lines = [], []
    for i, row in df.iterrows():
        lines.append("; ".join(f"{c}: {v}" for c, v in row.items() if str(v) != "nan"))
        if len(lines) == rows_per_block:
            out.append((f"rows {i - rows_per_block + 2}-{i + 1}", "\n".join(lines)))
            lines = []
    if lines:
        out.append((f"rows {len(df) - len(lines) + 1}-{len(df)}", "\n".join(lines)))
    return out


def parse_txt(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        return [("full", f.read())]


PARSERS = {".pdf": ("pdf", parse_pdf), ".html": ("html", parse_html), ".htm": ("html", parse_html),
           ".csv": ("csv", parse_csv), ".txt": ("txt", parse_txt)}


def parse_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext not in PARSERS:
        raise ValueError(f"Unsupported format: {ext}")
    source_type, fn = PARSERS[ext]
    return source_type, fn(path)


def guess_year(text):
    years = re.findall(r"\b(20[0-3]\d)\b", text[:5000])
    return max(set(years), key=years.count) if years else None
