"""Check prediction alignment, folds, matrices and reference metrics without refitting."""
import csv
import hashlib
from pathlib import Path
import numpy as np


def read(name, root="results"):
    with open(f"{root}/{name}.csv", newline="") as f:
        return list(csv.DictReader(f))


def check_row(row, y, p):
    a = y.astype(int)
    b = p.astype(int)
    m = a.sum(1) > 1
    t = (a * b).sum(0)
    n = (a + b).sum(0)
    vals = dict(
        n=len(y),
        micro_f1=2 * t.sum() / n.sum(),
        macro_f1=(2 * t / n).mean(),
        exact_match=(a == b).all(1).mean(),
        hamming_loss=(a != b).mean(),
        multi_recall=(a[m] * b[m]).sum() / a[m].sum(),
        multi_extra_per_sample=((1 - a[m]) * b[m]).sum() / m.sum(),
        empty_rate=(b.sum(1) == 0).mean(),
        multi_n=m.sum(),
        multi_tp=(a[m] * b[m]).sum(),
        multi_fp=((1 - a[m]) * b[m]).sum(),
        multi_fn=(a[m] * (1 - b[m])).sum(),
        multi_exact=(a[m] == b[m]).all(1).mean(),
    )
    for key, v in vals.items():
        if key in row:
            np.testing.assert_allclose(float(row[key]), v, atol=1e-6, err_msg=key)


def main():
    train, hpa = [dict(np.load("data/" + k + ".npz")) for k in ["train", "hpa"]]
    for k, d, n in [("train", train, 28303), ("hpa", hpa, 1717)]:
        with open("data/" + k + ".csv", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        np.testing.assert_equal(len(rows), n)
        seq = [r.get("Sequence", r.get("fasta", "")).strip().upper() for r in rows]
        np.testing.assert_array_equal(
            [hashlib.sha256(s.encode()).hexdigest() for s in seq], d["sha"]
        )
        np.testing.assert_array_equal(
            [[float(r[key]) for key in d["keys"]] for r in rows], d["y"]
        )
        np.testing.assert_array_equal(
            [int(r.get("Partition", -1)) for r in rows], d["g"]
        )
        np.testing.assert_equal(len(set(seq)), n)
        for i in range(0, n, 1000):
            x = np.load(f"embeddings/{k}_{i:05}.npy")
            np.testing.assert_equal(x.shape, (min(1000, n - i), 480))
            np.testing.assert_equal(
                bool(np.isfinite(x).all() and (np.linalg.norm(x, axis=1) > 0).all()),
                True,
            )
    np.testing.assert_equal(len(set(train["sha"]) & set(hpa["sha"])), 0)
    g = train["g"]
    np.testing.assert_array_equal(np.bincount(g), [5963, 5451, 5731, 5696, 5462])
    for table, count in [
        ("metrics", 31),
        ("external", 2),
        ("chains", 24),
        ("thresholds", 168),
    ]:
        rows = read(table)
        np.testing.assert_equal(len(rows), count)
        cache = {}
        for r in rows:
            if table == "external" or r.get("set") == "HPA":
                key = "HPA_BR" if r["model"] == "BR" else "HPA"
                f = np.load("results/" + key + ".npz")
                np.testing.assert_array_equal(f["ids"], hpa["ids"])
                np.testing.assert_array_equal(f["keys"], hpa["keys"])
                check_row(r, hpa["y"], f["pred"])
                continue
            key = "chains_" + r["chains"] if table == "chains" else r["model"] + "_oof"
            if key not in cache:
                f = cache[key] = dict(np.load("results/" + key + ".npz"))
                np.testing.assert_equal(f["probs"].shape, (28303, 10))
                np.testing.assert_equal(bool(np.isfinite(f["probs"]).all()), True)
                np.testing.assert_array_equal(f["pred"], f["probs"] >= f["cuts"][g])
            f = cache[key]
            p = f["pred"]
            if table == "thresholds":
                v = float(r["value"])
                p = f["probs"] >= (
                    v if r["mode"] == "fixed" else np.clip(f["cuts"][g] + v, 0, 1)
                )
            m = g == int(r["set"]) if r["set"] != "OOF" else slice(None)
            check_row(r, train["y"][m], p[m])
        print(table, count, "rows OK")
        if Path("reference/" + table + ".csv").exists():
            ref = read(table, "reference")
            np.testing.assert_equal(len(ref), len(rows))
            diffs = []
            for a, b in zip(ref, rows):
                for key in a:
                    if key in ("set", "model", "mode", "value", "chains"):
                        np.testing.assert_equal(a[key], b[key])
                    if key in ("micro_f1", "macro_f1", "multi_recall", "exact_match"):
                        diffs.append(abs(float(a[key]) - float(b[key])))
            print("max absolute difference vs reference", max(diffs))
    np.testing.assert_array_equal(
        np.load("results/chains_3.npz")["pred"], np.load("results/CC_oof.npz")["pred"]
    )
    print("Data, embeddings and predictions verified.")


if __name__ == "__main__":
    main()
