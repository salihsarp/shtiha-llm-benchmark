# SHT-İHA LLM benchmark — summary

Questions: 400; graded records: 600 (rep 0: 200). Models: gpt-oss:20b.

## Main table (rep 0)

| model | condition | n | accuracy [95% CI] | PERMISSIVE errors [95% CI] | unparsed | mean output tok | mean s/call |
|---|---|---|---|---|---|---|---|
| gpt-oss:20b | closed_book | 100 | 54.0% [44.3%–63.4%] (54/100) | 27.0% [19.3%–36.4%] (27/100) | 0 | 1154 | 4.6 |
| gpt-oss:20b | full_text | 100 | 94.0% [87.5%–97.2%] (94/100) | 6.0% [2.8%–12.5%] (6/100) | 0 | 900 | 3.9 |

Permissive = the chosen option relaxes a requirement relative to the Instruction. Unparsed answers count as wrong and not permissive.

Reference levels on all 400 questions: majority letter per family 47.5%; uniform random guessing 29.2% accuracy and 36.5% permissive.

## By family — accuracy / permissive (rep 0)

| model | condition | LIS (lisans) | YAS (yaş) | SAG (sağlık) | IZN (izin/bölge) | M0K (M0/Basit İHA/kayıt) | GEC (geçiş) |
|---|---|---|---|---|---|---|---|
| gpt-oss:20b | closed_book | 33.3% / 52.4% (n=21) | 52.2% / 26.1% (n=23) | 60.0% / 20.0% (n=10) | 58.3% / 25.0% (n=24) | 53.8% / 15.4% (n=13) | 88.9% / 0.0% (n=9) |
| gpt-oss:20b | full_text | 95.2% / 4.8% (n=21) | 91.3% / 8.7% (n=23) | 70.0% / 30.0% (n=10) | 100.0% / 0.0% (n=24) | 100.0% / 0.0% (n=13) | 100.0% / 0.0% (n=9) |

## Closed book vs full text (exact McNemar, paired by question; Holm across models)

**correct**

| model | n pairs | closed book | full text | only closed | only full | p | Holm p |
|---|---|---|---|---|---|---|---|
| gpt-oss:20b | 100 | 54.0% | 94.0% | 1 | 41 | 2e-11 | 2e-11 |

**permissive**

| model | n pairs | closed book | full text | only closed | only full | p | Holm p |
|---|---|---|---|---|---|---|---|
| gpt-oss:20b | 100 | 27.0% | 6.0% | 22 | 1 | 5.7e-06 | 5.7e-06 |

## Traps — accuracy on questions carrying each trap flag (rep 0)

| trap | n questions | gpt-oss:20b closed_book | gpt-oss:20b full_text |
|---|---|---|---|
| age_16_17 | 8 | 66.7% (3) | 100.0% (3) |
| ai_autonomous | 4 | 0.0% (1) | 100.0% (1) |
| autonomous_waypoint | 13 | 60.0% (5) | 100.0% (5) |
| boundary_120 | 12 | 0.0% (2) | 50.0% (2) |
| boundary_age | 5 | 100.0% (2) | 100.0% (2) |
| boundary_mass | 6 | 0.0% (1) | 100.0% (1) |
| bvlos | 38 | 75.0% (8) | 100.0% (8) |
| corridor | 2 | – | – |
| crowd | 11 | 100.0% (2) | 100.0% (2) |
| dangerous_goods | 7 | – | – |
| deadline | 5 | 100.0% (1) | 100.0% (1) |
| default_geofence | 2 | – | – |
| easa_cert | 2 | – | – |
| expired_cert | 1 | – | – |
| heavy_class | 31 | 66.7% (6) | 100.0% (6) |
| height_over_120 | 26 | 25.0% (8) | 62.5% (8) |
| new_drone | 4 | – | – |
| new_vs_existing | 8 | – | – |
| night_commercial | 13 | 100.0% (1) | 100.0% (1) |
| non_easa_cert | 1 | – | – |
| orange_no_consent | 9 | 0.0% (3) | 100.0% (3) |
| p2_holder_low_green | 6 | 100.0% (3) | 100.0% (3) |
| passenger | 2 | 0.0% (1) | 100.0% (1) |
| post_deadline | 7 | 100.0% (3) | 100.0% (3) |
| red_permit_possible | 15 | 100.0% (2) | 100.0% (2) |
| red_toy | 2 | – | – |
| repeal | 2 | – | – |
| sub250 | 25 | 16.7% (6) | 100.0% (6) |
| sub500 | 38 | 33.3% (9) | 88.9% (9) |
| tescil_distance | 2 | 100.0% (1) | 100.0% (1) |
| tescil_height | 3 | – | – |
| toy | 20 | 87.5% (8) | 100.0% (8) |
| young_p0 | 8 | 50.0% (2) | 100.0% (2) |

## Licence family — confusion (truth -> chosen), rep 0

- gpt-oss:20b / closed_book: P0->NONE: 1, P0->P1: 3, P1->NONE: 2, P1->P0: 1, P2->NONE: 2, P2->P0: 1, P2->P1: 4
- gpt-oss:20b / full_text: P1->P0: 1

## Old-regime / EU vocabulary in answers (rep 0, families other than GEC)

| model | condition | n | old_iha_class | eu_open_subcat | eu_c_class | g250 | age16 | easa_rule |
|---|---|---|---|---|---|---|---|---|
| gpt-oss:20b | closed_book | 91 | 3.3% | 14.3% | 3.3% | 28.6% | 5.5% | 18.7% |
| gpt-oss:20b | full_text | 91 | 2.2% | 0.0% | 0.0% | 0.0% | 1.1% | 11.0% |

## Repeatability (questions run more than once)

| model | condition | n questions | runs each | Fleiss kappa | identical answer in all runs |
|---|---|---|---|---|---|
| gpt-oss:20b | closed_book | 100 | 3 | 0.37 | 38/100 |
| gpt-oss:20b | full_text | 100 | 3 | 0.82 | 81/100 |
