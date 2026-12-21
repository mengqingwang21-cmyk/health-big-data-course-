import csv, datetime, time, hashlib, json, sys
from pathlib import Path
import numpy as np, torch, esm


def log(*args):
    print(datetime.datetime.now().isoformat(timespec="seconds"), *args, flush=True)


labels = "Cytoplasm,Nucleus,Extracellular,Cell membrane,Mitochondrion,Plastid,Endoplasmic reticulum,Lysosome/Vacuole,Golgi apparatus,Peroxisome".split(
    ","
)


def read(k):
    rows = list(csv.DictReader(open("data/" + k + ".csv", encoding="utf-8-sig")))
    keys = [l for l in labels if l in rows[0]]
    seq = [r.get("Sequence", r.get("fasta", "")).strip().upper() for r in rows]
    y = np.array([[float(r[l]) for l in keys] for r in rows], dtype=np.float32)
    g = np.array([int(r.get("Partition", -1)) for r in rows])
    assert (
        len(keys) == (10 if k == "train" else 8)
        and np.isin(y, [0, 1]).all()
        and all(s.isalpha() for s in seq)
    )
    info = dict(
        records=len(seq),
        unique=len(set(seq)),
        multi=int((y.sum(1) > 1).sum()),
        counts=dict(zip(keys, y.sum(0).astype(int).tolist())),
        lengths=np.percentile(list(map(len, seq)), [0, 50, 95, 100]).tolist(),
        folds=np.unique(g, return_counts=True)[1].tolist(),
    )
    log(k, info)
    Path("results/" + k + "_stats.json").write_text(json.dumps(info, indent=2))
    np.savez(
        "data/" + k + ".npz",
        y=y,
        g=g,
        keys=keys,
        ids=[r.get("ACC", r.get("sid")) for r in rows],
        sha=[hashlib.sha256(s.encode()).hexdigest() for s in seq],
        aac=[[s.count(c) / len(s) for c in "ACDEFGHIKLMNPQRSTVWY"] for s in seq],
    )
    return seq


@torch.inference_mode()
def encode(k, seq):
    t = time.time()
    for start in range(0, len(seq), 1000):
        p = Path(f"embeddings/{k}_{start:05}.npy")
        if p.exists():
            continue
        sub = seq[start : start + 1000]
        tasks = sorted(
            [
                (s[j : j + 900], i)
                for i, s in enumerate(sub)
                for j in range(0, len(s), 900)
            ],
            key=lambda a: len(a[0]),
            reverse=True,
        )
        out = np.zeros((len(sub), 480), np.float32)
        j = 0
        while j < len(tasks):
            b = tasks[j : j + min(48, 4096 // (len(tasks[j][0]) + 2))]
            toks = conv([("", s) for s, i in b])[2].cuda()
            z = model(toks, repr_layers=[12])["representations"][12]
            val = (
                (
                    z[:, 1:]
                    * (
                        (toks[:, 1:] != alpha.padding_idx)
                        & (toks[:, 1:] != alpha.eos_idx)
                    ).unsqueeze(-1)
                )
                .sum(1, dtype=torch.float32)
                .cpu()
                .numpy()
            )
            for v, (_, i) in zip(val, b):
                out[i] += v
            j += len(b)
            if start == 0 and j == len(b):
                log("first batch", len(b), time.time() - t)
        out /= np.array(list(map(len, sub)))[:, None]
        assert np.isfinite(out).all() and (np.linalg.norm(out, axis=1) > 0).all()
        with p.with_suffix(".tmp").open("wb") as f:
            np.save(f, out)
        p.with_suffix(".tmp").replace(p)
        log(
            k,
            start + len(sub),
            round(time.time() - t, 2),
            "seconds, peak GPU MiB",
            round(torch.cuda.max_memory_allocated() / 2**20),
        )


if __name__ == "__main__":
    from fetch import fetch

    fetch()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required for the original FP16 embedding recipe")
    log("device", torch.cuda.get_device_name())
    ck = torch.load("models/esm2_t12_35M_UR50D.pt", map_location="cpu")
    model, alpha = esm.pretrained.load_model_and_alphabet_core(
        "esm2_t12_35M_UR50D", ck, None
    )
    model.eval().cuda().half()
    conv = alpha.get_batch_converter()
    for k in sys.argv[1:]:
        encode(k, read(k))
