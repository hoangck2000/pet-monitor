"""Chim: bay lượn, đậu trên mép trên cửa sổ và thanh tác vụ, mổ mổ, hót ra nốt nhạc,
bị ném thì vỗ cánh bay tiếp chứ không rơi; chuột lắc gần thì bay đi."""
import math
import random

from species import put

KEY = "bird"
NAME = {"vi": "Chim", "en": "Bird"}
PET_NAMES = {"vi": ["Chíp", "Líu Lo", "Sẻ Nhỏ", "Mi"], "en": ["Chirpy", "Kiwi", "Sunny", "Pip"]}  # tên mặc định cho con mới
BUBBLE = "bird"
SIZE = 0.8
SPEED = 0.8
ABILITIES = {"fly"}
FOOD = "seed"

PAL = {"k": "#1d2433", "o": "#6bb0e8", "d": "#3f7fc0", "w": "#fbefe0", "p": "#f49ac1",
       "e": "#1d1b2b", "r": "#e5484d", "y": "#ffc94a"}
SKINS = {
    "blue": ({"vi": "Vẹt xanh", "en": "Blue budgie"}, {}),
    "green": ({"vi": "Vẹt lá", "en": "Green budgie"}, {"o": "#7ccf6b", "d": "#3f9a4a", "w": "#fff3a8"}),
    "yellow": ({"vi": "Hoàng yến", "en": "Canary"}, {"o": "#ffd84d", "d": "#e0a92b", "w": "#fff6cf"}),
    "robin": ({"vi": "Chim cổ đỏ", "en": "Robin"}, {"o": "#8a6a52", "d": "#5e4535", "w": "#f08a4b"}),
    "sparrow": ({"vi": "Chim sẻ", "en": "Sparrow"}, {"o": "#b08a62", "d": "#6e5238", "w": "#efe2cf"}),
}
IDLE_ACTS = [
    ("fly", 0.28, 30, 80), ("sit", 0.16, 30, 80), ("peck", 0.14, 20, 40), ("sing", 0.10, 24, 36),
    ("hop", 0.12, 8, 8), ("preen", 0.08, 30, 50), ("nap", 0.12, 200, 400),
]
SITTING = ("sit", "nap", "peck", "sing", "preen", "cling", "type", "watch")

BODY = [
    "................",
    "................",
    ".........kkk....",
    "........kooook..",
    ".......kooooekyy",
    "..kk..koooooopk.",
    "..kddkddddwwwk..",
    "...kkdddddwwwk..",
    ".....kkkkkkkk...",
    ".......y..y.....",
]
WING_UP = ["......kddk......", ".....kdddk......", "......kddk......"]  # hàng 3-5 khi vỗ cánh lên


def rows(pet):
    act, t = pet.act, pet.t
    out = list(BODY)
    flying = pet.place in ("fly", "air", "drag")
    if flying:
        out[9] = "................"
        if (t // 2) % 2 == 0:
            for i, line in enumerate(WING_UP):
                row = list(out[3 + i])
                for j, ch in enumerate(line):
                    if ch != ".":
                        row[j] = ch
                out[3 + i] = "".join(row)
            put(out, 6, 5, "kooo")
    if pet.eyes_closed():
        out = [r.replace("e", "o") for r in out]
    if act == "peck" and (pet.step // 3) % 2:
        out = ["................"] + out[:9]  # cúi đầu mổ
        out[9] = ".......y..y....."
    if act == "sing" and (t // 3) % 2:
        put(out, 4, 14, "y.")
        put(out, 5, 14, "y")
    if act == "nap":
        put(out, 4, 14, "yy")
    return out


def pick_perch(pet):
    """Chỗ đậu: mép trên một cửa sổ đang mở (nếu được leo cửa sổ) hoặc đáy màn hình."""
    from core import foreground_window
    left, top, right, bottom = pet.area
    fw = foreground_window(pet.hwnd) if pet.opt("climb_windows") else None
    if fw and random.random() < 0.55:
        wl, wt, wr, wb = fw[1]
        return random.uniform(wl + 40, wr - 40), float(wt), fw[0]
    return random.uniform(left + 60, right - 60), float(bottom), None


def take_off(pet, target=None):
    pet.place = "fly"
    pet.win = None
    if target is None:
        target = pick_perch(pet)
    pet.fly_to = target
    pet.fly_t = 0
    pet.act, pet.until = "fly", pet.t + 10**6


def move(pet):
    """Chim tự lo bay. Trả True khi đang bay (lõi không xử lý nữa)."""
    s = pet.s
    if pet.place == "air" and not pet.thrown:  # rơi (thả ra, mất chỗ đậu): vỗ cánh bay luôn
        take_off(pet)
    if pet.place == "air" and pet.thrown and pet.vy > 0 and pet.t % 3 == 0 and abs(pet.vx) < 25 * s:
        take_off(pet)  # bị ném: chao đảo một lúc rồi bay
        pet.thrown, pet.spin = False, None
    if pet.place in ("floor", "ledge") and pet.act == "fly":
        take_off(pet)
    if pet.place != "fly":
        return False
    tx, ty, win = pet.fly_to
    left, top, right, bottom = pet.area
    if win is not None:  # cửa sổ đích di chuyển / đóng: bám theo hoặc đổi chỗ
        from core import window_ok
        r = window_ok(win)
        if not r:
            pet.fly_to = pick_perch(pet)
            return True
        ty = float(r[1])
        tx = min(max(tx, r[0] + 30), r[2] - 30)
    pet.fly_t += 1
    dx, dy = tx - pet.fx, ty - pet.fy
    dist = math.hypot(dx, dy)
    v = 7 * s
    if dist <= v:
        pet.fx, pet.fy = tx, ty
        pet.place = "ledge" if win is not None else "floor"
        pet.win = win
        pet.start_act("sit", 20)
        pet.dust(2)
        return True
    pet.dir = 1 if dx > 0 else -1
    bob = math.sin(pet.fly_t / 2.5) * 2.5 * s
    pet.fx += dx / dist * v
    pet.fy += dy / dist * v + bob - (2.5 * s if dist > 120 * s and dy > -50 else 0)
    pet.fy = min(max(pet.fy, top + 20 * s), bottom)
    pet.fx = min(max(pet.fx, left + 20 * s), right - 20 * s)
    pet.move_window()
    return True


def habit(pet):
    act, st = pet.act, pet.step
    if act == "sing" and st % 6 == 0:
        pet.emit("note", 1, ("#ffc94a", "#6bb0e8", "#f49ac1"), at=pet.head_point(), vx=1.2, vy=-1.4, life=18, spread=4)
    elif act == "peck" and st % 6 == 3:
        pet.emit("dot", 1, ("#c3c8d8",), at=pet.feet_point(False), spread=3, vy=-0.6, life=6)
    elif act == "hop":
        pet.lift = [0, 1, 2, 1, 0, 0, 0, 0][st % 8]
    # chuột lắc / lao tới gần: bay đi
    if pet.place in ("floor", "ledge") and act not in ("nap",):
        cx, cy = pet.cursor()
        if math.hypot(cx - pet.fx, cy - pet.fy) < 70 * pet.s and random.random() < 0.3:
            take_off(pet)
            pet.say(pet.line("startle") or "Chíp!", 15)


LINES = {
    "vi": {
        "idle": ["Chíp chíp!", "Trời hôm nay đẹp ghê", "{name} hót cho bạn nghe nha~", "Có hạt nào không?",
                 "Bay một vòng nữa nào", "Nhớ uống nước nha!", "Mép cửa sổ này đậu êm ghê"],
        "pet": ["Chíp~ ♥", "*xù lông vì sướng*", "Thích quá!", "Gãi đầu nữa đi"],
        "hover": ["Chíp? Gì vậy?", "*nghiêng đầu*", "Đừng bắt {name} nha~"],
        "throw": ["Chíp! Vỗ cánh nè!", "Bay thì {name} giỏi nhất!", "Hú hồn…"],
        "feed": ["Hạt! *mổ mổ*", "Ngon quá chíp chíp!"],
        "full": ["{name} no rồi, chíp"],
        "drop": ["Chíp! Thả nhẹ thôi"],
        "angry": ["Chíp! Không cho bắt!"],
        "angry_throw": ["Chíp chíp! Ném hoài!"],
        "startle": ["Chíp!", "Hú hồn!", "Bay thôi!"],
        "leap": ["Vút~"],
        "build_fail": ["Chíp chíp! Lỗi rồi!", "Build hỏng… *xù lông*"],
        "tests_pass": ["♪ Test qua hết rồi ♪", "Hót mừng nè! Chíp chíp~"],
        "ask": ["Chíp! Claude hỏi bạn kìa!"],
        "long_task": ["{name} đậu đây đợi cùng bạn", "Lâu ghê… *rỉa lông*"],
        "commit": ["♪ Commit rồi ♪ Chíp chíp!"],
    },
    "en": {
        "idle": ["Tweet tweet!", "Lovely weather today", "{name} will sing for you~", "Any seeds around?",
                 "One more lap around", "Remember to drink water!", "This window ledge is comfy"],
        "pet": ["Tweet~ ♥", "*fluffs up happily*", "I like it!", "Scratch my head more"],
        "hover": ["Tweet? What's that?", "*tilts head*", "Don't catch {name}~"],
        "throw": ["Tweet! Flap flap!", "{name} is the best flyer!", "Phew…"],
        "feed": ["Seeds! *peck peck*", "So yummy, tweet!"],
        "full": ["{name} is full, tweet"],
        "drop": ["Tweet! Gently please"],
        "angry": ["Tweet! No catching!"],
        "angry_throw": ["Tweet tweet! Stop throwing me!"],
        "startle": ["Tweet!", "Yikes!", "Fly away!"],
        "leap": ["Whoosh~"],
        "build_fail": ["Tweet tweet! Errors!", "The build broke… *ruffles*"],
        "tests_pass": ["♪ All tests pass ♪", "A happy song! Tweet~"],
        "ask": ["Tweet! Claude is asking you!"],
        "long_task": ["{name} will perch here and wait", "Taking a while… *preens*"],
        "commit": ["♪ Committed ♪ Tweet tweet!"],
    },
}
