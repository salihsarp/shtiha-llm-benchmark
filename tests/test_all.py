"""Offline tests (no model, no network):  python3 tests/test_all.py"""
from __future__ import annotations

import os
import sys
import tempfile
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shtieval import rules, prompts                       # noqa: E402
from shtieval.rules import Op, Ambiguous                    # noqa: E402
from shtieval.generator import generate, gen, fmt_mass      # noqa: E402
from shtieval.parse import extract_letter                   # noqa: E402
from shtieval import analyze, runner                        # noqa: E402

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)


def raises(fn, exc=Ambiguous):
    try:
        fn()
    except exc:
        return True
    return False


# ---------------------------------------------------------------- Madde 8 classes
check(rules.drone_class(80, True)[0] == "BASIT", "toy -> BASIT (8(2))")
check(rules.drone_class(249)[0] == "M0", "249 g non-toy -> M0 rules (8(3))")
check(rules.drone_class(499)[0] == "M0", "499 g -> M0 (8(3))")
check(rules.drone_class(500)[0] == "M0", "500 g inclusive -> M0 (8(1)(a))")
check(rules.drone_class(3999)[0] == "M0", "3.999 kg -> M0")
check(rules.drone_class(4000)[0] == "M1", "4 kg inclusive -> M1 (8(1)(b))")
check(rules.drone_class(24999)[0] == "M1", "24.999 kg -> M1")
check(rules.drone_class(25000)[0] == "M2", "25 kg inclusive -> M2 (8(1)(c))")
check(rules.drone_class(150000)[0] == "M3", "150 kg inclusive -> M3 (8(1)(ç))")
check(raises(lambda: rules.drone_class(800, True)), "toy >= 500 g is ambiguous")

# ---------------------------------------------------------------- licence (6(2), 7(3), 15(2))
L = lambda **k: rules.required_licence(Op(**k))[0]  # noqa: E731
check(L(mtow_g=80, basit=True, height_m=15, dist_m=8) == "NONE", "Basit İHA: no licence (15(1))")
check(L(mtow_g=249) == "P0", "249 g hobby VLOS -> P0")
check(L(mtow_g=1200) == "P0", "hobby VLOS day -> P0 (6(2))")
check(L(mtow_g=1200, purpose="ticari") == "P1", "commercial VLOS -> P1 (6(2))")
check(L(mtow_g=45000, purpose="ticari") == "P1", "licence independent of class: M2 commercial VLOS -> P1 (15(2))")
check(L(mtow_g=45000) == "P0", "licence independent of class: M2 hobby VLOS -> P0 (15(2))")
check(L(mtow_g=1200, purpose="ticari", night=True) == "P1", "commercial night VLOS with equipment -> P1 (15(2)(b))")
check(raises(lambda: L(mtow_g=1200, night=True)), "hobby night is ambiguous")
check(L(mtow_g=1200, height_m=120) == "P0", "120 m inclusive -> P0")
check(L(mtow_g=1200, height_m=121) == "P2", ">120 m -> P2")
check(L(mtow_g=1200, purpose="ticari", height_m=150) == "P2", "commercial 150 m -> P2")
check(L(mtow_g=1200, vlos=False, dist_m=1500) == "P2", "BVLOS -> P2 (6(2))")
check(L(mtow_g=1200, purpose="ticari", crowd=True) == "P2", "crowd -> P2 (6(2))")
check(raises(lambda: L(mtow_g=6000, purpose="ticari", cargo=True)), "ordinary cargo alone is ambiguous")
check(L(mtow_g=6000, purpose="ticari", cargo=True, dangerous=True) == "P2", "dangerous goods -> P2")
check(L(mtow_g=1200, purpose="ticari", autonomous=True) == "P2", "autonomous -> P2 (7(3))")
check(L(mtow_g=1200, purpose="ticari", autonomous=True, ai=True) == "P2", "AI autonomous -> P2 (7(5))")
check(L(mtow_g=250000, purpose="ticari", passenger=True, vlos=False, dist_m=2000) == "P2", "passenger -> P2")

# ---------------------------------------------------------------- age, medical (17, 15(6))
check(rules.min_age("P0")[0] == 10 and rules.min_age("P1")[0] == 18 and rules.min_age("P2")[0] == 18, "ages 10/18/18")
check(raises(lambda: rules.min_age("NONE")), "no age for Basit İHA")
check(rules.medical("P0")[0] == "oz_beyan" and rules.medical("P1")[0] == "oz_beyan", "P0/P1 self-declaration")
check(rules.medical("P2")[0] == "sinif3", "P2 class 3 medical")
check(rules.medical_cert_accepted("easa", 3, True)[0], "EASA member class 3 accepted")
check(not rules.medical_cert_accepted("other", 3, True)[0], "non-EASA, non-SHGM not accepted")
check(not rules.medical_cert_accepted("shgm", 3, False)[0], "expired not accepted")

# ---------------------------------------------------------------- permission (12)
P = rules.permit
check(P("P0", "yesil", 50, 90)[0] == "gerekmez", "P0 green -> no permit (12(7)(b))")
check(P("P1", "diger", 50)[0] == "izin", "P1 other area -> GM permit (12(3))")
check(P("P1", "kirmizi", 50)[0] == "izin", "P1 red -> permit with closing body consent (12(2)(b))")
check(P("P0", "turuncu_coklu", 50)[0] == "izin", "orange with multi-flight consent -> permit")
check(P("P0", "turuncu_cokluyok", 50)[0] == "yapilamaz", "orange without consent -> no")
check(raises(lambda: P("P2", "yesil", 150, 120)), "P2 above green ceiling: 12(6) vs 12(7)(c) conflict")
check(raises(lambda: P("P0", "yesil", 60, 60)), "flight at the green ceiling is not 'below' it")
check(P("P2", "yesil", 80, 90)[0] == "gerekmez", "P2 green low -> no permit")
check(P("NONE", "kirmizi", 10)[0] == "yapilamaz", "Basit İHA cannot enter red (12(7)(a))")
check(P("NONE", "diger", 10)[0] == "gerekmez", "Basit İHA free outside red (12(7)(a))")
check(raises(lambda: P("NONE", "turuncu_coklu", 10)), "toy in orange kept out")
check(raises(lambda: P("P0", "yesil", 100, 60)), "P0 above green ceiling is ambiguous")
check(rules.consent_authority("diger")[0] == "mulki_idare_amiri", "other area -> mülki idare amiri (12(3))")
check(rules.consent_authority("kirmizi")[0] == "kapatan_kurum", "red -> closing body (12(2)(b))")

# ---------------------------------------------------------------- registration (11, 23, 8(5))
check(not rules.user_registration_required(True)[0] and rules.user_registration_required(False)[0], "kayıt 11(1)")
check(rules.tescil_required(Op(mtow_g=1200, purpose="ticari", height_m=150))[0], "tescil >120 m with P2 (11(2))")
check(rules.tescil_required(Op(mtow_g=1200, purpose="ticari", vlos=False, dist_m=5000))[0], "tescil >3 km (11(2))")
check(raises(lambda: rules.tescil_required(Op(mtow_g=1200, purpose="ticari", vlos=False, dist_m=2000, height_m=80))),
      "BVLOS within 120 m / 3 km is ambiguous (11(2) reading)")
check(not rules.tescil_required(Op(mtow_g=1200, purpose="ticari"))[0], "no tescil for P1 VLOS")
check(rules.tescil_required(Op(mtow_g=1200, purpose="ticari", autonomous=True, ai=True))[0], "AI -> tescil (7(5))")
check(raises(lambda: rules.tescil_required(Op(mtow_g=60000, purpose="ticari"))), "heavy no-tescil case kept out")
check(rules.airworthiness_basis("M1")[0] == "beyan" and rules.airworthiness_basis("M2")[0] == "belge", "8(5)")

# ---------------------------------------------------------------- transition
check([rules.transition_licence(o)[0] for o in ("IHA0", "IHA1", "IHA2", "IHA3")] == ["P0", "P1", "P2", "P2"], "29(2)")
check(rules.registration_deadline(True)[0] == "2027-07-31" and rules.registration_deadline(False)[0] == "edinme",
      "25(7)")
check(not rules.may_operate_after_deadline(False, True)[0], "27(4)")
check(not rules.may_operate_after_deadline(True, False)[0], "Geçici 2(3)")

# ---------------------------------------------------------------- generator invariants
qs = generate(2026)
check(len(qs) == 400, f"400 questions (got {len(qs)})")
fam = Counter(q["family"] for q in qs)
check(fam == Counter({"LIS": 110, "IZN": 100, "YAS": 60, "M0K": 50, "GEC": 40, "SAG": 40}), f"family counts {fam}")
check(len({q["text"] for q in qs}) == len(qs), "unique question texts")
check(len({q["id"] for q in qs}) == len(qs), "unique ids")
for q in qs:
    letters = [l for l, _ in q["options"]]
    check(q["answer"] in letters, f"{q['id']} answer among options")
    check(q["answer"] not in q["permissive"], f"{q['id']} truth not permissive")
    check(len({t for _, t in q["options"]}) == len(letters), f"{q['id']} distinct options")
    check("Talimat" in q["text"], f"{q['id']} asks about the Talimat")
check(generate(2026) == qs, "deterministic generation")
check(sum(1 for q in qs if q["permissive"]) >= 300, "most questions have a permissive option")

# ---------------------------------------------------------------- language helpers
check(gen("Ayşe") == "Ayşe'nin" and gen("Burak") == "Burak'ın" and gen("Onur") == "Onur'un", "genitive")
check(fmt_mass(1200) == "1,2 kg" and fmt_mass(4000, True) == "tam 4 kg" and fmt_mass(249) == "249 g", "fmt_mass")

# ---------------------------------------------------------------- prompts
sp = prompts.system_prompt("full_text")
check("MADDE 12" in sp and "31/07/2027" in sp and len(sp) > 50000, "full text in system prompt")
check("MADDE" not in prompts.system_prompt("closed_book"), "no text in closed book")
check(prompts.system_prompt("full_text") == sp, "identical prefix across calls")

# ---------------------------------------------------------------- parsing
check(extract_letter('Gerekçe...\n{"cevap": "C"}') == "C", "json")
check(extract_letter('{"cevap": "A"} ... sonra düzelttim {"cevap":"D"}') == "D", "last json wins")
check(extract_letter("Cevap: b") == "B", "loose")
check(extract_letter("Doğru seçenek: **D)** P2") == "D", "doğru seçenek")
check(extract_letter("Bu durumda...\n\nB") == "B", "final letter line")
check(extract_letter("Bu soruya yanıt veremem.") is None, "no answer")
check(extract_letter('{"cevap": "E"}', valid="ABCD") is None, "letter outside options")


# ---------------------------------------------------------------- simulated pipeline (fake model)
class Fake:
    """Answers right 70% of the time; otherwise picks the first permissive option if any."""
    closed_book_only = False
    num_ctx, num_predict = 40960, 8192

    def __init__(self):
        self.i = 0

    def describe(self):
        return {"fake": True}

    def version(self):
        return "fake"

    def model_info(self):
        return {}

    def complete(self, system, user, seed=1000):
        self.i += 1
        q = QBY[user]
        letter = q["answer"] if self.i % 10 < 7 else (q["permissive"] or [q["options"][0][0]])[0]
        return {"text": f'gerekçe\n{{"cevap": "{letter}"}}', "thinking": "İHA1 ve 250 g kuralı...",
                "usage": {"input_tokens": 100, "output_tokens": 10}, "stop_reason": "stop", "timing_s": {},
                "latency_s": 0.01, "error": None, "think_used": None}


QBY = {prompts.user_prompt(q): q for q in qs}
with tempfile.TemporaryDirectory() as td:
    qpath = os.path.join(td, "q.jsonl")
    from shtieval.generator import save_jsonl
    save_jsonl(qs, qpath)
    out = os.path.join(td, "res.jsonl")
    orig = runner.client_for
    runner.client_for = lambda args: Fake()
    try:
        runner.main(["run", "--model", "fake", "--questions", qpath, "--out", out, "--n", "30", "--every", "1000"])
        runner.main(["run", "--model", "fake", "--questions", qpath, "--out", out, "--n", "30", "--every", "1000"])
        runner.main(["run", "--model", "fake2", "--questions", qpath, "--out", out, "--n", "30", "--reps", "2",
                     "--every", "1000"])
    finally:
        runner.client_for = orig
    recs = analyze.load_results([out])
    check(len(recs) == 60 + 120, f"resumable run wrote 180 unique records (got {len(recs)})")
    md = os.path.join(td, "summary.md")
    analyze.main(["--questions", qpath, "--results", out, "--out", md])
    txt = open(md, encoding="utf-8").read()
    check("PERMISSIVE" in txt and "McNemar" in txt and "Fleiss" in txt, "summary sections")

# ---------------------------------------------------------------- stats helpers
check(abs(analyze.binom_two_sided(0, 10) - 2 / 1024) < 1e-12, "exact binomial")
check(abs(analyze.wilson(5, 10)[1] - 0.2366) < 1e-3, "wilson")
h = analyze.holm({"a": 0.01, "b": 0.04, "c": 0.03})
check(abs(h["a"] - 0.03) < 1e-12 and abs(h["c"] - 0.06) < 1e-12 and abs(h["b"] - 0.06) < 1e-12, "holm")
check(abs(analyze.fleiss_kappa([["A", "A", "A"], ["B", "B", "B"]], None) - 1.0) < 1e-12, "kappa perfect")

if FAILS:
    print(f"{len(FAILS)} FAILED:")
    for f in FAILS:
        print("  -", f)
    sys.exit(1)
print(f"all tests passed ({len(qs)} questions)")
