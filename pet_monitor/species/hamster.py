"""Hamster: nhỏ, chạy lon ton từng đợt, chạy trong bánh xe, nhét đồ ăn vào má phồng,
cuộn tròn ngủ, đứng lên ngó nghiêng; không leo tường."""
import math
import random

from species import put

KEY = "hamster"
NAME = {"vi": "Hamster", "en": "Hamster"}
PET_NAMES = {"vi": ["Mochi", "Hạt Dẻ", "Bột", "Tròn"], "en": ["Peanut", "Nugget", "Mochi", "Hazel"]}  # tên mặc định cho con mới
BUBBLE = "hamster"
SIZE = 0.75
SPEED = 1.3
ABILITIES = {"kick"}
FOOD = "seed"

PAL = {"k": "#3a2716", "o": "#f2b56b", "d": "#c98b45", "w": "#fff3e2", "p": "#f49ac1",
       "e": "#1d1b2b", "r": "#e5484d", "y": "#ffd166"}
SKINS = {
    "golden": ({"vi": "Vàng", "en": "Golden"}, {}),
    "white": ({"vi": "Trắng tuyết", "en": "Winter white"}, {"o": "#eceef2", "d": "#b8bcc8", "w": "#ffffff"}),
    "gray": ({"vi": "Xám bông", "en": "Gray"}, {"o": "#9a9aa8", "d": "#6f6f7d", "w": "#e7e7ee"}),
    "panda": ({"vi": "Panda", "en": "Panda"}, {"o": "#f4f1ea", "d": "#2a2430", "w": "#ffffff"}),
    "cinnamon": ({"vi": "Quế", "en": "Cinnamon"}, {"o": "#d98a4e", "d": "#a85f2c", "w": "#fbe5cf", "e": "#c0392b"}),
}
IDLE_ACTS = [
    ("scurry", 0.26, 10, 30), ("sit", 0.14, 30, 70), ("wheel", 0.12, 60, 140), ("stuff", 0.08, 30, 50),
    ("stand", 0.10, 20, 40), ("groom", 0.08, 30, 50), ("walk", 0.08, 20, 40), ("nap", 0.14, 200, 500),
]
SITTING = ("sit", "nap", "stuff", "stand", "groom", "cling", "type", "watch", "wheel")

BODY = [
    "................",
    "................",
    "........kk..kk..",
    "....kkkkkpkkpk..",
    "...koooooooooek.",
    "..kooooodooooopk",
    "..kodoooooowwwk.",
    "..koooooowwwwk..",
    "...kkoooooookk..",
    "....kwk...kwk...",
]
CURL = [  # cuộn tròn ngủ
    "................",
    "................",
    "................",
    "................",
    ".....kkkkkk.....",
    "...kkooooookk...",
    "..kooodoooooook.",
    "..koooooooddook.",
    "..kooooooooook..",
    "...kkkkkkkkkk...",
]
STAND = [
    "................",
    "..........kk.kk.",
    "........kkkpkkpk",
    ".......koooooeok",
    "......kooooooopk",
    "......kowwwwwwk.",
    ".....koowwwwwwk.",
    ".....koowwwwwk..",
    "......kooooook..",
    "......kwk..kwk..",
]


def rows(pet):
    act, t = pet.act, pet.t
    if act == "nap" and pet.place == "floor":
        return list(CURL)
    if act == "stand" and pet.place == "floor":
        out = [r[:16].ljust(16, ".") for r in STAND]
    else:
        out = list(BODY)
        if act in ("scurry", "walk", "run", "zoomies", "wheel") and (t // 1) % 2:
            out[9] = "...kwk.....kwk.."
    if getattr(pet, "cheeks_until", 0) > t or act == "stuff":  # má phồng
        put(out, 5, 13, "ooo")
        put(out, 6, 13, "ook")
    if pet.eyes_closed():
        out = [r.replace("e", "d") for r in out]
    return out


def habit(pet):
    act, st, s = pet.act, pet.step, pet.s
    if act == "scurry":  # chạy lon ton từng đợt
        if (st // 6) % 2 == 0:
            pet.fx += pet.dir * 6 * s
            if st % 3 == 0:
                pet.dust(1)
        elif st % 12 == 7 and random.random() < 0.4:
            pet.dir *= -1
    elif act == "stuff":
        if st % 8 == 0:
            pet.emit("dot", 1, ("#5a4330", "#c8a27a"), at=pet.head_point(), spread=4, vy=-0.5, life=8)
        if st == 25:
            pet.cheeks_until = pet.t + 400
    elif act == "stand":
        pet.face_cursor(500)
    elif act == "wheel":
        pet.dir = 1


def draw_extra(pet):
    """Bánh xe khi chạy trong bánh xe (vẽ sau lưng thì khó; vẽ vòng mảnh quanh hamster)."""
    if pet.act != "wheel" or pet.surface() != "floor":
        return
    c, s = pet.canvas, pet.s
    x0, y0, x1, y1 = pet.cat_box()
    cx, cy = (x0 + x1) / 2, y1 - (x1 - x0) * 0.55
    r = (x1 - x0) * 0.62
    c.create_oval(cx - r, cy - r, cx + r, cy + r, outline="#9aa0b5", width=max(2, round(2 * s)))
    for k in range(6):
        a = k * math.pi / 3 + pet.t * 0.6
        c.create_line(cx, cy, cx + math.cos(a) * r, cy + math.sin(a) * r, fill="#c3c8d8", width=max(1, round(s)))
    c.create_line(cx, cy + r, cx - r * 0.5, y1 + 2 * s, fill="#9aa0b5", width=max(2, round(2 * s)))
    c.create_line(cx, cy + r, cx + r * 0.5, y1 + 2 * s, fill="#9aa0b5", width=max(2, round(2 * s)))


LINES = {
    "vi": {
        "idle": ["*chít chít*", "Má {name} còn chỗ chứa hạt nè", "Chạy bánh xe thôi!", "Có hạt hướng dương không?",
                 "{name} bé nhưng có võ!", "Nhớ uống nước nha!", "*ngó nghiêng*"],
        "pet": ["Chít~ ♥", "*nhắm mắt tận hưởng*", "Mềm quá phải không?", "Thích ghê!"],
        "hover": ["Chít? Ai đó?", "*đứng lên ngó*", "Bạn có hạt không?"],
        "throw": ["Chíttt! Bay nè!", "Chóng mặt quá…", "Lần nữa đi!"],
        "feed": ["*nhét vào má* Để dành!", "Hạt! Nhiều hạt quá!"],
        "full": ["Má {name} đầy hạt rồi nè!"],
        "drop": ["Chít! Nhẹ thôi"],
        "angry": ["Chít chít! Không bế!"],
        "angry_throw": ["Chít! Ném hoài là cắn đó!"],
        "leap": ["Chít! Nhảy nè!"],
        "build_fail": ["Chít chít! Lỗi rồi!", "Build hỏng… *ôm má*"],
        "tests_pass": ["Test qua hết! Chạy bánh xe mừng!", "Chít chít~ giỏi quá!"],
        "ask": ["Chít! Claude hỏi bạn kìa!"],
        "long_task": ["{name} chạy bánh xe đợi cùng bạn", "Lâu ghê… *ngáp*"],
        "commit": ["Commit rồi! Thưởng hạt hướng dương!"],
    },
    "en": {
        "idle": ["*squeak squeak*", "{name}'s cheeks still have room", "Wheel time!", "Any sunflower seeds?",
                 "{name} is small but mighty!", "Remember to drink water!", "*looks around*"],
        "pet": ["Squeak~ ♥", "*eyes closed, enjoying*", "So soft, right?", "Love it!"],
        "hover": ["Squeak? Who's there?", "*stands up to look*", "Got any seeds?"],
        "throw": ["Squeeeak! Flying!", "So dizzy…", "Again!"],
        "feed": ["*stuffs cheeks* Saving it!", "Seeds! So many seeds!"],
        "full": ["{name}'s cheeks are full!"],
        "drop": ["Squeak! Gently"],
        "angry": ["Squeak squeak! No carrying!"],
        "angry_throw": ["Squeak! Throw me again and I'll nibble you!"],
        "leap": ["Squeak! Jump!"],
        "build_fail": ["Squeak squeak! Errors!", "The build broke… *holds cheeks*"],
        "tests_pass": ["All tests pass! Victory wheel run!", "Squeak~ great job!"],
        "ask": ["Squeak! Claude is asking you!"],
        "long_task": ["{name} will run the wheel and wait", "Taking a while… *yawn*"],
        "commit": ["Committed! Sunflower seed reward!"],
    },
}
