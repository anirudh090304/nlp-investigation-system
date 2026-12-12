"""Gold-evidence matching. A retrieved chunk is RELEVANT if it contains a gold phrase.
Matching on phrases (not chunk ids) keeps the gold standard valid when chunk size changes (Req. G)."""
import re

DOC_PATTERNS = {"RedSea": "Red_Sea_crisis", "Houthi": "Houthi_attacks", "UNCTAD": "unctad", "Suez": "wiki_Suez_Canal",
                "EverGiven": "Ever_Given", "Maersk": "wiki_Maersk", "Hapag": "Hapag", "MSC": "Mediterranean",
                "Panama": "Panama", "Container": "Container_ship", "Bab": "Bab-el", "Cape": "Cape_of_Good",
                "Supply": "Supply_chain"}


def norm(s):
    s = s.lower()
    s = re.sub(r"\s+([,.;:)\]])", r"\1", s)
    s = re.sub(r"([(\[])\s+", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def chunk_matches(chunk, group):
    """chunk: dict with 'text','source'; group: list of {'doc','phrase'} alternatives."""
    t = norm(chunk["text"])
    return any(DOC_PATTERNS[g["doc"]].lower() in chunk["source"].lower() and norm(g["phrase"]) in t for g in group)
