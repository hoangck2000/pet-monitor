"""Tính năng 4: báo pin yếu và hẹn giờ (Pomodoro).

- Pin dưới 20% và không cắm sạc: mèo kéo cục pin pixel đỏ ra, nhắc cắm sạc (nhắc lại mỗi 10 phút, tự tắt khi cắm).
- Menu "Hẹn giờ": 5 / 15 / 25 phút, hoặc Hủy. Đang hẹn thì có đồng hồ đếm ngược nhỏ cạnh mèo.
- Hết giờ: mèo ra giữa đáy màn hình gõ chuông 15 giây. Bấm vào chuông để tắt.
- Không đọc thông báo của ứng dụng khác.
"""
import ctypes
import random
import time
import tkinter as tk
from ctypes import wintypes

KEY = "notify"
LABEL = "Báo pin và hẹn giờ"
DEFAULT = True
SCOPE = "main"  # main: chỉ con chính (nối Claude); each: mọi con

LOW = 20            # % pin coi là yếu
BATTERY_REPEAT = 600
RING_SECONDS = 15
TIMERS = (5, 15, 25)


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", wintypes.BYTE), ("BatteryFlag", wintypes.BYTE), ("BatteryLifePercent", wintypes.BYTE),
                ("SystemStatusFlag", wintypes.BYTE), ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]


def battery():
    """(phần trăm, đang cắm sạc) hoặc None nếu máy không có pin."""
    st = SYSTEM_POWER_STATUS()
    if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
        return None
    flag, pct = st.BatteryFlag & 0xFF, st.BatteryLifePercent & 0xFF
    if flag & 128 or pct == 255:  # không có pin / không rõ
        return None
    return pct, (st.ACLineStatus & 0xFF) == 1


now = time.monotonic  # tách ra để kiểm tra giả lập


def setup(cat):
    cat.nt = {"timer_end": None, "timer_min": 0, "ring_until": 0.0, "bat_next": 0.0, "bat_show_until": 0.0,
              "bat_pct": None, "bat_check": 0.0}
    cat.timer_var = tk.IntVar(master=cat.root, value=0)
    sub = tk.Menu(cat.menu, tearoff=0)
    for m in TIMERS:
        sub.add_radiobutton(label=f"{m} phút" + (" (Pomodoro)" if m == 25 else ""), variable=cat.timer_var, value=m,
                            command=lambda m=m: start_timer(cat, m))
    sub.add_radiobutton(label="Hủy hẹn giờ", variable=cat.timer_var, value=0, command=lambda: cancel(cat))
    try:
        idx = cat.menu.index("Cài đặt") + 1
    except tk.TclError:
        idx = 0
    cat.menu.insert_cascade(idx, label="Hẹn giờ", menu=sub)
    cat.canvas.tag_bind("nt_bell", "<Button-1>", lambda _e: stop_ring(cat))


def start_timer(cat, minutes):
    n = cat.nt
    n.update(timer_end=now() + minutes * 60, timer_min=minutes, ring_until=0.0)
    cat.timer_var.set(minutes)
    cat.say(f"Hẹn {minutes} phút nha, {{name}} canh giờ cho!", 35, kind="happy")


def cancel(cat):
    cat.nt.update(timer_end=None, ring_until=0.0)
    cat.timer_var.set(0)


def stop_ring(cat):
    cat.nt["ring_until"] = 0.0
    cat.say("Ừ, tắt chuông rồi~", 25)


def off(cat):
    if getattr(cat, "nt", None):
        cat.nt.update(ring_until=0.0, bat_show_until=0.0)


def update(cat):
    n, t = cat.nt, now()
    # --- hẹn giờ ---
    if n["timer_end"] is not None and t >= n["timer_end"]:
        n.update(timer_end=None, ring_until=t + RING_SECONDS)
        cat.timer_var.set(0)
        cat.say(f"Reng reng! Hết {n['timer_min']} phút rồi!", 60, kind="levelup")
        cat.stat("timers_done")
    # --- pin (đọc mỗi 30 giây) ---
    if t >= n["bat_check"]:
        n["bat_check"] = t + 30
        b = battery()
        n["bat_pct"] = b
        if b is None or b[1] or b[0] >= LOW:
            n["bat_show_until"] = 0.0
            n["bat_next"] = 0.0 if (b is None or b[1]) else n["bat_next"]
        elif t >= n["bat_next"]:
            n["bat_next"] = t + BATTERY_REPEAT
            n["bat_show_until"] = t + 20
            cat.say(f"Pin còn {b[0]}% thôi, cắm sạc đi nè!", 50, kind="oops")
            cat.stat("battery_warnings")
    if t < n["ring_until"] or t < n["bat_show_until"]:
        go_center(cat)


def go_center(cat):
    from core import CLIMB
    left, top, right, bottom = cat.area
    cx = (left + right) / 2
    if cat.place in CLIMB:
        cat.drop()
    elif cat.place == "ledge":
        cat.leap(cx, bottom)
    elif cat.place == "floor":
        if abs(cat.fx - cx) > 20 * cat.s:
            cat.dir = 1 if cx > cat.fx else -1
            cat.act, cat.until = "run", cat.t + 5
        else:
            cat.act, cat.until = "sit", cat.t + 5


BELL = [
    "...x...",
    "..xxx..",
    ".xxxxx.",
    ".xxxxx.",
    ".xxxxx.",
    "xxxxxxx",
    "...x...",
]
BATTERY = [
    ".xx.......",
    "xxxxxxxxxx",
    "x........x",
    "x.rr.....x",
    "x.rr.....x",
    "x........x",
    "xxxxxxxxxx",
]


def draw(cat):
    n, t = cat.nt, now()
    c, s, q = cat.canvas, cat.s, max(2, round(2 * cat.s))
    x0, y0, x1, y1 = cat.cat_box()
    if n["timer_end"] is not None:  # đồng hồ đếm ngược nhỏ dưới chân mèo
        left = max(0, int(n["timer_end"] - t))
        c.create_text((x0 + x1) / 2 + 1, y1 + 2 * s + 1, text=f"⏰ {left // 60}:{left % 60:02d}", fill="#07080f",
                      font=("Segoe UI Semibold", 9), anchor="n")
        c.create_text((x0 + x1) / 2, y1 + 2 * s, text=f"⏰ {left // 60}:{left % 60:02d}", fill="#ffd166",
                      font=("Segoe UI Semibold", 9), anchor="n")
    if cat.surface() != "floor":
        return
    side = x1 + 4 * s if cat.dir > 0 else x0 - 4 * s - 10 * q
    if t < n["ring_until"]:  # chuông lắc
        sx = side + random.choice((-1, 0, 1)) * q
        sy = y1 - 8 * q
        cat.pix(BELL, sx, sy, q, "#ffd166")
        c.addtag_overlapping("nt_bell", sx, sy, sx + 7 * q, sy + 7 * q)  # bấm vào chuông để tắt
        for k in range(2):
            c.create_arc(sx - 4 * q - k * 2 * q, sy - k * 2 * q, sx + 11 * q + k * 2 * q, sy + 7 * q + k * 2 * q,
                         start=30, extent=120, style="arc", outline="#fff3b0", width=max(1, round(s)), tags=("nt_bell",))
    elif t < n["bat_show_until"]:
        sy = y1 - 7 * q
        cat.pix([r.replace("r", ".") for r in BATTERY], side, sy, q, "#e9ecf5")
        if (cat.t // 4) % 2 == 0:  # vạch đỏ nhấp nháy
            cat.pix([r.replace("x", ".").replace("r", "x") for r in BATTERY], side, sy, q, "#f07178")

