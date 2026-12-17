import sys, json, numpy as np
from PIL import Image
src, out = sys.argv[1], sys.argv[2]
im = np.array(Image.open(src).convert('RGBA')).astype(float)
mask = im[..., 3] > 128
cols = []
for x in range(2, im.shape[1]):
    ys = np.where(mask[:, x])[0]
    if len(ys): cols.append((x, int(ys.min()), int(ys.max())))
c60 = [c for c in cols if c[0] == 60][0]
json.dump(dict(photo="12/17 upload, 812x198 px, transparent background", base_px=[c60[1], c60[2]],
               note="px_cols: (photo column, top row, bottom row) of the lever silhouette (alpha > 128)", px_cols=cols), open(out, 'w'))
print(len(cols), c60)
