# Human survey and household roles

[EnergyBridge-Pref](../README.md) asks which of two schedules a household prefers. The survey asks whether the household would accept a change to its current schedule **as offered**.

Participants completed 200 Chinese-language questionnaires, each with ten decisions and three follow-up questions. Luna saw the same assigned profiles and proposals without the respondents’ answers. The survey and the benchmark share 27 synthetic household profiles.

## Acceptance of the same proposals

Respondents accepted 1,123 proposals, requested changes to 514 and rejected 363. We count only the first group as acceptance. [Counts by role](acceptance.csv)

| Role | Decisions | Human | Luna | Luna − human (pp) |
| --- | ---: | ---: | ---: | ---: |
| A · Cost | 330 | 59.70% | 63.33% | +3.64 |
| B · Comfort | 400 | 53.50% | 55.75% | +2.25 |
| C · Routines | 250 | 58.80% | 54.00% | −4.80 |
| D · Grid participation | 300 | 61.00% | 68.33% | +7.33 |
| E · Caregiving | 310 | 55.16% | 56.45% | +1.29 |
| F · EV commuting | 410 | 51.46% | 56.59% | +5.12 |
| **Overall** | **2,000** | **56.15%** | **58.95%** | **+2.80** |

The mean absolute gap across the six roles is **4.1 percentage points**, weighting each role equally. The overall row weights each decision equally. The comparison includes responses used to refine role prompts. These refinements informed annotation of the additional 800 households in EnergyBridge-1000. The original 200 benchmark households kept their A/B choices.

## Household roles

| Role | Main consideration | Pool households | Benchmark households | Survey forms |
| :---: | --- | ---: | ---: | ---: |
| A | Electricity cost | 166 | 27 | 33 |
| B | Thermal comfort | 198 | 77 | 40 |
| C | Variable daily routines | 125 | 4 | 25 |
| D | Grid participation | 151 | 19 | 30 |
| E | Caregiving responsibilities | 156 | 48 | 31 |
| F | Electric vehicle commuting | 204 | 25 | 41 |
| | **Total** | **1,000** | **200** | **200** |

We selected households with ten feasible days and opportunities to reduce demand at low and high cost in both the history and test periods. Selection used estimated schedule outcomes before preference labeling. We grouped profiles that shared a source household or were paired across roles C and D. Each selected group contributed one household. This screening changed the role mix.

## Household sources

We used household surveys to construct 125 profiles per country, assigning routines and roles. Equal quotas support comparisons across settings and do not estimate national prevalence.

| Country | Source |
| --- | --- |
| Australia | [Consumer Energy Report Card, June 2025](https://energyconsumersaustralia.com.au/our-work/surveys/energy-consumer-survey-data) |
| China | [Chinese Residential Energy Consumption Survey, 2012](https://crecs.ruc.edu.cn/sjjs/crecs2012/index.htm) |
| Germany, Spain and the United Kingdom | [ENABLE.EU household energy survey](https://zenodo.org/records/3523916) |
| India | [India Residential Energy Survey, 2020](https://doi.org/10.7910/DVN/U8NYUP) |
| Mexico | [ENASIC 2022](https://www.inegi.org.mx/programas/enasic/2022/default.html) with housing attributes matched from [ENIGH 2024](https://www.inegi.org.mx/programas/enigh/nc/2024/default.html) |
| United States | [Residential Energy Consumption Survey, 2020, version 7](https://www.eia.gov/consumption/residential/data/2020/index.php?view=microdata) |

Each household has air conditioning and three to five other controllable loads. A CP-SAT solver scheduled the same tasks under both alternatives using the control constraints described in EnergyBridge (2026). EnergyPlus simulated both schedules with identical housing, equipment and weather. See the [simulation references and data sources](../LICENSE.md#source-acknowledgments).

## Survey files

| File | Unit and contents |
| --- | --- |
| [acceptance.csv](acceptance.csv) | One row per role with matched decision counts and acceptances by humans and Luna. |
| [by_decision.parquet](by_decision.parquet) | Human counts and rating sums by role and decision (`accept`, `modify`, `reject`). |
| [by_day_pair.parquet](by_day_pair.parquet) | Human counts, acceptances and rating sums by role and two-day interval. |
| [follow_up.parquet](follow_up.parquet) | Counts for items 11–13 on participation, changes and return. Small categories are pooled. |

Ratings range from 0 to 5. Divide the sums by `n` for mean scheduling convenience (`response_sum`), comfort (`comfort_sum`), energy and cost (`energy_sum`) and grid support (`grid_sum`). The combined rating is the mean of the four scores. We release only aggregates.
