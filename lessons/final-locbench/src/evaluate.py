"""Post-hoc external comparison, nested chain ablation and decision threshold sensitivity."""
import argparse
import csv
from pathlib import Path
import numpy as np
from classify import score, thresholds

OUT = Path("results")
METRICS = "n micro_f1 macro_f1 hamming_loss exact_match multi_recall multi_extra_per_sample empty_rate multi_n multi_tp multi_fp multi_fn multi_exact".split()


def save(name, fields, rows):
    with (OUT / name).open("w", encoding="utf8", newline="") as f:
        w = csv.writer(f)
        w.writerow(fields)
        w.writerows(rows)


def measure(y, p):
    y = y.astype(int)
    p = p.astype(int)
    m = y.sum(axis=1) > 1
    t = y[m]
    q = p[m]
    return score(y, p) + [
        len(t),
        (t * q).sum(),
        ((1 - t) * q).sum(),
        (t * (1 - q)).sum(),
        (t == q).all(1).mean(),
    ]


def external(d):
    h = np.load("data/hpa.npz")
    keep = ~np.isin(h["sha"], d["sha"])
    y = h["y"][keep]
    rows = []
    details = []
    for model, path in [("BR", "HPA_BR"), ("CC", "HPA")]:
        with np.load(OUT / (path + ".npz")) as f:
            np.testing.assert_array_equal(f["ids"], h["ids"][keep])
            np.testing.assert_array_equal(f["keys"], h["keys"])
            p = f["pred"].astype(int)
            cols = [list(d["keys"]).index(label) for label in h["keys"]]
            cut = np.median(np.load(OUT / (model + "_oof.npz"))["cuts"], axis=0)[cols]
            np.testing.assert_array_equal(p, f["probs"] >= cut)
        rows.append([model] + measure(y, p))
        for j, k in enumerate(h["keys"]):
            tp = int((y[:, j] * p[:, j]).sum())
            pos = int(y[:, j].sum())
            n = int(p[:, j].sum())
            details.append(
                [
                    model,
                    k,
                    cut[j],
                    pos,
                    n,
                    tp,
                    n - tp,
                    pos - tp,
                    2 * tp / (pos + n) if pos + n else 0,
                ]
            )
    save("external.csv", ["model"] + METRICS, rows)
    save(
        "external_labels.csv",
        "model label threshold support predicted tp fp fn f1".split(),
        details,
    )


def stratified(y, g, p):
    for i in range(5):
        yield [str(i)] + measure(y[g == i], p[g == i])
    yield ["OOF"] + measure(y, p)


def sensitivity(d):
    y, g = d["y"], d["g"]
    rows = []
    for name in ["BR", "CC"]:
        with np.load(OUT / (name + "_oof.npz")) as f:
            scores = f["probs"]
            base = f["cuts"][g]
            np.testing.assert_array_equal(f["pred"], scores >= base)
        options = [
            ("shift", v, np.clip(base + v, 0, 1)) for v in (-0.10, -0.05, 0, 0.05, 0.10)
        ]
        options.extend(("fixed", i / 10, i / 10) for i in range(1, 10))
        for mode, value, cut in options:
            p = scores >= cut
            rows.extend([[name, mode, value] + r for r in stratified(y, g, p)])
    save("thresholds.csv", ["model", "mode", "value", "set"] + METRICS, rows)


def ablate(d):
    y, g = d["y"], d["g"]
    sizes = (1, 3, 5, 10)
    cuts = {k: [] for k in sizes}
    scores = {k: np.zeros_like(y) for k in sizes}
    orders = []
    for i in range(5):
        val = g == (i + 1) % 5
        test = g == i
        a, b = [], []
        for size in range(1, 11):
            seed = 41 + size
            with np.load(f"cache/chains/{i}_{seed}.npz") as f:
                order = f["order"]
                np.testing.assert_array_equal(
                    order, np.random.RandomState(seed).permutation(y.shape[1])
                )
                if i == 0:
                    orders.append([seed] + list(d["keys"][order]))
                a.append(f["val"])
                b.append(f["test"])
            if size in sizes:
                cuts[size].append(thresholds(y[val], np.mean(a, axis=0)))
                scores[size][test] = np.mean(b, axis=0)
    rows = []
    for k in sizes:
        t = np.array(cuts[k])
        p = scores[k] >= t[g]
        if k == 3:
            with np.load(OUT / "CC_oof.npz") as original:
                np.testing.assert_allclose(scores[k], original["probs"], atol=1e-6)
                np.testing.assert_array_equal(p, original["pred"])
        np.savez_compressed(OUT / f"chains_{k}.npz", cuts=t, probs=scores[k], pred=p)
        rows.extend([[k] + r for r in stratified(y, g, p)])
    save(
        "chain_orders.csv",
        ["seed"] + [f"step_{j+1}" for j in range(y.shape[1])],
        orders,
    )
    save("chains.csv", ["chains", "set"] + METRICS, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-chains", action="store_true")
    args = parser.parse_args()
    with np.load("data/train.npz") as d:
        external(d)
        sensitivity(d)
        if not args.skip_chains:
            ablate(d)
    print("Evaluation completed")
