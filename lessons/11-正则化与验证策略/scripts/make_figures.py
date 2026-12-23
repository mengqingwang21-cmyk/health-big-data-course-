"""Build the course paper figures from the saved experiment CSVs."""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

LESSON = Path(__file__).resolve().parents[1]
RESULTS = LESSON / "outputs/results"
FIGURES = LESSON / "outputs/figures"
# Restrained, high-contrast palette based on the supplied figure examples.
COLORS = ("#7894C3", "#D55E00", "#83B88A")


def read_csv(filename):
    with (RESULTS / filename).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def configure_style():
    for name in ("Microsoft YaHei", "Noto Sans CJK SC", "SimHei"):
        try:
            font_manager.findfont(name, fallback_to_default=False)
        except ValueError:
            continue
        plt.rcParams["font.family"] = name
        break
    plt.rcParams.update({
        "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
        "axes.unicode_minus": False, "legend.frameon": False,
        "axes.labelcolor": "#203649", "axes.titlecolor": "#203649",
        "svg.fonttype": "path",
    })


def save(figure, stem):
    FIGURES.mkdir(parents=True, exist_ok=True)
    for extension in ("png", "svg"):
        figure.savefig(FIGURES / f"{stem}.{extension}", dpi=290, bbox_inches="tight", pad_inches=0.10)
    plt.close(figure)


def regularization_path():
    rows = read_csv("E1-path.csv")
    fig, axes = plt.subplots(2, 1, figsize=(4.7, 5.2), layout="constrained", sharex=True)
    for ax, column, title in zip(axes, ("nonzero", "validation_auc"), ("A  非零系数数目", "B  验证集 ROC-AUC")):
        for model, color, marker in zip(("L1", "L2"), COLORS, ("o", "s")):
            subset = sorted((r for r in rows if r["model"] == model), key=lambda r: float(r["C"]))
            ax.plot([float(r["C"]) for r in subset], [float(r[column]) for r in subset],
                    color=color, marker=marker, markersize=4, label=model)
        ax.set(xscale="log", title=title)
        ax.grid(axis="y", alpha=0.2)
    axes[0].set(ylim=(-1, 32), yticks=[0, 10, 20, 30])
    axes[1].set(ylim=(0.47, 1.02), yticks=[0.5, 0.65, 0.8, 0.95, 1.0])
    axes[0].tick_params(labelbottom=False)
    axes[1].set_xlabel("C（对数轴）")
    axes[0].legend(loc="lower right")
    axes[1].legend(loc="lower right")
    save(fig, "figure-1-regularization")


def cv_curve():
    rows = read_csv("E2-cv-grid.csv")
    fig, ax = plt.subplots(figsize=(7.6, 2.25), layout="constrained")
    for model, color, marker in zip(("L1", "L2", "Elastic Net"), COLORS, ("o", "s", "^")):
        subset = sorted((r for r in rows if r["model"] == model), key=lambda r: float(r["C"]))
        ax.errorbar([float(r["C"]) for r in subset], [float(r["mean_auc"]) for r in subset],
                    yerr=[float(r["sd_auc"]) for r in subset], color=color, marker=marker,
                    markersize=4, capsize=3, linewidth=1.25, label=model)
    selected = next(r for r in rows if r["selected"] == "1")
    ax.scatter(float(selected["C"]), float(selected["mean_auc"]), s=95,
               facecolors="none", edgecolors="#1D2730", zorder=6)
    ax.set(xscale="log", xlabel="C（对数轴）", ylabel="五折平均 ROC-AUC")
    ax.grid(axis="y", alpha=0.2)
    ax.legend(loc="lower right", ncol=3)
    save(fig, "figure-2-cv-grid")


def nested_flow():
    fig, ax = plt.subplots(figsize=(8, 2.38))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")

    def cell(x, y, label, shade="#EAF3F7"):
        ax.text(x, y, label, ha="center", va="center", fontsize=10,
                bbox=dict(boxstyle="round,pad=.40", facecolor=shade, edgecolor="#A6BDCA"), zorder=3)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", lw=1.15, color="#426475"))

    cell(.5, .91, "开发集 455 条｜划出一个外层留出折")
    cell(.16, .59, "外层训练｜364 条")
    cell(.82, .59, "外层留出｜91 条", "#F8EFE4")
    cell(.16, .18, "内层四折选参数\n折内拟合标准化与模型")
    cell(.51, .18, "按选定参数在 364 条上\n重拟合标准化与模型")
    cell(.82, .18, "预测 91 条并计算\n外层 ROC-AUC", "#F8EFE4")
    for span in ((.44,.82,.20,.68),(.56,.82,.77,.68),(.16,.51,.16,.30),
                 (.30,.18,.37,.18),(.66,.18,.71,.18),(.82,.51,.82,.30)):
        arrow(*span)
    save(fig, "figure-3-nested-flow")


def calibration():
    rows = read_csv("E3-calibration.csv")
    fig, axes = plt.subplots(1, 3, figsize=(8.8, 2.9), sharex=True, sharey=True, layout="constrained")
    models = ("Nearly unregularized", "L2 C=1", "L2 C=0.01")
    names = ("近似无惩罚", "L2：C=1", "L2：C=0.01")
    for ax, model, title, color in zip(axes, models, names, COLORS):
        subset = [r for r in rows if r["model"] == model and int(r["n"])]
        x = [float(r["mean_probability"]) for r in subset]
        y = [float(r["observed_fraction"]) for r in subset]
        ax.plot([0, 1], [0, 1], linestyle="--", color="#82909C", linewidth=1)
        ax.plot(x, y, color=color, marker="o", markersize=4, linewidth=1.35)
        for mean, observed, row in zip(x, y, subset):
            offset = (-4 if mean > .66 else 4, -12 if observed > .85 else 6)
            if model == "L2 C=1" and .45 <= mean <= .7:
                offset = (8, 13 if mean < .6 else -17)
            ax.annotate(f'n={row["n"]}', (mean, observed), xytext=offset,
                        textcoords="offset points", fontsize=8,
                        ha="right" if mean > .66 else "left", color="#192D3C")
        ax.set(xlim=(-.035, 1.04), ylim=(-.035, 1.055), title=title,
               xlabel="平均预测概率", xticks=[0, .25, .5, .75, 1],
               yticks=[0, .25, .5, .75, 1])
        ax.tick_params(labelsize=8)
        ax.set_aspect("equal", adjustable="box")
        ax.grid(alpha=.17)
    axes[0].set_ylabel("观察恶性比例")
    save(fig, "figure-4-calibration")


def main():
    configure_style()
    regularization_path()
    cv_curve()
    nested_flow()
    calibration()


if __name__ == "__main__":
    main()
