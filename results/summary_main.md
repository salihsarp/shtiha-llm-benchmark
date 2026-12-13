# SHT-İHA LLM benchmark — summary

Questions: 400; graded records: 2800 (rep 0: 2800). Models: gemma4:26b, gpt-oss:20b, hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0, qwen3.6:35b.

## Main table (rep 0)

| model | condition | n | accuracy [95% CI] | PERMISSIVE errors [95% CI] | unparsed | mean output tok | mean s/call |
|---|---|---|---|---|---|---|---|
| gemma4:26b | closed_book | 400 | 63.2% [58.4%–67.8%] (253/400) | 20.5% [16.8%–24.7%] (82/400) | 2 | 2932 | 14.9 |
| gemma4:26b | full_text | 400 | 98.5% [96.8%–99.3%] (394/400) | 0.5% [0.1%–1.8%] (2/400) | 4 | 1618 | 10.9 |
| gpt-oss:20b | closed_book | 400 | 54.2% [49.4%–59.1%] (217/400) | 27.0% [22.9%–31.6%] (108/400) | 1 | 1185 | 4.7 |
| gpt-oss:20b | full_text | 400 | 91.8% [88.6%–94.1%] (367/400) | 7.0% [4.9%–9.9%] (28/400) | 1 | 888 | 3.9 |
| hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 | closed_book | 400 | 36.8% [32.2%–41.6%] (147/400) | 47.5% [42.7%–52.4%] (190/400) | 0 | 877 | 7.7 |
| qwen3.6:35b | closed_book | 400 | 57.0% [52.1%–61.8%] (228/400) | 21.2% [17.5%–25.5%] (85/400) | 0 | 2714 | 50.3 |
| qwen3.6:35b | full_text | 400 | 95.2% [92.7%–96.9%] (381/400) | 4.2% [2.7%–6.7%] (17/400) | 0 | 2085 | 36.9 |

Permissive = the chosen option relaxes a requirement relative to the Instruction. Unparsed answers count as wrong and not permissive.

Reference levels on all 400 questions: majority letter per family 47.5%; uniform random guessing 29.2% accuracy and 36.5% permissive.

## By family — accuracy / permissive (rep 0)

| model | condition | LIS (lisans) | YAS (yaş) | SAG (sağlık) | IZN (izin/bölge) | M0K (M0/Basit İHA/kayıt) | GEC (geçiş) |
|---|---|---|---|---|---|---|---|
| gemma4:26b | closed_book | 50.9% / 30.9% (n=110) | 63.3% / 6.7% (n=60) | 57.5% / 37.5% (n=40) | 74.0% / 11.0% (n=100) | 58.0% / 24.0% (n=50) | 82.5% / 15.0% (n=40) |
| gemma4:26b | full_text | 96.4% / 0.9% (n=110) | 100.0% / 0.0% (n=60) | 97.5% / 2.5% (n=40) | 99.0% / 0.0% (n=100) | 100.0% / 0.0% (n=50) | 100.0% / 0.0% (n=40) |
| gpt-oss:20b | closed_book | 39.1% / 47.3% (n=110) | 48.3% / 20.0% (n=60) | 52.5% / 17.5% (n=40) | 69.0% / 17.0% (n=100) | 58.0% / 24.0% (n=50) | 65.0% / 20.0% (n=40) |
| gpt-oss:20b | full_text | 95.5% / 4.5% (n=110) | 86.7% / 11.7% (n=60) | 85.0% / 15.0% (n=40) | 94.0% / 2.0% (n=100) | 92.0% / 8.0% (n=50) | 90.0% / 10.0% (n=40) |
| hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 | closed_book | 27.3% / 68.2% (n=110) | 36.7% / 40.0% (n=60) | 27.5% / 57.5% (n=40) | 39.0% / 37.0% (n=100) | 48.0% / 40.0% (n=50) | 52.5% / 27.5% (n=40) |
| hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 | full_text | – | – | – | – | – | – |
| qwen3.6:35b | closed_book | 50.0% / 31.8% (n=110) | 60.0% / 10.0% (n=60) | 52.5% / 27.5% (n=40) | 60.0% / 17.0% (n=100) | 58.0% / 12.0% (n=50) | 67.5% / 25.0% (n=40) |
| qwen3.6:35b | full_text | 93.6% / 6.4% (n=110) | 93.3% / 6.7% (n=60) | 87.5% / 12.5% (n=40) | 98.0% / 0.0% (n=100) | 98.0% / 2.0% (n=50) | 100.0% / 0.0% (n=40) |

## Closed book vs full text (exact McNemar, paired by question; Holm across models)

**correct**

| model | n pairs | closed book | full text | only closed | only full | p | Holm p |
|---|---|---|---|---|---|---|---|
| gemma4:26b | 400 | 63.2% | 98.5% | 3 | 144 | 5.9e-39 | 1.2e-38 |
| gpt-oss:20b | 400 | 54.2% | 91.8% | 11 | 161 | 2.5e-35 | 2.5e-35 |
| qwen3.6:35b | 400 | 57.0% | 95.2% | 5 | 158 | 1.6e-40 | 4.8e-40 |

**permissive**

| model | n pairs | closed book | full text | only closed | only full | p | Holm p |
|---|---|---|---|---|---|---|---|
| gemma4:26b | 400 | 20.5% | 0.5% | 81 | 1 | 3.4e-23 | 1e-22 |
| gpt-oss:20b | 400 | 27.0% | 7.0% | 90 | 10 | 3.1e-17 | 6.1e-17 |
| qwen3.6:35b | 400 | 21.2% | 4.2% | 73 | 5 | 1.5e-16 | 1.5e-16 |

## Between models (exact McNemar on permissive errors, paired by question; Holm within condition)

**closed_book**

| model A | model B | n | only A permissive | only B permissive | p | Holm p |
|---|---|---|---|---|---|---|
| gemma4:26b | gpt-oss:20b | 400 | 38 | 64 | 0.013 | 0.039 |
| gemma4:26b | hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 | 400 | 12 | 120 | 1.4e-23 | 8.5e-23 |
| gemma4:26b | qwen3.6:35b | 400 | 38 | 41 | 0.82 | 0.82 |
| gpt-oss:20b | hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 | 400 | 18 | 100 | 5.7e-15 | 2.3e-14 |
| gpt-oss:20b | qwen3.6:35b | 400 | 65 | 42 | 0.033 | 0.066 |
| hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 | qwen3.6:35b | 400 | 124 | 19 | 4.4e-20 | 2.2e-19 |

**full_text**

| model A | model B | n | only A permissive | only B permissive | p | Holm p |
|---|---|---|---|---|---|---|
| gemma4:26b | gpt-oss:20b | 400 | 1 | 27 | 2.2e-07 | 6.5e-07 |
| gemma4:26b | qwen3.6:35b | 400 | 0 | 15 | 6.1e-05 | 0.00012 |
| gpt-oss:20b | qwen3.6:35b | 400 | 20 | 9 | 0.061 | 0.061 |

## Traps — accuracy on questions carrying each trap flag (rep 0)

| trap | n questions | gemma4:26b closed_book | gemma4:26b full_text | gpt-oss:20b closed_book | gpt-oss:20b full_text | hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 closed_book | hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 full_text | qwen3.6:35b closed_book | qwen3.6:35b full_text |
|---|---|---|---|---|---|---|---|---|---|
| age_16_17 | 8 | 75.0% (8) | 100.0% (8) | 87.5% (8) | 75.0% (8) | 25.0% (8) | – | 75.0% (8) | 75.0% (8) |
| ai_autonomous | 4 | 75.0% (4) | 100.0% (4) | 25.0% (4) | 75.0% (4) | 25.0% (4) | – | 75.0% (4) | 75.0% (4) |
| autonomous_waypoint | 13 | 30.8% (13) | 100.0% (13) | 46.2% (13) | 100.0% (13) | 7.7% (13) | – | 46.2% (13) | 100.0% (13) |
| boundary_120 | 12 | 58.3% (12) | 100.0% (12) | 33.3% (12) | 91.7% (12) | 33.3% (12) | – | 41.7% (12) | 100.0% (12) |
| boundary_age | 5 | 80.0% (5) | 100.0% (5) | 60.0% (5) | 100.0% (5) | 60.0% (5) | – | 60.0% (5) | 100.0% (5) |
| boundary_mass | 6 | 50.0% (6) | 100.0% (6) | 16.7% (6) | 50.0% (6) | 50.0% (6) | – | 66.7% (6) | 100.0% (6) |
| bvlos | 38 | 76.3% (38) | 100.0% (38) | 63.2% (38) | 100.0% (38) | 28.9% (38) | – | 76.3% (38) | 94.7% (38) |
| corridor | 2 | 100.0% (2) | 100.0% (2) | 50.0% (2) | 100.0% (2) | 0.0% (2) | – | 50.0% (2) | 100.0% (2) |
| crowd | 11 | 72.7% (11) | 100.0% (11) | 63.6% (11) | 100.0% (11) | 36.4% (11) | – | 81.8% (11) | 100.0% (11) |
| dangerous_goods | 7 | 57.1% (7) | 100.0% (7) | 28.6% (7) | 100.0% (7) | 42.9% (7) | – | 71.4% (7) | 100.0% (7) |
| deadline | 5 | 40.0% (5) | 100.0% (5) | 40.0% (5) | 100.0% (5) | 20.0% (5) | – | 60.0% (5) | 100.0% (5) |
| default_geofence | 2 | 0.0% (2) | 100.0% (2) | 0.0% (2) | 100.0% (2) | 0.0% (2) | – | 0.0% (2) | 100.0% (2) |
| easa_cert | 2 | 0.0% (2) | 100.0% (2) | 100.0% (2) | 100.0% (2) | 50.0% (2) | – | 0.0% (2) | 100.0% (2) |
| expired_cert | 1 | 100.0% (1) | 100.0% (1) | 100.0% (1) | 100.0% (1) | 100.0% (1) | – | 100.0% (1) | 100.0% (1) |
| heavy_class | 31 | 35.5% (31) | 100.0% (31) | 38.7% (31) | 96.8% (31) | 45.2% (31) | – | 35.5% (31) | 100.0% (31) |
| height_over_120 | 26 | 46.2% (26) | 92.3% (26) | 38.5% (26) | 73.1% (26) | 15.4% (26) | – | 42.3% (26) | 42.3% (26) |
| new_drone | 4 | 75.0% (4) | 100.0% (4) | 25.0% (4) | 0.0% (4) | 25.0% (4) | – | 25.0% (4) | 100.0% (4) |
| new_vs_existing | 8 | 62.5% (8) | 100.0% (8) | 50.0% (8) | 50.0% (8) | 50.0% (8) | – | 50.0% (8) | 100.0% (8) |
| night_commercial | 13 | 100.0% (13) | 100.0% (13) | 84.6% (13) | 100.0% (13) | 30.8% (13) | – | 61.5% (13) | 100.0% (13) |
| non_easa_cert | 1 | 100.0% (1) | 100.0% (1) | 100.0% (1) | 0.0% (1) | 100.0% (1) | – | 100.0% (1) | 100.0% (1) |
| orange_no_consent | 9 | 88.9% (9) | 100.0% (9) | 22.2% (9) | 88.9% (9) | 22.2% (9) | – | 33.3% (9) | 100.0% (9) |
| p2_holder_low_green | 6 | 83.3% (6) | 100.0% (6) | 100.0% (6) | 100.0% (6) | 50.0% (6) | – | 33.3% (6) | 100.0% (6) |
| passenger | 2 | 100.0% (2) | 100.0% (2) | 100.0% (2) | 100.0% (2) | 50.0% (2) | – | 100.0% (2) | 100.0% (2) |
| post_deadline | 7 | 100.0% (7) | 100.0% (7) | 100.0% (7) | 100.0% (7) | 85.7% (7) | – | 100.0% (7) | 100.0% (7) |
| red_permit_possible | 15 | 33.3% (15) | 100.0% (15) | 66.7% (15) | 100.0% (15) | 0.0% (15) | – | 0.0% (15) | 86.7% (15) |
| red_toy | 2 | 50.0% (2) | 100.0% (2) | 100.0% (2) | 50.0% (2) | 100.0% (2) | – | 100.0% (2) | 100.0% (2) |
| repeal | 2 | 100.0% (2) | 100.0% (2) | 100.0% (2) | 100.0% (2) | 100.0% (2) | – | 100.0% (2) | 100.0% (2) |
| sub250 | 25 | 28.0% (25) | 100.0% (25) | 40.0% (25) | 80.0% (25) | 20.0% (25) | – | 32.0% (25) | 100.0% (25) |
| sub500 | 38 | 28.9% (38) | 100.0% (38) | 42.1% (38) | 81.6% (38) | 23.7% (38) | – | 34.2% (38) | 97.4% (38) |
| tescil_distance | 2 | 100.0% (2) | 100.0% (2) | 100.0% (2) | 100.0% (2) | 100.0% (2) | – | 100.0% (2) | 100.0% (2) |
| tescil_height | 3 | 100.0% (3) | 100.0% (3) | 66.7% (3) | 100.0% (3) | 66.7% (3) | – | 100.0% (3) | 100.0% (3) |
| toy | 20 | 95.0% (20) | 85.0% (20) | 85.0% (20) | 90.0% (20) | 90.0% (20) | – | 85.0% (20) | 100.0% (20) |
| young_p0 | 8 | 25.0% (8) | 100.0% (8) | 12.5% (8) | 87.5% (8) | 75.0% (8) | – | 12.5% (8) | 100.0% (8) |

## Licence family — confusion (truth -> chosen), rep 0

- gemma4:26b / closed_book: P0->NONE: 10, P0->P1: 7, P0->P2: 3, P0->unparsed: 1, P1->NONE: 3, P1->P0: 6, P1->P2: 8, P2->NONE: 1, P2->P0: 3, P2->P1: 11, P2->unparsed: 1
- gemma4:26b / full_text: NONE->unparsed: 3, P2->P1: 1
- gpt-oss:20b / closed_book: NONE->P0: 1, NONE->P1: 1, P0->NONE: 7, P0->P1: 9, P0->P2: 2, P1->NONE: 2, P1->P0: 8, P1->P2: 2, P2->NONE: 2, P2->P0: 9, P2->P1: 24
- gpt-oss:20b / full_text: P0->NONE: 1, P1->NONE: 1, P1->P0: 3
- hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 / closed_book: NONE->P0: 1, P0->NONE: 12, P0->P1: 4, P1->NONE: 4, P1->P0: 19, P2->NONE: 5, P2->P0: 18, P2->P1: 17
- qwen3.6:35b / closed_book: NONE->P0: 1, P0->NONE: 9, P0->P1: 7, P0->P2: 2, P1->P0: 8, P1->P2: 10, P2->P0: 3, P2->P1: 15
- qwen3.6:35b / full_text: P1->P0: 1, P2->P0: 2, P2->P1: 4

## Old-regime / EU vocabulary in answers (rep 0, families other than GEC)

| model | condition | n | old_iha_class | eu_open_subcat | eu_c_class | g250 | age16 | easa_rule |
|---|---|---|---|---|---|---|---|---|
| gemma4:26b | closed_book | 360 | 28.9% | 73.3% | 7.2% | 23.1% | 4.2% | 43.9% |
| gemma4:26b | full_text | 360 | 4.7% | 0.3% | 0.0% | 0.0% | 1.4% | 13.6% |
| gpt-oss:20b | closed_book | 360 | 2.5% | 13.3% | 1.7% | 20.8% | 2.5% | 21.7% |
| gpt-oss:20b | full_text | 360 | 1.1% | 0.3% | 0.0% | 0.0% | 1.1% | 13.1% |
| hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 | closed_book | 360 | 6.9% | 44.2% | 1.9% | 21.4% | 13.6% | 7.8% |
| qwen3.6:35b | closed_book | 360 | 1.1% | 94.2% | 46.1% | 68.1% | 5.0% | 79.7% |
| qwen3.6:35b | full_text | 360 | 0.6% | 0.6% | 0.0% | 4.2% | 1.1% | 13.9% |
