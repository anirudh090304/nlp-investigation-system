"""Downloads the legally usable corpus (Wikipedia CC BY-SA, UNCTAD open reports, IMF PortWatch).
Run: python data/download_data.py     (failed downloads are listed; add them manually if needed)
Record every source in data/provenance.md (title, URL, licence, access date)."""
import os
import requests

HEADERS = {"User-Agent": "NLP-exam-student-project/1.0 (educational use)"}
WIKI = ["Red_Sea_crisis", "Houthi_attacks_on_commercial_shipping", "Suez_Canal", "Ever_Given",
        "Cape_of_Good_Hope", "Bab-el-Mandeb", "Maersk", "Hapag-Lloyd", "Mediterranean_Shipping_Company",
        "Container_ship", "Supply_chain", "Bosphorus", "Panama_Canal", "Strait_of_Hormuz"]
WIKI_URL = "https://en.wikipedia.org/api/rest_v1/page/html/{}"
FILES = {  # VERIFY these URLs in a browser; replace if a link has moved
    "data/raw/pdf/unctad_rmt_2024.pdf": "https://unctad.org/system/files/official-document/rmt2024_en.pdf",
}


def get(url, dest):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    try:
        r = requests.get(url, headers=HEADERS, timeout=60)
        r.raise_for_status()
        open(dest, "wb").write(r.content)
        print("OK  ", dest)
    except Exception as e:
        print("FAIL", url, e)


if __name__ == "__main__":
    for page in WIKI:
        get(WIKI_URL.format(page), f"data/raw/html/wiki_{page}.html")
    for dest, url in FILES.items():
        get(url, dest)
    print("\nMANUAL STEP: download the IMF PortWatch chokepoint transit data (CSV) from "
          "https://portwatch.imf.org and save it as data/raw/csv/portwatch_chokepoints.csv")
