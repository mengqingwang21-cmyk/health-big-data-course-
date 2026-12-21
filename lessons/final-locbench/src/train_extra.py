"""Fit BR on all development data and cache individual validation/test chain scores."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import argparse
import numpy as np
from classify import load, fit, prob, ClassifierChain, LogisticRegression, log, joblib


def atomic(path, **arrays):
    tmp = path.with_suffix(".tmp")
    with tmp.open("wb") as f:
        np.savez(f, **arrays)
    tmp.replace(path)


def init():
    global data
    data = load("train")


def run(task):
    i, seed = task
    g = data["g"]
    test = g == i
    val = g == ((i + 1) % 5)
    tr = ~(test | val)
    x = data["x"]
    y = data["y"]
    if seed == -1:
        h = load("hpa")
        ok = ~np.isin(h["sha"], data["sha"])
        cols = [list(data["keys"]).index(k) for k in h["keys"]]
        cuts = np.median(np.load("results/BR_oof.npz")["cuts"], axis=0)
        br = fit("BR", x, y)
        scores = prob(br, h["x"][ok])[:, cols]
        joblib.dump((br, cuts, data["keys"]), "models/BR.joblib")
        atomic(
            Path("results/HPA_BR.npz"),
            probs=scores,
            pred=scores >= cuts[cols],
            ids=h["ids"][ok],
            keys=h["keys"],
            cuts=cuts[cols],
        )
        return "BR HPA"
    lr = LogisticRegression(C=1, solver="liblinear", max_iter=500, random_state=42)
    chain = ClassifierChain(lr, order="random", random_state=seed).fit(x[tr], y[tr])
    atomic(
        Path(f"cache/chains/{i}_{seed}.npz"),
        val=chain.predict_proba(x[val]),
        test=chain.predict_proba(x[test]),
        order=chain.order_,
    )
    return task


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--resume", action="store_true")
    args = p.parse_args()
    base = Path("cache/chains")
    base.mkdir(exist_ok=True, parents=True)
    tasks = [(-1, -1)] + [
        (i, s)
        for s in range(42, 52)
        for i in range(5)
        if not (args.resume and (base / f"{i}_{s}.npz").exists())
    ]
    log("starting", len(tasks))
    from concurrent.futures import as_completed

    with ProcessPoolExecutor(args.workers, initializer=init) as pool:
        for k, f in enumerate(as_completed([pool.submit(run, t) for t in tasks]), 1):
            log(k, "done", f.result())
