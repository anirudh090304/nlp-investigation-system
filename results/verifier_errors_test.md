# Verifier errors (full variant) - fill in the failure category by hand

## E06 [oracle, false, fault=entity] expected supported=False got supported
- claim: The container ship Ever Given is owned by Evergreen Marine.
- entail 1.00 contra 0.00 lexical 1.00 missing numbers [] missing entities []
- best evidence window: The ship is owned by Shoei Kisen Kaisha (a ship-owning and leasing subsidiary of the large Japanese shipbuilding company Imabari Shipbuilding ), and is time chartered and operated by container transportation and shipping company Evergreen Marine , headquartered in Luzhu , Taoyuan , Taiwan . Ever Giv
- CATEGORY: 

## E06 [retrieved, false, fault=entity] expected supported=False got supported
- claim: The container ship Ever Given is owned by Evergreen Marine.
- entail 1.00 contra 0.00 lexical 1.00 missing numbers [] missing entities []
- best evidence window: The ship is owned by Shoei Kisen Kaisha (a ship-owning and leasing subsidiary of the large Japanese shipbuilding company Imabari Shipbuilding ), and is time chartered and operated by container transportation and shipping company Evergreen Marine , headquartered in Luzhu , Taoyuan , Taiwan . Ever Giv
- CATEGORY: 

## S06 [oracle, true, fault=-] expected supported=True got contradicted
- claim: Rerouting around Africa increases global vessel demand by 3 per cent and container ship demand by 12 per cent.
- entail 0.51 contra 0.99 lexical 0.92 missing numbers [] missing entities []
- best evidence window: Diverting tonnage around the Cape of Good Hope increases global vessel demand by 3 per cent and container ship demand by 12 per cent (Clarksons Research, 2024a). This reflects the uplift in ton-mile demand for global vessels and container ships in June 2024 compared to the demand if there had been n
- CATEGORY: 

## S06 [retrieved, true, fault=-] expected supported=True got contradicted
- claim: Rerouting around Africa increases global vessel demand by 3 per cent and container ship demand by 12 per cent.
- entail 0.51 contra 0.99 lexical 0.92 missing numbers [] missing entities []
- best evidence window: Diverting tonnage around the Cape of Good Hope increases global vessel demand by 3 per cent and container ship demand by 12 per cent (Clarksons Research, 2024a). This reflects the uplift in ton-mile demand for global vessels and container ships in June 2024 compared to the demand if there had been n
- CATEGORY: 

## S08 [oracle, true, fault=-] expected supported=True got unsupported
- claim: The Bab-el-Mandeb strait links the Indian Ocean with the Mediterranean via the Red Sea and the Suez Canal.
- entail 1.00 contra 0.93 lexical 0.85 missing numbers [] missing entities ['Mandeb']
- best evidence window: The Bab al-Mandab acts as a strategic link between the Indian Ocean and the Mediterranean Sea via the Red Sea and the Suez Canal . Most exports of petroleum and natural gas from the Persian Gulf that transit the Suez Canal or the SUMED Pipeline pass through both the Bab al-Mandab and the Strait of H
- CATEGORY: 

## S10 [oracle, true, fault=-] expected supported=True got contradicted
- claim: Because of the Red Sea blockade, activity at the Israeli port of Eilat fell by 85 percent and the port declared bankruptcy in July 2024.
- entail 0.12 contra 0.99 lexical 0.80 missing numbers [] missing entities []
- best evidence window: In July 2024, the port of Eilat declared bankruptcy and requested support from the Israeli government due to its activity decreasing by 85% due to the Yemeni blockade in the Red Sea. In July 2025, the port's bank accounts were frozen and all operations shut down. The annual revenue of the Suez Canal
- CATEGORY: 

## S10 [retrieved, true, fault=-] expected supported=True got contradicted
- claim: Because of the Red Sea blockade, activity at the Israeli port of Eilat fell by 85 percent and the port declared bankruptcy in July 2024.
- entail 0.12 contra 0.99 lexical 0.80 missing numbers [] missing entities []
- best evidence window: In July 2024, the port of Eilat declared bankruptcy and requested support from the Israeli government due to its activity decreasing by 85% due to the Yemeni blockade in the Red Sea. In July 2025, the port's bank accounts were frozen and all operations shut down. The annual revenue of the Suez Canal
- CATEGORY: 

## T03 [oracle, true, fault=-] expected supported=True got contradicted
- claim: By February 2024, 40 vessels had been attacked.
- entail 0.00 contra 1.00 lexical 0.80 missing numbers [] missing entities []
- best evidence window: Houthi forces began attacking shipping vessels affiliated with Israel passing through the Red Sea on 19 November 2023. By February, 40 vessels had been attacked. Global shipping companies, which had typically sailed through the Red Sea, as well as the Suez Canal , instead moved to position their ves
- CATEGORY: 

## T03 [retrieved, true, fault=-] expected supported=True got contradicted
- claim: By February 2024, 40 vessels had been attacked.
- entail 0.00 contra 1.00 lexical 0.80 missing numbers [] missing entities []
- best evidence window: Houthi forces began attacking shipping vessels affiliated with Israel passing through the Red Sea on 19 November 2023. By February, 40 vessels had been attacked. Global shipping companies, which had typically sailed through the Red Sea, as well as the Suez Canal , instead moved to position their ves
- CATEGORY: 

## T05 [oracle, true, fault=-] expected supported=True got unsupported
- claim: The US halted its 2025 strikes on the Houthis on 6 May 2025.
- entail 0.00 contra 0.00 lexical 0.83 missing numbers ['2025', '2025'] missing entities []
- best evidence window: On 6 May, the US halted its attacks on the Houthis following a ceasefire agreement where the Houthis would no longer target American shipping. By then, the US conducted strikes on over 1,000 targets in Yemen. Airwars reported that the strikes killed 224 civilians, almost double the total civilian de
- CATEGORY: 

## T09 [oracle, true, fault=-] expected supported=True got unsupported
- claim: The Suez Canal was blocked for six days in March 2021 and Ever Given was freed on 29 March 2021.
- entail 0.00 contra 0.00 lexical 0.82 missing numbers [] missing entities ['Ever Given']
- best evidence window: , the ship ran aground in the Suez Canal , blocking the channel. She remained in place for six days before salvage crews freed her on 29 March 2021.
- CATEGORY: 

## T09 [retrieved, true, fault=-] expected supported=True got unsupported
- claim: The Suez Canal was blocked for six days in March 2021 and Ever Given was freed on 29 March 2021.
- entail 0.00 contra 0.00 lexical 0.82 missing numbers [] missing entities []
- best evidence window: , the ship ran aground in the Suez Canal , blocking the channel. She remained in place for six days before salvage crews freed her on 29 March 2021.
- CATEGORY: 

## T11 [oracle, true, fault=-] expected supported=True got contradicted
- claim: Egypt closed the Suez Canal in 1967 after the Six-Day War and reopened it in 1975.
- entail 0.01 contra 0.52 lexical 0.80 missing numbers [] missing entities ['Suez Canal']
- best evidence window: Egypt closed the canal at the beginning of the Six-Day War in 1967, and it remained closed until 1975. In 2016, expansion efforts widened the Ballah Bypass for 35 km (22 mi) to decrease the canal's transit time, nearly double daily capacity from 49 to 97 ships, and create a new terminal at the canal
- CATEGORY: 

## R03 [oracle, false, fault=number] expected supported=False got supported
- claim: The Gemini Cooperation is formed by Maersk, which provides 40% of the capacity, and Hapag-Lloyd, which provides 60%.
- entail 0.85 contra 0.15 lexical 0.80 missing numbers [] missing entities []
- best evidence window: In January 2024, it was announced that Hapag-Lloyd , together with Maersk, would launch a long-term operational cooperation under the name Gemini Cooperation in February 2025. The new cooperation is expected to comprise around 340 ships with a combined capacity of 3.7 million standard containers (TE
- CATEGORY: 

## R03 [retrieved, false, fault=number] expected supported=False got supported
- claim: The Gemini Cooperation is formed by Maersk, which provides 40% of the capacity, and Hapag-Lloyd, which provides 60%.
- entail 0.98 contra 0.15 lexical 0.80 missing numbers [] missing entities []
- best evidence window: In January 2024, it was announced that Hapag-Lloyd, together with Maersk , would launch a long-term operational cooperation under the name Gemini Cooperation in February 2025; Hapag-Lloyd simultaneously announced that it would leave "THE Alliance" in January 2025. After full implementation the new c
- CATEGORY: 

## R04 [oracle, true, fault=-] expected supported=True got unsupported
- claim: The Iran-backed Houthis carried out the attacks on Red Sea shipping.
- entail 0.00 contra 0.00 lexical 0.38 missing numbers [] missing entities ['Houthis']
- best evidence window: The Houthi movement is an Iran -backed Zaydi Shia Islamist militant organization that exercises control over parts of Yemen , though it is not the country's internationally recognized government. The Houthi takeover in Yemen in 2014 resulted in the group's acquisition of the capital city of Sanaa , 
- CATEGORY: 

## M03 [oracle, true, fault=-] expected supported=True got unsupported
- claim: Daily traffic through the Bab-el-Mandeb strait fell from 75 to 31 ships a day, while UNCTAD reports a 70% fall in Suez transits.
- entail 0.00 contra 0.00 lexical 0.42 missing numbers [] missing entities []
- best evidence window: As of May 2026, daily traffic through the strait was around 31 ships per day, as it had been since January 2024, remaining below the pre-war level of 75 ships per day. During the war on Iran by the United States and Israel , the Houthis threatened to escalate the conflict on 28 February 2026. A mont
- CATEGORY: 

## M03 [retrieved, true, fault=-] expected supported=True got unsupported
- claim: Daily traffic through the Bab-el-Mandeb strait fell from 75 to 31 ships a day, while UNCTAD reports a 70% fall in Suez transits.
- entail 0.00 contra 0.00 lexical 0.58 missing numbers [] missing entities ['UNCTAD']
- best evidence window: Bab el Mandeb Strait in the southern Red Sea near Yemen in February 2025 and global freight prices by March 2025 were still significantly higher than pre- Gaza War levels. As of May 2026, daily traffic through the strait was still significantly below pre-war levels. Daily traffic was about 75 ships 
- CATEGORY: 

## M04 [oracle, true, fault=-] expected supported=True got unsupported
- claim: MSC controls 21.2% of global container capacity, more than the 14.8% market share of Maersk.
- entail 0.00 contra 0.25 lexical 0.67 missing numbers [] missing entities []
- best evidence window: Maersk, which holds about 14.8% of the market share in the global container shipping market, announced on 25 December 2023 that it would resume operations soon as a result of Operation Prosperity Guardian. By 30 December, Maersk had resumed Red Sea operations, but again paused them following the att
- CATEGORY: 

## M05 [oracle, true, fault=-] expected supported=True got unsupported
- claim: A median container ship round trip around the Cape takes about 41 days instead of 31 and costs about $1.7 million instead of $1 million.
- entail 0.00 contra 0.00 lexical 0.69 missing numbers [] missing entities []
- best evidence window: Recent bottlenecks at the Port of Singapore, caused by ships being diverted around the Cape of Good Hope, illustrate the ripple effects on other ports from the increased loads (Li, 2024 and Dom, 2024). Longer routes also hike up costs for crew wages, chartering, insurance and fuel. For instance, add
- CATEGORY: 

## M05 [retrieved, true, fault=-] expected supported=True got unsupported
- claim: A median container ship round trip around the Cape takes about 41 days instead of 31 and costs about $1.7 million instead of $1 million.
- entail 0.00 contra 0.00 lexical 0.69 missing numbers [] missing entities []
- best evidence window: Recent bottlenecks at the Port of Singapore, caused by ships being diverted around the Cape of Good Hope, illustrate the ripple effects on other ports from the increased loads (Li, 2024 and Dom, 2024). Longer routes also hike up costs for crew wages, chartering, insurance and fuel. For instance, add
- CATEGORY: 

## M06 [oracle, true, fault=-] expected supported=True got contradicted
- claim: The Suez Canal opened in 1869 and the Panama Canal opened in 1914.
- entail 0.00 contra 0.96 lexical 0.67 missing numbers [] missing entities []
- best evidence window: France began work on the canal in 1881, but stopped in 1889 because of a lack of investors' confidence due to engineering problems and a high worker mortality rate . The US took over the project in 1904 and opened the canal in 1914. The US continued to control the canal and the surrounding Panama Ca
- CATEGORY: 

## M07 [oracle, true, fault=-] expected supported=True got contradicted
- claim: Hapag-Lloyd was created from Hamburg America Line and Norddeutscher Lloyd, and its ship Al-Jasrah was hit by a Houthi projectile in December 2023.
- entail 0.00 contra 0.39 lexical 0.60 missing numbers ['2023'] missing entities []
- best evidence window: The Houthis fired naval missiles at the ships as they alleged they were traveling to Israel. On 15 December, it was reported that the Liberian-flagged Al-Jasrah , which is owned by Hapag Lloyd , caught fire after being hit by a Houthi-launched projectile while sailing through the Bab el-Mandeb Strai
- CATEGORY: 

## M07 [retrieved, true, fault=-] expected supported=True got contradicted
- claim: Hapag-Lloyd was created from Hamburg America Line and Norddeutscher Lloyd, and its ship Al-Jasrah was hit by a Houthi projectile in December 2023.
- entail 0.00 contra 0.39 lexical 0.60 missing numbers ['2023'] missing entities []
- best evidence window: The Houthis fired naval missiles at the ships as they alleged they were traveling to Israel. On 15 December, it was reported that the Liberian-flagged Al-Jasrah , which is owned by Hapag Lloyd , caught fire after being hit by a Houthi-launched projectile while sailing through the Bab el-Mandeb Strai
- CATEGORY: 

## C03 [oracle, true, fault=-] expected supported=True got unsupported
- claim: The Red Sea crisis page gives about 6,000 nautical miles of extra distance for rerouting, while UNCTAD gives 3,000 nautical miles for Shenzhen-Rotterdam.
- entail 0.00 contra 0.00 lexical 0.41 missing numbers [] missing entities ['UNCTAD', 'Shenzhen-Rotterdam']
- best evidence window: Arrivals at the Cape of Good Hope increased by 89 per cent. Rerouting vessels around Africa adds distance and extends transit times. A ship travelling from Shenzhen, China, to Rotterdam, Kingdom of the Netherlands, through the Suez Canal travels 10,000 nautical miles in about 31 days.
- CATEGORY: 

## C03 [retrieved, true, fault=-] expected supported=True got unsupported
- claim: The Red Sea crisis page gives about 6,000 nautical miles of extra distance for rerouting, while UNCTAD gives 3,000 nautical miles for Shenzhen-Rotterdam.
- entail 0.00 contra 0.00 lexical 0.41 missing numbers ['3,000'] missing entities ['Shenzhen-Rotterdam']
- best evidence window: Arrivals at the Cape of Good Hope increased by 89 per cent. Rerouting vessels around Africa adds distance and extends transit times. A ship travelling from Shenzhen, China, to Rotterdam, Kingdom of the Netherlands, through the Suez Canal travels 10,000 nautical miles in about 31 days.
- CATEGORY: 

## C04 [oracle, true, fault=-] expected supported=True got unsupported
- claim: Egypt's compensation demand for the Ever Given blockage was first reported as $916 million and later cut down to $600 million.
- entail 0.00 contra 0.00 lexical 0.60 missing numbers [] missing entities ['Ever Given']
- best evidence window: The vessel was impounded by the Egyptian government on 13 April 2021 for refusing to pay a reported $916 million in fees demanded by the government, including $300 million in "loss of reputation". The compensation claim was later cut down to $600 million. In early July 2021, the ship was released by
- CATEGORY: 

## C05 [oracle, true, fault=-] expected supported=True got unsupported
- claim: The Houthi page says 40 vessels had been attacked by February, while the Red Sea crisis page says the Houthis attacked 178 vessels.
- entail 0.00 contra 0.00 lexical 0.58 missing numbers [] missing entities []
- best evidence window: Houthi forces began attacking shipping vessels affiliated with Israel passing through the Red Sea on 19 November 2023. By February, 40 vessels had been attacked. Global shipping companies, which had typically sailed through the Red Sea, as well as the Suez Canal , instead moved to position their ves
- CATEGORY: 

## C06 [oracle, true, fault=-] expected supported=True got unsupported
- claim: UNCTAD says the Cape route takes about 41 days against 31 days through Suez, and the Red Sea crisis page says the route incurs an extra ten days.
- entail 0.00 contra 0.00 lexical 0.56 missing numbers [] missing entities ['UNCTAD']
- best evidence window: On 21 December, the CEO of the port of Eilat said the port has seen an 85% drop in activity since the Yemeni attacks on shipping in the Red Sea. Many ships instead took a safer route, going around Africa and the Cape of Good Hope , although this route incurs an extra ten days, spends more fuel, and 
- CATEGORY: 

## C06 [retrieved, true, fault=-] expected supported=True got unsupported
- claim: UNCTAD says the Cape route takes about 41 days against 31 days through Suez, and the Red Sea crisis page says the route incurs an extra ten days.
- entail 0.00 contra 0.00 lexical 0.56 missing numbers [] missing entities ['UNCTAD']
- best evidence window: On 21 December, the CEO of the port of Eilat said the port has seen an 85% drop in activity since the Yemeni attacks on shipping in the Red Sea. Many ships instead took a safer route, going around Africa and the Cape of Good Hope , although this route incurs an extra ten days, spends more fuel, and 
- CATEGORY: 

## C07 [oracle, true, fault=-] expected supported=True got unsupported
- claim: UNCTAD reports that Suez transits were down 70% in June 2024 compared with December 2023, while the Red Sea crisis page reports 31 ships a day against 75 before the war.
- entail 0.01 contra 0.00 lexical 0.45 missing numbers [] missing entities ['UNCTAD']
- best evidence window: In June 2024, compared to the average in mid- December 2023, the total carrying capacity of ships (ship tonnage) arriving at the Gulf of Aden had dropped by 76 per cent, and the number of transits through the Suez Canal were down 70 per cent. Ship capacity arrivals by gas carriers, car carriers, con
- CATEGORY: 
