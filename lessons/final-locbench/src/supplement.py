"""Draw supplementary comparisons from CSV summaries only."""
import csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def rows(name):
    with open(f"results/{name}.csv") as f:
        return [r for r in csv.DictReader(f) if r.get("set", "OOF") == "OOF"]


plt.rcParams.update(
    {
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.7,
        "font.size": 9,
        "pdf.fonttype": 42,
    }
)
fig, axes = plt.subplots(1, 3, figsize=(11.6, 3.45), layout="constrained")
a, b, c = axes
colors = ["#73568F", "#32785F"]
for ax, title in zip(
    axes,
    [
        "a   HPA  /  independent test",
        "b   Number of classifier chains",
        "c   Decision threshold shift",
    ],
):
    ax.set_title(title, loc="left", pad=11, weight="bold", fontsize=10)
    ax.set_axisbelow(True)
    ax.grid(axis="y", lw=0.5, c="#DFE4EA")
    ax.tick_params(length=3)
for j, r in enumerate(rows("external")):
    vals = [100 * float(r[k]) for k in ("micro_f1", "exact_match", "multi_recall")]
    a.bar_label(
        a.bar(
            np.arange(3) + 0.18 * (2 * j - 1),
            vals,
            0.34,
            color=colors[j],
            label=r["model"],
        ),
        fmt="%.1f",
        padding=2,
        fontsize=8,
    )
a.set_xticks(range(3), ["Micro F1", "Exact match", "Multi-label\nrecall"])
a.set_ylim(0, 70)
a.set_ylabel("Score (%)")
a.legend(ncol=2, frameon=False, loc="upper center")
for k, label, m, col in [
    ("micro_f1", "Micro F1", "o", "#385779"),
    ("multi_recall", "Multi-label recall", "s", "#32785F"),
    ("macro_f1", "Macro F1", "^", "#73568F"),
]:
    t = rows("chains")
    b.plot(
        [int(r["chains"]) for r in t],
        [100 * float(r[k]) for r in t],
        marker=m,
        c=col,
        label=label,
        ms=5,
    )
b.set_xticks([1, 3, 5, 10])
b.set_xlabel("Chains")
b.set_ylabel("Out-of-fold score (%)")
b.set_ylim(54, 72)
b.legend(
    frameon=False,
    fontsize=8,
    ncol=2,
    loc="upper left",
    columnspacing=0.6,
    handlelength=1.4,
)
for j, model in enumerate(["BR", "CC"]):
    t = [r for r in rows("thresholds") if r["mode"] == "shift" and r["model"] == model]
    x = [float(r["multi_extra_per_sample"]) for r in t]
    y = [100 * float(r["multi_recall"]) for r in t]
    c.plot(x, y, c=colors[j], marker=["o", "s"][j], ms=4, label=model)
    c.scatter(x[2], y[2], s=80, facecolors="none", edgecolors=colors[j])
c.set_xlabel("False positives per multi-label protein")
c.set_ylabel("Multi-label recall (%)")
c.legend(frameon=False, loc="upper left")
c.text(
    0.97,
    0.06,
    "Rings: calibrated thresholds",
    transform=c.transAxes,
    ha="right",
    fontsize=8,
)
for ext in ("png", "pdf"):
    fig.savefig("paper/supplement." + ext, dpi=350)
