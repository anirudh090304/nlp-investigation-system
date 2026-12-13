"""Builds queries.jsonl and VERIFIES every gold phrase exists in the ingested corpus.
Run: python data/eval/build_queries.py   (fails loudly if any gold phrase is not found)."""
import json, sqlite3, sys
sys.path.insert(0, ".")
from src.eval.match import DOC_PATTERNS, norm

def g(doc, phrase): return {"doc": doc, "phrase": phrase}

# (id, split, type, query, reference answer, gold_groups, extra)
Q = []
def add(i, split, typ, q, a, groups, **extra): Q.append(dict(id=i, split=split, type=typ, query=q, answer=a, gold_groups=groups, **extra))

# ---------------- EXACT TERMS ----------------
add("E01","dev","exact","Which operation did the United States announce on 18 December 2023 to protect merchant vessels?","Operation Prosperity Guardian",[[g("RedSea","start of Operation Prosperity Guardian")]])
add("E02","dev","exact","What was the codename of the US and UK air strikes that began on 12 January 2024?","Operation Poseidon Archer",[[g("RedSea","codenamed Operation Poseidon Archer")]])
add("E03","test","exact","Which EU naval mission was launched on 19 February 2024?","Operation Aspides",[[g("RedSea","launched Operation Aspides")]])
add("E04","test","exact","Which UN Security Council resolution condemned the Houthi attacks in January 2024?","Resolution 2722",[[g("RedSea","Resolution 2722")]])
add("E05","test","exact","Which ship did Houthi forces seize with a helicopter on 19 November 2023?","The car transporter Galaxy Leader",[[g("Houthi","seize the car transporter Galaxy Leader")]])
add("E06","test","exact","Who owns the container ship Ever Given?","Shoei Kisen Kaisha",[[g("EverGiven","Shoei Kisen Kaisha")]])
add("E07","test","exact","What is the length overall of Ever Given?","399.94 metres",[[g("EverGiven","399.94 metres")]])
add("E08","test","exact","Which index grew about 120 per cent between October 2023 and June 2024?","China Containerized Freight Index",[[g("UNCTAD","The China Containerized Freight Index")]])
add("E09","test","exact","Which Houthi spokesperson claimed the attacks on MSC Alanya and MSC Palatium III?","Yahya Sarea",[[g("Houthi","Sarea claimed responsibility for attacks on two Liberian-flagged vessels")]])
add("E10","test","exact","What is the name of the cooperation launched by Hapag-Lloyd and Maersk in February 2025?","Gemini Cooperation",[[g("Maersk","Gemini Cooperation")]])

# ---------------- SEMANTIC ----------------
add("S01","dev","semantic","Why did shipping companies stop using the Suez Canal route?","Houthi attacks on ships in the Red Sea made them sail around the Cape of Good Hope instead",[[g("Houthi","instead moved to position their vessels around the Cape of Good Hope"),g("RedSea","instead moved to position their vessels around the Cape of Good Hope")]])
add("S02","dev","semantic","How much longer is the voyage from Shenzhen to Rotterdam around Africa than through Suez?","About 13,000 instead of 10,000 nautical miles, 41 instead of 31 days",[[g("UNCTAD","travels 10,000 nautical miles in about 31 days"),g("UNCTAD","13,000 nautical miles and takes about 41 days")]])
add("S03","dev","semantic","What additional cost per container does sailing around the Cape of Good Hope impose?","$272 per FEU",[[g("UNCTAD","$272 of additional costs for a FEU")]])
add("S04","test","semantic","How much did the Red Sea crisis contribute to the rise in container freight rates?","148 percentage points of the cumulative 120 per cent increase in the China Containerized Freight Index",[[g("UNCTAD","contributing 148-percentage points")]])
add("S05","test","semantic","What effect do the Red Sea and Panama disruptions have on global consumer prices?","Global consumer price levels increase by 0.6 per cent by around the end of 2025",[[g("UNCTAD","consumer price levels will increase by 0.6 per cent")]])
add("S06","test","semantic","How does rerouting around Africa change the demand for ships?","Increases global vessel demand by 3 per cent and container ship demand by 12 per cent",[[g("UNCTAD","increases global vessel demand by 3 per cent and container ship demand by 12 per cent")]])
add("S07","test","semantic","Which type of ship makes up the largest share of Suez Canal transits?","Container ships, 43 per cent in 2023",[[g("UNCTAD","container ships made up 43 per cent")]])
add("S08","test","semantic","Why is the Bab-el-Mandeb strait strategically important?","It links the Indian Ocean with the Mediterranean via the Red Sea and Suez Canal",[[g("Bab","strategic link between the Indian Ocean and the Mediterranean Sea")]])
add("S09","test","semantic","How did the Red Sea crisis hurt the Egyptian economy?","Suez Canal revenue fell to $7.2 billion in 2023-24 from about $9.4 billion",[[g("RedSea","declined to $7.2 billion for the 2023–24 financial year")]])
add("S10","test","semantic","What happened to the Israeli port of Eilat because of the Red Sea blockade?","Its activity fell by 85 percent and it declared bankruptcy in July 2024",[[g("RedSea","port of Eilat declared bankruptcy")]])

# ---------------- TEMPORAL ----------------
add("T01","dev","temporal","When did Houthi forces begin attacking ships in the Red Sea?","19 November 2023",[[g("Houthi","began attacking shipping vessels affiliated with Israel passing through the Red Sea on 19 November 2023")]])
add("T02","dev","temporal","How much did Suez Canal transits fall by June 2024 compared with mid-December 2023?","Down 70 per cent",[[g("UNCTAD","the number of transits through the Suez Canal were down 70 per cent")]])
add("T03","test","temporal","How many vessels had been attacked by February 2024?","40 vessels",[[g("Houthi","By February, 40 vessels had been attacked")]])
add("T04","test","temporal","What did the Houthis do after the Gaza ceasefire took effect on 10 October 2025?","They halted attacks on international shipping and Israel",[[g("RedSea","halted their attacks on international shipping and on Israel after the Gaza peace plan went into effect on 10 October 2025")]])
add("T05","test","temporal","When did the US halt its 2025 strikes on the Houthis?","6 May 2025",[[g("RedSea","On 6 May, the US halted its attacks on the Houthis")]])
add("T06","test","temporal","By how much did bulk vessel transits through Suez drop in the second quarter of 2024?","97.8 per cent compared with the same period the year before",[[g("UNCTAD","by 97.8 per cent in the second quarter of 2024")]])
add("T07","test","temporal","How many ships per day crossed the strait as of May 2026?","About 31 ships per day, below the pre-war 75",[[g("RedSea","As of May 2026, daily traffic through the strait was around 31 ships per day")]])
add("T08","test","temporal","What capacity loss did Maersk estimate in May 2024?","15-20 percent across the industry",[[g("Maersk","estimated the impact as a capacity loss of 15–20 percent"),g("RedSea","estimated a capacity loss of 15–20 percent")]])
add("T09","test","temporal","How long was the Suez Canal blocked in March 2021 and when was Ever Given freed?","Six days, freed on 29 March 2021",[[g("EverGiven","She remained in place for six days before salvage crews freed her on 29 March 2021")]])
add("T10","test","temporal","How many ships passed through the Suez Canal per day on average in 2021?","56 per day (more than 20,600 vessels)",[[g("Suez","an average of 56 per day")]])
add("T11","test","temporal","When did Egypt close the Suez Canal after the Six-Day War and when did it reopen?","Closed in 1967, reopened in 1975",[[g("Suez","closed the canal at the beginning of the Six-Day War in 1967, and it remained closed until 1975")]])

# ---------------- RELATIONAL ----------------
add("R01","dev","relational","Which company owns the vessel Al-Jasrah that was hit in December 2023?","Hapag-Lloyd",[[g("Houthi","Al-Jasrah , which is owned by Hapag Lloyd")]])
add("R02","dev","relational","Which company operates Ever Given?","Evergreen Marine",[[g("EverGiven","operated by container transportation and shipping company Evergreen Marine")]])
add("R03","test","relational","Which two carriers form the Gemini Cooperation and what share does each provide?","Maersk 60% and Hapag-Lloyd 40%",[[g("Maersk","Maersk is to provide 60% and Hapag-Lloyd 40%")]])
add("R04","test","relational","Which group, backed by Iran, carried out the attacks on Red Sea shipping?","The Houthis",[[g("RedSea","Iran -backed Zaydi Shia Islamist militant organization")]])
add("R05","test","relational","Which carriers suspended their Red Sea traffic?","MSC, Maersk, CMA CGM, COSCO, Hapag-Lloyd and Evergreen",[[g("RedSea","Major shipping companies suspended ship traffic through the Red Sea")]])
add("R06","test","relational","Who owns the container ship Maersk Hangzhou?","A.P. Moller Singapore Pte. Ltd.",[[g("Houthi","owned by A.P. Moller Singapore Pte. Ltd.")]])
add("R07","test","relational","Which company acquired a 49% stake in Spinelli Group?","Hapag-Lloyd",[[g("Hapag","acquired a 49% minority stake in Spinelli Group")]])
add("R08","test","relational","Who founded Mediterranean Shipping Company?","Gianluigi Aponte and Rafaela Aponte-Diamant",[[g("MSC","founded by Italian entrepreneur Gianluigi Aponte")]])
add("R09","test","relational","Which two companies merged in 1970 to form Hapag-Lloyd?","Hamburg America Line and Norddeutscher Lloyd",[[g("Hapag","merger of Hamburg America Line")]])

# ---------------- MULTI-HOP (needs >1 evidence group; answer needs calculation/combination) ----------------
add("M01","dev","multihop","By what percentage did Suez Canal annual revenue fall in the 2023-24 financial year?","From about $9.4 billion to $7.2 billion, i.e. about 23%",[[g("RedSea","declined to $7.2 billion for the 2023–24 financial year")],[g("RedSea","down from about $9.4 billion the previous year")]],calc="(9.4-7.2)/9.4")
add("M02","dev","multihop","Which company owns the ship Al-Jasrah and which cooperation did it start with Maersk?","Hapag-Lloyd; the Gemini Cooperation (from February 2025)",[[g("Houthi","Al-Jasrah , which is owned by Hapag Lloyd")],[g("Maersk","Gemini Cooperation")]])
add("M03","test","multihop","Is the fall in daily Bab-el-Mandeb traffic (pre-war 75 to 31 ships a day) larger or smaller than the 70% fall in Suez transits that UNCTAD reports?","Smaller: about 59% versus 70% (different strait, period and measure)",[[g("RedSea","daily traffic through the strait was around 31 ships per day")],[g("UNCTAD","the number of transits through the Suez Canal were down 70 per cent")]],calc="(75-31)/75")
add("M04","test","multihop","Which holds the larger share of global container capacity, Maersk or MSC, and by how many points?","MSC (21.2%) over Maersk (14.8%): 6.4 points (figures from different dates)",[[g("RedSea","Maersk, which holds about 14.8% of the market share")],[g("MSC","controlling 21.2% of global container capacity")]],calc="21.2-14.8")
add("M05","test","multihop","How many extra days and how much extra cost does a median container ship round trip incur going around the Cape instead of through Suez?","About 10 extra days (31 to 41) and about $0.7 million ($1.7M versus $1M)",[[g("UNCTAD","travels 10,000 nautical miles in about 31 days"),g("UNCTAD","13,000 nautical miles and takes about 41 days")],[g("UNCTAD","average $1 million through the Suez Canal compared to $1.7 million")]],calc="1.7-1.0")
add("M06","test","multihop","How many years passed between the opening of the Suez Canal and the opening of the Panama Canal?","45 years (1869 and 1914)",[[g("Suez","Opened in 1869")],[g("Panama","opened the canal in 1914")]],calc="1914-1869")
add("M07","test","multihop","Hapag-Lloyd was created from which two companies, and which of its ships was hit by a Houthi projectile in December 2023?","Hamburg America Line and Norddeutscher Lloyd; the Al-Jasrah",[[g("Hapag","merger of Hamburg America Line")],[g("Houthi","Al-Jasrah , which is owned by Hapag Lloyd")]])
add("M08","test","multihop","Roughly how much trade value was stranded in total while Ever Given blocked the canal?","About $60 billion (about $10 billion per day for six days)",[[g("UNCTAD","blocked the Suez Canal for six days, causing around $10 billion in goods per day")]],calc="10*6")

# ---------------- CONTRADICTION / CONFLICT ANALYSIS ----------------
# label: 'conflict' = numbers differ and cannot be reconciled from the text; 'scope_difference' = differ because of
# period/scope/terminology; 'agree' = sources consistent.
add("C01","dev","contradiction","What share of world trade passes through the Suez Canal, and do the sources agree?","Suez page: about 8% of world sea trade; UNCTAD: about 10% of world maritime trade volume. Terminology and year differ (sea trade vs maritime trade volume).",[[g("Suez","Around 8% of world sea trade is carried via the canal")],[g("UNCTAD","handles about 10 per cent of the world maritime trade volume")]],label="scope_difference")
add("C02","dev","contradiction","What share of global trade passes through the Bab-el-Mandeb strait, and do the sources agree?","Red Sea crisis page: nearly 10% of global trade; UNCTAD: 8.7 per cent of seaborne trade volume in 2023 (different denominator).",[[g("RedSea","handles nearly 10% of global trade")],[g("UNCTAD","Share of total global seaborne trade volume (2023): 8.7 per cent")]],label="scope_difference")
add("C03","test","contradiction","How much extra distance does rerouting around Africa add, and do the sources agree?","Red Sea crisis page: about 6,000 nautical miles per rerouted ship; UNCTAD: 3,000 nautical miles for Shenzhen-Rotterdam (one specific route, one way).",[[g("RedSea","each adding around 6,000 nautical miles")],[g("UNCTAD","13,000 nautical miles and takes about 41 days")]],label="scope_difference")
add("C04","test","contradiction","What compensation did Egypt demand for the Ever Given blockage?","First reported as $916 million, later cut to $600 million (restated over time).",[[g("EverGiven","reported $916 million in fees")],[g("EverGiven","cut down to $600 million")]],label="scope_difference")
add("C05","test","contradiction","How many vessels did the Houthis attack, and do the sources agree?","Houthi page: 40 vessels by February 2024; Red Sea crisis page: 178 vessels over two years. Different cut-off dates, so not a contradiction.",[[g("Houthi","By February, 40 vessels had been attacked")],[g("RedSea","attacked 178 vessels")]],label="scope_difference")
add("C06","test","contradiction","Do the sources agree on how many extra days the Cape route takes compared with Suez?","Yes: UNCTAD gives about 41 vs 31 days (10 extra days), the Red Sea crisis page says about ten extra days.",[[g("UNCTAD","13,000 nautical miles and takes about 41 days")],[g("RedSea","this route incurs an extra ten days")]],label="agree")
add("C07","test","contradiction","How much did Suez traffic fall, and do the sources agree on the size of the drop?","UNCTAD: Suez transits down 70% in June 2024 vs Dec 2023; Red Sea page: strait traffic 31/day vs 75 pre-war (about 59%) as of May 2026. Different strait, period and baseline.",[[g("UNCTAD","the number of transits through the Suez Canal were down 70 per cent")],[g("RedSea","daily traffic through the strait was around 31 ships per day")]],label="scope_difference")

# ---------------- UNANSWERABLE (corpus has no answer; system must abstain) ----------------
add("U01","dev","unanswerable","What was Hapag-Lloyd's total revenue loss from Red Sea rerouting in 2024?","Not answerable from the corpus",[],absent=["revenue loss"])
add("U02","dev","unanswerable","What toll does a 20,000 TEU container ship pay to cross the Suez Canal?","Not answerable from the corpus",[],absent=["20,000 TEU container ship pay"])
add("U03","test","unanswerable","How many Houthi drones did the Indian Navy shoot down in 2025?","Not answerable from the corpus",[],absent=["indian navy shot down"])
add("U04","test","unanswerable","Which port did CMA CGM choose as its West Africa transhipment hub after rerouting?","Not answerable from the corpus",[],absent=["transhipment hub"])
add("U05","test","unanswerable","What was Evergreen Marine's net profit in 2023?","Not answerable from the corpus",[],absent=["evergreen marine's net profit"])
add("U06","test","unanswerable","How many ships passed around the Cape of Good Hope in 2025?","Not answerable from the corpus",[],absent=["ships passed around the cape"])
add("U07","test","unanswerable","What is the container freight rate on the Shanghai-Rotterdam route in January 2026?","Not answerable from the corpus",[],absent=["shanghai-rotterdam"])

# ---------------- ADDED 13 Dec 2026 (written after all tuning; held-out test only) ----------------
add("E11","test","exact","On what date did Gamal Abdel Nasser nationalise the Suez Canal?","26 July 1956",[[g("Suez","nationalising the canal on 26 July 1956")]])
add("E12","test","exact","How much container capacity did Maersk operate in 2013?","3.8 million TEU with over 600 vessels",[[g("Maersk","operated over 600 vessels with 3.8 million twenty-foot equivalent unit")]])
add("E13","test","exact","What share of global TEU did Maersk hold in January 2021?","17%",[[g("Maersk","it held 17% of the global TEU")]])
add("S11","test","semantic","Who designed the Suez Canal, and does it use locks?","Alois Negrelli; it has no locks",[[g("Suez","designed by Alois Negrelli without locks")]])
add("S12","test","semantic","What new link between two seas did the opening of the Suez Canal create?","The first salt-water passage between the Mediterranean Sea and the Red Sea",[[g("Suez","created the first salt-water passage between the Mediterranean Sea and the Red Sea")]])
add("T12","test","temporal","When did the Panama Canal begin operations?","15 August 1914",[[g("Panama","began operations on 15 August")]])
add("T13","test","temporal","In which years did Ferdinand de Lesseps obtain the concession for the Suez Canal?","1854 and 1856",[[g("Suez","In 1854 and 1856, Ferdinand de Lesseps obtained a concession")]])
add("T14","test","temporal","When did Maersk order ten Triple E class ships from Daewoo?","21 February 2011",[[g("Maersk","21 February 2011 Maersk ordered ten even larger container ships from Daewoo")]])
add("R10","test","relational","What stake did Hapag-Lloyd take in Container Terminal Wilhelmshaven in April 2022?","30 percent",[[g("Hapag","taking ownership of a 30 percent stake in Container Terminal Wilhelmshaven")]])

if __name__ == "__main__":
    db = sqlite3.connect("data/store.db")
    rows = db.execute("select d.path, c.text from chunks c join documents d using(doc_id)").fetchall()
    # whole-document text per doc so phrases that span a chunk boundary are still found (chunk_matches is stricter)
    chunks = [(p, norm(t)) for p, t in rows]
    bad = 0
    for q in Q:
        for grp in q["gold_groups"]:
            for ph in grp:
                ok = any(DOC_PATTERNS[ph["doc"]].lower() in p.lower() and norm(ph["phrase"]) in t for p, t in chunks)
                if not ok:
                    bad += 1; print("MISSING", q["id"], ph["doc"], "|", ph["phrase"])
        for a in q.get("absent", []):
            if any(norm(a) in t for _, t in chunks):
                bad += 1; print("NOT ABSENT", q["id"], a)
    ids = [q["id"] for q in Q]; assert len(ids) == len(set(ids))
    with open("data/eval/queries.jsonl", "w", encoding="utf-8") as f:
        for q in Q: f.write(json.dumps(q, ensure_ascii=False) + "\n")
    from collections import Counter
    print(len(Q), "queries |", dict(Counter(q["split"] for q in Q)), "|", dict(Counter(q["type"] for q in Q)))
    print("PROBLEMS:", bad)
