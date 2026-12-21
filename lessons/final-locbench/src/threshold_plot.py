"""Figure 5. Run from locbench after evaluate."""
import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager
import matplotlib.pyplot as plt
import numpy as np

font = next(
    f
    for f in [
        "Microsoft YaHei",
        "Noto Sans CJK SC",
        "Noto Sans CJK JP",
        "PingFang SC",
        "SimHei",
    ]
    if f in font_manager.get_font_names()
)
plt.rcParams.update(
    {
        "font.family": font,
        "font.size": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.linewidth": 0.7,
        "pdf.fonttype": 42,
    }
)
with open("results/thresholds.csv") as file:
    rows = [r for r in csv.DictReader(file) if r["set"] == "OOF"]
fig, axs = plt.subplots(2, 2, figsize=(7.3, 4.35), sharex="col", sharey="row")
fig.subplots_adjust(
    left=0.107, right=0.975, bottom=0.135, top=0.84, hspace=0.17, wspace=0.14
)
for j, mode in enumerate(["shift", "fixed"]):
    for k, model in enumerate(["BR", "CC"]):
        t = [r for r in rows if r["model"] == model and r["mode"] == mode]
        x = [float(r["value"]) for r in t]
        for i, key in enumerate(["multi_recall", "multi_extra_per_sample"]):
            ax = axs[i, j]
            vals = [float(r[key]) * (100 if i == 0 else 1) for r in t]
            ax.plot(
                x,
                vals,
                label=model,
                color=["#73568F", "#32785F"][k],
                marker=["o", "s"][k],
                ms=4,
                mfc="white" if k == 0 else "#32785F",
                lw=1.45,
            )
            ax.set_xticks(x)
            ax.set_axisbelow(True)
            ax.grid(axis="y", c="#dfe3ec", lw=0.55)
            ax.tick_params(length=2.5)
            if k == 0:
                ax.axvline([0, 0.5][j], ls="--", c="#939ba7", lw=0.9, zorder=0)
    axs[0, j].set_title(["a   逐标签校准阈值偏移", "b   统一固定阈值"][j], loc="left", fontsize=10)
    axs[1, j].set_xlabel(["阈值偏移量", "固定阈值"][j])
axs[0, 0].set_ylabel("多定位召回率 (%)")
axs[1, 0].set_ylabel("每条多定位样本误报数")
axs[0, 0].set_ylim(0, 90)
axs[1, 0].set_ylim(0, 1.45)
fig.legend(
    *axs[0, 0].get_legend_handles_labels(), loc="upper center", frameon=False, ncol=2
)
for ext in ["png", "pdf"]:
    fig.savefig("paper/thresholds." + ext, dpi=450)
