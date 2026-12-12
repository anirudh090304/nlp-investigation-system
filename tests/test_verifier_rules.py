"""Regression tests for the deterministic parts of verifier v2. Each case comes from an error found in
results/verifier_errors_test.md (evidence strings copied from that file; R03's evidence is SYNTHETIC because the file
truncated it). Run: python -m tests.test_verifier_rules"""
from src.verify.verifier import (check_numbers, check_entities, relation_binding, swap_binding, union_premise,
                                 strip_missing_years)

E06 = ("The ship is owned by Shoei Kisen Kaisha (a ship-owning and leasing subsidiary of the large Japanese shipbuilding "
       "company Imabari Shipbuilding ), and is time chartered and operated by container transportation and shipping "
       "company Evergreen Marine , headquartered in Luzhu , Taoyuan , Taiwan .")
R03_SYNTHETIC = "Maersk will provide 60% and Hapag-Lloyd 40% of the capacity of the Gemini Cooperation."
T05 = "On 6 May, the US halted its attacks on the Houthis following a ceasefire agreement."
S08 = "The Bab al-Mandab acts as a strategic link between the Indian Ocean and the Mediterranean Sea via the Red Sea."
R04 = "The Houthi movement is an Iran -backed Zaydi Shia Islamist militant organization that exercises control over parts of Yemen."
C06 = "Many ships instead took a safer route, going around Africa and the Cape of Good Hope , although this route incurs an extra ten days."
fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

# 1 role swaps that were ACCEPTED in v1
check("E06 false 'owned by Evergreen' -> binding fails", not relation_binding("The container ship Ever Given is owned by Evergreen Marine.", E06)[0])
check("E06 true 'owned by Shoei Kisen Kaisha' -> binding ok", relation_binding("The container ship Ever Given is owned by Shoei Kisen Kaisha.", E06)[0])
check("R03 swapped 40/60 -> binding fails", not swap_binding("The Gemini Cooperation is formed by Maersk, which provides 40% of the capacity, and Hapag-Lloyd, which provides 60%.", R03_SYNTHETIC)[0])
check("R03 correct 60/40 -> binding ok", swap_binding("The Gemini Cooperation is formed by Maersk, which provides 60% of the capacity, and Hapag-Lloyd, which provides 40%.", R03_SYNTHETIC)[0])
# 2 entity known only from page / spelling / plural
check("C06 'UNCTAD' missing without context", not check_entities("UNCTAD says the Cape route takes about 41 days.", C06)[0])
check("C06 'UNCTAD' found via source name", check_entities("UNCTAD says the Cape route takes about 41 days.", C06 + " unctad_rmt_2024.pdf p.83")[0])
check("S08 Mandeb ~ Mandab (fuzzy)", check_entities("The Bab-el-Mandeb strait links the Indian Ocean with the Mediterranean.", S08)[0])
check("R04 Houthis ~ Houthi (plural)", check_entities("The Iran-backed Houthis carried out the attacks.", R04)[0])
# 3 year only in heading
check("T05 year 2025 missing without heading", not check_numbers("The US halted its 2025 strikes on the Houthis on 6 May 2025.", T05)[0])
check("T05 year found via heading context", check_numbers("The US halted its 2025 strikes on the Houthis on 6 May 2025.", T05 + " Second ceasefire (2025)")[0])
# 4 the original protections still work
check("wrong entity still rejected", not check_entities("The United States announced Operation Poseidon Archer on 18 December 2023.", "The US announced Operation Prosperity Guardian on 18 December 2023.")[0])
check("wrong number still rejected", not check_numbers("Ever Given has a length overall of 299.94 metres.", "Ever Given has a length overall of 399.94 metres.")[0])
check("wrong year still rejected", not check_numbers("Houthi forces seized the ship on 19 November 2022.", "Houthi forces seized the ship on 19 November 2023.")[0])
# 5 helpers
up = union_premise("MSC controls 21.2% of capacity, more than the 14.8% of Maersk.", ["Maersk holds 14.8% of the market. It sails widely.", "MSC controls 21.2% of global container capacity as of November 2025."])
check("union premise holds BOTH facts", "14.8%" in up and "21.2%" in up)
check("year stripped only when absent from premise", strip_missing_years("By February 2024, 40 vessels had been attacked.", "By February, 40 vessels had been attacked.") == "By February, 40 vessels had been attacked.")
check("no stripping when year present", strip_missing_years("By February 2024, 40 vessels.", "By February 2024, 40 vessels.") is None)
print("\n%d failures" % len(fails)); raise SystemExit(1 if fails else 0)
