# Vẽ thử sprite từng loài, từng bộ lông, vài hành động; kiểm tra mọi hàng đủ 16 ký tự, 10 hàng
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pet_monitor"))
from PIL import Image, ImageDraw
import species

class Fake:
    def __init__(self, sp, act, t=0):
        self.sp, self.act, self.step, self.t, self.sub = sp, act, 6, t, 0
        self.place, self.lift, self.mood = "floor", 0, "idle"
        self.fluff_until = 0
    def sitting_pose(self, acts): return self.act in acts
    def excited(self): return False
    def eyes_closed(self): return self.act == "nap"

P = 8
problems = []
blocks = []
for sp in species.all_species():
    acts = [a for a, *_ in sp.IDLE_ACTS][:7]
    for skin, (names, over) in sp.SKINS.items():
        pal = {**sp.PAL, **over}
        row_imgs = []
        for act in ["walk"] + acts:
            for t in (0, 2):
                f = Fake(sp, act, t)
                if act == "fly": f.place = "fly"
                rows = sp.rows(f)
                if len(rows) != 10 or any(len(r) != 16 for r in rows):
                    problems.append((sp.KEY, act, [len(r) for r in rows]))
                    rows = [r[:16].ljust(16, ".") for r in rows[:10]]
                im = Image.new("RGB", (16 * P + 4, 10 * P + 4), (40, 42, 54))
                d = ImageDraw.Draw(im)
                for y, r in enumerate(rows):
                    for x, ch in enumerate(r):
                        if ch != "." and ch in pal:
                            d.rectangle([2 + x * P, 2 + y * P, 2 + x * P + P - 1, 2 + y * P + P - 1], fill=pal[ch])
                        elif ch != ".":
                            problems.append((sp.KEY, act, "màu lạ " + ch))
                row_imgs.append(im)
            if skin != list(sp.SKINS)[0]:
                break  # bộ lông khác: chỉ cần 1 khung
        blocks.append((f"{sp.KEY}/{skin}", row_imgs))
W = max(len(r) for _, r in blocks) * (16 * P + 8) + 130
H = len(blocks) * (10 * P + 10)
sheet = Image.new("RGB", (W, H), (24, 25, 32))
d = ImageDraw.Draw(sheet)
for i, (name, ims) in enumerate(blocks):
    d.text((6, i * (10 * P + 10) + 30), name, fill=(220, 220, 230))
    for j, im in enumerate(ims):
        sheet.paste(im, (130 + j * (16 * P + 8), i * (10 * P + 10)))
sheet.save(Path(__file__).with_name("sprites.png"))
print("problems:", sorted(set(map(str, problems))) or "none", sheet.size)
