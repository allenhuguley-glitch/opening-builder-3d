import sys, json, numpy as np
from PIL import Image, ImageDraw
rd, trace = sys.argv[1], sys.argv[2]
d = json.load(open(trace)); S = (d["base_px"][1] - d["base_px"][0]) / 1.12; hx, hz = 60, 81
fr = Image.open(f"{rd}/photo.png").convert("RGBA"); R = 1500 / 6.6
ov = Image.new("RGBA", fr.size, (62, 64, 68, 255)); ov.alpha_composite(fr); dr = ImageDraw.Draw(ov)
P = lambda px, py: (750 + ((px - hx) / S - 2.5) * R, 500 - ((hz - py) / S) * R)
c = d["px_cols"]
dr.line([P(x, t) for x, t, b in c], fill=(230, 40, 40), width=4); dr.line([P(x, b) for x, t, b in c], fill=(230, 40, 40), width=4)
a = np.array(fr)[..., 3] > 128; dev = []
for x, t, b in c[::5]:
    X, Yt = P(x, t); _, Yb = P(x, b); ys = np.where(a[:, int(round(X))])[0]
    if len(ys): dev.append(max(abs(ys.min() - Yt), abs(ys.max() - Yb)) / R)
dev = np.array(dev); ov.save(f"{rd}/overlay.png"); print("gap mean %.3f max %.3f" % (dev.mean(), dev.max()))
