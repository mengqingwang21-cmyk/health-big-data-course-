import numpy as np, matplotlib as mpl

mpl.use("Agg")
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
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from scipy.stats import gaussian_kde
from pathlib import Path

mpl.rcParams.update(
    {
        "font.family": [
            "Arial" if "Arial" in font_manager.get_font_names() else "DejaVu Sans",
            cjk,
        ],
        "font.size": 8.4,
        "pdf.fonttype": 42,
        "axes.linewidth": 0.65,
        "xtick.major.size": 2.7,
        "ytick.major.size": 2.7,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelpad": 3,
        "text.color": "#171b24",
    }
)
data = np.load("data/train.npz")
y = data["y"].astype(int)
g = data["g"]
pred = np.array(
    [np.load("results/" + x + "_oof.npz")["pred"].astype(int) for x in ["BR", "CC"]]
)
import json

pal = json.loads(Path("configs/palette.json").read_text("utf8"))
blue, red = pal["BR"], pal["CC"]
cmap = LinearSegmentedColormap.from_list("F1", pal["F1"])
diff = LinearSegmentedColormap.from_list("diff", pal["delta"])


def save(f, k):
    for ext in ["png", "pdf"]:
        f.savefig("paper/" + k + "_7.0." + ext, dpi=600, facecolor="white")
    plt.close(f)


names = "细胞质 细胞核 细胞外 细胞膜 线粒体 质体 内质网 溶酶体/液泡 高尔基体 过氧化物酶体".split()
n = y.sum(0)
idx = np.argsort(-n)
tp = (pred * y).sum(1)
pr = 100 * tp / pred.sum(1)
rec = 100 * tp / n
f1 = 200 * tp / (pred.sum(1) + n)
f = plt.figure(figsize=(7.15, 3.43))
ax = f.add_axes([0.218, 0.105, 0.445, 0.77])
h = f.add_axes([0.701, 0.105, 0.284, 0.77])
z = np.arange(10)
for j, c in enumerate([blue, red]):
    at = z + (j - 0.5) * 0.355
    ax.barh(
        at, -pr[j, idx], height=0.304, color=pal["bars"][j], edgecolor=c, linewidth=0.4
    )
    ax.barh(
        at, rec[j, idx], height=0.304, color=pal["bars"][j], edgecolor=c, linewidth=0.4
    )
ax.set(
    xlim=(-100, 100),
    ylim=(9.5, -0.5),
    yticks=[],
    xticks=np.arange(-100, 101, 50),
    xticklabels=["100", "50", "0", "50", "100"],
)
ax.spines["left"].set_visible(False)
for x in [-100, -50, 0, 50, 100]:
    ax.axvline(
        x, c="#626b76" if x == 0 else "#d1d8df", lw=0.68 if not x else 0.4, zorder=0
    )
for i, j in enumerate(idx):
    ax.text(-193, i, names[j], ha="left", va="center")
    ax.text(-109, i, f"{n[j]:,}", ha="right", va="center", fontsize=8)
for x, s in [(-193, "定位标签"), (-109, "n"), (-50, "精确率 (%)"), (50, "召回率 (%)")]:
    ax.text(
        x,
        -0.94,
        s,
        ha="left" if x == -193 else "right" if x == -109 else "center",
        va="center",
        fontstyle="italic" if s == "n" else "normal",
    )
h.set(xlim=(0, 3.16), ylim=(9.5, -0.5))
h.axis("off")
for j, x in enumerate([0, 1, 2.16]):
    h.text(
        x + 0.5,
        -0.94,
        ["BR", "CC", "ΔF1"][j],
        ha="center",
        va="center",
        weight="bold",
        color=[blue, red, "#202831"][j],
    )
    for i, k in enumerate(idx):
        v = f1[j, k] if j < 2 else f1[1, k] - f1[0, k]
        color = cmap(v / 100) if j < 2 else diff(0.5 + v / 10)
        h.add_patch(
            Rectangle((x, i - 0.5), 1, 1, facecolor=color, edgecolor="white", lw=0.85)
        )
        h.text(
            x + 0.5,
            i,
            f"{v:.2f}" if j < 2 else f"{v:+.2f}".replace("-", "−"),
            ha="center",
            va="center",
            color="white"
            if (j < 2 and v > 58) or (j == 2 and abs(v) > 3.7)
            else "#111821",
        )
f.text(0.007, 0.945, "a", fontsize=12, weight="bold")
f.text(0.68, 0.945, "b", fontsize=12, weight="bold")
f.text(0.846, 0.95, "F1 (%) 与差值（百分点）", ha="center")
for i, (c, s) in enumerate([(blue, "BR"), (red, "CC")]):
    x = 0.35 + i * 0.108
    f.add_artist(
        Rectangle(
            (x, 0.95), 0.028, 0.023, transform=f.transFigure, color=pal["bars"][i], lw=0
        )
    )
    f.text(x + 0.036, 0.961, s, va="center")
f.text(0.844, 0.035, "ΔF1 = CC − BR", ha="center")
save(f, "Fig2")
em = (pred == y).all(2).astype(int)
rng = np.random.default_rng(42)
f = plt.figure(figsize=(7.15, 2.99))
a = f.add_axes([0.09, 0.206, 0.456, 0.641])
b = f.add_axes([0.648, 0.206, 0.334, 0.641])
groups = [y.sum(1) == 1, y.sum(1) > 1, y[:, :2].sum(1) == 2]
labs = ["单定位", "多定位", "细胞核与细胞质"]
for ax, lim, ticks, title in [
    (a, (15, 64), [20, 30, 40, 50], "完全匹配率 (%)"),
    (b, (-9, 8), [-8, -4, 0, 4, 8], "差值（百分点）"),
]:
    ax.set(xlim=(-0.5, 2.5), ylim=lim, yticks=ticks, ylabel=title)
    ax.tick_params(pad=2)
    ax.set_xticks(range(3), labs)
    ax.tick_params(axis="x", length=0, pad=6, labelsize=7.6)
b.axhline(0, lw=0.8, c="#444b55", ls=(0, (3, 2)))
for i, m in enumerate(groups):
    rates = em[:, m].mean(1) * 100
    folds = np.array([em[:, m & (g == j)].mean(1) * 100 for j in range(5)])
    print(i, m.sum(), rates, folds.min(), folds.max())
    xx = [i - 0.21, i + 0.21]
    for j, row in enumerate(folds):
        a.plot(xx, row, c="#969fa9", lw=0.78, zorder=1)
    for j, c in enumerate([blue, red]):
        a.scatter(
            [xx[j]] * 5,
            folds[:, j],
            s=16,
            c="white",
            edgecolors=c,
            linewidth=0.92,
            zorder=2,
        )
        a.scatter(xx[j], rates[j], marker="D", s=23, color=c, zorder=3)
        a.text(
            xx[j],
            61,
            f"{rates[j]:.2f}",
            va="center",
            ha="center",
            color=c,
            weight="bold",
            fontsize=8,
        )
    a.text(
        i, 9.0, f"n = {m.sum():,}", ha="center", va="top", fontsize=7.6, color="#454d54"
    )
    dif = em[1, m] - em[0, m]
    freq = np.bincount(dif + 1, minlength=3)
    sims = rng.multinomial(m.sum(), freq / m.sum(), size=10000)
    dist = 100 * (sims[:, 2] - sims[:, 0]) / m.sum()
    low, high = np.percentile(dist, [2.5, 97.5])
    delta = 100 * dif.mean()
    print(delta, low, high)
    yy = np.linspace(dist.min(), dist.max(), 220)
    dens = gaussian_kde(dist)(yy)
    b.fill_betweenx(
        yy,
        i,
        i + 0.35 * dens / dens.max(),
        facecolor=pal["density"],
        edgecolor=pal["edge"],
        linewidth=0.65,
    )
    b.plot([i - 0.063] * 2, [low, high], color="#192733", lw=1.3)
    b.scatter(i - 0.063, delta, s=21, c="#192733", zorder=4)
    b.text(
        i,
        6.45 if delta > 0 else -7.58,
        f"{delta:+.2f}".replace("-", "−"),
        weight="bold",
        ha="center",
        va="center",
    )
f.text(0.006, 0.924, "a", fontsize=12, weight="bold")
f.text(0.57, 0.924, "b", fontsize=12, weight="bold")
for j, (c, label) in enumerate([(blue, "BR"), (red, "CC")]):
    a.scatter(
        [0.118 + j * 0.08],
        [0.938],
        s=25,
        transform=f.transFigure,
        clip_on=False,
        c=c,
        marker="s",
    )
    f.text(0.132 + j * 0.08, 0.938, label, va="center")
for j, (mark, label) in enumerate([("o", "单折"), ("D", "五折合并")]):
    a.scatter(
        [0.283 + j * 0.1],
        [0.938],
        s=18,
        transform=f.transFigure,
        clip_on=False,
        facecolors="white" if not j else "#333333",
        edgecolors="#333333",
        marker=mark,
    )
    f.text(0.297 + j * 0.1, 0.938, label, va="center")
f.text(0.8, 0.938, "CC − BR 及配对 Bootstrap 95% 区间", ha="center", va="center")
save(f, "Fig3")
