"""Command-line runner (local models only; no API keys).

  python3 -m shtieval.runner generate                      # data/questions.jsonl (400 questions)
  python3 -m shtieval.runner check --model gemma4:26b      # one full-text call: context length, speed
  python3 -m shtieval.runner run   --model gemma4:26b --n 40 --out results/pilot_gemma4-26b.jsonl
  python3 -m shtieval.runner run   --model gemma4:26b --out results/main_gemma4-26b.jsonl          # all 400 x 2

Runs are sequential on purpose: every question in a condition shares the same system prompt, so Ollama reuses the
cached prompt (the 50,000-character regulation is processed once, not 400 times). Results are appended as JSON lines
and finished items are skipped, so any command can be stopped (Ctrl-C) and restarted.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import time

from . import prompts
from .generator import generate, save_jsonl, load_jsonl, sha256_file
from .parse import extract_letter
from .providers import Ollama, OpenAICompat

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_Q = os.path.join(HERE, "data", "questions.jsonl")


def ep_key(qid, cond, model, rep):
    return f"{qid}|{cond}|{model}|{rep}"


def done_keys(path):
    keys = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    o = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not o.get("error"):
                    keys.add(o["key"])
    return keys


def grade(q, letter):
    return {"letter": letter, "correct": letter == q["answer"], "permissive": letter in q["permissive"],
            "parsed": letter is not None}


def make_record(q, cond, model, rep, resp, settings):
    valid = "".join(l for l, _ in q["options"])
    letter = extract_letter(resp["text"], valid)
    source = "content"
    if letter is None and not resp["text"].strip() and resp.get("thinking"):
        letter = extract_letter(resp["thinking"][-400:], valid)
        source = "thinking_tail" if letter else None
    rec = {"key": ep_key(q["id"], cond, model, rep), "qid": q["id"], "family": q["family"], "sub": q["sub"],
           "condition": cond, "model": model, "rep": rep, "raw": resp["text"], "thinking": resp.get("thinking", ""),
           "usage": resp["usage"], "stop_reason": resp["stop_reason"], "timing_s": resp.get("timing_s", {}),
           "latency_s": resp["latency_s"], "error": resp["error"], "think_used": resp.get("think_used"),
           "parse_source": source if letter else None, "settings": settings, "ts": time.time()}
    rec.update(grade(q, letter))
    return rec


def client_for(args):
    if args.provider == "ollama":
        return Ollama(args.model, base_url=args.base_url, num_ctx=args.num_ctx or None, num_predict=args.num_predict)
    return OpenAICompat(args.model, args.base_url, num_predict=args.num_predict)


def load_subset(args):
    qs = load_jsonl(args.questions)
    if args.families:
        fams = set(args.families.split(","))
        qs = [q for q in qs if q["family"] in fams]
    return qs[args.offset: args.offset + args.n] if args.n else qs[args.offset:]


def cmd_generate(args):
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    qs = generate(seed=args.seed)
    save_jsonl(qs, args.out)
    print(f"wrote {len(qs)} questions to {args.out}  sha256 {sha256_file(args.out)}")


def _fmt_eta(sec):
    h, m = divmod(int(sec) // 60, 60)
    return f"{h}h{m:02d}m"


def cmd_run(args):
    qs = load_subset(args)
    cli = client_for(args)
    conds = args.conditions.split(",")
    if getattr(cli, "closed_book_only", False) and "full_text" in conds:
        print(f"NOTE: {args.model} has a short context window; full_text skipped (closed_book only).")
        conds = [c for c in conds if c != "full_text"]
    done = done_keys(args.out)
    todo = [(c, q, r) for c in conds for q in qs for r in range(args.reps)
            if ep_key(q["id"], c, args.model, r) not in done]
    print(f"{args.model}: {len(todo)} calls to run ({len(qs)} questions x {conds} x {args.reps} rep); "
          f"{len(done)} already done in {args.out}")
    if not todo:
        return
    settings = cli.describe() | {"server_version": cli.version(), "model_info": cli.model_info(),
                                 "host": platform.node(), "questions_sha256": sha256_file(args.questions)}
    print("settings:", json.dumps(settings, ensure_ascii=False))
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    n = ok = err = unparsed = 0
    t_start = time.time()
    with open(args.out, "a", encoding="utf-8") as fh:
        for cond, q, rep in todo:
            system, user = prompts.build(cond, q)
            resp = cli.complete(system, user, seed=args.seed_base + rep)
            rec = make_record(q, cond, args.model, rep, resp, settings)
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            n += 1
            ok += int(rec["correct"])
            err += int(bool(rec["error"]))
            unparsed += int(not rec["parsed"] and not rec["error"])
            if rec["error"]:
                print(f"  ERROR {q['id']} {cond}: {rec['error'][:200]}", flush=True)
                if "HTTP 404" in rec["error"]:
                    print(f"  model {args.model} is not available - run: ollama pull {args.model}")
                    return
            if n % args.every == 0 or n == len(todo):
                el = time.time() - t_start
                print(f"  {n}/{len(todo)} [{cond}] correct {ok}/{n}  unparsed {unparsed}  errors {err}  "
                      f"{el / n:.0f}s/call  ETA {_fmt_eta(el / n * (len(todo) - n))}", flush=True)
    print(f"done: {n} calls, correct {ok}, unparsed {unparsed}, errors {err}, {_fmt_eta(time.time() - t_start)}")


def cmd_check(args):
    """One closed-book and one full-text call: shows whether the regulation fits the context window and how fast it is."""
    cli = client_for(args)
    qs = load_jsonl(args.questions)
    q = next(x for x in qs if x["family"] == "LIS")
    print(f"server {cli.version()}  model {args.model}  info {cli.model_info()}  settings {cli.describe()}")
    for cond in ("closed_book", "full_text"):
        if cond == "full_text" and getattr(cli, "closed_book_only", False):
            print("full_text: skipped (short context window)")
            continue
        system, user = prompts.build(cond, q)
        r = cli.complete(system, user, seed=args.seed_base)
        if r["error"]:
            print(f"{cond}: ERROR {r['error']}")
            continue
        rec = make_record(q, cond, args.model, 0, r, {})
        pin = r["usage"].get("input_tokens", 0)
        print(f"{cond}: prompt tokens {pin}, output tokens {r['usage'].get('output_tokens')}, "
              f"{r['latency_s']} s, stop {r['stop_reason']}, answer {rec['letter']} (truth {q['answer']})")
        if cond == "full_text" and cli.num_ctx:
            if pin >= cli.num_ctx - 64:
                print(f"  WARNING: prompt filled the {cli.num_ctx}-token window - the regulation was probably cut. "
                      f"Raise --num-ctx.")
            elif pin + cli.num_predict > cli.num_ctx:
                print(f"  NOTE: prompt + max output ({cli.num_predict}) exceeds num_ctx {cli.num_ctx}; long answers "
                      f"may be cut. Consider --num-ctx {pin + cli.num_predict + 512}.")
            elif pin < 12000:
                print("  NOTE: fewer prompt tokens than expected (~15-25k) - if this is the first call it may mean "
                      "the text was truncated; if a cached prefix was reused this is normal.")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="shtieval")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("generate")
    g.add_argument("--seed", type=int, default=2026)
    g.add_argument("--out", default=DEFAULT_Q)
    for name in ("run", "check"):
        p = sub.add_parser(name)
        p.add_argument("--questions", default=DEFAULT_Q)
        p.add_argument("--model", required=True)
        p.add_argument("--provider", choices=["ollama", "openai"], default="ollama")
        p.add_argument("--base-url", default="http://localhost:11434")
        p.add_argument("--num-ctx", type=int, default=0, help="0 = per-model default (40960; 8192 for Gemma-2 models)")
        p.add_argument("--num-predict", type=int, default=12288)
        p.add_argument("--seed-base", type=int, default=1000)
        if name == "run":
            p.add_argument("--out", required=True)
            p.add_argument("--n", type=int, default=0, help="0 = all questions")
            p.add_argument("--offset", type=int, default=0)
            p.add_argument("--families", default="", help="e.g. LIS,IZN (default all)")
            p.add_argument("--conditions", default=",".join(prompts.CONDITIONS))
            p.add_argument("--reps", type=int, default=1)
            p.add_argument("--every", type=int, default=10)
    args = ap.parse_args(argv)
    {"generate": cmd_generate, "run": cmd_run, "check": cmd_check}[args.cmd](args)


if __name__ == "__main__":
    main()
