"""Chó: không leo tường; chạy nhanh, đánh hơi, đào đất, vẫy đuôi tít, sủa khi Claude báo lỗi, tha đồ chơi."""
import random

from species import put

KEY = "dog"
NAME = {"vi": "Chó", "en": "Dog"}
PET_NAMES = {"vi": ["Lu", "Vàng", "Bánh Bao", "Cún"], "en": ["Buddy", "Biscuit", "Max", "Lucky"]}  # tên mặc định cho con mới
BUBBLE = "dog"
SIZE = 1.05
SPEED = 1.25
ABILITIES = {"kick", "fetch"}
FOOD = "bone"

PAL = {"k": "#2a1d14", "o": "#d9a066", "d": "#9c6235", "w": "#fbefe0", "p": "#f07a8a",
       "e": "#1d1b2b", "r": "#e5484d", "y": "#ffd166"}
SKINS = {
    "golden": ({"vi": "Vàng (Golden)", "en": "Golden"}, {}),
    "shiba": ({"vi": "Shiba đỏ", "en": "Red shiba"}, {"o": "#e08a45", "d": "#b8652a"}),
    "dalmatian": ({"vi": "Đốm", "en": "Dalmatian"}, {"o": "#f4f1ea", "d": "#2a1d14", "w": "#ffffff"}),
    "chocolate": ({"vi": "Nâu socola", "en": "Chocolate"}, {"o": "#7a4a2a", "d": "#4e2c17", "w": "#c49a72"}),
    "husky": ({"vi": "Husky xám", "en": "Gray husky"}, {"o": "#8d93a6", "d": "#4d5266", "w": "#f4f4f8", "e": "#4aa3df"}),
}
IDLE_ACTS = [
    ("walk", 0.30, 30, 80), ("sniff", 0.14, 30, 60), ("sit", 0.12, 30, 80), ("wag", 0.08, 20, 40),
    ("dig", 0.07, 30, 50), ("bark", 0.04, 12, 12), ("run", 0.06, 15, 30), ("zoomies", 0.06, 25, 40),
    ("hop", 0.04, 8, 8), ("nap", 0.09, 200, 500),
]
SITTING = ("sit", "nap", "watch", "wag", "dig", "bark", "cling", "type")

BODY = [
    "..........kkkk..",
    ".k.......kooook.",
    "kok.....kddoeok.",
    ".kok....kddoowwk",
    "..kokkkkkddowpk.",
    "..koooooorrwwk..",
    "..koodoooddook..",
    "..kooddooooook..",
]
LEGS_A = ["..kwwoooooowwk..", "..kwwk....kwwk.."]
LEGS_B = ["..kwwoooooowwk..", "...kwwk....kwwk."]
LEGS_SIT = ["..kwwoooooowwk..", "..kwwkkkkkkwwk.."]
TAILS = [  # hàng 1-4, cột 0-3
    [".k..", "kok.", ".kok", "..ko"],
    ["k...", "kok.", ".kok", "..ko"],
    ["....", "kk..", "kook", "..ko"],
]


def rows(pet):
    act, st, t = pet.act, pet.step, pet.t
    sitting = pet.sitting_pose(SITTING)
    if pet.place == "drag":
        legs = LEGS_A if (pet.sub + t) % 2 else LEGS_B
    else:
        legs = LEGS_SIT if sitting else (LEGS_A if (t // 2) % 2 == 0 else LEGS_B)
    out = BODY + legs
    fast = act in ("wag", "zoomies", "run", "bark") or pet.excited()
    tail = TAILS[0] if act == "nap" else TAILS[(t // (1 if fast else 3)) % len(TAILS)]
    for i, part in enumerate(tail):
        out[1 + i] = part + out[1 + i][4:]
    if pet.eyes_closed():
        out = [r.replace("e", "d") for r in out]
    if act == "sniff":  # cúi đầu đánh hơi
        out = out[:1] + [r for r in out[1:8]] + out[8:]
        put(out, 0, 10, "....")
        put(out, 4, 13, "kk")
    if act == "bark" and (st // 2) % 2 == 0:
        put(out, 4, 13, "kpk")
    if act == "dig":
        put(out, 9, 10 if (t // 2) % 2 else 11, "....")
        put(out, 8, 11, "kwwk")
    if pet.excited() or act in ("wag", "zoomies"):
        put(out, 4, 13, "p")  # lè lưỡi
    return out


def habit(pet):
    act, st = pet.act, pet.step
    if act == "sniff":
        pet.fx += pet.dir * 0.8 * pet.s
        if st % 8 == 0:
            pet.emit("dot", 1, ("#c3c8d8",), at=pet.head_point(), spread=3, vy=-0.4, life=8)
    elif act == "dig" and st % 2 == 0:
        x, y = pet.feet_point(False)
        pet.emit("dot", 2, ("#8b5a2b", "#a8743f", "#6b4423"), at=(x, y), spread=6, vx=-pet.dir * 2.2, vy=-1.6,
                 life=9, gravity=0.25)
    elif act == "bark" and st == 1:
        pet.say(pet.line("bark") or "Gâu!", 14)
        pet.emit("bang", 1, ("#ffd166",), at=pet.head_point(), vy=-1.2, life=10)


LINES = {
    "vi": {
        "idle": ["Gâu!", "Đi dạo không?", "Ngửi thấy mùi gì ngon ngon…", "Ném bóng đi mà!", "{name} canh nhà cho bạn nè",
                 "Vẫy đuôi nè~", "Hôm nay bạn giỏi lắm!", "Ai là bé ngoan? {name} nè!"],
        "pet": ["Gâu gâu! ♥", "Gãi bụng nữa đi!", "Thương bạn nhất!", "*vẫy đuôi tít*"],
        "hover": ["Bạn ơi chơi với {name} đi!", "Gâu? Gì đó?", "*ngửi ngửi tay bạn*"],
        "throw": ["Gâu! Bay nè!", "Lần nữa! Lần nữa!", "Chóng mặt quá gâu…"],
        "feed": ["Xương! Ngon quá trời!", "Gâu! Măm măm~"],
        "full": ["{name} no căng bụng rồi"],
        "drop": ["Ẳng! Nhẹ tay thôi"],
        "angry": ["Gừ… không bế nữa"],
        "angry_throw": ["Gừ! Ném hoài, {name} giận đó!"],
        "leap": ["Gâu! Nhảy nè!", "Hạ cánh!"],
        "bark": ["Gâu!", "Gâu gâu!", "Ẳng!"],
        "build_fail": ["GÂU GÂU! Build hỏng rồi!", "Gâu! Có lỗi kìa!"],
        "tests_pass": ["Gâu! Test qua hết! *vẫy đuôi*", "Giỏi quá! Xứng đáng một cục xương!"],
        "ask": ["Gâu! Claude hỏi bạn kìa!"],
        "long_task": ["{name} nằm chờ cùng bạn nha", "Lâu ghê… *ngáp*"],
        "commit": ["Gâu! Commit rồi, đi dạo ăn mừng!"],
    },
    "en": {
        "idle": ["Woof!", "Walkies?", "I smell something tasty…", "Throw the ball, please!", "{name} is guarding the house",
                 "Wag wag~", "You're doing great today!", "Who's a good dog? {name} is!"],
        "pet": ["Woof woof! ♥", "Belly rubs, please!", "Love you the most!", "*wags tail like crazy*"],
        "hover": ["Play with {name}!", "Woof? What's that?", "*sniffs your hand*"],
        "throw": ["Woof! Flying!", "Again! Again!", "So dizzy… woof"],
        "feed": ["A bone! So tasty!", "Woof! Nom nom~"],
        "full": ["{name} is stuffed"],
        "drop": ["Yelp! Gently please"],
        "angry": ["Grr… no more carrying"],
        "angry_throw": ["Grr! Stop throwing {name}!"],
        "leap": ["Woof! Jump!", "Landed!"],
        "bark": ["Woof!", "Woof woof!", "Arf!"],
        "build_fail": ["WOOF WOOF! The build broke!", "Woof! There's an error!"],
        "tests_pass": ["Woof! All tests pass! *wags*", "Good job! You deserve a bone!"],
        "ask": ["Woof! Claude is asking you something!"],
        "long_task": ["{name} will lie here and wait with you", "Taking a while… *yawn*"],
        "commit": ["Woof! Committed, walkies to celebrate!"],
    },
}
