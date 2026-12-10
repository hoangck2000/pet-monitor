"""Tính năng 2: đuổi con trỏ.

- Rình: chuột đứng yên trong vòng 300 px quanh mèo hơn 2 giây thì mèo rình (pounce) và vồ tới chỗ chuột.
  Mèo chỉ vồ theo phương ngang trên sàn / mép cửa sổ, không bay theo.
- Hoảng: chuột lắc nhanh (đổi hướng hơn 4 lần trong 1 giây) ngay cạnh mèo thì mèo dựng lông, chạy ngược hướng.
"""
import math
import random

KEY = "cursor_chase"
LABEL = "Đuổi con trỏ"
DEFAULT = True
SCOPE = "each"  # main: chỉ con chính (nối Claude); each: mọi con

NEAR = 300          # px (nhân tỉ lệ màn hình)
STILL_TICKS = 20    # 2 giây
COOLDOWN = 150      # 15 giây giữa hai lần vồ


def setup(cat):
    cat.cc = {"pos": cat.cursor(), "still": 0, "dirs": [], "last_dx": 0, "cool": 0}


def update(cat):
    cc = cat.cc
    cur = cat.cursor()
    dx = cur[0] - cc["pos"][0]
    moved = math.hypot(dx, cur[1] - cc["pos"][1]) > 3
    cc["pos"] = cur
    cc["still"] = 0 if moved else cc["still"] + 1
    # đếm số lần đổi hướng ngang trong 1 giây gần nhất
    flip = 0
    if abs(dx) > 8:
        sign = 1 if dx > 0 else -1
        flip = 1 if cc["last_dx"] and sign != cc["last_dx"] else 0
        cc["last_dx"] = sign
    cc["dirs"] = (cc["dirs"] + [flip])[-10:]

    if cat.place not in ("floor", "ledge") or cat.mood != "idle" or cat.drag_off is not None or cat.can("fly")             or cat.social is not None:
        return
    s = cat.s
    dist = math.hypot(cur[0] - cat.fx, cur[1] - (cat.fy - 20 * s))
    if sum(cc["dirs"]) > 4 and dist < 160 * s and getattr(cat, "fluff_until", 0) <= cat.t:
        # Hoảng: dựng lông, chạy ngược hướng chuột
        cat.fluff_until = cat.t + 30
        cat.dir = -1 if cur[0] > cat.fx else 1
        cat.start_act("run", 25)
        cat.say(random.choice(["Á! Gì vậy!", "Hoảng quá!", "Đừng lắc nữa mà!"]), 25, kind="oops")
        cat.emit("bang", 1, ("#f07178",), vy=-1.4, life=12)
        cat.stat("cursor_scares")
        cc["dirs"] = []
        return
    if cc["still"] == STILL_TICKS and dist < NEAR * s and cat.t >= cc["cool"] and abs(cur[0] - cat.fx) > 25 * s \
            and cur[1] < cat.fy + 10 * s and cat.act not in ("nap", "pounce"):
        # Rình rồi vồ: quãng vồ gần đúng tới chỗ chuột (pounce đi 7 nhịp x 3 x speed)
        cat.dir = 1 if cur[0] > cat.fx else -1
        if not cat.can("pounce"):  # loài không rình vồ: chạy tới ngó
            cat.start_act("run" if cat.place == "floor" else "watch", 8)
            cc["cool"] = cat.t + COOLDOWN
            return
        cat.start_act("pounce", 22)
        cc["cool"] = cat.t + COOLDOWN
        cat.stat("cursor_pounces")
        if random.random() < 0.4:
            cat.say(random.choice(["Rình… rình…", "Bắt được con trỏ nè!", "Đứng yên đó!"]), 25, kind="happy")
