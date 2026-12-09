"""Generate reference masks from question Figure 2 and labelled stress images."""
import json
from pathlib import Path
from PIL import Image, ImageDraw
import pypdfium2 as pdf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Tests" / "vision_fixtures"
OUT.mkdir(exist_ok=True)
doc = pdf.PdfDocument(r"C:/Users/QiHan/Desktop/智能送货小车（B题）.pdf")
page = doc[2].render(scale=3).to_pil().convert("RGB")
# Figure 2 card boxes measured on a 2x page render, scaled to 3x here.
boxes = {"A": (442, 168, 580, 307), "B": (608, 168, 745, 307),
         "C": (442, 335, 580, 472), "D": (608, 335, 745, 472)}

def mask_rows(mask):
    box = mask.getbbox()
    mask = mask.crop(box)
    rows = [0] * 32
    for y in range(28):
        for x in range(28):
            if mask.getpixel((x * mask.width // 28, y * mask.height // 28)):
                rows[y + 2] |= 1 << (x + 2)
    return rows

bank = {}
glyphs = {}
for letter, box in boxes.items():
    crop = page.crop(tuple(round(v * 1.5) for v in box))
    mask = Image.new("L", crop.size)
    mask.putdata([255 if r > 100 and r > g * 1.7 and r > b * 1.7 else 0
                  for r, g, b in crop.getdata()])
    mask = mask.crop(mask.getbbox())
    glyphs[letter] = mask
    bank[letter] = [mask_rows(mask.rotate(angle, expand=True, resample=Image.Resampling.NEAREST))
                    for angle in (-16, -8, 0, 8, 16)]
(OUT / "reference_masks.json").write_text(json.dumps(bank), encoding="utf8")
manifest = []

def save(name, canvas, expected):
    canvas.save(OUT / (name + ".bmp"))
    manifest.append([name, expected])

def card(letter, height=64, angle=0):
    mask = glyphs[letter]
    mask = mask.resize((round(height * mask.width / mask.height), height), Image.Resampling.NEAREST)
    mask = mask.rotate(angle, expand=True, resample=Image.Resampling.NEAREST)
    canvas = Image.new("RGB", (320, 240), (238, 238, 238))
    draw = ImageDraw.Draw(canvas)
    draw.line([(12, 0), (12, 220), (300, 220)], fill=(185, 0, 0), width=9)
    canvas.paste((185, 0, 0), (160-mask.width//2, 120-mask.height//2), mask)
    return canvas

for letter in glyphs:
    for height, angle in ((32, 0), (48, -12), (64, 0), (80, 12)):
        save("%s_%d_%s" % (letter, height, str(angle).replace("-", "m")), card(letter, height, angle), letter)
for kind in ("horizontal", "vertical", "corner", "u_turn", "box", "disc", "triangle", "blank"):
    canvas = Image.new("RGB", (320,240), (238,238,238))
    draw = ImageDraw.Draw(canvas)
    red = (185,0,0)
    if kind == "horizontal": draw.line((0,120,319,120),fill=red,width=12)
    if kind == "vertical": draw.line((160,0,160,239),fill=red,width=12)
    if kind == "corner": draw.line([(90,70),(90,170),(210,170)],fill=red,width=10)
    if kind == "u_turn": draw.line([(210,70),(90,70),(90,170),(210,170)],fill=red,width=10)
    if kind == "box": draw.rectangle((90,70,210,170),outline=red,width=10)
    if kind == "disc": draw.ellipse((110,70,210,170),fill=red)
    if kind == "triangle": draw.polygon([(160,70),(110,170),(210,170)],fill=red)
    save("negative_"+kind, canvas, None)
canvas=card("A")
other=card("B")
canvas.paste(other.crop((130,80,190,160)), (220,80))
save("ambiguous_AB",canvas,None)
canvas=card("C")
ImageDraw.Draw(canvas).line((160,0,160,239),fill=(185,0,0),width=12)
save("occluded_C",canvas,None)
(OUT / "manifest.json").write_text(json.dumps(manifest),encoding="utf8")
print("Generated",len(manifest),"fixtures and A-D reference bank from original PDF")
