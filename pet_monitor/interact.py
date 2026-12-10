"""Tương tác giữa các con vật (bật khi trên màn hình có từ general.interact_min con trở lên, mặc định 2).

Mỗi nhịp, với từng cặp đang rảnh trên sàn và ở gần nhau, có một xác suất nhỏ bắt đầu một trò:
- chó + mèo: chó đuổi mèo; mèo bỏ chạy, có khi leo tường trốn.
- mèo + chim: mèo rình vồ; chim giật mình bay đi.
- chó + con khác: chó chạy tới đánh hơi chào hỏi.
- cùng loài: chơi đùa nhảy quanh nhau, tim bay; hoặc nằm ngủ cạnh nhau.
- thỏ + hamster (và các con nhỏ khác): nằm ngủ chung.
- chim + con khác: bay tới đậu gần và hót.
Mỗi cặp nghỉ 40 giây giữa hai trò. Con đang bị kéo, đang leo, đang có việc với Claude thì không tham gia.
"""
import math
import random

from i18n import tr

COOLDOWN = 400      # nhịp (40 giây)
NEAR = 320          # px (nhân tỉ lệ)
CHANCE = 0.006      # mỗi nhịp, mỗi cặp


def free(p):
    return (p.place in ("floor", "ledge") and p.mood == "idle" and p.social is None and p.drag_off is None
            and not p.hidden_until and not getattr(p, "hidden_in_claude", False)
            and p.act not in ("pounce", "type"))


def pick(a, b):
    """Chọn trò cho cặp (a, b); trả (tên trò, con chủ động, con bị động) hoặc None."""
    ka, kb = a.sp.KEY, b.sp.KEY
    pair = {ka, kb}
    if pair == {"dog", "cat"}:
        dog, cat = (a, b) if ka == "dog" else (b, a)
        return ("chase", dog, cat)
    if pair == {"cat", "bird"}:
        cat, bird = (a, b) if ka == "cat" else (b, a)
        return ("stalk", cat, bird)
    if "bird" in pair and ka != kb:
        bird, other = (a, b) if ka == "bird" else (b, a)
        return ("serenade", bird, other)
    if "dog" in pair and ka != kb:
        dog, other = (a, b) if ka == "dog" else (b, a)
        return ("sniff", dog, other)
    if ka == kb:
        return (random.choice(["play", "play", "nap"]), a, b)
    if pair <= {"rabbit", "hamster", "cat"}:
        return ("nap", a, b)
    return ("play", a, b)


class Interactions:
    def __init__(self, stage):
        self.stage = stage
        self.active = []
        self.cool = {}

    def enabled(self):
        st = self.stage.settings
        return bool(st.get("general.interact")) and len(self.stage.pets) >= max(2, int(st.get("general.interact_min") or 2))

    def update(self):
        t = self.stage.ticks
        for g in list(self.active):
            if not self.run(g, t):
                self.finish(g)
        if not self.enabled():
            for g in list(self.active):
                self.finish(g)
            return
        pets = self.stage.pets
        for i in range(len(pets)):
            for j in range(i + 1, len(pets)):
                a, b = pets[i], pets[j]
                key = (id(a), id(b))
                if self.cool.get(key, 0) > t or not (free(a) and free(b)):
                    continue
                if abs(a.fx - b.fx) > NEAR * a.s or abs(a.fy - b.fy) > 40 * a.s:
                    continue
                if random.random() > CHANCE:
                    continue
                kind, x, y = pick(a, b)
                self.start(kind, x, y, t)
                self.cool[key] = t + COOLDOWN
                return  # mỗi nhịp tối đa một trò mới

    def start(self, kind, a, b, t):
        g = {"kind": kind, "a": a, "b": b, "t0": t, "until": t + {"nap": 300, "serenade": 80}.get(kind, 60)}
        a.social = b.social = g
        self.active.append(g)
        self.stage.state.bump(f"social_{kind}")
        if kind == "chase":
            a.say(tr("{name} ơi, chơi đuổi bắt không?").replace("{name}", b.name), 30)
        elif kind == "play":
            a.say(tr("Đuổi theo nè!"), 25)
        elif kind == "nap":
            b.say(tr("Ngủ chung cho ấm~"), 30)
        elif kind == "sniff":
            b.say(tr("Chào bạn mới!"), 25)
        elif kind == "stalk":
            a.start_act("pounce", 22)
            a.dir = 1 if b.fx > a.fx else -1
        elif kind == "serenade":
            from species import bird
            if b.place in ("floor", "ledge"):
                bird.take_off(a, (b.fx + 50 * a.s * (1 if b.fx < a.fx else -1), b.fy, b.win if b.place == "ledge" else None))

    def finish(self, g):
        for p in (g["a"], g["b"]):
            if p.social is g:
                p.social = None
                if p.place in ("floor", "ledge") and p.act in ("run", "walk", "hop", "wag"):
                    p.start_act("sit", 20)
        if g in self.active:
            self.active.remove(g)

    def run(self, g, t):
        """Một nhịp của trò; trả False khi xong."""
        a, b, kind = g["a"], g["b"], g["kind"]
        if t >= g["until"] or a not in self.stage.pets or b not in self.stage.pets:
            return False
        if a.drag_off is not None or b.drag_off is not None:
            return False
        s = a.s
        dx = b.fx - a.fx
        if kind == "chase":
            if a.place == "floor":
                a.dir = 1 if dx > 0 else -1
                a.act, a.until = "run", a.t + 3
            if b.place == "floor":
                b.dir = 1 if dx > 0 else -1  # chạy cùng chiều, tránh xa
                b.act, b.until = "run", b.t + 3
                if b.climb_ok() and random.random() < 0.03:
                    left, top, right, bottom = b.area
                    if b.fx < left + 80 * s or b.fx > right - 80 * s:
                        b.start_climb("wallR" if b.dir > 0 else "wallL")
                        b.say(b.line("climb"), 25)
                        return False
            if abs(dx) < 30 * s and t - g["t0"] > 10:
                a.emit("heart", 3, ("#f49ac1",), spread=10, vy=-1.4, life=16)
                return False
        elif kind == "stalk":
            if a.act != "pounce" and t - g["t0"] > 4:
                return False
            if a.step == 12 and b.place in ("floor", "ledge"):
                from species import bird
                bird.take_off(b)
                b.say(b.line("startle") or "!", 15)
        elif kind == "sniff":
            if abs(dx) > 26 * s:
                a.dir = 1 if dx > 0 else -1
                a.act, a.until = "walk", a.t + 3
            else:
                a.act, a.until = "sniff" if a.sp.KEY == "dog" else "sit", a.t + 3
                b.dir = -a.dir
                b.act, b.until = "sit", b.t + 3
                if t % 8 == 0:
                    a.emit("heart", 1, ("#ffd166",), vy=-1.2, life=14)
        elif kind == "play":
            if abs(dx) > 40 * s:
                for p, other in ((a, b), (b, a)):
                    p.dir = 1 if other.fx > p.fx else -1
                    p.act, p.until = "hop", p.t + 3
            else:
                for p in (a, b):
                    if (t // 6) % 2 == 0:
                        p.act, p.until = "hop", p.t + 3
                        p.dir *= -1 if random.random() < 0.3 else 1
                if t % 5 == 0:
                    a.emit("heart", 2, ("#f49ac1", "#ff6b8b"), spread=14, vy=-1.6, life=18)
        elif kind == "nap":
            if abs(dx) > 34 * s:
                a.dir = 1 if dx > 0 else -1
                a.act, a.until = "walk", a.t + 3
                b.act, b.until = "sit", b.t + 3
            else:
                for p in (a, b):
                    if p.act != "nap":
                        p.start_act("nap", 300)
                if t % 14 == 0:
                    a.emit("heart", 1, ("#f49ac1",), vy=-0.8, life=20)
        elif kind == "serenade":
            if a.place != "fly" and a.act != "sing":
                a.start_act("sing", 40)
            if b.place == "floor" and b.act not in ("nap",):
                b.dir = 1 if a.fx > b.fx else -1
                b.act, b.until = "sit", b.t + 3
        return True
