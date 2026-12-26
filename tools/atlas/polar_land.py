"""The land under the ice maps of scripts/own_maps.py (Freegrass, 26 December 2026: "Can't we make that look nice with a better map?", "if we take real land, we need to add the snow on land too"). By hand, once:
python3 tools/atlas/polar_land.py <folder> <out folder>. Reads from <folder>, on the grid of Bremen's 3.125 km maps cut to the boxes of own_maps.py: Next_<n|s>.png (NASA Blue Marble Next Generation, from GIBS, WMS,
EPSG 3413 and 3031), height_<n|s>.png (NOAA ETOPO 2022: red * 256 + green - 12000 = metres) and glaciers.json (Natural Earth, ne_10m_glaciated_areas). All public domain. Writes
land-arctic.webp (without snow, only the glaciers are white), land-arctic-snow.webp (the same land with snow everywhere; forests shine through it) and land-antarctica.webp.
Land everywhere, also in the sea (the nearest land), so any coastline can be laid over it."""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter

src, out = sys.argv[1:3]; E = .0818191908
save = lambda a, n: Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f"{out}/land-{n}.webp", quality=86, method=6)


def glaciers(h, w):
    """1 where there is a glacier or an ice sheet, on the grid of the northern map, drawn three times as fine"""
    p0 = np.radians(70); T = lambda p: np.tan(np.pi / 4 - p / 2) / ((1 - E * np.sin(p)) / (1 + E * np.sin(p))) ** (E / 2); m = np.cos(p0) / np.sqrt(1 - (E * np.sin(p0)) ** 2)
    im = Image.new("L", (w * 3, h * 3)); d = ImageDraw.Draw(im)
    for f in json.load(open(f"{src}/glaciers.json"))["features"]:
        for poly in ([f["geometry"]["coordinates"]] if f["geometry"]["type"] == "Polygon" else f["geometry"]["coordinates"]):
            for k, ring in enumerate(poly):
                a = np.radians(np.array(ring)[:, :2]);
                if a[:, 1].max() < np.radians(45): continue
                r = 6378137 * m * T(a[:, 1]) / T(p0); x, y = r * np.sin(a[:, 0] + np.pi / 4), -r * np.cos(a[:, 0] + np.pi / 4); d.polygon(list(zip((x + 3.2e6) / 3125 * 3, (2.7e6 - y) / 3125 * 3)), fill=0 if k else 255)
    return np.asarray(im.resize((w, h), Image.BOX)).astype(np.float32) / 255


for h, name in (("n", "arctic"), ("s", "antarctica")):
    c = np.asarray(Image.open(f"{src}/Next_{h}.png").convert("RGB")).astype(np.float32) / 255; q = np.asarray(Image.open(f"{src}/height_{h}.png")).astype(np.float32); z = q[..., 0] * 256 + q[..., 1] - 12000
    white = c.min(-1) > .5; ok = ((z > 0) & ~((c[..., 2] > c[..., 0] * 1.35) & (c.mean(-1) < .25))) | white; ok &= (h == "n") | (c[..., 0] >= c[..., 2] * .9) & (c.mean(-1) > .12)
    # light from the upper left, small forms and large ones
    z = np.where(z > 0, z, 0); z = z[tuple(distance_transform_edt(~ok, return_distances=False, return_indices=True))]
    def light(s, k): g = gaussian_filter(z, s); y, x = np.gradient(g, 3125.); nx, ny = -x * k, -y * k; return (-.55 * nx - .55 * ny + .63) / np.sqrt(nx * nx + ny * ny + 1) / .63
    rock = np.clip(.55 * light(.5, 14) + .45 * light(2, 26), .45, 1.55)[..., None]; snow = np.clip(.4 * light(.6, 22) + .6 * light(2.5, 60), .5, 1.25)[..., None]; cap = np.array([.80, .845, .885]) * (.42 + .58 * snow) * 1.02      # the snow and the ice sheets a shade darker and cooler than the ice on the sea
    if h == "n":
        ice = glaciers(*z.shape); bare = ok & (c.min(-1) < .3) & (ice < .05); a, n = np.zeros_like(c), np.zeros(z.shape, np.float32)      # where the photos have snow, the colour of the bare land around it
        for s in (3, 9, 27, 81): w = gaussian_filter(bare.astype(np.float32), s); g = np.stack([gaussian_filter(c[..., k] * bare, s) for k in range(3)], -1) / np.maximum(w, 1e-6)[..., None]; f = (n == 0) & (w > .04); a[f] = g[f]; n[f] = 1
        far = distance_transform_edt(n == 0, return_distances=False, return_indices=True); a = a[tuple(far)]; soft = np.clip(gaussian_filter(bare.astype(np.float32), .7) * 1.4 - .2, 0, 1)[..., None] * bare[..., None]; c = c * soft + a * (1 - soft)
    else: c = c[tuple(distance_transform_edt(~ok, return_distances=False, return_indices=True))]; ice = gaussian_filter((np.clip((c.min(-1) - .45) / .25, 0, 1)), .6)
    ice = ice[..., None]; g = np.clip(c, 0, 1) ** .62; grey = g.mean(-1, keepdims=True); land = (grey + (g - grey) * .72) * np.array([1.04, 1.0, .93]) * rock * 1.04; save(land * (1 - ice) + cap * ice, name)
    if h == "n":
        wood = gaussian_filter(np.clip((.13 - c.mean(-1)) / .07, 0, 1) * np.clip((c[..., 1] - c[..., 0]) / .015 + .6, 0, 1), 1)[..., None] * (1 - ice); on = .93 - .33 * wood; save(cap * on + land * .8 * (1 - on), name + "-snow"); print("wood", wood.mean())
    print(name, land.shape)
