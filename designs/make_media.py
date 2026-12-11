# Tạo ảnh cho README: designs/demo.gif (4 con vật trên nền trơn) và designs/settings_*.png.
# Chạy:  python designs/make_media.py
# Dùng thư mục dữ liệu tạm (không đụng cài đặt thật). Dựng một cửa sổ nền trơn ở đáy màn hình chính rồi quay
# vùng đó, nên ảnh không chứa gì trên màn hình của bạn. Hãy tắt Pet Monitor đang chạy trước khi chạy script.
import ctypes
import random
import sys
import tempfile
import time
import tkinter as tk
from pathlib import Path

from PIL import Image, ImageGrab

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "designs"
sys.path.insert(0, str(ROOT / "pet_monitor"))
tmp = Path(tempfile.mkdtemp())
import store  # noqa: E402

store.HOME_DIR = tmp
store.OLD_DIR = tmp / "old"
import autostart  # noqa: E402
import claude_link  # noqa: E402
import stage as stage_mod  # noqa: E402
from core import work_area  # noqa: E402

claude_link.LINK_FILE = tmp / "link.txt"
stage_mod.CONTROL_FILE = tmp / "control.json"
autostart.sync = lambda enabled, dry_run=False: []
random.seed(11)

W, H = 1000, 300
left, top, right, bottom = work_area()
rx0, ry0 = left + 80, bottom - H

st = stage_mod.Stage(tmp / "claude")
st.settings.set("general.autostart_asked", True)
st.settings.set("general.hide_fullscreen", False)
st.settings.set("general.update_check", False)
st.settings.set("fun.seasons", False)  # ảnh README không đội mũ theo mùa
pets = [{"id": "p1", "species": "cat", "name": "Misty", "skin": "orange", "babies": 1, "claude": True},
        {"id": "p2", "species": "dog", "name": "Buddy", "skin": "golden", "babies": 0, "claude": False},
        {"id": "p3", "species": "rabbit", "name": "Cotton", "skin": next(iter(__import__("species").get("rabbit").SKINS)),
         "babies": 0, "claude": False},
        {"id": "p4", "species": "bird", "name": "Kiwi", "skin": next(iter(__import__("species").get("bird").SKINS)),
         "babies": 0, "claude": False}]
st.settings.set("general.language", "en")
st.settings.set_pets(pets)

# nền trơn (dưới các con vật vì tạo trước; các cửa sổ con vật tạo lại sau sẽ nằm trên)
bg = tk.Toplevel(st.root)
bg.overrideredirect(True)
bg.geometry(f"{W}x{H}+{rx0}+{ry0}")
cv = tk.Canvas(bg, width=W, height=H, highlightthickness=0, bd=0)
cv.pack()
for y in range(H):  # chuyển màu dịu như hình nền
    t = y / H
    c = tuple(int(a + (b - a) * t) for a, b in zip((214, 228, 240), (236, 226, 214)))
    cv.create_line(0, y, W, y, fill="#%02x%02x%02x" % c)
bg.attributes("-topmost", True)
st.root.update()
from bubbles import LayeredWindow  # noqa: E402
for p in st.pets:  # đưa các con (và con non, bong bóng) lên trên nền, giữ trong vùng quay
    p.root.lift()
    for b in p.babies:
        b.win.lift()
    p.bubble_win.destroy()
    p.bubble_win = LayeredWindow(st.root)
    p.area = (rx0, ry0, rx0 + W, bottom)
for i, p in enumerate(st.pets):
    p.fx = rx0 + 140 + i * 230
    p.prev = (p.fx, p.fy)
    p.say(p.line("idle") or "Hi!", 60)

frames = []
t_end = time.time() + 9
while time.time() < t_end:
    t0 = time.time()
    for _ in range(4):
        st.root.update()
        time.sleep(0.02)
    for p in st.pets:
        p.area = (rx0, ry0, rx0 + W, bottom)
        p.fx = min(max(p.fx, rx0 + 40), rx0 + W - 40)
    for p in st.pets:
        if p.bubble == "" and random.random() < 0.03:
            p.say(p.line("idle") or "Hi!", 40)
    frames.append(ImageGrab.grab(bbox=(rx0, ry0, rx0 + W, bottom), all_screens=True))
    time.sleep(max(0, 0.1 - (time.time() - t0)))
small = [f.resize((W * 3 // 4, H * 3 // 4), Image.LANCZOS).convert("P", palette=Image.ADAPTIVE, colors=128) for f in frames]
small[0].save(OUT / "demo.gif", save_all=True, append_images=small[1:], duration=100, loop=0, optimize=True)
print("demo.gif", len(small), "frames")

# cửa sổ Cài đặt: tiếng Việt trang Chung, tiếng Anh trang Thú cưng
bg.destroy()
for lang, page in (("vi", "general"), ("en", "pets")):
    st.settings.set("general.language", lang)
    for _ in range(5):  # chờ app đổi tên mặc định theo ngôn ngữ
        st.root.update()
        time.sleep(0.05)
    st.open_settings()
    sw = st.settings_win
    sw.show_page(page)
    sw.win.attributes("-topmost", True)
    sw.win.lift()
    for _ in range(10):
        st.root.update()
        time.sleep(0.05)
    w = sw.win
    ImageGrab.grab(bbox=(w.winfo_rootx(), w.winfo_rooty(), w.winfo_rootx() + w.winfo_width(),
                         w.winfo_rooty() + w.winfo_height()), all_screens=True).save(OUT / f"settings_{lang}.png")
    sw.close()
print("settings_vi.png, settings_en.png")
st.quit()
