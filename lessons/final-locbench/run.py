"""Portable CLI. Paths are relative to the repository, not the calling directory."""
import argparse, datetime, os, sys, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(name, *args):
    cmd = [sys.executable, "-u", *map(str, args)]
    with open("logs/" + name + ".log", "a", encoding="utf8") as f:
        print(datetime.datetime.now().isoformat(), *cmd, file=f, flush=True)
        with subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf8",
            errors="replace",
        ) as proc:
            for line in proc.stdout:
                print(line, end="", flush=True)
                print(line, file=f, end="", flush=True)
            if proc.wait():
                raise SystemExit(f"{name} failed. See logs/{name}.log")


def main():
    os.chdir(ROOT)
    stages = {
        "full": ["fetch", "embed", "baseline", "extra", "evaluate", "plot", "check"],
        "cached": ["baseline", "extra", "evaluate", "plot", "check"],
        "replay": ["evaluate", "plot", "check"],
        "test": ["test"],
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=sorted(set(stages) | set(stages["full"])))
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Reuse individual chain files only for unchanged inputs",
    )
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("workers must be positive")
    for d in [
        "logs",
        "results",
        "data",
        "embeddings",
        "models",
        "paper",
        "cache/tmp",
        "cache/mpl",
    ]:
        Path(d).mkdir(exist_ok=True, parents=True)
    for key in ["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"]:
        os.environ[key] = "1"
    os.environ.update(
        PYTHONUTF8="1",
        PYTHONDONTWRITEBYTECODE="1",
        MPLCONFIGDIR=str(ROOT / "cache/mpl"),
        TORCH_HOME=str(ROOT / "cache/torch"),
    )
    for key in ["TEMP", "TMP", "TMPDIR"]:
        os.environ[key] = str(ROOT / "cache/tmp")
    commands = {
        "fetch": ["src/fetch.py"],
        "embed": ["src/embed.py", "train", "hpa"],
        "baseline": ["src/classify.py"],
        "extra": ["src/train_extra.py", "--workers", args.workers]
        + (["--resume"] if args.resume else []),
        "evaluate": ["src/evaluate.py"],
        "check": ["tests/verify.py"],
        "test": ["-m", "unittest", "discover", "-s", "tests", "-v"],
    }
    for name in stages.get(args.stage, [args.stage]):
        if name == "plot":
            for file in ["fig7", "error_figure", "supplement", "threshold_plot"]:
                run(file, "src/" + file + ".py")
        else:
            run(name, *commands[name])


if __name__ == "__main__":
    main()

