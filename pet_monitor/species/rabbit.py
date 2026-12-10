"""Thỏ: chỉ di chuyển bằng cú nhảy cóc; đứng hai chân dỏng tai khi chuột lại gần; gặm cà rốt;
dậm chân khi giật mình; nhảy xoay (binky) khi vui; không leo tường."""
import math
import random

from species import put

KEY = "rabbit"
NAME = {"vi": "Thỏ", "en": "Rabbit"}
PET_NAMES = {"vi": ["Bông", "Mây", "Củ Cải", "Thỏ Ngọc"], "en": ["Cotton", "Clover", "Bunbun", "Snowy"]}  # tên mặc định cho con mới
BUBBLE = "rabbit"
SIZE = 0.95
SPEED = 1.0
ABILITIES = {"kick"}
FOOD = "carrot"

PAL = {"k": "#2a2430", "o": "#efe9e1", "d": "#cfc6ba", "w": "#ffffff", "p": "#f49ac1",
       "e": "#2a2430", "r": "#e5484d", "y": "#ffd166"}
SKINS = {
    "white": ({"vi": "Trắng", "en": "White"}, {}),
    "brown": ({"vi": "Nâu", "en": "Brown"}, {"o": "#b8875a", "d": "#8d6440", "w": "#f2e2cf"}),
    "gray": ({"vi": "Xám", "en": "Gray"}, {"o": "#a3a3ad", "d": "#7d7d88", "w": "#ececf0"}),
    "dutch": ({"vi": "Lang đen trắng", "en": "Dutch"}, {"o": "#3a3550", "d": "#24213a", "w": "#ffffff", "e": "#ffd166"}),
    "cream": ({"vi": "Kem", "en": "Cream"}, {"o": "#f5dcb4", "d": "#dfbd8c", "w": "#fff8ee"}),
}
IDLE_ACTS = [
    ("hopwalk", 0.34, 24, 64), ("sit", 0.14, 30, 80), ("nibble", 0.10, 30, 60), ("alert", 0.08, 20, 40),
    ("groom", 0.08, 30, 50), ("binky", 0.06, 10, 10), ("thump", 0.04, 12, 12), ("nap", 0.16, 200, 500),
]
SITTING = ("sit", "nap", "nibble", "groom", "thump", "cling", "type", "watch")

BODY = [
    "..........kk.kk.",
    "..........kpkkpk",
    "..........kpkkpk",
    ".........koooook",
    "........kooooeok",
    "..kkkkkkkooowwpk",
    ".kwooooooooookk.",
    "kwwoooooooooook.",
]
LEGS = [".kooooooooooook.", "..kwwwk...kwwk.."]
LEGS_HOP = [".kooooooooooook.", ".kwwk......kwwk."]
ALERT = [  # đứng hai chân, tai dựng thẳng
    "...........kk.kk",
    "...........kpkkp",
    "...........kpkkp",
    "..........kooook",
    ".........kooeook",
    "....kkkkkkoowwpk",
    "...kwoooooooook.",
    "..kwwoooooooook.",
    "...kooooooooook.",
    "....kwwk..kwwk..",
]


def rows(pet):
    act, st, t = pet.act, pet.step, pet.t
    if act == "alert" and pet.place == "floor":
        out = list(ALERT)
    else:
        hopping = act in ("hopwalk", "binky", "run", "zoomies", "walk", "hop") and pet.lift > 0
        out = BODY + (LEGS_HOP if hopping else LEGS)
    if pet.eyes_closed():
        out = [r.replace("e", "d") for r in out]
    if act == "nibble" and (t // 2) % 2:
        put(out, 5, 14, "kk")  # miệng nhai
    if act == "nap":  # tai cụp
        put(out, 0, 10, "......")
        put(out, 1, 10, "......")
        put(out, 2, 10, "kpkkpk")
    return out


def habit(pet):
    act, st = pet.act, pet.step
    s = pet.s
    if act in ("hopwalk", "walk", "run", "zoomies"):  # thỏ không đi bộ: nhảy từng cú
        phase = st % 8
        pet.lift = [0, 2, 3, 4, 4, 3, 2, 0][phase]
        fast = 2.2 if act in ("run", "zoomies") else 1.0
        pet.fx += pet.dir * (4.5 * s * fast if pet.lift else -3 * s * (1 if act == "walk" else 0))
        if phase == 7:
            pet.dust(1)
    elif act == "binky":  # nhảy cẫng xoay mình
        pet.lift = [0, 2, 4, 6, 6, 4, 2, 0, 0, 0][st % 10]
        if st == 4:
            pet.dir *= -1
            pet.emit("spark", 3, ("#ffd166", "#f49ac1"), spread=12, vy=-1.4, life=12)
    elif act == "thump" and st in (3, 9):
        pet.dust(3, back=True)
    elif act == "nibble" and st % 10 == 0:
        pet.emit("dot", 1, ("#f0913a", "#5fb36b"), at=pet.head_point(), spread=4, vy=-0.6, life=8)
    elif act == "alert":
        pet.face_cursor(600)
    # Chuột lại gần: dỏng tai đứng lên
    if pet.place == "floor" and act in ("sit", "nibble", "groom") and pet.mood == "idle":
        cx, cy = pet.cursor()
        if math.hypot(cx - pet.fx, cy - pet.fy) < 160 * s and random.random() < 0.15:
            pet.start_act("alert", 30)


LINES = {
    "vi": {
        "idle": ["*khụt khịt*", "Cà rốt đâu rồi nhỉ?", "Nhảy nhảy~", "{name} gặm gặm…", "Bạn nhớ nghỉ mắt nha",
                 "Tai {name} nghe hết đó!", "Cỏ ngoài kia xanh ghê", "Ở đây yên tĩnh quá"],
        "pet": ["*rung rung mũi* ♥", "Êm quá~", "Thích lắm luôn!", "*nghiến răng khe khẽ vì sướng*"],
        "hover": ["Ai đó?", "*dỏng tai*", "Chuột của bạn đó hả?"],
        "throw": ["Áaa! Bay xa quá!", "Thỏ biết bay!", "Chóng mặt…"],
        "feed": ["Cà rốt! *gặm gặm*", "Ngon giòn ghê~"],
        "full": ["{name} no rồi, để dành sau"],
        "drop": ["Úi! Nhẹ thôi mà"],
        "angry": ["*dậm chân* Không bế!"],
        "angry_throw": ["*dậm chân thình thịch* Đủ rồi đó!"],
        "leap": ["Nhảy xa nè!", "Hạ cánh êm ru"],
        "build_fail": ["*dậm chân* Lỗi rồi!", "Ối, build đỏ rồi…"],
        "tests_pass": ["Nhảy mừng nè! Test qua hết!", "*nhảy cẫng* Giỏi quá!"],
        "ask": ["Claude hỏi bạn kìa, *dỏng tai*"],
        "long_task": ["{name} gặm cà rốt đợi cùng bạn", "Lâu ghê… *ngáp*"],
        "commit": ["Commit rồi! Thưởng cà rốt nha!"],
    },
    "en": {
        "idle": ["*sniff sniff*", "Where did the carrot go?", "Hop hop~", "{name} is nibbling…", "Rest your eyes a bit",
                 "{name}'s ears hear everything!", "The grass looks so green", "So quiet here"],
        "pet": ["*nose wiggle* ♥", "So soft~", "Love it!", "*happy tooth purr*"],
        "hover": ["Who's there?", "*ears up*", "Is that your cursor?"],
        "throw": ["Aaah! So far!", "Rabbits can fly!", "Dizzy…"],
        "feed": ["Carrot! *crunch crunch*", "So crunchy~"],
        "full": ["{name} is full, saving it for later"],
        "drop": ["Oof! Gently please"],
        "angry": ["*thump* No carrying!"],
        "angry_throw": ["*thump thump* That's enough!"],
        "leap": ["Big jump!", "Soft landing"],
        "build_fail": ["*thump* Errors!", "Oh no, the build is red…"],
        "tests_pass": ["Happy hops! All tests pass!", "*binky* Great job!"],
        "ask": ["Claude is asking you, *ears up*"],
        "long_task": ["{name} will munch a carrot and wait", "Taking a while… *yawn*"],
        "commit": ["Committed! Carrot reward!"],
    },
}
