# Data provenance

The corpus covers the 2023–2024 disruption of Red Sea / Suez Canal shipping and related context (Ever Given 2021, Panama Canal, major carriers). It contains no confidential or personal data. The raw files are **not redistributed** in this repository (`data/raw/` is in `.gitignore`); they are re-created with the commands below.

## How to rebuild the data
```
python data\download_data.py              # downloads the HTML pages and the UNCTAD PDF into data\raw\
python -m src.ingest.extract_tables       # extracts Wikipedia tables into data\raw\csv\*.csv (third format)
python -m src.ingest.pipeline             # parses, cleans, chunks and stores everything in data\store.db
```

## Sources

| # | Source | Format | URL | Licence |
|---|---|---|---|---|
| 1 | Wikipedia: Suez Canal | HTML | https://en.wikipedia.org/wiki/Suez_Canal | CC BY-SA 4.0 |
| 2 | Wikipedia: Panama Canal | HTML | https://en.wikipedia.org/wiki/Panama_Canal | CC BY-SA 4.0 |
| 3 | Wikipedia: Red Sea crisis | HTML | https://en.wikipedia.org/wiki/Red_Sea_crisis | CC BY-SA 4.0 |
| 4 | Wikipedia: Houthi attacks on commercial vessels | HTML | https://en.wikipedia.org/wiki/Houthi_attacks_on_commercial_vessels | CC BY-SA 4.0 |
| 5 | Wikipedia: Bab-el-Mandeb | HTML | https://en.wikipedia.org/wiki/Bab-el-Mandeb | CC BY-SA 4.0 |
| 6 | Wikipedia: Bosphorus | HTML | https://en.wikipedia.org/wiki/Bosphorus | CC BY-SA 4.0 |
| 7 | Wikipedia: Cape of Good Hope | HTML | https://en.wikipedia.org/wiki/Cape_of_Good_Hope | CC BY-SA 4.0 |
| 8 | Wikipedia: Ever Given | HTML | https://en.wikipedia.org/wiki/Ever_Given | CC BY-SA 4.0 |
| 9 | Wikipedia: Maersk | HTML | https://en.wikipedia.org/wiki/Maersk | CC BY-SA 4.0 |
| 10 | Wikipedia: Mediterranean Shipping Company | HTML | https://en.wikipedia.org/wiki/Mediterranean_Shipping_Company | CC BY-SA 4.0 |
| 11 | Wikipedia: Hapag-Lloyd | HTML | https://en.wikipedia.org/wiki/Hapag-Lloyd | CC BY-SA 4.0 |
| 12 | Wikipedia: Container ship | HTML | https://en.wikipedia.org/wiki/Container_ship | CC BY-SA 4.0 |
| 13 | Wikipedia: Supply chain | HTML | https://en.wikipedia.org/wiki/Supply_chain | CC BY-SA 4.0 |
| 14 | UNCTAD, *Review of Maritime Transport 2024: Navigating maritime chokepoints* | PDF | https://unctad.org/publication/review-maritime-transport-2024 | United Nations publication; used for non-commercial academic work with attribution; not redistributed here |
| 15–29 | 15 tables extracted from the Wikipedia pages above | CSV | derived from sources 1–13 | CC BY-SA 4.0 (derived) |

All files were downloaded in December 2026. Wikipedia pages are living documents, so a later download can differ from the version evaluated. The page "Houthi attacks on commercial shipping" was renamed by Wikipedia to "Houthi attacks on commercial vessels" before download.

## Preprocessing
- **HTML:** BeautifulSoup; removes References, Citations, Notes, External links and See also sections, citation markup and short navigation fragments. Tables are skipped in the text and exported separately as CSV.
- **PDF:** PyMuPDF; removes header and footer lines that repeat on many pages.
- **CSV:** each row becomes one text line of "column: value" pairs.
- **Chunking:** 128-word chunks (chosen on the dev split), with source file, section or page, dates, entities and document class as metadata.
- **Deduplication:** SHA-256 for unchanged files; MinHash for near-duplicates. New files are added incrementally.

## Scope and limitations
- English only; mostly encyclopaedic text plus one institutional report, so there are few primary sources (no company filings or news wires).
- Wikipedia figures can differ from UNCTAD figures (for example the Suez share of world trade, 8% vs 10%); these differences are used as contradiction cases, not corrected.
- The evaluation set (`data/eval/`) was written from this corpus and is part of the repository.
- During the application test on 12 December 2026, one test file (`test_upload.txt`, 1 chunk) was added to the local database. It is not part of the evaluated corpus.
