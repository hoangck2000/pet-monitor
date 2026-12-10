"""Tính năng 6: đồ chơi (cuộn len, chuột đồ chơi).

- Mỗi đồ chơi là một cửa sổ trong suốt nhỏ, luôn nằm trên (cùng kỹ thuật với cửa sổ mèo).
- Vật lý: trọng lực, ma sát sàn, nảy ở sàn / tường / trần (hệ số 0,6), luôn kẹp trong màn hình.
- Mèo đuổi theo, chạm thì đá bay đi; chơi 20-60 giây rồi chán, nằm ngủ cạnh đồ chơi.
- Menu chuột phải: Thả cuộn len / Thả chuột đồ chơi / Cất đồ chơi. Tối đa 2 món.
- Kéo và ném đồ chơi bằng chuột. Chơi xong một lượt: ghi "plays" vào desktop-events.json để mod cộng XP.
"""
import math
import random
import time
import tkinter as tk

KEY = "toys"
LABEL = "Đồ chơi"
DEFAULT = True
SCOPE = "each"  # đồ chơi dùng chung (stage.toys); mọi con đều đuổi được; con chính lo vật lý

KEYCOLOR = "#010203"
BOUNCE = 0.6
MAX_TOYS = 2
PLAY_TICKS = (200, 600)   # một lượt chơi: 20-60 giây
BORED_TICKS = 1200        # chán rồi: 2 phút sau mới tự chơi tiếp
GRAVITY = 1.6


class Toy:
    def __init__(self, cat, kind, x, y):
        self.cat, self.kind = cat, kind
        s = cat.s
        self.r = {"yarn": 11, "ball": 10}.get(kind, 9) * s
        self.x, self.y, self.vx, self.vy = float(x), float(y), 0.0, 0.0
        self.prev = (self.x, self.y)
        self.angle = 0.0
        self.size = round(36 * s)
        self.drag = None
        self.hist = []
        w = self.win = tk.Toplevel(cat.stage.root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.configure(bg=KEYCOLOR)
        w.attributes("-transparentcolor", KEYCOLOR)
        self.canvas = tk.Canvas(w, width=self.size, height=self.size, bg=KEYCOLOR, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.shown = None
        self.place(1.0)

    # --- chuột: kéo, ném ---
    def on_press(self, ev):
        self.drag = (ev.x_root - self.x, ev.y_root - self.y)
        self.hist = []

    def on_drag(self, ev):
        if self.drag is None:
            return
        self.x, self.y = ev.x_root - self.drag[0], ev.y_root - self.drag[1]
        self.vx = self.vy = 0.0
        self.prev = (self.x, self.y)
        self.hist = (self.hist + [(time.perf_counter(), self.x, self.y)])[-5:]
        self.place(1.0)

    def on_release(self, _ev):
        self.drag = None
        h = self.hist
        if len(h) >= 2 and time.perf_counter() - h[-1][0] < 0.12:
            dt = max(h[-1][0] - h[0][0], 0.008)
            k = 0.1 / dt  # px/giây -> px/nhịp
            self.vx = max(-60.0, min(60.0, (h[-1][1] - h[0][1]) * k)) * self.cat.s
            self.vy = max(-60.0, min(60.0, (h[-1][2] - h[0][2]) * k)) * self.cat.s
        excite(self.cat, self)  # thả / ném đồ chơi: mèo hứng lên chơi

    # --- vật lý (mỗi nhịp logic) ---
    def step(self):
        self.prev = (self.x, self.y)
        if self.drag is not None:
            return
        left, top, right, bottom = self.cat.area
        r = self.r
        self.vy += GRAVITY * self.cat.s
        self.x += self.vx
        self.y += self.vy
        if self.y + r >= bottom:
            self.y = bottom - r
            self.vy = -self.vy * BOUNCE if abs(self.vy) > 3 * self.cat.s else 0.0
            self.vx *= 0.9  # ma sát sàn
            if abs(self.vx) < 0.2:
                self.vx = 0.0
        if self.y - r <= top:
            self.y, self.vy = top + r, abs(self.vy) * BOUNCE
        if self.x - r <= left:
            self.x, self.vx = left + r, abs(self.vx) * BOUNCE
        elif self.x + r >= right:
            self.x, self.vx = right - r, -abs(self.vx) * BOUNCE
        self.angle += self.vx / max(r, 1)  # lăn

    def on_floor(self):
        return self.y + self.r >= self.cat.area[3] - 2

    # --- vẽ (mỗi khung, nội suy vị trí) ---
    def place(self, a):
        x = self.prev[0] + (self.x - self.prev[0]) * a
        y = self.prev[1] + (self.y - self.prev[1]) * a
        pos = (int(x - self.size / 2), int(y - self.size / 2))
        if pos != self.shown:
            self.shown = pos
            self.win.geometry(f"{self.size}x{self.size}+{pos[0]}+{pos[1]}")

    def draw(self, a):
        self.place(a)
        c, s, m = self.canvas, self.cat.s, self.size / 2
        c.delete("all")
        r = self.r
        if self.kind == "ball":  # bóng tennis
            c.create_oval(m - r, m - r, m + r, m + r, fill="#c8e64b", outline="#6b7d1e", width=max(1, round(s)))
            a = self.angle
            c.create_arc(m - r * 1.6 + math.cos(a) * r * 0.3, m - r, m + r * 0.2 + math.cos(a) * r * 0.3, m + r,
                         start=-60, extent=120, style="arc", outline="#ffffff", width=max(1, round(1.5 * s)))
            c.create_arc(m - r * 0.2 - math.cos(a) * r * 0.3, m - r, m + r * 1.6 - math.cos(a) * r * 0.3, m + r,
                         start=120, extent=120, style="arc", outline="#ffffff", width=max(1, round(1.5 * s)))
        elif self.kind == "yarn":
            c.create_oval(m - r, m - r, m + r, m + r, fill="#e5484d", outline="#8c1f2a", width=max(1, round(s)))
            for i in range(3):  # sọc len xoay theo khi lăn
                ang = self.angle + i * math.pi / 3
                dx, dy = math.cos(ang) * r * 0.85, math.sin(ang) * r * 0.85
                c.create_line(m - dx, m - dy, m + dx, m + dy, fill="#ff9aa2", width=max(1, round(1.5 * s)))
            tail = self.angle + math.pi / 4  # sợi len thòng ra
            c.create_line(m + math.cos(tail) * r, m + math.sin(tail) * r, m + math.cos(tail) * (r + 6 * s),
                          m + math.sin(tail) * (r + 6 * s) + 3 * s, fill="#e5484d", width=max(1, round(1.5 * s)))
        else:
            d = -1 if self.vx < -0.3 else 1
            c.create_oval(m - r, m - r * 0.6, m + r, m + r * 0.6, fill="#9aa0b5", outline="#4a4f63", width=max(1, round(s)))
            c.create_oval(m + d * r * 0.2 - 3 * s, m - r * 0.9, m + d * r * 0.2 + 3 * s, m - r * 0.3, fill="#f49ac1", outline="#4a4f63")
            c.create_oval(m + d * r - 2 * s, m - 2 * s, m + d * r + 2 * s, m + 2 * s, fill="#f49ac1", width=0)
            c.create_line(m - d * r, m, m - d * (r + 7 * s), m - 4 * s, fill="#4a4f63", width=max(1, round(1.5 * s)),
                          smooth=True)

    def destroy(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass


# ---------- Gắn vào mèo ----------
def setup(cat):
    if not hasattr(cat.stage, "toys"):
        cat.stage.toys = []
    cat.toy_play = None        # lượt chơi đang diễn ra: {"until", "kicks"}
    cat.toy_bored_until = 0
    cat.toy_kick_cd = 0
    try:
        idx = cat.menu.index("Cho ăn") + 1
    except tk.TclError:
        idx = 0
    cat.menu.insert_command(idx, label="Cất đồ chơi", command=lambda: clear(cat))
    cat.menu.insert_command(idx, label="Thả chuột đồ chơi", command=lambda: drop_toy(cat, "mouse"))
    cat.menu.insert_command(idx, label="Thả bóng", command=lambda: drop_toy(cat, "ball"))
    cat.menu.insert_command(idx, label="Thả cuộn len", command=lambda: drop_toy(cat, "yarn"))


def drop_toy(cat, kind):
    if not cat.opt(KEY):
        cat.settings.set(KEY, True)
        if KEY in getattr(cat, "setting_vars", {}):
            cat.setting_vars[KEY].set(True)
    if len(cat.stage.toys) >= MAX_TOYS:
        cat.stage.toys.pop(0).destroy()
    left, top, right, bottom = cat.area
    x = min(max(cat.fx + cat.dir * 180 * cat.s, left + 40), right - 40)
    y = max(top + 40, min(cat.fy, bottom) - 260 * cat.s)
    toy = Toy(cat, kind, x, y)
    toy.vx = random.uniform(-3, 3) * cat.s
    cat.stage.toys.append(toy)
    cat.say({"yarn": "Ồ! Đồ chơi kìa!", "ball": "Bóng! Bóng!"}.get(kind, "Chuột! Chuột!"), 30, kind="happy")
    excite(cat, toy)


def clear(cat):
    for t in cat.stage.toys:
        t.destroy()
    cat.stage.toys = []
    end_play(cat, nap=False)


def excite(cat, toy):
    cat.toy_bored_until = 0
    if cat.toy_play is None:
        cat.toy_play = {"until": cat.t + random.randint(*PLAY_TICKS), "kicks": 0, "target": toy}
    else:
        cat.toy_play["target"] = toy


def end_play(cat, nap=True):
    play = cat.toy_play
    cat.toy_play = None
    if play is None:
        return
    cat.toy_bored_until = cat.t + BORED_TICKS
    if play["kicks"] > 0:
        cat.bump_event("plays")  # mod cộng XP
        cat.stat("plays")
    if nap and cat.place == "floor":
        cat.say(random.choice(["Chơi mệt rồi… ngủ chút", "Hết hứng rồi, nằm đây thôi"]), 35)
        cat.start_act("nap", random.randint(200, 400))


def off(cat):
    if cat.is_main and cat.stage.toys:
        clear(cat)


def update(cat):
    toys = [t for t in cat.stage.toys if t.win.winfo_exists()]
    cat.stage.toys = toys
    if cat is owner(cat):  # một con lo vật lý cho mọi đồ chơi
        for t in toys:
            t.step()
    if not (cat.can("kick") or cat.can("fetch")):
        return
    if not toys:
        cat.toy_play = None
        return
    # Rảnh và không chán: đôi khi tự đi chơi
    if cat.toy_play is None and cat.t >= cat.toy_bored_until and cat.mood == "idle" and cat.place == "floor" \
            and cat.act not in ("nap",) and random.random() < 0.01:
        excite(cat, random.choice(toys))
    play = cat.toy_play
    if play is None:
        return
    if cat.t >= play["until"]:
        end_play(cat)
        return
    if cat.mood != "idle" or cat.place != "floor":
        return  # Claude đang có việc / mèo đang leo, bay: tạm dừng
    toy = play["target"] if play["target"] in toys else toys[0]
    play["target"] = toy
    dx = toy.x - cat.fx
    near = abs(dx) < (14 * cat.px / 5 + toy.r)
    cat.dir = 1 if dx > 0 else -1
    if toy.drag is not None or (not toy.on_floor() and toy.y < cat.area[3] - 140 * cat.s):
        cat.act, cat.until = "watch", cat.t + 5  # đồ chơi đang bay cao / đang bị cầm: nhìn theo
        return
    if near and cat.toy_kick_cd <= cat.t:
        # Đá: bay theo hướng mèo nhìn, cộng chút ngẫu nhiên
        if cat.can("fetch"):  # chó: tha về phía con trỏ (chỗ bạn)
            cat.dir = 1 if cat.cursor()[0] > cat.fx else -1
            if random.random() < 0.25:
                cat.say("Tha về cho bạn nè!", 20, kind="happy")
        toy.vx = cat.dir * random.uniform(8, 18) * cat.s
        toy.vy = -random.uniform(5, 14) * cat.s
        play["kicks"] += 1
        cat.toy_kick_cd = cat.t + 8
        cat.start_act("hop", 8)
        cat.emit("spark", 3, ("#ffd166", "#ffffff"), at=(toy.x, toy.y), spread=6, vy=-1.0, life=8)
        if random.random() < 0.15:
            cat.say(random.choice(["Bắt được rồi!", "Đá nè!", "Hehe~"]), 20, kind="happy")
    elif not near and cat.act != "hop":
        cat.act, cat.until = ("run" if abs(dx) > 120 * cat.s else "walk"), cat.t + 10


def owner(cat):
    return next((p for p in cat.stage.pets if not p.hidden_until and not getattr(p, "hidden_in_claude", False)), None)


def draw(cat):
    if cat is owner(cat):
        for t in cat.stage.toys:
            t.draw(cat.alpha)
