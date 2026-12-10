"""Tính năng 11: theo giờ, mùa và thời tiết.

Không cần mạng:
- Đêm (22h-6h): đội mũ ngủ.  Tháng 12: đội mũ Noel.  Dịp Tết âm lịch (từ 2 ngày trước tới mùng 5): cầm bao lì xì.
Cần mạng (mặc định TẮT, bật ở Cài đặt > "Thời tiết (cần mạng)"):
- Mỗi giờ gọi Open-Meteo một lần (miễn phí, không key). Chỉ gửi tên thành phố (lấy toạ độ) rồi toạ độ thành phố;
  không tự dò vị trí. Thành phố nhập ở menu "Thời tiết: đặt thành phố…" (lưu vào settings.json "weather_city").
- Mưa: mèo cầm ô, có giọt mưa pixel.  Nóng (>= 33 độ C): mèo lè lưỡi.  Mất mạng: bỏ qua, không báo lỗi.
"""
import datetime
import json
import random
import threading
import time
import tkinter as tk
import urllib.parse
import urllib.request
from tkinter import simpledialog

from i18n import tr

KEY = "seasons"
LABEL = "Mũ theo giờ và mùa"
DEFAULT = True
SCOPE = "each"  # main: chỉ con chính (nối Claude); each: mọi con

# Mùng 1 Tết âm lịch (Việt Nam) 2026-2036
TET = {2026: (2, 17), 2027: (2, 6), 2028: (1, 26), 2029: (2, 13), 2030: (2, 3), 2031: (1, 23), 2032: (2, 11),
       2033: (1, 31), 2034: (2, 19), 2035: (2, 8), 2036: (1, 28)}
RAIN_CODES = set(range(51, 68)) | set(range(80, 83)) | set(range(95, 100))
REFRESH = 3600

today = datetime.datetime.now  # tách ra để kiểm tra giả lập


def is_tet(d):
    md = TET.get(d.year)
    if not md:
        return False
    first = datetime.date(d.year, *md)
    return -2 <= (d.date() - first).days <= 4


def hat_for(d):
    if d.month == 12:
        return "santa"
    if d.hour >= 22 or d.hour < 6:
        return "night"
    return None


def fetch_weather(city):
    """(đang mưa, nhiệt độ) hoặc None khi lỗi / mất mạng. Chạy trong luồng phụ."""
    try:
        q = urllib.parse.urlencode({"name": city, "count": 1, "language": "vi"})
        with urllib.request.urlopen(f"https://geocoding-api.open-meteo.com/v1/search?{q}", timeout=10) as r:
            place = json.load(r)["results"][0]
        q = urllib.parse.urlencode({"latitude": round(place["latitude"], 2), "longitude": round(place["longitude"], 2),
                                    "current": "temperature_2m,precipitation,weather_code"})
        with urllib.request.urlopen(f"https://api.open-meteo.com/v1/forecast?{q}", timeout=10) as r:
            cur = json.load(r)["current"]
        rain = float(cur.get("precipitation") or 0) > 0 or int(cur.get("weather_code") or 0) in RAIN_CODES
        return rain, float(cur.get("temperature_2m") or 0)
    except Exception:
        return None


def setup(cat):
    # thời tiết dùng chung cho mọi con (chỉ con chính gọi mạng)
    if not hasattr(cat.stage, "wx"):
        cat.stage.wx = {"next": 0.0, "rain": False, "temp": None, "busy": False, "city": None, "drops": []}
    cat.wx = cat.stage.wx
    if not cat.is_main:
        return
    try:
        idx = cat.menu.index("Cài đặt") + 1
    except tk.TclError:
        idx = 0
    cat.menu.insert_command(idx, label="Thời tiết: đặt thành phố…", command=lambda: ask_city(cat))


def ask_city(cat):
    city = simpledialog.askstring(tr("Thời tiết"), tr("Thành phố của bạn (vd: Hà Nội, Đà Nẵng):"), parent=cat.root,
                                  initialvalue=cat.opt("weather_city") or "")
    if city is None:
        return
    cat.settings.set("weather_city", city.strip())
    if city.strip():
        cat.settings.set("weather", True)
        if "weather" in getattr(cat, "setting_vars", {}):
            cat.setting_vars["weather"].set(True)
    cat.wx["next"] = 0.0


def refresh(cat, city):
    wx = cat.wx

    def work():
        res = fetch_weather(city)
        if res is not None:
            wx["rain"], wx["temp"] = res
        wx["busy"] = False

    wx["busy"] = True
    threading.Thread(target=work, daemon=True).start()


def update(cat):
    wx = cat.wx
    if not cat.is_main:
        return
    city = (cat.opt("weather_city") or "").strip()
    if not cat.opt("weather") or not city:
        wx.update(rain=False, temp=None)
        return
    if city != wx["city"]:
        wx.update(city=city, next=0.0)
    t = time.monotonic()
    if t >= wx["next"] and not wx["busy"]:
        wx["next"] = t + REFRESH
        refresh(cat, city)
    # giọt mưa pixel quanh mèo
    if wx["rain"] and cat.opt("effects"):
        drops = [(x, y + 9 * cat.s) for x, y in wx["drops"] if y < 60 * cat.s]
        if random.random() < 0.8:
            drops.append((random.uniform(-70, 70) * cat.s, -40 * cat.s))
        wx["drops"] = drops[-25:]
    else:
        wx["drops"] = []


def draw(cat):
    c, s, p = cat.canvas, cat.s, cat.px
    d = today()
    surf = cat.surface()
    hx, hy = cat.cell_point(cat.head_col(), 0)
    x0, y0, x1, y1 = cat.cat_box()
    wx = cat.wx
    if surf == "floor" and cat.spin is None:
        hat = hat_for(d)
        lw = max(1, round(s))
        if hat == "santa":
            c.create_polygon(hx - 2.5 * p, hy + p, hx + 2.5 * p, hy + p, hx - cat.dir * 3 * p, hy - 3 * p,
                             fill="#e5484d", outline="#1d1b2b", width=lw)
            c.create_rectangle(hx - 3 * p, hy + 0.3 * p, hx + 3 * p, hy + 1.3 * p, fill="#fbefe0", width=0)
            c.create_oval(hx - cat.dir * 3 * p - p, hy - 4 * p, hx - cat.dir * 3 * p + p, hy - 2 * p, fill="#ffffff", width=0)
        elif hat == "night":
            c.create_polygon(hx - 2.5 * p, hy + p, hx + 2.5 * p, hy + p, hx - cat.dir * 4 * p, hy,
                             fill="#5a6fd0", outline="#1d1b2b", width=lw)
            c.create_oval(hx - cat.dir * 4 * p - 0.8 * p, hy - 0.8 * p, hx - cat.dir * 4 * p + 0.8 * p, hy + 0.8 * p,
                          fill="#ffd166", width=0)
        if is_tet(d):  # bao lì xì đỏ viền vàng cạnh chân trước
            fx = x1 - 3 * p if cat.dir > 0 else x0 + 3 * p
            c.create_rectangle(fx - 1.5 * p, y1 - 5 * p, fx + 1.5 * p, y1 - p, fill="#d62828", outline="#ffd166", width=lw)
            c.create_rectangle(fx - 0.5 * p, y1 - 3.6 * p, fx + 0.5 * p, y1 - 2.6 * p, fill="#ffd166", width=0)
        if wx["rain"]:  # ô
            ux = hx - cat.dir * 2 * p
            c.create_line(ux, hy + 4 * p, ux, hy - 5 * p, fill="#5c3a1a", width=max(2, round(1.5 * s)))
            c.create_arc(ux - 7 * p, hy - 9 * p, ux + 7 * p, hy - p, start=0, extent=180, fill="#6bcbff",
                         outline="#1d1b2b", width=lw)
        elif wx["temp"] is not None and wx["temp"] >= 33:  # nóng: lè lưỡi
            tx = hx + cat.dir * 1.5 * p
            c.create_rectangle(tx - 0.5 * p, hy + 5 * p, tx + 0.5 * p, hy + 6.5 * p, fill="#f07178", width=0)
    if wx["drops"]:
        ax, ay = cat.anchor()
        for dx, dy in wx["drops"]:
            x, y = ax + dx, ay - 40 * s + dy
            c.create_rectangle(x, y, x + max(1, round(s)), y + 4 * s, fill="#8ecbff", width=0)
