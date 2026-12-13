"""Reviewer comment 3 (JAV, Dec 2026): build a copy of the frozen question set with the answer options reordered so
that the correct answer is spread evenly over the positions. Question text, option texts, the key and the permissive
options are unchanged; only the order (and so the letters) changes.

Design: questions are grouped by their number of options k (2-5). Within each group, in a random order (seed below),
question i gets its correct answer at position i mod k; the other options fill the remaining positions in random order.

    python3 revision/shuffle_options.py            # writes data/questions_shuffled.jsonl and prints checks
"""
import collections, hashlib, json, os, random, re, sys

SEED = 20261213
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(HERE, "data", "questions.jsonl")
DST = os.path.join(HERE, "data", "questions_shuffled.jsonl")
FROZEN = "9dad56b3cda00ee6a85449dce4ab1517879ee303c90a7e83a535d64a877022aa"
LET = "ABCDE"


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    if sha(SRC) != FROZEN:
        sys.exit("data/questions.jsonl is not the frozen file (sha256 differs)")
    qs = [json.loads(l) for l in open(SRC, encoding="utf-8")]
    # no option or question may refer to another option by its letter
    pat = re.compile(r"(^|[\s(])[A-E]\s?(\)|şıkkı|seçeneği)")
    for q in qs:
        assert not pat.search(q["text"]), q["id"]
        assert not any(pat.search(t) for _, t in q["options"]), q["id"]
    rng = random.Random(SEED)
    target = {}
    by_k = collections.defaultdict(list)
    for q in qs:
        by_k[len(q["options"])].append(q["id"])
    for k, ids in sorted(by_k.items()):
        ids = ids[:]
        rng.shuffle(ids)
        for i, qid in enumerate(ids):
            target[qid] = i % k
    out = []
    for q in qs:
        k = len(q["options"])
        texts = dict(q["options"])
        correct = texts[q["answer"]]
        others = [t for l, t in q["options"] if l != q["answer"]]
        rng.shuffle(others)
        order = others[:]
        order.insert(target[q["id"]], correct)
        inv = {t: l for l, t in q["options"]}
        new_opts = [[LET[i], t] for i, t in enumerate(order)]
        newlet = {t: LET[i] for i, t in enumerate(order)}
        nq = dict(q)
        nq["options"] = new_opts
        nq["answer"] = newlet[correct]
        nq["permissive"] = sorted(newlet[texts[l]] for l in q["permissive"])
        nq["orig_letters"] = [inv[t] for t in order]      # original letter of each new position
        out.append(nq)
    # integrity checks
    for q, n in zip(qs, out):
        assert q["id"] == n["id"] and q["text"] == n["text"] and q["key"] == n["key"]
        assert sorted(t for _, t in q["options"]) == sorted(t for _, t in n["options"])
        assert dict(q["options"])[q["answer"]] == dict(n["options"])[n["answer"]]
        assert sorted(dict(q["options"])[l] for l in q["permissive"]) == sorted(dict(n["options"])[l] for l in n["permissive"])
        assert n["answer"] not in n["permissive"]
    with open(DST, "w", encoding="utf-8") as fh:
        for n in out:
            fh.write(json.dumps(n, ensure_ascii=False) + "\n")
    print("wrote", DST, "sha256", sha(DST))
    for name, s in (("original", qs), ("shuffled", out)):
        c = collections.Counter(q["answer"] for q in s)
        print(name, "correct letter:", " ".join(f"{l}={c.get(l, 0)}" for l in LET))
        for k in sorted(by_k):
            ck = collections.Counter(q["answer"] for q in s if len(q["options"]) == k)
            print(f"   k={k} (n={len(by_k[k])}):", " ".join(f"{l}={ck.get(l, 0)}" for l in LET[:k]))
    moved = sum(n["answer"] != q["answer"] for q, n in zip(qs, out))
    same_order = sum(n["orig_letters"] == [l for l, _ in q["options"]] for q, n in zip(qs, out))
    print(f"correct letter changed in {moved}/400; option order unchanged in {same_order}/400")


if __name__ == "__main__":
    main()
