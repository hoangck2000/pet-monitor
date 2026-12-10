# Xuất ảnh mẫu bubble cho từng loài, trên nền tối và nền sáng (để thấy viền mịn, bóng)
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw
from pet_monitor.bubbles import render
samples = [("dog", "Gâu! Đi dạo không bạn ơi?"), ("cat", "Meo~ vuốt ve mình đi nào"),
           ("rabbit", "Cà rốt đâu rồi nhỉ?"), ("bird", "Chíp chíp! Test qua hết rồi!"),
           ("hamster", "Má mình đầy hạt rồi nè!"), ("dog", "Woof! Build passed, good job!")]
imgs = [render(t, s, 1.5)[0] for s, t in samples]
W = max(i.width for i in imgs) * 2 + 60
H = sum(i.height + 10 for i in imgs) + 20
sheet = Image.new("RGB", (W, H))
ImageDraw.Draw(sheet).rectangle([W // 2, 0, W, H], fill=(236, 236, 240))
ImageDraw.Draw(sheet).rectangle([0, 0, W // 2, H], fill=(30, 31, 36))
y = 10
for im in imgs:
    sheet.paste(im, (20, y), im); sheet.paste(im, (W // 2 + 20, y), im); y += im.height + 10
sheet.save(Path(__file__).with_name("bubbles.png")); print(sheet.size)
