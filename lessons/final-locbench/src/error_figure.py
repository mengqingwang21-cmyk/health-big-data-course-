import numpy as np, matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

cjk = next(
    (
        f
        for f in [
            "Microsoft YaHei",
            "Noto Sans CJK SC",
            "Noto Sans CJK JP",
            "PingFang SC",
            "SimHei",
        ]
        if f in font_manager.get_font_names()
    ),
    None,
)
if cjk is None:
    raise RuntimeError("Install a CJK font (e.g. fonts-noto-cjk).")
plt.rcParams.update(
    {
        "font.family": cjk,
        "font.size": 11,
        **{"axes.spines." + s: False for s in ["top", "bottom", "left", "right"]},
    }
)
y = np.load("data/train.npz")["y"]
m = y.sum(1) > 1
a, b = [np.load("results/" + n + "_oof.npz")["pred"] for n in ("BR", "CC")]
fn = ((a - b) * y)[m].sum(0)
fp = ((b - a) * (1 - y))[m].sum(0)
print("Net changes in FN and FP", fn.sum(), fp.sum())
ix = np.argsort(-fn)
names = np.array("细胞质 细胞核 细胞外 细胞膜 线粒体 质体 内质网 溶酶体/液泡 高尔基体 过氧化物酶体".split())
fig, axs = plt.subplots(1, 2, figsize=(8.6, 4.2), sharey=True)
for j, (ax, vals, c, title, lim) in enumerate(
    zip(
        axs,
        [fn, fp],
        ["#B95224", "#166E78"],
        ["A   漏判数变化", "B   误报数变化"],
        [(-26, 222), (-74, 65)],
    )
):
    ax.set_xlim(lim)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#e2e7ea")
    ax.axvline(0, color="#56606b", lw=1)
    ax.barh(range(10), vals[ix], height=0.48, color=c)
    ax.set_title(title, loc="left", fontsize=12)
    ax.tick_params(length=0, pad=5)
    for i, v in enumerate(vals[ix]):
        ax.text(
            v + (1 if v >= 0 else -1) * (3 if j == 0 else 2),
            i,
            f"{v:+.0f}" if v else "0",
            ha="right" if v < 0 else "left",
            va="center",
            fontsize=10,
        )
axs[0].set_yticks(range(10), names[ix])
axs[0].invert_yaxis()
fig.tight_layout()
fig.savefig("paper/error_delta.png", dpi=360)

