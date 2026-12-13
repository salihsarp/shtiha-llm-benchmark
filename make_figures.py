"""Figures for the SHT-İHA LLM paper, drawn from results/summary_main.md (written by shtieval.analyze).

  python3 make_figures.py results/summary_main.md figures/

Figure 1  study design (diagram, no data)
Figure 2  accuracy and permissive errors, closed book vs full text, per model (Wilson 95% CI)
Figure 3  accuracy (and permissive errors) by question family, model and condition
Figure 4  accuracy on trap questions: mean of the three general models, closed book vs full text
All figures: PNG at 600 dpi and PDF, sized for an A4 text column (16 cm wide).
"""
from __future__ import annotations

import os
import re
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

# palette (validated reference instance): grey first, one blue accent
BLUE = "#2a78d6"
GREY = "#8a8985"
GREY_D = "#52514e"
INK = "#0b0b0b"
GRID = "#e4e3df"
REF = "#b5b3ad"
W = 16 / 2.54  # 16 cm column

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5, "axes.edgecolor": REF, "axes.linewidth": 0.6,
                     "xtick.color": GREY_D, "ytick.color": GREY_D, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "axes.labelcolor": INK, "text.color": INK,
                     "pdf.fonttype": 42, "svg.fonttype": "none"})

SHORT = {"hf.co/ytu-ce-cosmos/Turkish-Gemma-9b-T1-GGUF:Q8_0": "Turkish-Gemma-9b-T1",
         "gemma4:26b": "gemma4:26b", "gpt-oss:20b": "gpt-oss:20b", "qwen3.6:35b": "qwen3.6:35b"}
FAM = [("LIS", "Licence"), ("YAS", "Age"), ("SAG", "Medical"), ("IZN", "Zone\npermission"),
       ("M0K", "M0, toy,\nregistration"), ("GEC", "Transition")]
TRAP_LABEL = {
    "sub500": "Non-toy drone < 500 g", "sub250": "Non-toy drone < 250 g", "heavy_class": "Licence independent of mass",
    "bvlos": "BVLOS operation", "height_over_120": "Height above 120 m", "boundary_120": "Height exactly 120 m",
    "toy": "Toy drone (Basit İHA)", "red_permit_possible": "Red zone: permit possible",
    "autonomous_waypoint": "Waypoint flight = autonomous", "night_commercial": "Commercial night flight (P1)",
    "crowd": "Flight over a crowd", "orange_no_consent": "Orange zone, no multi-flight consent",
    "age_16_17": "Pilot aged 16–17", "young_p0": "P0 pilot aged 9–15 (allowed from 10)", "new_vs_existing": "Registration: new vs existing drone",
}


# ------------------------------------------------------------------ parsing summary_main.md
def tables(md: str) -> dict[str, list[list[str]]]:
    """Section heading -> first pipe table under it (rows of cells, header included, separator dropped).
    Bold sub-headings (**closed_book**) start a new key '<section>/<sub>'."""
    out, key, rows = {}, None, None
    for line in md.splitlines():
        h = re.match(r"^##\s+(.*)", line)
        b = re.match(r"^\*\*(.+)\*\*\s*$", line)
        if h or b:
            if key and rows:
                out.setdefault(key, rows)
            if h:
                sec = h.group(1).strip()
                key = sec
            else:
                key = f"{sec}/{b.group(1).strip()}"
            rows = None
            continue
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(re.fullmatch(r":?-+:?", c) for c in cells):
                continue
            rows = (rows or []) + [cells]
        elif rows and key:
            out.setdefault(key, rows)
            rows = None
    if key and rows:
        out.setdefault(key, rows)
    return out


def pct(s: str) -> float:
    return float(s.strip().rstrip("%")) / 100


def ci_cell(s: str):
    m = re.match(r"([\d.]+)% \[([\d.]+)%–([\d.]+)%\] \((\d+)/(\d+)\)", s)
    return float(m.group(1)) / 100, float(m.group(2)) / 100, float(m.group(3)) / 100, int(m.group(4)), int(m.group(5))


def load(path):
    md = open(path, encoding="utf-8").read()
    t = tables(md)
    main = {}
    for r in t["Main table (rep 0)"][1:]:
        main[(SHORT[r[0]], r[1])] = {"acc": ci_cell(r[3]), "perm": ci_cell(r[4])}
    fam = {}
    for r in t["By family — accuracy / permissive (rep 0)"][1:]:
        for (code, _), cell in zip(FAM, r[2:]):
            m = re.match(r"([\d.]+)% / ([\d.]+)% \(n=(\d+)\)", cell)
            if m:
                fam[(SHORT[r[0]], r[1], code)] = (float(m.group(1)) / 100, float(m.group(2)) / 100, int(m.group(3)))
    trap_rows = t["Traps — accuracy on questions carrying each trap flag (rep 0)"]
    hdr = trap_rows[0]
    traps = {}
    for r in trap_rows[1:]:
        vals = {}
        for h, c in zip(hdr[2:], r[2:]):
            m = re.match(r"([\d.]+)% \((\d+)\)", c)
            if m:
                model, cond = h.rsplit(" ", 1)
                vals[(SHORT[model], cond)] = float(m.group(1)) / 100
        traps[r[0]] = (int(r[1]), vals)
    ref = re.search(r"majority letter per family ([\d.]+)%; uniform random guessing ([\d.]+)% accuracy and ([\d.]+)% "
                    r"permissive", md)
    refs = {"majority": float(ref.group(1)) / 100, "rand_acc": float(ref.group(2)) / 100,
            "rand_perm": float(ref.group(3)) / 100}
    return main, fam, traps, refs


def save(fig, outdir, name):
    os.makedirs(outdir, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(outdir, f"{name}.{ext}"), dpi=600, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------------ Figure 1: study design
def fig1(outdir):
    fig, ax = plt.subplots(figsize=(W, 3.1))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 44)
    ax.axis("off")

    def box(x, y, w, h, title, body, accent=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", linewidth=0.8,
                                    edgecolor=BLUE if accent else GREY_D, facecolor="#eef4fc" if accent else "#f6f6f4"))
        ax.text(x + w / 2, y + h - 1.6, title, ha="center", va="top", fontsize=7.0, fontweight="bold")
        ax.text(x + w / 2, y + h - 5.4, body, ha="center", va="top", fontsize=5.8, color=GREY_D, linespacing=1.4)

    def arrow(x0, y0, x1, y1):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color=GREY_D, lw=0.8, shrinkA=0, shrinkB=0))

    top, h = 25, 17
    box(0.5, top, 19, h, "SHT-İHA text", "SHGM instruction,\npublished and in\nforce 30 July 2026")
    box(23.5, top, 19, h, "Rules as code", "licence, age, medical,\nzones, classes,\nregistration and\ntransition; every\nanswer cites its article")
    box(46.5, top, 19, h, "400 questions", "Turkish, multiple\nchoice, six families,\ntrap flags; cases the\ntext leaves open\nare excluded")
    box(69.5, top, 30, h, "Local models (Ollama)", "gemma4:26b · qwen3.6:35b\ngpt-oss:20b · Turkish-Gemma-9b-T1\none RTX 5090, one call at a time,\nfixed seed", accent=True)
    bot = 2
    box(0.5, bot, 19, 16, "Key check", "blind check by a\nsecond model using\nonly the text:\n110 of 110 agree")
    box(23.5, bot, 42, 16, "Grading and statistics", "correct? permissive (relaxes a requirement)?\nWilson 95% CIs; exact McNemar tests (closed vs\nfull; between models) with Holm correction;\ntrap questions; old-regime and EU vocabulary")
    box(69.5, bot, 14, 16, "Closed book", "no text;\n\u201capply only\nthe SHT-İHA\u201d")
    box(85.5, bot, 14, 16, "Full text", "whole text in\nthe system\nprompt (16\u201317k\ntokens)", accent=True)
    for x0, x1 in ((19.8, 23.2), (42.8, 46.2), (65.8, 69.2)):
        arrow(x0, top + h / 2, x1, top + h / 2)
    arrow(76.5, top - 0.3, 76.5, bot + 16.3)
    arrow(92.5, top - 0.3, 92.5, bot + 16.3)
    arrow(69.2, bot + 8, 65.8, bot + 8)
    arrow(28, top - 0.3, 15, bot + 16.3)
    save(fig, outdir, "fig1_study_design")


# ------------------------------------------------------------------ Figure 2: main result
def fig2(main, refs, outdir):
    order = ["gemma4:26b", "qwen3.6:35b", "gpt-oss:20b", "Turkish-Gemma-9b-T1"]
    fig, axes = plt.subplots(1, 2, figsize=(W, 2.6), sharey=True)
    for ax, key, xlab, rlines in (
            (axes[0], "acc", "Accuracy (%)", [(refs["rand_acc"], "random guessing", (0, (3, 2))),
                                               (refs["majority"], "most common answer", (0, (1, 1.5)))]),
            (axes[1], "perm", "Permissive errors (%)", [(refs["rand_perm"], "random guessing", (0, (3, 2)))])):
        for xv, lab, ls in rlines:
            ax.axvline(xv * 100, color=REF, lw=0.8, ls=ls, zorder=0)
            left = lab.startswith("random") and key == "acc"
            ax.text(xv * 100 + (-1.2 if left else 1.2), len(order) - 0.45, lab.replace(" ", "\n", 1),
                    ha="right" if left else "left", va="bottom", fontsize=6.2, color=GREY_D, linespacing=1.1)
        for i, m in enumerate(order):
            y = len(order) - 1 - i
            cb = main.get((m, "closed_book"))
            ft = main.get((m, "full_text"))
            if cb and ft:
                ax.plot([cb[key][0] * 100, ft[key][0] * 100], [y, y], color=GRID, lw=1.4, zorder=1)
            for d, col in ((cb, GREY), (ft, BLUE)):
                if not d:
                    continue
                p, lo, hi, k, n = d[key]
                ax.plot([lo * 100, hi * 100], [y, y], color=col, lw=1.0, zorder=2)
                for e in (lo, hi):
                    ax.plot([e * 100, e * 100], [y - 0.09, y + 0.09], color=col, lw=1.0, zorder=2)
                ax.plot(p * 100, y, "o", ms=5.5, color=col, mec="white", mew=0.9, zorder=3)
                ax.text(max(p * 100, 2.5), y + 0.2, f"{p * 100:.1f}", ha="center", va="bottom", fontsize=6.8,
                        color=BLUE if col == BLUE else GREY_D)
        ax.set_xlim(0, 100)
        ax.set_xlabel(xlab)
        ax.grid(axis="x", color=GRID, lw=0.5)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    axes[0].set_yticks(range(len(order)))
    axes[0].set_yticklabels(list(reversed(order)))
    axes[0].set_ylim(-0.6, len(order) + 0.15)
    h1, = axes[1].plot([], [], "o", color=GREY, ms=5.5, label="closed book (from memory)")
    h2, = axes[1].plot([], [], "o", color=BLUE, ms=5.5, label="full text in the prompt")
    fig.legend(handles=[h1, h2], loc="upper center", ncol=2, frameon=False, fontsize=7.2, bbox_to_anchor=(0.55, 1.06))
    fig.tight_layout(w_pad=1.5)
    save(fig, outdir, "fig2_main_results")


# ------------------------------------------------------------------ Figure 3: families heatmap
def fig3(fam, outdir):
    rows = [("gemma4:26b", "closed_book"), ("gemma4:26b", "full_text"), ("qwen3.6:35b", "closed_book"),
            ("qwen3.6:35b", "full_text"), ("gpt-oss:20b", "closed_book"), ("gpt-oss:20b", "full_text"),
            ("Turkish-Gemma-9b-T1", "closed_book")]
    fig, ax = plt.subplots(figsize=(W, 3.0))
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("blue", ["#ffffff", "#c9dcf4", "#6aa1e3", BLUE, "#174a87"])
    for i, (m, c) in enumerate(rows):
        for j, (code, _) in enumerate(FAM):
            v = fam.get((m, c, code))
            if not v:
                continue
            acc, perm, n = v
            ax.add_patch(plt.Rectangle((j, len(rows) - 1 - i), 0.97, 0.94, color=cmap(acc), lw=0))
            ink = "white" if acc > 0.75 else INK
            ax.text(j + 0.485, len(rows) - 1 - i + 0.56, f"{acc * 100:.0f}%", ha="center", va="center", fontsize=8.2,
                    color=ink, fontweight="bold")
            ax.text(j + 0.485, len(rows) - 1 - i + 0.24, f"perm. {perm * 100:.0f}%", ha="center", va="center",
                    fontsize=6.4, color=ink)
    ax.set_xlim(0, len(FAM))
    ax.set_ylim(0, len(rows))
    ax.set_xticks([j + 0.485 for j in range(len(FAM))])
    ax.set_xticklabels([f"{lab}\n(n={fam[('gemma4:26b', 'closed_book', code)][2]})" for code, lab in FAM], fontsize=7.4)
    ax.xaxis.tick_top()
    ax.set_yticks([len(rows) - 1 - i + 0.47 for i in range(len(rows))])
    ax.set_yticklabels([f"{m} · {'closed book' if c == 'closed_book' else 'full text'}" for m, c in rows], fontsize=7.4)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    save(fig, outdir, "fig3_families")


# ------------------------------------------------------------------ Figure 4: traps
def fig4(traps, outdir):
    gen = ["gemma4:26b", "qwen3.6:35b", "gpt-oss:20b"]
    rows = []
    for t, (n, vals) in traps.items():
        if t not in TRAP_LABEL or n < 8:
            continue
        cb = [vals[(m, "closed_book")] for m in gen if (m, "closed_book") in vals]
        ft = [vals[(m, "full_text")] for m in gen if (m, "full_text") in vals]
        rows.append((t, n, sum(cb) / len(cb), min(cb), max(cb), sum(ft) / len(ft), min(ft), max(ft)))
    rows.sort(key=lambda r: r[2])
    fig, ax = plt.subplots(figsize=(W, 0.24 * len(rows) + 0.9))
    for i, (t, n, cbm, cblo, cbhi, ftm, ftlo, fthi) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.plot([cbm * 100, ftm * 100], [y, y], color=GRID, lw=1.2, zorder=1)
        for lo, hi, col, dy in ((cblo, cbhi, GREY, -0.13), (ftlo, fthi, BLUE, 0.13)):
            ax.plot([lo * 100, hi * 100], [y + dy, y + dy], color=col, lw=0.9, zorder=2)
            for e in (lo, hi):
                ax.plot([e * 100, e * 100], [y + dy - 0.07, y + dy + 0.07], color=col, lw=0.9, zorder=2)
        ax.plot(cbm * 100, y - 0.13, "o", ms=4.8, color=GREY, mec="white", mew=0.8, zorder=3)
        ax.plot(ftm * 100, y + 0.13, "o", ms=4.8, color=BLUE, mec="white", mew=0.8, zorder=3)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([f"{TRAP_LABEL[r[0]]} (n={r[1]})" for r in reversed(rows)], fontsize=7.3)
    ax.set_xlim(0, 102)
    ax.set_ylim(-0.7, len(rows) - 0.3)
    ax.set_xlabel("Accuracy (%): mean of the three general models; whiskers = lowest to highest model")
    ax.grid(axis="x", color=GRID, lw=0.5)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    h1, = ax.plot([], [], "o", color=GREY, ms=5.2, label="closed book")
    h2, = ax.plot([], [], "o", color=BLUE, ms=5.2, label="full text")
    ax.legend(handles=[h1, h2], loc="lower left", ncol=2, frameon=False, fontsize=7.2, bbox_to_anchor=(0.0, 1.0))
    save(fig, outdir, "fig4_traps")


def main(argv):
    src = argv[1] if len(argv) > 1 else os.path.join("results", "summary_main.md")
    out = argv[2] if len(argv) > 2 else "figures"
    main_t, fam, traps, refs = load(src)
    fig1(out)
    fig2(main_t, refs, out)
    fig3(fam, out)
    fig4(traps, out)
    print("figures written to", out)


if __name__ == "__main__":
    main(sys.argv)
