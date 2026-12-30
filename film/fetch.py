import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parent
assets = root / "assets"
assets.mkdir(exist_ok=True)


def fetch(o):
    name = o["name"]
    assert name == Path(name).name and name.endswith((".obj", ".stl"))
    path = assets / name
    url = (
        "https://raw.githubusercontent.com/google-deepmind/mujoco_menagerie/main/agilex_piper/assets/"
        + name
    )
    for i in range(3):
        if path.is_file():
            raw = path.read_bytes()
            if (
                len(raw) == o["size"]
                and hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
                == o["sha"]
            ):
                return len(raw)
        if i < 2:
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--retry",
                    "3",
                    "--retry-delay",
                    "1",
                    "--max-time",
                    "120",
                    url,
                    "-o",
                    str(path),
                ]
            )
    print("Check", name, flush=True)
    return 0


if __name__ == "__main__":
    tasks = [
        x
        for x in json.loads((root / "assets-index.json").read_text())
        if x["name"].endswith(".obj")
        or x["name"] in ("base_link.stl", "link1.stl", "link6.stl", "link7.stl", "link8.stl")
    ]
    with ThreadPoolExecutor(
        1 if all((assets / x["name"]).exists() for x in tasks) else 4
    ) as pool:
        totals = list(pool.map(fetch, tasks))
    print(len(tasks), sum(totals), "bytes, missing", totals.count(0))
    sys.exit(int(min(totals) == 0))
