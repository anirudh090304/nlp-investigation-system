"""Third source type (Req. A): turn the 'wikitable' tables of the downloaded Wikipedia pages into CSV files.
Each CSV gets a leading 'table_title' column (page + caption/section) so that table rows keep their context when they are
chunked. Run: python -m src.ingest.extract_tables   (then: python -m src.ingest.pipeline)"""
import io, os, re
import pandas as pd
from bs4 import BeautifulSoup


def clean(x):
    return re.sub(r"\[[^\]]*\]", "", str(x)).strip()           # drop footnote markers like [12]


def extract(html_dir="data/raw/html", out_dir="data/raw/csv", max_per_page=6, min_rows=4):
    os.makedirs(out_dir, exist_ok=True)
    report = []
    for f in sorted(os.listdir(html_dir)):
        if not (f.startswith("wiki_") and f.endswith(".html")):
            continue
        page = f[5:-5]
        soup = BeautifulSoup(open(os.path.join(html_dir, f), encoding="utf-8", errors="ignore").read(), "html.parser")
        n = 0
        for t in soup.find_all("table", class_="wikitable"):
            if n >= max_per_page:
                break
            try:
                df = pd.read_html(io.StringIO(str(t)))[0]
            except Exception:
                continue
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = [" ".join(dict.fromkeys(clean(c) for c in col if "Unnamed" not in str(c))) for col in df.columns]
            df.columns = [clean(c) or f"col{i}" for i, c in enumerate(df.columns)]
            df = df.dropna(axis=1, how="all").map(clean) if hasattr(df, "map") else df.dropna(axis=1, how="all").applymap(clean)
            if len(df) < min_rows or df.shape[1] < 2:
                continue
            numeric = df.apply(lambda col: col.str.contains(r"\d", regex=True)).values.mean()
            if numeric < 0.2:                                  # navigation / pure-text tables are skipped
                continue
            cap = t.find("caption")
            if cap is None:
                h = t.find_previous(["h2", "h3"])
                cap_txt = h.get_text(" ", strip=True) if h else ""
            else:
                cap_txt = cap.get_text(" ", strip=True)
            df.insert(0, "table_title", f"{page.replace('_', ' ')}: {clean(cap_txt)[:80]}")
            n += 1
            out = os.path.join(out_dir, f"wiki_{page}_table{n}.csv")
            df.to_csv(out, index=False, encoding="utf-8")
            report.append((out, len(df), df.shape[1]))
    for r in report:
        print(f"{r[0]}: {r[1]} rows x {r[2]} cols")
    print(f"\n{len(report)} tables written. Licence: CC BY-SA (derived from Wikipedia); record in data/provenance.md.")
    return report


if __name__ == "__main__":
    extract()
