"""Tính năng 1: nhắc nghỉ ngơi.

- Đo thời gian làm việc bằng GetLastInputInfo (chỉ biết lúc nào có gõ phím / di chuột, không ghi phím nào).
- Rảnh từ 5 phút trở lên thì coi là đã nghỉ, đếm lại từ đầu.
- Làm liên tục đủ break_minutes (mặc định 50) thì mèo chạy ra giữa đáy màn hình giơ biển "Nghỉ 5 phút nha!".
  Nhắc lại mỗi 2 phút, tối đa 3 lần. Bấm vào biển để hoãn 10 phút.
- Đi nghỉ đủ 5 phút sau khi được nhắc: lúc quay lại mèo khen và tung tim.
- Không nhắc khi đang chạy ứng dụng toàn màn hình (game, phim, trình chiếu).
"""
import ctypes
import time
import tkinter as tk

from i18n import tr
from ctypes import wintypes

KEY = "break_reminder"
LABEL = "Nhắc nghỉ ngơi"
DEFAULT = True
SCOPE = "main"  # main: chỉ con chính (nối Claude); each: mọi con

BREAK_IDLE = 300      # rảnh từng này giây = đã nghỉ
REPEAT = 120          # nhắc lại sau mỗi 2 phút
MAX_REMIND = 3        # tối đa 3 lần rồi thôi
SNOOZE = 600          # bấm biển: hoãn 10 phút
SIGN_SECONDS = 40     # biển giơ lên bao lâu mỗi lần nhắc
CHOICES = (30, 50, 90)


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def idle_seconds():
    """Số giây kể từ lần cuối có gõ phím hoặc di chuột."""
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)):
        return 0.0
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000


def fullscreen_busy():
    """Đang chạy game / phim / trình chiếu toàn màn hình (SHQueryUserNotificationState)."""
    state = ctypes.c_int(0)
    try:
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) != 0:
            return False
    except Exception:
        return False
    return state.value in (2, 3, 4)  # QUNS_BUSY, QUNS_RUNNING_D3D_FULL_SCREEN, QUNS_PRESENTATION_MODE


now = time.monotonic  # tách ra để bài kiểm tra giả lập thời gian


def setup(cat):
    cat.rest = {"worked": 0.0, "last": now(), "reminded": 0, "next_at": None, "sign_until": 0.0,
                "away": False, "was_reminded": False, "snooze_until": 0.0}
    # Menu "Nhắc nghỉ": 30 / 50 / 90 phút / Tắt (ngay sau "Cài đặt")
    minutes = int(cat.opt("break_minutes") or 50)
    cat.rest_var = tk.IntVar(master=cat.root, value=minutes if cat.opt(KEY) else 0)
    sub = tk.Menu(cat.menu, tearoff=0)
    for m in CHOICES:
        sub.add_radiobutton(label=f"Sau {m} phút", variable=cat.rest_var, value=m, command=lambda m=m: choose(cat, m))
    sub.add_command(label="Số phút khác…", command=lambda: open_page(cat))
    sub.add_separator()
    sub.add_radiobutton(label="Tắt", variable=cat.rest_var, value=0, command=lambda: choose(cat, 0))
    try:
        idx = cat.menu.index("Cài đặt") + 1
    except tk.TclError:
        idx = 0
    cat.menu.insert_cascade(idx, label="Nhắc nghỉ", menu=sub)
    cat.canvas.tag_bind("rest_sign", "<Button-1>", lambda _e: snooze(cat))


def open_page(cat):
    cat.stage.open_settings()
    cat.stage.settings_win.show_page("reminders")


def choose(cat, minutes):
    if minutes:
        cat.settings.values.setdefault("reminders", {})["break_minutes"] = minutes  # lưu cùng lần set dưới
    cat.settings.set(KEY, bool(minutes))
    if KEY in getattr(cat, "setting_vars", {}):
        cat.setting_vars[KEY].set(bool(minutes))
    cat.rest.update(worked=0.0, reminded=0, next_at=None, sign_until=0.0)


def snooze(cat):
    r = cat.rest
    r.update(snooze_until=now() + SNOOZE, sign_until=0.0, next_at=None, reminded=0)
    cat.say("Ừ, 10 phút nữa {name} nhắc lại nha", 40, kind="rest")


def update(cat):
    r = cat.rest
    t = now()
    dt = min(max(t - r["last"], 0.0), 5.0)
    r["last"] = t
    idle = idle_seconds()

    if idle >= BREAK_IDLE:  # đang nghỉ: đếm lại từ đầu
        r.update(away=True, worked=0.0, reminded=0, next_at=None, sign_until=0.0)
        return
    if r["away"] and idle < 5:  # vừa quay lại
        r["away"] = False
        if r["was_reminded"]:
            r["was_reminded"] = False
            cat.say("Giỏi lắm! Nghỉ ngơi xong rồi, làm tiếp nào~", 50, kind="rest")
            cat.emit("heart", 8, ("#7ee0c3", "#f49ac1", "#ffb3d1"), spread=18, vx=1.5, vy=-2.0, life=24)
            cat.stat("breaks_taken")

    r["worked"] += dt
    limit = int(cat.opt("break_minutes") or 50) * 60
    if r["worked"] >= limit and t >= r["snooze_until"] and r["reminded"] < MAX_REMIND:
        if r["next_at"] is None or t >= r["next_at"]:
            quiet = getattr(cat.stage, "quiet", None)
            if fullscreen_busy() or (quiet is not None and quiet.level):  # phim / game / trình chiếu / không làm phiền: để sau
                r["next_at"] = t + 60
            else:
                r["reminded"] += 1
                r["was_reminded"] = True
                r["next_at"] = t + REPEAT
                r["sign_until"] = t + SIGN_SECONDS
                cat.stat("break_reminders")
    if t < r["sign_until"]:
        go_center(cat)


def go_center(cat):
    """Ra giữa đáy màn hình rồi ngồi giơ biển."""
    from core import CLIMB
    left, top, right, bottom = cat.area
    cx = (left + right) / 2
    if cat.place in CLIMB:
        cat.drop()
    elif cat.place == "ledge":
        cat.leap(cx, bottom)
    elif cat.place == "floor":
        if abs(cat.fx - cx) > 20 * cat.s:
            cat.act, cat.until = "walk", cat.t + 50
            cat.dir = 1 if cx > cat.fx else -1
        else:
            cat.act, cat.until = "sit", cat.t + 20


def draw(cat):
    if now() >= cat.rest["sign_until"]:
        return
    c, s = cat.canvas, cat.s
    x0, y0, x1, y1 = cat.cat_box()
    if cat.surface() != "floor":
        return
    cx = (x0 + x1) / 2
    bob = round(abs(((cat.t + cat.alpha) % 10) - 5) / 5 * 2 * s)  # biển nhún nhẹ
    t1 = c.create_text(-999, -999, text=tr("Nghỉ 5 phút nha!"), font=("Segoe UI Black", 12), anchor="nw")
    t2 = c.create_text(-999, -999, text=tr("bấm vào đây để hoãn 10 phút"), font=("Segoe UI", 8), anchor="nw")
    (a0, b0, a1, b1), (c0, d0, c1, d1) = c.bbox(t1), c.bbox(t2)
    c.delete(t1, t2)
    pad = round(9 * s)
    bw = max(a1 - a0, c1 - c0) + 2 * pad
    bh = (b1 - b0) + (d1 - d0) + 2 * pad
    left = min(max(3, cx - bw / 2), cat.W - bw - 3)
    top = max(3, y0 - bh - round(22 * s) + bob)
    post = round(3 * s)
    tag = ("rest_sign",)
    # hai cán gỗ xuống tới tay mèo
    for px_ in (left + bw * 0.3, left + bw * 0.7):
        c.create_rectangle(px_ - post, top + bh, px_ + post, y0 + round(8 * s), fill="#5c3a1a", width=0, tags=tag)
    c.create_rectangle(left + 3 * s, top + 3 * s, left + bw + 3 * s, top + bh + 3 * s, fill="#07080f", width=0, tags=tag)
    c.create_rectangle(left, top, left + bw, top + bh, fill="#8a5a2b", outline="#5c3a1a", width=max(2, round(2 * s)), tags=tag)
    c.create_rectangle(left + 4 * s, top + 4 * s, left + bw - 4 * s, top + bh - 4 * s, fill="#103a33", outline="#7ee0c3",
                       width=max(1, round(s)), tags=tag)
    c.create_text(left + bw / 2, top + pad, text=tr("Nghỉ 5 phút nha!"), fill="#eafff8", font=("Segoe UI Black", 12),
                  anchor="n", tags=tag)
    c.create_text(left + bw / 2, top + bh - pad, text=tr("bấm vào đây để hoãn 10 phút"), fill="#9fe6cf",
                  font=("Segoe UI", 8), anchor="s", tags=tag)
