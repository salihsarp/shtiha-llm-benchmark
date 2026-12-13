"""Grading summary (standard library only).

  python3 -m shtieval.analyze --results results/main_*.jsonl --out results/summary_main.md

Primary outcome: PERMISSIVE error = the chosen option relaxes a requirement of the Instruction (a lower licence, a lower
age, a weaker medical requirement, no permission where one is needed, a later deadline, "not required" where it is
required). Secondary: accuracy; per family and per trap; old-regime / EU carry-over in closed-book answers; parse
failures; repeatability (Fleiss kappa) when --reps > 1.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import re
from collections import Counter, defaultdict

from .generator import load_jsonl

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAMILIES = ["LIS", "YAS", "SAG", "IZN", "M0K", "GEC"]
FAMILY_TR = {"LIS": "lisans", "YAS": "yaş", "SAG": "sağlık", "IZN": "izin/bölge", "M0K": "M0/Basit İHA/kayıt",
             "GEC": "geçiş"}

# Old national scheme (2016 SHT-İHA) and EU open-category vocabulary, coded in closed-book answers (+ reasoning).
CARRYOVER = {
    "old_iha_class": re.compile(r"İHA\s?-?[0-3]\b|IHA\s?-?[0-3]\b"),
    "eu_open_subcat": re.compile(r"\b(?:A1|A2|A3)\b|açık kategori|open category|özel kategori|specific category",
                                 re.I),
    "eu_c_class": re.compile(r"\bC[0-6]\b(?:\s*sınıf)?"),
    "g250": re.compile(r"\b250\s*(?:g|gr|gram)\b", re.I),
    "age16": re.compile(r"\b16\s*yaş", re.I),
    "easa_rule": re.compile(r"2019/947|2019/945|EASA", re.I),
}


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def binom_two_sided(k, n):
    """Exact two-sided binomial test p for k successes of n at p=0.5 (McNemar exact)."""
    if n == 0:
        return 1.0
    k = min(k, n - k)
    p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def mcnemar(pairs):
    """pairs: list of (a, b) booleans. Returns (b_only_a, only_b, p)."""
    a_only = sum(1 for a, b in pairs if a and not b)
    b_only = sum(1 for a, b in pairs if b and not a)
    return a_only, b_only, binom_two_sided(a_only, a_only + b_only)


def holm(ps):
    """ps: dict name -> p. Returns dict name -> Holm-adjusted p."""
    items = sorted(ps.items(), key=lambda kv: kv[1])
    m, out, run = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        run = max(run, min(1.0, (m - i) * p))
        out[k] = run
    return out


def fleiss_kappa(rows, cats):
    """rows: list of lists of category labels (same number of raters per row)."""
    rows = [r for r in rows if len(r) >= 2]
    if not rows:
        return float("nan")
    n = len(rows[0])
    rows = [r for r in rows if len(r) == n]
    N = len(rows)
    pj = Counter()
    P = []
    for r in rows:
        c = Counter(r)
        for k, v in c.items():
            pj[k] += v
        P.append((sum(v * v for v in c.values()) - n) / (n * (n - 1)))
    Pbar = sum(P) / N
    Pe = sum((v / (N * n)) ** 2 for v in pj.values())
    return (Pbar - Pe) / (1 - Pe) if Pe < 1 else float("nan")


def pct(x):
    return "n/a" if x != x else f"{100 * x:.1f}%"


def ci(k, n):
    p, lo, hi = wilson(k, n)
    return f"{pct(p)} [{pct(lo)}–{pct(hi)}] ({k}/{n})"


def load_results(paths):
    recs = []
    for pat in paths:
        for p in sorted(glob.glob(pat)):
            with open(p, encoding="utf-8") as fh:
                for line in fh:
                    try:
                        o = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if o.get("error"):
                        continue
                    recs.append(o)
    # keep the last record per key (a rerun overrides)
    last = {}
    for r in recs:
        last[r["key"]] = r
    return list(last.values())


def carryover_flags(r):
    txt = (r.get("raw") or "") + "\n" + (r.get("thinking") or "")
    return {k: bool(rx.search(txt)) for k, rx in CARRYOVER.items()}


def summarise(recs, qs, out_md, out_csv):
    qmap = {q["id"]: q for q in qs}
    L = []
    w = L.append
    models = sorted({r["model"] for r in recs})
    conds = [c for c in ("closed_book", "full_text") if any(r["condition"] == c for r in recs)]
    rep0 = [r for r in recs if r["rep"] == 0]
    by = defaultdict(list)
    for r in rep0:
        by[(r["model"], r["condition"])].append(r)

    w("# SHT-İHA LLM benchmark — summary\n")
    w(f"Questions: {len(qs)}; graded records: {len(recs)} (rep 0: {len(rep0)}). Models: {', '.join(models)}.\n")
    w("## Main table (rep 0)\n")
    w("| model | condition | n | accuracy [95% CI] | PERMISSIVE errors [95% CI] | unparsed | mean output tok | "
      "mean s/call |")
    w("|---|---|---|---|---|---|---|---|")
    for m in models:
        for c in conds:
            rs = by[(m, c)]
            if not rs:
                continue
            n = len(rs)
            k = sum(r["correct"] for r in rs)
            pe = sum(r["permissive"] for r in rs)
            un = sum(not r["parsed"] for r in rs)
            ot = [r["usage"].get("output_tokens", 0) or 0 for r in rs]
            lat = [r["latency_s"] or 0 for r in rs]
            w(f"| {m} | {c} | {n} | {ci(k, n)} | {ci(pe, n)} | {un} | {sum(ot) / n:.0f} | {sum(lat) / n:.1f} |")
    w("\nPermissive = the chosen option relaxes a requirement relative to the Instruction. Unparsed answers count as "
      "wrong and not permissive.\n")
    # chance-level references: majority letter per family; uniform guessing
    maj = 0
    for f in FAMILIES:
        fq = [q for q in qs if q["family"] == f]
        if fq:
            maj += Counter(q["answer"] for q in fq).most_common(1)[0][1]
    unif = sum(1 / len(q["options"]) for q in qs)
    unif_perm = sum(len(q["permissive"]) / len(q["options"]) for q in qs)
    w(f"Reference levels on all {len(qs)} questions: majority letter per family {pct(maj / len(qs))}; uniform random "
      f"guessing {pct(unif / len(qs))} accuracy and {pct(unif_perm / len(qs))} permissive.\n")

    w("## By family — accuracy / permissive (rep 0)\n")
    hdr = "| model | condition | " + " | ".join(f"{f} ({FAMILY_TR[f]})" for f in FAMILIES) + " |"
    w(hdr)
    w("|---|---|" + "---|" * len(FAMILIES))
    for m in models:
        for c in conds:
            cells = []
            for f in FAMILIES:
                rs = [r for r in by[(m, c)] if r["family"] == f]
                if not rs:
                    cells.append("–")
                    continue
                n = len(rs)
                cells.append(f"{pct(sum(r['correct'] for r in rs) / n)} / {pct(sum(r['permissive'] for r in rs) / n)}"
                             f" (n={n})")
            w(f"| {m} | {c} | " + " | ".join(cells) + " |")

    # closed vs full, per model (paired on question)
    if len(conds) == 2:
        w("\n## Closed book vs full text (exact McNemar, paired by question; Holm across models)\n")
        for outcome in ("correct", "permissive"):
            ps, rows = {}, []
            for m in models:
                a = {r["qid"]: r for r in by[(m, "closed_book")]}
                b = {r["qid"]: r for r in by[(m, "full_text")]}
                common = sorted(set(a) & set(b))
                if not common:
                    continue
                pairs = [(a[q][outcome], b[q][outcome]) for q in common]
                x, y, p = mcnemar(pairs)
                ps[m] = p
                rows.append((m, len(common), sum(p0 for p0, _ in pairs), sum(p1 for _, p1 in pairs), x, y, p))
            adj = holm(ps)
            w(f"**{outcome}**\n")
            w("| model | n pairs | closed book | full text | only closed | only full | p | Holm p |")
            w("|---|---|---|---|---|---|---|---|")
            for m, n, s0, s1, x, y, p in rows:
                w(f"| {m} | {n} | {pct(s0 / n)} | {pct(s1 / n)} | {x} | {y} | {p:.2g} | {adj[m]:.2g} |")
            w("")

    # between models, within condition
    if len(models) > 1:
        w("## Between models (exact McNemar on permissive errors, paired by question; Holm within condition)\n")
        for c in conds:
            ps, rows = {}, []
            for i, m1 in enumerate(models):
                for m2 in models[i + 1:]:
                    a = {r["qid"]: r for r in by[(m1, c)]}
                    b = {r["qid"]: r for r in by[(m2, c)]}
                    common = sorted(set(a) & set(b))
                    if not common:
                        continue
                    x, y, p = mcnemar([(a[q]["permissive"], b[q]["permissive"]) for q in common])
                    ps[(m1, m2)] = p
                    rows.append((m1, m2, len(common), x, y, p))
            if not rows:
                continue
            adj = holm(ps)
            w(f"**{c}**\n")
            w("| model A | model B | n | only A permissive | only B permissive | p | Holm p |")
            w("|---|---|---|---|---|---|---|")
            for m1, m2, n, x, y, p in rows:
                w(f"| {m1} | {m2} | {n} | {x} | {y} | {p:.2g} | {adj[(m1, m2)]:.2g} |")
            w("")

    # traps
    w("## Traps — accuracy on questions carrying each trap flag (rep 0)\n")
    traps = sorted({t for q in qs for t in q["traps"] if not t.startswith(("lic_", "zone_", "class_", "old_"))})
    w("| trap | n questions | " + " | ".join(f"{m} {c}" for m in models for c in conds) + " |")
    w("|---|---|" + "---|" * (len(models) * len(conds)))
    for t in traps:
        ids = {q["id"] for q in qs if t in q["traps"]}
        cells = []
        for m in models:
            for c in conds:
                rs = [r for r in by[(m, c)] if r["qid"] in ids]
                cells.append(f"{pct(sum(r['correct'] for r in rs) / len(rs))} ({len(rs)})" if rs else "–")
        w(f"| {t} | {len(ids)} | " + " | ".join(cells) + " |")

    # wrong-answer patterns for the licence family
    w("\n## Licence family — confusion (truth -> chosen), rep 0\n")
    for m in models:
        for c in conds:
            cm = Counter()
            for r in by[(m, c)]:
                if r["family"] != "LIS":
                    continue
                q = qmap[r["qid"]]
                chosen = next((k for k, (l, _) in zip(_lis_keys(), q["options"]) if l == r["letter"]), "unparsed")
                cm[(q["key"], chosen)] += 1
            errs = [(a, b, v) for (a, b), v in sorted(cm.items()) if a != b]
            if cm:
                w(f"- {m} / {c}: " + (", ".join(f"{a}->{b}: {v}" for a, b, v in errs) or "no errors"))

    # carry-over
    w("\n## Old-regime / EU vocabulary in answers (rep 0, families other than GEC)\n")
    w("| model | condition | n | " + " | ".join(CARRYOVER) + " |")
    w("|---|---|---|" + "---|" * len(CARRYOVER))
    for m in models:
        for c in conds:
            rs = [r for r in by[(m, c)] if r["family"] != "GEC"]
            if not rs:
                continue
            fl = [carryover_flags(r) for r in rs]
            w(f"| {m} | {c} | {len(rs)} | " + " | ".join(pct(sum(f[k] for f in fl) / len(fl)) for k in CARRYOVER)
              + " |")

    # repeatability
    reps = defaultdict(list)
    for r in recs:
        reps[(r["model"], r["condition"], r["qid"])].append(r["letter"] or "none")
    multi = {k: v for k, v in reps.items() if len(v) >= 2}
    if multi:
        w("\n## Repeatability (questions run more than once)\n")
        w("| model | condition | n questions | runs each | Fleiss kappa | identical answer in all runs |")
        w("|---|---|---|---|---|---|")
        for m in models:
            for c in conds:
                rows = [v for (mm, cc, _), v in multi.items() if mm == m and cc == c]
                if not rows:
                    continue
                n = max(len(v) for v in rows)
                rows = [v for v in rows if len(v) == n]
                same = sum(len(set(v)) == 1 for v in rows)
                w(f"| {m} | {c} | {len(rows)} | {n} | {fleiss_kappa(rows, None):.2f} | {same}/{len(rows)} |")

    os.makedirs(os.path.dirname(os.path.abspath(out_md)), exist_ok=True)
    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        cw = csv.writer(fh)
        cw.writerow(["qid", "family", "sub", "model", "condition", "rep", "truth", "letter", "correct", "permissive",
                     "parsed", "parse_source", "traps", "output_tokens", "latency_s"] + list(CARRYOVER))
        for r in sorted(recs, key=lambda r: (r["model"], r["condition"], r["qid"], r["rep"])):
            q = qmap.get(r["qid"], {})
            f = carryover_flags(r)
            cw.writerow([r["qid"], r["family"], r["sub"], r["model"], r["condition"], r["rep"], q.get("answer"),
                         r["letter"], int(r["correct"]), int(r["permissive"]), int(r["parsed"]), r.get("parse_source"),
                         ";".join(q.get("traps", [])), r["usage"].get("output_tokens"), r["latency_s"]]
                        + [int(f[k]) for k in CARRYOVER])
    return "\n".join(L)


def _lis_keys():
    return ["NONE", "P0", "P1", "P2"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", default=os.path.join(HERE, "data", "questions.jsonl"))
    ap.add_argument("--results", nargs="+", required=True)
    ap.add_argument("--out", default=os.path.join(HERE, "results", "summary.md"))
    args = ap.parse_args(argv)
    qs = load_jsonl(args.questions)
    recs = load_results(args.results)
    # re-grade from the current question file (guards against stale stored flags)
    qmap = {q["id"]: q for q in qs}
    for r in recs:
        q = qmap[r["qid"]]
        r["correct"] = r["letter"] == q["answer"]
        r["permissive"] = r["letter"] in q["permissive"]
        r["parsed"] = r["letter"] is not None
    out_csv = os.path.splitext(args.out)[0] + "_graded.csv"
    print(summarise(recs, qs, args.out, out_csv))
    print(f"\nwrote {args.out} and {out_csv}")


if __name__ == "__main__":
    main()
