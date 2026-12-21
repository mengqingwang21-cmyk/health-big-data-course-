import numpy as np, csv, datetime, joblib, json
from pathlib import Path
from sklearn.linear_model import LogisticRegression
from sklearn.multioutput import ClassifierChain
from sklearn.multiclass import OneVsRestClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, precision_recall_curve
from sklearn.preprocessing import normalize


def log(*a):
    print(datetime.datetime.now().isoformat(timespec="seconds"), *a, flush=True)


def load(k):
    d = dict(np.load("data/" + k + ".npz"))
    d["x"] = np.vstack(
        [np.load(p) for p in sorted(Path("embeddings").glob(k + "_*.npy"))]
    )
    assert len(d["x"]) == len(d["y"])
    return d


class MLKNN:
    def neighbors(self, x, selfmatch=False):
        out = []
        for j in range(0, len(x), 256):
            sim = x[j : j + 256] @ self.x.T
            if selfmatch:
                sim[np.arange(len(sim)), j + np.arange(len(sim))] = -np.inf
            out.append(
                self.y[np.argpartition(-sim, self.k, axis=1)[:, : self.k]]
                .sum(1)
                .astype(int)
            )
        return np.vstack(out)

    def fit(self, x, y):
        self.x, self.y, self.k = normalize(x), y, 10
        c = self.neighbors(self.x, True)

        def joint(mask):
            n = mask.sum(0)
            hist = np.array([((c == i) * mask).sum(0) for i in range(self.k + 1)])
            return (n + 1) / (len(y) + 2) * (1 + hist) / (n + self.k + 1)

        a, b = joint(y), joint(1 - y)
        self.table = a / (a + b)
        return self

    def predict_proba(self, x):
        return self.table[self.neighbors(normalize(x)), np.arange(self.y.shape[1])]


def fit(name, x, y):
    lr = LogisticRegression(C=1, solver="liblinear", max_iter=500, random_state=42)
    if name == "CC":
        return [
            ClassifierChain(lr, order="random", random_state=i).fit(x, y)
            for i in (42, 43, 44)
        ]
    if name == "MLKNN":
        return [MLKNN().fit(x, y)]
    if name == "RF":
        return [
            RandomForestClassifier(
                n_estimators=100,
                max_depth=16,
                min_samples_leaf=3,
                n_jobs=2,
                random_state=42,
            ).fit(x, y)
        ]
    return [OneVsRestClassifier(lr).fit(x, y)]


def prob(models, x):
    if isinstance(models[0], RandomForestClassifier):
        return np.array([p[:, 1] for p in models[0].predict_proba(x)]).T
    return np.mean([m.predict_proba(x) for m in models], axis=0)


def thresholds(y, p):
    t = []
    for a, b in zip(y.T, p.T):
        pr, re, th = precision_recall_curve(a, b)
        t.append(th[np.argmax((2 * pr * re / (pr + re + 1e-12))[:-1])])
    return np.array(t)


def score(y, p):
    multi = y.sum(1) > 1

    def f(av):
        return f1_score(y, p, average=av, zero_division=0)

    return [
        len(y),
        f("micro"),
        f("macro"),
        (y != p).mean(),
        (y == p).all(1).mean(),
        (p[multi] * y[multi]).sum() / y[multi].sum(),
        (p[multi] * (1 - y[multi])).sum() / multi.sum(),
        (p.sum(1) == 0).mean(),
    ]


def main():
    d, h = load("train"), load("hpa")
    y, g = d["y"], d["g"]
    assert set(g) == set(range(5))
    assert all(
        len(set(d["sha"][g == i]) & set(d["sha"][g != i])) == 0 for i in range(5)
    )
    ok = ~np.isin(h["sha"], d["sha"])
    cols = [list(d["keys"]).index(l) for l in h["keys"]]
    log("HPA overlaps excluded", sum(~ok))
    np.savetxt(
        "results/cooccurrence.csv",
        y.T @ y,
        fmt="%d",
        delimiter=",",
        header=",".join(d["keys"]),
        comments="",
    )
    with open("results/metrics.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            "model,set,n,micro_f1,macro_f1,hamming_loss,exact_match,multi_recall,multi_extra_per_sample,empty_rate".split(
                ","
            )
        )
        for name in ["AAC", "BR", "CC", "RF", "MLKNN"]:
            key = "aac" if name == "AAC" else "x"
            x = d[key]
            pred = np.zeros_like(y)
            probs = np.zeros_like(y)
            cuts = []
            for i in range(5):
                log(name, "fold", i)
                test = g == i
                val = g == ((i + 1) % 5)
                tr = ~(test | val)
                models = fit(name, x[tr], y[tr])
                t = thresholds(y[val], prob(models, x[val]))
                cuts.append(t)
                probs[test] = prob(models, x[test])
                pred[test] = probs[test] >= t
                w.writerow([name, i] + score(y[test], pred[test]))
                f.flush()
            log(name, "OOF", score(y, pred))
            w.writerow([name, "OOF"] + score(y, pred))
            np.savez("results/" + name + "_oof.npz", pred=pred, probs=probs, cuts=cuts)
            f.flush()
        # Fixed primary model for independent evaluation, chosen before looking at test metrics.
        t = np.median(np.load("results/CC_oof.npz")["cuts"], axis=0)
        final = fit("CC", d["x"], y)
        joblib.dump((final, t, d["keys"]), "models/CC.joblib")
        hp = prob(final, h["x"][ok])[:, cols]
        yp = hp >= t[cols]
        np.savez("results/HPA.npz", ids=h["ids"][ok], pred=yp, probs=hp, keys=h["keys"])
        w.writerow(["CC", "HPA"] + score(h["y"][ok], yp))
        log("HPA", score(h["y"][ok], yp))
    rng = np.random.default_rng(42)
    a, b = [np.load("results/" + n + "_oof.npz")["pred"] for n in ("BR", "CC")]

    def parts(p):
        return np.stack([(p * y).sum(1) * 2, (p + y).sum(1)], 1)

    v = np.column_stack([parts(a), parts(b)])
    delta = []
    for i in range(1000):
        n, m, r, s = v[rng.integers(len(v), size=len(v))].sum(0)
        delta.append(r / s - n / m)
    ci = np.percentile(delta, [2.5, 97.5]).tolist()
    Path("results/bootstrap.json").write_text(
        json.dumps(dict(CC_minus_BR_micro_F1_95pct=ci))
    )
    log("finished", ci)


if __name__ == "__main__":
    main()
