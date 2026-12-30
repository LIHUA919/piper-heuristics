"""Check trace lengths, selected record identity, and a decoded frame."""

import json
import os

import numpy as np
from cameras import view
from capture import HERE, PICKS, ROOT, verify
from hud import annotate
from PIL import Image
from scene import Film

verify()
for tag in PICKS:
    snapshot = json.loads((HERE / f"traces/{tag}.json").read_text())
    original = json.loads((ROOT / f"evidence/filmed-trials/{tag}.json").read_text())
    if snapshot["record"] != original["record"]:
        raise ValueError(tag)
    data = np.load(HERE / f"traces/{tag}.npz")
    assert len(data["world"]) == 1 + round(snapshot["record"]["seconds"] * 500)
f = Film("placed")
cam = view(f.tag, 22.4)
frame = annotate(f.frame(22.4, cam, 960, 540, threads=1), f, 22.4, cam)
assert np.std(np.array(frame)) > 14
path = os.path.join(os.environ["FILM_OUT"], "check.png")
frame.save(path)
assert Image.open(path).size == (960, 540)
print("Six matching trials. CPU frame saved to", path)
