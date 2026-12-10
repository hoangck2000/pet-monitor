"""Mèo: leo tường, trần, mép cửa sổ; rình vồ; liếm lông; ngáp; chạy loạn (zoomies)."""
import random

from species import paste, put

KEY = "cat"
NAME = {"vi": "Mèo", "en": "Cat"}
PET_NAMES = {"vi": ["Mưa", "Miu", "Bơ", "Mướp"], "en": ["Misty", "Luna", "Milo", "Tofu"]}  # tên mặc định cho con mới
BUBBLE = "cat"
SIZE = 1.0
SPEED = 1.0
ABILITIES = {"climb", "pounce", "kick"}
FOOD = "fish"

PAL = {"k": "#1d1b2b", "o": "#f2a65a", "d": "#c9773a", "w": "#fbefe0", "p": "#f49ac1",
       "e": "#23263a", "r": "#e5484d", "y": "#ffd166"}
SKINS = {
    "orange": ({"vi": "Mướp cam", "en": "Orange tabby"}, {}),
    "black": ({"vi": "Mèo đen", "en": "Black"}, {"o": "#3a3550", "d": "#24213a", "w": "#5a5470", "e": "#ffd166"}),
    "white": ({"vi": "Mèo trắng", "en": "White"}, {"o": "#f4f1ea", "d": "#d9d3c7", "w": "#ffffff", "e": "#4aa3df"}),
    "calico": ({"vi": "Tam thể", "en": "Calico"}, {"o": "#f2a65a", "d": "#3a3550", "w": "#fbefe0"}),
    "bluegray": ({"vi": "Xám xanh", "en": "Blue gray"}, {"o": "#8a9bb8", "d": "#647592", "w": "#d5deeb", "e": "#ffd166"}),
}
IDLE_ACTS = [
    ("walk", 0.39, 30, 90), ("sit", 0.13, 30, 90), ("watch", 0.08, 30, 70), ("groom", 0.06, 30, 50),
    ("yawn", 0.04, 24, 24), ("hop", 0.06, 8, 8), ("pounce", 0.07, 22, 22), ("zoomies", 0.06, 25, 45),
    ("spin", 0.04, 16, 16), ("nap", 0.07, 200, 500),
]
SITTING = ("sit", "nap", "watch", "groom", "yawn", "cling", "type")

HEAD = [
    "...........k..k.",
    "..........kpkkpk",
    ".k........kooook",
    "kok......koeooek",
    ".kok.....kowppwk",
    "..kokkkkkkoowwk.",
    "..koooodoodook..",
    "..kodooodooook..",
]
LEGS_A = ["..kwwoooooowwk..", "..kwwk....kwwk.."]
LEGS_B = ["..kwwoooooowwk..", "...kwwk....kwwk."]
LEGS_SIT = ["..kwwoooooowwk..", "..kwwkkkkkkwwk.."]
TAIL_FRAMES = [
    [".....", ".k...", "kok..", ".kok.", "..kok"],
    [".....", "..k..", ".kok.", ".kok.", "..kok"],
    ["..k..", ".kok.", ".kok.", "..kok", "..kok"],
    [".....", "..k..", ".kok.", ".kok.", "..kok"],
]
TAIL_FLUFF = ["k.k..", "kokk.", "koook", ".kook", "..kok"]


def rows(pet):
    act, st, t = pet.act, pet.step, pet.t
    sitting = pet.sitting_pose(SITTING)
    if pet.place == "drag":
        legs = LEGS_A if (pet.sub + t) % 2 else LEGS_B
    else:
        legs = LEGS_SIT if sitting else (LEGS_A if (t // 2) % 2 == 0 else LEGS_B)
    out = HEAD + legs
    excited = pet.excited()
    if getattr(pet, "fluff_until", 0) > t:
        tail = TAIL_FLUFF
    elif act == "nap":
        tail = TAIL_FRAMES[0]
    else:
        tail = TAIL_FRAMES[(t // (1 if excited else 3)) % len(TAIL_FRAMES)]
    for i, part in enumerate(tail):
        out[1 + i] = part + out[1 + i][5:]
    if pet.eyes_closed() or (act == "groom" and (st // 4) % 2 == 0):
        out = [r.replace("e", "d") for r in out]
    if act == "yawn" and 3 <= st % 24 <= 14:
        put(out, 4, 12, "kk")
        put(out, 5, 12, "rk")
    if act == "groom":
        put(out, 6, 12, "w")
        put(out, 7, 12, "w")
        put(out, 9, 10, "kk..")
        if (st // 3) % 2:
            put(out, 5, 13, "p")
    if act == "type":
        put(out, 7, 11 if (t // 2) % 2 else 12, "w")
        put(out, 9, 11 if (t // 2) % 2 else 12, ".")
    return out


LINES = {
    "vi": {
        "idle": ["Meo~", "Ngoài trời mưa to quá…", "{name} buồn ngủ ghê", "Nhớ uống nước nha!", "Đứng dậy vươn vai đi!",
                 "Code xong chưa đó?", "Rung rinh cái đuôi~", "Có ai chơi với {name} không?", "Màn hình này rộng ghê"],
        "pet": ["Prrr… ♥", "Gừ gừ~", "Thích quá đi ♥", "Nữa đi nữa đi!"],
        "hover": ["Prrr~ gãi tiếp đi", "Gừ gừ… sướng ghê", "Ở đây nè ♥", "Chuột của bạn kìa!"],
        "throw": ["Lần nữa đi!", "Chóng mặt quá…", "Wheee~!", "Bay cao ghê!"],
        "climb": ["Leo lên cao ngắm cảnh~", "{name} là người nhện!", "Trên này gió mát ghê", "Đừng nhìn xuống… đừng nhìn xuống"],
        "feed": ["Măm măm… cá ngon quá!", "Cá! Cá! Cảm ơn nha~"],
        "full": ["{name} no rồi, lát nữa nhé"],
        "drop": ["Úi! Thả {name} xuống nhẹ thôi"],
        "angry": ["Hứ! Không cho bế đâu!"],
        "angry_throw": ["Hứ! Ném hoài, không chơi nữa!"],
        "grab": ["Bám được rồi!"],
        "leap": ["Wheee~!", "Nhảy nè!", "Hạ cánh an toàn!"],
        "build_fail": ["Ối, build hỏng rồi!", "Lỗi rồi… {name} ôm đầu luôn", "Đỏ lòm hết rồi kìa!"],
        "tests_pass": ["Test qua hết rồi! 🎉", "Xanh lè! Giỏi quá!", "Pass hết luôn~"],
        "ask": ["Claude đang hỏi bạn kìa!", "Có câu hỏi cho bạn nè!"],
        "long_task": ["Việc này lâu ghê… {name} đợi cùng bạn", "Claude vẫn đang làm, uống nước đi~"],
        "commit": ["Commit rồi! Ăn mừng nào 🎉", "Lưu lại rồi, yên tâm nha!"],
    },
    "en": {
        "idle": ["Meow~", "It's pouring outside…", "{name} is sleepy", "Remember to drink water!", "Stand up and stretch!",
                 "Is the code done yet?", "Tail wiggle~", "Anyone want to play with {name}?", "This screen is huge"],
        "pet": ["Prrr… ♥", "Purr purr~", "I love this ♥", "More, more!"],
        "hover": ["Prrr~ keep scratching", "Purr… so nice", "Right here ♥", "Your cursor!"],
        "throw": ["Again!", "So dizzy…", "Wheee~!", "So high!"],
        "climb": ["Climbing up for the view~", "{name} the spider-cat!", "Breezy up here", "Don't look down… don't look down"],
        "feed": ["Nom nom… yummy fish!", "Fish! Fish! Thank you~"],
        "full": ["{name} is full, maybe later"],
        "drop": ["Oof! Put {name} down gently"],
        "angry": ["Hmph! No cuddles!"],
        "angry_throw": ["Hmph! Stop throwing me!"],
        "grab": ["Got a grip!"],
        "leap": ["Wheee~!", "Jump!", "Safe landing!"],
        "build_fail": ["Oops, the build broke!", "Errors… {name} is covering their eyes", "Everything is red!"],
        "tests_pass": ["All tests passed! 🎉", "All green! Great job!", "Passing everything~"],
        "ask": ["Claude has a question for you!", "A question for you!"],
        "long_task": ["This is taking a while… {name} will wait with you", "Claude is still working, grab some water~"],
        "commit": ["Committed! Let's celebrate 🎉", "Saved, no worries!"],
    },
}
