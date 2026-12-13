"""Analyses added for the JAV review (Dec 2026). Reads the frozen questions, the November runs and, if present, the
reordered-options runs; writes CSV tables to revision/analysis/.

    python3 revision/review_analysis.py            # needs numpy, pandas, scipy, statsmodels

1. Answer-key audit: coverage of the blind-check sample by template (family x sub-type) and the questions that two or
   more general models answered differently from the key with the full text.
2. Correct-letter distribution, letters chosen, and letters of wrong answers against uniform choice among wrong options.
3. Permissive errors by consequence class.
4. Template-level (cluster-robust) re-analysis: cluster-bootstrap CIs (20,000 resamples of templates, seed 20261213),
   ICC within templates, Wilcoxon signed-rank and GEE (binomial, exchangeable) for closed book vs full text, and
   cluster-bootstrap CIs for differences between models.
5. Run-to-run spread of the gpt-oss repeat runs.
6. Original vs reordered option order (only when results/shuffled_*.jsonl exist).
"""
import collections, glob, json, os, re
import numpy as np, pandas as pd
from scipy import stats
import statsmodels.api as sm

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "revision", "analysis"); os.makedirs(OUT, exist_ok=True)
SHORT = {"gemma4:26b": "gemma4", "qwen3.6:35b": "qwen3.6", "gpt-oss:20b": "gpt-oss",
         "hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0": "T-Gemma"}
GEN = ["gemma4", "qwen3.6", "gpt-oss"]
LET = "ABCDE"


def load_jsonl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


qs = load_jsonl(os.path.join(HERE, "data", "questions.jsonl")); Q = {q["id"]: q for q in qs}
ids = [q["id"] for q in qs]


def load_runs(pattern):
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, "results", pattern))):
        rows += load_jsonl(f)
    d = pd.DataFrame(rows)
    if len(d):
        d["m"] = d["model"].map(SHORT)
    return d


def cls(q):
    f, s = q["family"], q["sub"]
    if f in ("LIS", "YAS", "IZN"): return "1 flight authorisation"
    if f == "SAG": return "2 medical fitness"
    if f == "M0K" and s != "kayit": return "3 aircraft and equipment"
    return "4 administrative"


df = load_runs("main_*.jsonl")
df["cls"] = df.qid.map(lambda i: cls(Q[i]))

# ---- 1. answer-key audit
key0 = json.load(open(os.path.join(HERE, "validation", "answer_key_v0.json"), encoding="utf-8"))
txt = open(os.path.join(HERE, "validation", "blind_questions_v0.md"), encoding="utf-8").read()
blocks = re.split(r"^### (Q\d+)\s*$", txt, flags=re.M); v0text = {blocks[i]: blocks[i + 1] for i in range(1, len(blocks), 2)}
fam_of = collections.defaultdict(set)
for q in qs: fam_of[q["sub"]].add(q["family"])
def fam_guess(qid):
    s, c, t = key0[qid]["sub"], key0[qid]["cite"], v0text.get(qid, "").lower()
    if s in fam_of and len(fam_of[s]) == 1: return next(iter(fam_of[s]))
    if "15(6)" in c or "sağlık" in t: return "SAG"
    return "LIS"
pairs0 = {(fam_guess(i), key0[i]["sub"]) for i in key0}
subs0 = {v["sub"] for v in key0.values()}
pairs1 = collections.Counter((q["family"], q["sub"]) for q in qs)
unc = {p for p in pairs1 if p not in pairs0}
print(f"templates: {len(pairs1)}; covered by the blind-check sample: {len(pairs1) - len(unc)}; "
      f"questions not directly checked: {sum(pairs1[p] for p in unc)} "
      f"({sum(pairs1[p] for p in unc if p[1] not in subs0)} in new sub-types)")
ft = df[(df.condition == "full_text") & df.m.isin(GEN)]
C = ft.pivot(index="qid", columns="m", values="correct").astype(bool); W = ft.pivot(index="qid", columns="m", values="letter")
nwrong = (~C).sum(axis=1)
print("full text, questions by number of general models wrong:", nwrong.value_counts().sort_index().to_dict())
aud = pd.DataFrame([dict(qid=i, family=Q[i]["family"], sub=Q[i]["sub"], key=Q[i]["answer"], n_wrong=int(nwrong[i]),
                         **{f"ans_{m}": W.loc[i, m] for m in GEN}, cite=Q[i]["cite"]) for i in nwrong[nwrong >= 2].index])
aud.to_csv(os.path.join(OUT, "audit_fulltext_disagreements.csv"), index=False)
pd.DataFrame([dict(qid=q["id"], family=q["family"], sub=q["sub"], key=q["answer"], new_sub_type=q["sub"] not in subs0,
                   n_wrong_fulltext=int(nwrong[q["id"]])) for q in qs if (q["family"], q["sub"]) in unc]
             ).to_csv(os.path.join(OUT, "not_directly_checked.csv"), index=False)

# ---- 2. letters
pd.crosstab(pd.Series([len(q["options"]) for q in qs], name="n_options"),
            pd.Series([q["answer"] for q in qs], name="key")).to_csv(os.path.join(OUT, "key_letter_by_noptions.csv"))
ch = df[df.parsed]
(ch.groupby(["m", "condition"])["letter"].value_counts(normalize=True).unstack().reindex(columns=list(LET)).fillna(0) * 100
 ).round(2).to_csv(os.path.join(OUT, "chosen_letter_share.csv"))
rows = []
for (m, c), g in ch[~ch.correct].groupby(["m", "condition"]):
    obs = g.letter.value_counts().reindex(list(LET)).fillna(0); exp = pd.Series(0.0, index=list(LET))
    for qid in g.qid:
        wl = [l for l, _ in Q[qid]["options"] if l != Q[qid]["answer"]]
        for l in wl: exp[l] += 1 / len(wl)
    rows.append(dict(m=m, condition=c, n_err=len(g), obs_B=int(obs["B"]), exp_B=round(exp["B"], 1),
                     obs_D_or_E=int(obs["D"] + obs["E"]), exp_D_or_E=round(exp["D"] + exp["E"], 1)))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "wrong_answer_letters_vs_uniform.csv"), index=False)

# ---- 3. consequence classes
sev = df.groupby(["cls", "m", "condition"]).permissive.mean().mul(100).round(1).unstack(["m", "condition"])
sev.to_csv(os.path.join(OUT, "permissive_by_consequence_class.csv"))
(df[df.permissive].groupby(["m", "condition"]).cls.value_counts(normalize=True).unstack().fillna(0) * 100
 ).round(1).to_csv(os.path.join(OUT, "permissive_errors_share_by_class.csv"))

# ---- 4. template-level analysis
rng = np.random.default_rng(20261213)
clusters = sorted(pairs1); cidx = {c: i for i, c in enumerate(clusters)}; K = len(clusters)
cl = np.array([cidx[(q["family"], q["sub"])] for q in qs]); sizes = np.bincount(cl, minlength=K).astype(float)
draws = rng.multinomial(K, np.full(K, 1 / K), size=20000).astype(float)
def vec(d, m, c, col):
    return d[(d.m == m) & (d.condition == c)].set_index("qid")[col].astype(float).reindex(ids).values
def csum(y): return np.bincount(cl, weights=y, minlength=K)
def boot(y): return draws @ csum(y) / (draws @ sizes)
def icc1(y):
    g = pd.DataFrame({"y": y, "c": cl}); k = g.groupby("c").y.agg(["mean", "size"]); N, a = len(y), len(k)
    msb = (k["size"] * (k["mean"] - y.mean()) ** 2).sum() / (a - 1)
    msw = ((g.y - g.c.map(k["mean"])) ** 2).sum() / (N - a); n0 = (N - (k["size"] ** 2).sum() / N) / (a - 1)
    return max(0.0, (msb - msw) / (msb + (n0 - 1) * msw))
rows = []
for m in GEN + ["T-Gemma"]:
    for c in (["closed_book", "full_text"] if m != "T-Gemma" else ["closed_book"]):
        for col in ("correct", "permissive"):
            y = vec(df, m, c, col); b = boot(y); r = icc1(y)
            rows.append(dict(model=m, condition=c, measure=col, pct=100 * y.mean(), cluster_lo=100 * np.percentile(b, 2.5),
                             cluster_hi=100 * np.percentile(b, 97.5), one_sided_lo95=100 * np.percentile(b, 5), icc=r,
                             design_effect=1 + (sizes.mean() - 1) * r))
pd.DataFrame(rows).round(3).to_csv(os.path.join(OUT, "cluster_robust_rates.csv"), index=False)
rows = []
for m in GEN:
    for col in ("correct", "permissive"):
        d = vec(df, m, "closed_book", col) - vec(df, m, "full_text", col); b = boot(d); cm = csum(d) / sizes
        yy = np.r_[vec(df, m, "closed_book", col), vec(df, m, "full_text", col)]
        X = sm.add_constant(np.r_[np.zeros(len(ids)), np.ones(len(ids))])
        gee = sm.GEE(yy, X, groups=np.r_[cl, cl], family=sm.families.Binomial(), cov_struct=sm.cov_struct.Exchangeable()).fit()
        rows.append(dict(model=m, measure=col, diff_pp=100 * d.mean(), cluster_lo=100 * np.percentile(b, 2.5),
                         cluster_hi=100 * np.percentile(b, 97.5), wilcoxon_p=stats.wilcoxon(cm[cm != 0]).pvalue, gee_p=gee.pvalues[1]))
pd.DataFrame(rows).to_csv(os.path.join(OUT, "cluster_robust_closed_vs_full.csv"), index=False)
rows = []
for a_, b_ in [("gemma4", "qwen3.6"), ("gemma4", "gpt-oss"), ("qwen3.6", "gpt-oss")]:
    for c in ("closed_book", "full_text"):
        for col in ("correct", "permissive"):
            b = boot(vec(df, a_, c, col) - vec(df, b_, c, col))
            rows.append(dict(pair=f"{a_} - {b_}", condition=c, measure=col, diff_pp=100 * (vec(df, a_, c, col) - vec(df, b_, c, col)).mean(),
                             cluster_lo=100 * np.percentile(b, 2.5), cluster_hi=100 * np.percentile(b, 97.5)))
pd.DataFrame(rows).round(3).to_csv(os.path.join(OUT, "cluster_robust_between_models.csv"), index=False)

# ---- 5. repeatability spread
rp = load_runs("repeat_*.jsonl")
rp.groupby(["condition", "rep"]).agg(acc=("correct", "mean"), perm=("permissive", "mean")).reset_index().to_csv(
    os.path.join(OUT, "repeat_gptoss_by_seed.csv"), index=False)

# ---- 6. reordered options
sh = load_runs("shuffled_*.jsonl")
if len(sh):
    qsh = {q["id"]: q for q in load_jsonl(os.path.join(HERE, "data", "questions_shuffled.jsonl"))}
    rows = []
    for (m, c), g in sh.groupby(["m", "condition"]):
        o = df[(df.m == m) & (df.condition == c)].set_index("qid"); s = g.set_index("qid")
        common = o.index.intersection(s.index)
        # same option text chosen in both orders?
        def text_of(qmap, qid, letter): return dict(qmap[qid]["options"]).get(letter) if isinstance(letter, str) else None
        same = np.mean([text_of(Q, i, o.loc[i, "letter"]) == text_of(qsh, i, s.loc[i, "letter"]) for i in common])
        def mc(x, y):
            b = int((x & ~y).sum()); cc = int((~x & y).sum()); return b, cc, stats.binomtest(b, b + cc).pvalue if b + cc else 1.0
        bo, co, po = mc(o.loc[common, "correct"].astype(bool), s.loc[common, "correct"].astype(bool))
        bp, cp, pp = mc(o.loc[common, "permissive"].astype(bool), s.loc[common, "permissive"].astype(bool))
        rows.append(dict(model=m, condition=c, n=len(common), acc_orig=100 * o.loc[common, "correct"].mean(),
                         acc_shuf=100 * s.loc[common, "correct"].mean(), perm_orig=100 * o.loc[common, "permissive"].mean(),
                         perm_shuf=100 * s.loc[common, "permissive"].mean(), same_option_pct=100 * same,
                         acc_only_orig=bo, acc_only_shuf=co, acc_mcnemar_p=po, perm_only_orig=bp, perm_only_shuf=cp, perm_mcnemar_p=pp,
                         unparsed_shuf=int((~s.parsed).sum())))
    pd.DataFrame(rows).round(4).to_csv(os.path.join(OUT, "reordered_options_comparison.csv"), index=False)
print("tables written to", OUT)
