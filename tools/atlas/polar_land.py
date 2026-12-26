"""The land under the ice maps of scripts/own_maps.py (Freegrass, 26 December 2026: "Can't we make that look nice with a better map?"). By hand, once: python3 tools/atlas/polar_land.py <folder> <out folder>
Reads from <folder>, on the grid of Bremen's 3.125 km maps cut to the boxes of own_maps.py: Next_<n|s>.png (NASA Blue Marble Next Generation, from GIBS, WMS, EPSG 3413 and 3031) and
height_<n|s>.png (NOAA ETOPO 2022: red * 256 + green - 12000 = metres). Both are public domain. Writes land-arctic.webp and land-antarctica.webp: land everywhere, also in the sea (the nearest land), so any coastline can be laid over it."""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

for h, name in (("n", "arctic"), ("s", "antarctica")):
    c = np.asarray(Image.open(f"{sys.argv[1]}/Next_{h}.png").convert("RGB")).astype(np.float32) / 255; q = np.asarray(Image.open(f"{sys.argv[1]}/height_{h}.png")).astype(np.float32); z = q[..., 0] * 256 + q[..., 1] - 12000
    white = c.min(-1) > .5; ok = ((z > 0) & ~((c[..., 2] > c[..., 0] * 1.35) & (c.mean(-1) < .25))) | white; ok &= (h == "n") | (c[..., 0] >= c[..., 2] * .9) & (c.mean(-1) > .12); near = distance_transform_edt(~ok, return_distances=False, return_indices=True); c, z = c[near[0], near[1]], np.where(z > 0, z, 0)
    # light from the upper left, small forms and large ones
    def light(s, k): g = gaussian_filter(z, s); y, x = np.gradient(g, 3125.); nx, ny = -x * k, -y * k; return (-.55 * nx - .55 * ny + .63) / np.sqrt(nx * nx + ny * ny + 1) / .63
    ice = gaussian_filter((np.clip((c.min(-1) - .45) / .25, 0, 1)), .6)[..., None]; rock = np.clip(.55 * light(.5, 14) + .45 * light(2, 26), .45, 1.55)[..., None]; snow = np.clip(.4 * light(.6, 22) + .6 * light(2.5, 60), .5, 1.25)[..., None]
    g = np.clip(c, 0, 1) ** .62; grey = g.mean(-1, keepdims=True); land = (grey + (g - grey) * .72) * np.array([1.04, 1.0, .93]) * rock * 1.04; cap = np.array([.80, .845, .885]) * (.42 + .58 * snow) * 1.02      # the ice sheets a shade darker and cooler than the ice on the sea
    a = np.clip(land * (1 - ice) + cap * ice, 0, 1); Image.fromarray((a * 255).astype(np.uint8)).save(f"{sys.argv[2]}/land-{name}.webp", quality=86, method=6); print(name, a.shape, a.mean((0, 1)))
