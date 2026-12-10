"""Con non: nhỏ bằng 3/5 mẹ, cùng loài, cùng bộ lông, đi dưới sàn theo mẹ cách khoảng 60 px,
thỉnh thoảng đuổi nhau; bấm vào thì kêu, tim bay. Mỗi con non là một cửa sổ trong suốt riêng."""
import random
import tkinter as tk

KEYCOLOR = "#010203"
GAP = 60


class Baby:
    def __init__(self, mom, idx):
        self.mom, self.idx = mom, idx
        self.kp = max(2, round(mom.px * 3 / 5))
        self.w, self.h = 16 * self.kp, 10 * self.kp
        left, top, right, bottom = mom.area
        self.x = float(min(max(mom.fx - (idx + 1) * GAP * mom.s, left + 30), right - 30))
        self.prev_x = self.x
        self.dir = mom.dir
        self.act, self.until, self.t, self.step_n = "sit", 0, random.randint(0, 50), 0
        self.chase = None
        self.shown = None
        self.place, self.lift, self.mood, self.sub, self.hover = "floor", 0, "idle", 0, 0
        w = self.win = tk.Toplevel(mom.stage.root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.configure(bg=KEYCOLOR)
        w.attributes("-transparentcolor", KEYCOLOR)
        self.canvas = tk.Canvas(w, width=self.w, height=self.h, bg=KEYCOLOR, highlightthickness=0, bd=0)
        self.canvas.pack()
        self.canvas.bind("<Button-1>", lambda _e: self.poke())

    # các hàm loài dùng khi chọn khung hình
    @property
    def step(self):
        return self.step_n

    @property
    def sp(self):
        return self.mom.sp

    def sitting_pose(self, acts):
        return self.act in acts

    def excited(self):
        return self.act == "hop"

    def eyes_closed(self):
        return self.act == "nap"

    def poke(self):
        self.act, self.until = "hop", self.t + 8
        mom = self.mom
        mom.emit("heart", 4, ("#f49ac1", "#ffb3d1"), at=(self.x, mom.area[3] - self.h), spread=8, vy=-1.6, life=18)
        mom.say(mom.line("pet") or "♥", 25, kind="pet")
        mom.stat("baby_pets")

    def advance(self):  # Pet.logic gọi mỗi nhịp
        self.t += 1
        self.step_n += 1
        self.prev_x = self.x
        mom, s = self.mom, self.mom.s
        left, top, right, bottom = mom.area
        home = mom.fx if mom.place == "floor" else getattr(self, "home", mom.fx)
        if mom.place == "floor":
            self.home = mom.fx
        target = home - mom.dir * (self.idx + 1) * GAP * s
        speed = 2.4 * s * mom.sp.SPEED
        others = [b for b in mom.babies if b is not self]
        if self.chase is not None:
            target = self.chase.x
            speed = 4.5 * s
            if abs(self.chase.x - self.x) < 14 * s or self.t >= self.until:
                self.chase = None
                self.act, self.until = "sit", self.t + 20
        elif self.t >= self.until and others and random.random() < 0.01:
            self.chase = random.choice(others)
            self.until = self.t + 60
            mom.stat("baby_chases")
        dx = target - self.x
        if abs(dx) > 8 * s and self.act != "hop":
            self.dir = 1 if dx > 0 else -1
            self.x += self.dir * min(abs(dx), speed * (2 if abs(dx) > 200 * s else 1))
            self.act = "walk"
        elif self.act == "walk":
            self.act, self.until = "sit", self.t + random.randint(20, 60)
        if self.act == "hop" and self.t >= self.until:
            self.act = "sit"
        if mom.act == "nap" and self.act == "sit":
            self.act = "nap"
        self.lift = [0, 1, 2, 2, 1, 0, 0, 0][self.t % 8] if self.act == "hop" else 0
        self.x = min(max(self.x, left + self.w / 2), right - self.w / 2)

    def draw(self, alpha):
        mom = self.mom
        x = self.prev_x + (self.x - self.prev_x) * alpha
        bottom = mom.area[3]
        pos = (int(x - self.w / 2), int(bottom - self.h - self.lift * self.kp))
        if pos != self.shown:
            self.shown = pos
            self.win.geometry(f"{self.w}x{self.h}+{pos[0]}+{pos[1]}")
        c, p = self.canvas, self.kp
        c.delete("all")
        rows = list(mom.sp.rows(self))
        if self.dir < 0:
            rows = [r[::-1] for r in rows]
        pal = mom.pal
        for y, row in enumerate(rows):
            i = 0
            while i < len(row):
                ch = row[i]
                if ch == "." or ch not in pal:
                    i += 1
                    continue
                n = 1
                while i + n < len(row) and row[i + n] == ch:
                    n += 1
                c.create_rectangle(i * p, y * p, (i + n) * p, (y + 1) * p, fill=pal[ch], width=0)
                i += n

    def destroy(self):
        try:
            self.win.destroy()
        except tk.TclError:
            pass

