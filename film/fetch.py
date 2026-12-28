"""
The scanned materials, models and skies the film uses, from Poly Haven. All
CC0 (public domain): https://polyhaven.com/license. Fetched once into
assets/ (kept out of git; the farm caches them).

    python film/fetch.py <assets dir>
"""
import concurrent.futures as cf
import json
import os
import sys
import urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "assets"
UA = {"User-Agent": "Mozilla/5.0"}

TEX = {
    # id: (resolution, maps)
    "concrete_layers_02": ("4k", ("diff", "nor", "rough")),
    "concrete_floor_worn_001": ("4k", ("diff", "nor", "rough")),
    "metal_plate_02": ("4k", ("diff", "nor", "rough")),
    "metal_plate": ("2k", ("diff", "nor", "rough")),
    "brown_leather": ("2k", ("diff", "nor", "rough")),
    "dark_wooden_planks": ("4k", ("diff", "nor", "rough")),
    "plastered_wall_04": ("4k", ("diff", "nor", "rough")),
    "japanese_cedar_planks": ("4k", ("diff", "nor", "rough")),
    "rust_coarse_01": ("2k", ("diff", "nor", "rough")),
    "cotton_jersey": ("2k", ("nor",)),
    "rough_linen": ("2k", ("nor",)),
}
MODELS = {"hanging_industrial_lamp": "2k", "overhead_crane": "2k", "modular_industrial_pipes_01": "2k", "island_tree_01": "2k", "desk_lamp_arm_01": "2k", "modern_arm_chair_01": "2k"}
HDRIS = {}
# Of these only the scans of the bark (the shape of the tree is in film/data/tree.npz).
PARTS = {"jacaranda_tree": ("2k", ("trunk", "branches"))}

MAPS = {"diff": ("Diffuse", "diffuse", "Color"), "nor": ("nor_gl",), "rough": ("Rough", "rough"), "ao": ("AO",), "disp": ("Displacement",)}


def get(url, tries=4):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except Exception:
            if k == tries - 1:
                raise


def save(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = get(url)
    with open(path + ".part", "wb") as f:
        f.write(data)
    os.replace(path + ".part", path)
    return len(data)


def files(i):
    return json.loads(get(f"https://api.polyhaven.com/files/{i}"))


def plan():
    jobs = []
    with cf.ThreadPoolExecutor(8) as ex:
        every = [*TEX, *MODELS, *HDRIS, *PARTS]
        F = dict(zip(every, ex.map(files, every)))
    for i, (res, maps) in TEX.items():
        for m in maps:
            key = next((k for k in MAPS[m] if k in F[i]), None)
            if not key:
                print("no", m, "for", i)
                continue
            jobs.append((F[i][key][res]["jpg"]["url"], os.path.join(OUT, "tex", i, f"{m}.jpg")))
    for i, res in MODELS.items():
        g = F[i]["gltf"][res]["gltf"]
        jobs.append((g["url"], os.path.join(OUT, "models", i, f"{i}.gltf")))
        for rel, inc in g["include"].items():
            jobs.append((inc["url"], os.path.join(OUT, "models", i, rel)))
    for i, (res, parts) in PARTS.items():
        for rel, inc in F[i]["gltf"][res]["gltf"]["include"].items():
            if any(f"_{p}_" in rel for p in parts):
                jobs.append((inc["url"], os.path.join(OUT, "models", i, rel)))
    for i, res in HDRIS.items():
        jobs.append((F[i]["hdri"][res]["hdr"]["url"], os.path.join(OUT, "hdri", f"{i}.hdr")))
    return jobs


if __name__ == "__main__":
    J = plan()
    with cf.ThreadPoolExecutor(8) as ex:
        n = sum(ex.map(lambda j: save(*j), J))
    print(f"assets: {len(J)} files, {n / 1e6:.0f} MB fetched")
