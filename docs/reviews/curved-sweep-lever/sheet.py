import sys, json, numpy as np
from PIL import Image, ImageDraw, ImageFont
photo, trace, rd, out = sys.argv[1:5]
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
f_t, f_h, f_b = ImageFont.truetype(FB, 44), ImageFont.truetype(FB, 28), ImageFont.truetype(F, 22)
BG = (238, 238, 236); PANEL = (62, 64, 68)
def panel(im, w, h):
    p = Image.new("RGB", (w, h), PANEL); im = im.copy(); im.thumbnail((w - 20, h - 20)); p.paste(im, ((w - im.width) // 2, (h - im.height) // 2), im if im.mode == "RGBA" else None); return p
import subprocess
gap = subprocess.run(["python3", "-I", "/home/claude/scripts/ov.py", rd, trace], capture_output=True, text=True).stdout.split()
W = 2400; sheet = Image.new("RGB", (W, 2050), BG); D = ImageDraw.Draw(sheet)
D.text((60, 40), "Curved sweep lever (maker unknown): review v01, 12/17/2026", font=f_t, fill=(20, 20, 20))
D.text((60, 100), "Built from your photo only. Not saved as a program model yet. All sizes are estimates (see notes).", font=f_b, fill=(70, 70, 70))
ph = Image.open(photo).convert("RGBA")
I = lambda n: Image.open(f"{rd}/{n}.png").convert("RGBA")
cells = [("Your photo", panel(ph, 1120, 420)), ("Model, seen from the same angle as the photo", panel(I("photo"), 1120, 420)),
         ("Overlay: red line = photo outline on the model", panel(I("overlay"), 1120, 420)), ("Model, straight on, as mounted on the door", panel(I("front"), 1120, 420)),
         ("Model, from above (door at top)", panel(I("top"), 1120, 420)), ("Model, 3/4 view", panel(I("iso"), 1120, 420))]
for k, (lab, im) in enumerate(cells):
    x = 60 + (k % 2) * 1160; y = 160 + (k // 2) * 480
    D.text((x, y), lab, font=f_h, fill=(20, 20, 20)); sheet.paste(im, (x, y + 40))
y = 1610
notes = [f"Outline match at the photo's angle: average gap {float(gap[2]):.2f}\", largest {float(gap[4]):.2f}\" (at the base end face).",
         "The photo is an angled product shot (about 40 degrees off straight-on), so the model was fitted in that view.",
         "Estimates (no maker, no scale in the photo): base 1.12\" across (sets the scale), which makes it 5.5\" from hub to tip;",
         "  projection 2.5\" from the door; blade thickness 0.72\" at the neck tapering to 0.22\" at the tip; tip curls 0.30\" back toward the door.",
         "Not visible in the photo, so guessed: the view from above and the neck length. No rose, spindle or screws yet (the photo shows none).",
         "Pointing right when you face it, as in the photo. The other hand is a mirror copy."]
for n in notes:
    D.text((60, y), n, font=f_b, fill=(30, 30, 30)); y += 36
sheet.save(out); print(gap)
