# SHT-İHA LLM benchmark

Data and code for the manuscript *Memory or Text? Local Language Models and Türkiye's 2026 Drone Instruction (SHT-İHA)*.
Author: Salih Sarp, Department of Computer Engineering, Gebze Technical University, Türkiye.

Locally run open-weight language models answer 400 Turkish multiple-choice questions about Türkiye's 2026 Unmanned
Aircraft Systems Instruction (SHT-İHA). The correct answers are computed from the Instruction's own rules written as
code (rules as code), so no human labels are needed. Each model answers every question from memory (`closed_book`) and,
where the context window allows, with the full Instruction text in the prompt (`full_text`). The primary outcome is the
permissive error rate: answers that relax a legal requirement (a lower licence, a lower age, a weaker medical rule,
"no permission needed" where one is required, a later deadline).

## Contents
| path | what it holds |
|---|---|
| `shtieval/rules.py` | the Instruction's deterministic provisions as Python functions, each with its article |
| `shtieval/generator.py` | question templates (116 templates = family × sub-type) and option sets |
| `shtieval/prompts.py`, `providers.py`, `runner.py`, `parse.py` | prompts (Turkish), Ollama client, runner, answer parser |
| `shtieval/analyze.py` | Wilson CIs, exact McNemar with Holm correction, traps, vocabulary search, Fleiss' kappa |
| `data/questions.jsonl` | the frozen question set (seed 2026; sha256 `9dad56b3cda00ee6a85449dce4ab1517879ee303c90a7e83a535d64a877022aa`) |
| `data/questions_shuffled.jsonl` | the same questions with the options reordered so the correct answer is spread evenly over positions (`revision/shuffle_options.py`, seed 20261213) |
| `data/talimat_sht_iha_2026.txt` | the Instruction text given to the models (cleaned from SHGM's official PDF) |
| `validation/` | the blind check of an earlier version of the answer key by a second language model |
| `results/main_*.jsonl` | every model answer of the main runs (prompt settings, model digest, tokens, timings, grading) |
| `results/repeat_*.jsonl` | three seeds of gpt-oss:20b on the first 100 questions |
| `results/shuffled_*.jsonl` | the rerun with reordered options (added during review) |
| `results/summary_*.md`, `*_graded.csv` | summaries produced by `shtieval/analyze.py` |
| `revision/review_analysis.py` | analyses added during review: answer-key audit, letter distribution, consequence classes, template-level (cluster-robust) statistics, run-to-run spread, original vs reordered options |
| `revision/analysis/*.csv` | the tables written by `review_analysis.py` |
| `figures/` | the manuscript figures (`make_figures.py`) |

Each record in `results/` stores the Ollama version, model digest and quantisation, token counts and timings.

## Reproduce
Python 3.9+; models are served by Ollama (version 0.40.13 was used).
```bash
bash run_local.sh test                          # offline tests, no model needed
bash run_local.sh main gemma4:26b               # 400 questions x 2 conditions -> results/main_gemma4_26b.jsonl
python3 -m shtieval.runner run --model gemma4:26b --questions data/questions_shuffled.jsonl --out results/shuffled_gemma4_26b.jsonl
bash run_local.sh analyze                       # results/summary_main.md
python3 revision/review_analysis.py             # review analyses -> revision/analysis/ (needs numpy, pandas, scipy, statsmodels)
```
Models (Ollama tags and digests): gemma4:26b `001e5dafc3c7`, qwen3.6:35b `a7eb95c53bcf`, gpt-oss:20b `f38aa0c53da5`,
hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0 `97f394fc645d`. Sampling settings are in `shtieval/providers.py`.

## Licence
Code: MIT (see `LICENSE`). Questions, answers and analysis tables: CC BY 4.0. The SHT-İHA text is an official publication
of the Directorate General of Civil Aviation (SHGM) and is included unchanged apart from the removal of page numbers.
