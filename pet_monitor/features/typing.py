"""Tính năng 12: gõ phím theo bạn.

Không hook bàn phím: mỗi nhịp (100 ms) lấy mẫu GetLastInputInfo, đếm số lần "có thao tác mới"
mà con trỏ chuột không nhúc nhích (để loại di chuột). Không biết phím nào, chỉ biết đang gõ nhanh.
Gõ nhanh (từ 5 nhịp có phím trong 1 giây, kéo dài 2 giây) thì mèo ngồi đập hai chân trước, nốt nhạc bay.
"""
import ctypes
from ctypes import wintypes

KEY = "typing"
LABEL = "Gõ phím theo bạn"
DEFAULT = True
SCOPE = "each"  # main: chỉ con chính (nối Claude); each: mọi con


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def last_input():
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
    return li.dwTime


def setup(cat):
    cat.ty = {"last": last_input(), "cur": cat.cursor(), "hist": [], "busy": 0}


def keys_per_second(cat):
    return sum(cat.ty["hist"][-10:])


def update(cat):
    ty = cat.ty
    now_in, cur = last_input(), cat.cursor()
    key = 1 if (now_in != ty["last"] and cur == ty["cur"] and cat.drag_off is None) else 0
    ty["last"], ty["cur"] = now_in, cur
    ty["hist"] = (ty["hist"] + [key])[-30:]
    fast = keys_per_second(cat) >= 5
    ty["busy"] = ty["busy"] + 1 if fast else max(0, ty["busy"] - 2)
    if ty["busy"] >= 20 and cat.place == "floor" and cat.mood == "idle":
        if cat.act != "type":
            cat.start_act("type", 15)
            if ty["busy"] == 20:
                cat.stat("typing_sessions")
        cat.until = cat.t + 15  # gõ tiếp thì mèo gõ tiếp
        if cat.t % 5 == 0:
            cat.emit("note", 1, ("#b69cf0", "#6bcbff", "#ffd166"), vx=0.8, vy=-1.3, life=16, spread=6)
    elif cat.act == "type" and ty["busy"] == 0:
        cat.start_act("sit", 20)
