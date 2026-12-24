"""MakeHuman base data (CC0) used by build_player.py.

Downloads two pinned npm packages once into a cache folder and reads them as plain data:
  ara3d-data  body, morph targets, clothes, hair and skins (CC0, from MakeHuman)
  ara3d       motion capture clips (MIT package; data from the CMU motion capture database)
No code from either package is executed.
"""
import base64
import gzip
import io
import json
import os
import re
import struct
import tarfile
import urllib.request

import numpy as np

CACHE = os.environ.get("PP_CHAR_CACHE", os.path.join(os.path.expanduser("~"), ".cache", "pestpesto-characters"))
PACKAGES = {"ara3d-data": "1.4.0", "ara3d": "0.32.0"}
TYPES = {"Uint32Array": "<u4", "Float32Array": "<f4", "Uint8Array": "u1", "Int16Array": "<i2", "Uint16Array": "<u2"}


def package(name):
    """Folder with the unpacked npm package, downloaded on first use."""
    version = PACKAGES[name]
    folder = os.path.join(CACHE, f"{name}-{version}")
    if not os.path.isdir(folder):
        url = f"https://registry.npmjs.org/{name}/-/{name}-{version}.tgz"
        with urllib.request.urlopen(url) as r:
            tarfile.open(fileobj=io.BytesIO(r.read()), mode="r:gz").extractall(folder, filter="data")
    return os.path.join(folder, "package")


ASSETS = os.path.join(package("ara3d-data"), "assets")
TEXTURES = os.path.join(ASSETS, "textures")


def load(rel):
    with open(os.path.join(ASSETS, rel), "rb") as f:
        b = gzip.decompress(f.read())
    n = struct.unpack("<I", b[4:8])[0]
    head = json.loads(b[8:8 + n])
    arrays = {a["name"]: np.frombuffer(b, TYPES[a["type"]], a["length"], 8 + n + a["offset"]) for a in head["arrays"]}
    return head["meta"], arrays


BASE_META, BASE = load("base.pack")
_TM, _TA = load("targets.pack")
REST = BASE["positions"].reshape(-1, 3).astype(float)


def target(name):
    """Vertex ids and offsets of one MakeHuman morph target (stored as running differences)."""
    start, count, unit = _TM["targets"][name]
    s = slice(start, start + count)

    def axis(a):
        raw = _TA[a + "lo"][s].astype(np.int64) | (_TA[a + "hi"][s].astype(np.int64) << 8)
        return np.cumsum(raw).astype(np.uint16).astype(np.int16) * unit

    return np.cumsum(_TA["idx"][s].astype(int)), np.stack([axis("x"), axis("y"), axis("z")], 1)


def morph(weights):
    p = REST.copy()
    for name, w in weights.items():
        i, d = target(name)
        p[i] += d * w
    return p


def fit(meta, a, p):
    """Place a clothes or hair mesh on the morphed body."""
    ref = a["refs"].reshape(-1, 3)
    w = a["weights"].reshape(-1, 3)
    off = a["offsets"].reshape(-1, 3)
    scale = np.array([abs(p[e[0], k] - p[e[1], k]) / e[2] if e else 1.0 for k, e in enumerate(meta["scale"])])
    return (p[ref] * w[..., None]).sum(1) + off * scale


def clip(name):
    """One motion capture clip: bones, quaternions (xyzw, world, relative to the source rest pose), hips."""
    with open(os.path.join(package("ara3d"), "dist", "index.js"), encoding="utf8") as f:
        src = f.read()
    at = re.search(r"[,{]" + name + r":\{duration:", src).start() + 1
    body = src[at:at + 400000]
    num = r"-?\d*\.?\d+(?:e-?\d+)?"
    bones = re.findall(r"`(\w+)`", re.search(r"bones:\[(.*?)\]", body).group(1))
    frames = int(re.search(r"frames:(\d+)", body).group(1))
    rot = np.frombuffer(base64.b64decode(re.search(r"rot:`(.*?)`", body).group(1)), "<i2").reshape(frames, len(bones), 4) / 32767
    hips = np.frombuffer(base64.b64decode(re.search(r"hips:`(.*?)`", body).group(1)), "<i2").reshape(frames, 3) / 1e4
    travel = re.search(r"travel:\[(.*?)\]", body[:200])

    def table(key):
        block = re.search(key + r":\{(.*?)\}", body).group(1)
        return {b: np.array([float(x) for x in re.findall(num, v)]) for b, v in re.findall(r"(\w+):\[(.*?)\]", block)}

    return {
        "duration": float(re.match(name + r":\{duration:([\d.]+)", body).group(1)),
        "bones": bones, "rot": rot / np.linalg.norm(rot, axis=-1, keepdims=True), "hips": hips,
        "travel": np.array([float(x) for x in travel.group(1).split(",")]) if travel else np.zeros(3),
        "dir": table("dir"), "bias": table("bias"),
    }
