"""Download pinned artifacts and check both cached and downloaded inputs."""
from pathlib import Path
import hashlib, json, urllib.request, shutil


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024**2), b""):
            h.update(block)
    return h.hexdigest()


def fetch():
    for name, (path, url, expected) in json.loads(
        Path("configs/inputs.json").read_text()
    ).items():
        target = Path(path)
        target.parent.mkdir(exist_ok=True)
        tmp = target if target.exists() else target.with_suffix(".part")
        if tmp != target:
            with urllib.request.urlopen(url, timeout=180) as src, tmp.open("wb") as out:
                shutil.copyfileobj(src, out)
        if digest(tmp) != expected:
            raise ValueError(
                f"Unexpected SHA256 for {tmp}. Obtain the pinned version from the original provider."
            )
        if tmp != target:
            tmp.replace(target)
        print(name, expected)


if __name__ == "__main__":
    fetch()
