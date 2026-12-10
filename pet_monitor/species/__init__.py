"""Các loài thú cưng. Mỗi loài một module trong thư mục này, khai báo:

    KEY = "dog"                       # khóa trong settings.json
    NAME = {"vi": "Chó", "en": "Dog"}
    BUBBLE = "dog"                    # kiểu bubble trong bubbles.STYLES
    SIZE = 1.0                        # cỡ so với mèo
    SPEED = 1.0                       # tốc độ đi so với mèo
    ABILITIES = {"climb", "pounce"}   # climb (leo tường/mép cửa sổ), fly, pounce, kick (đá đồ chơi)
    PAL = {...}; SKINS = {"key": ({"vi":..,"en":..}, {màu thay})}
    IDLE_ACTS = [(act, xác suất, ít nhất, nhiều nhất), ...]
    LINES = {"vi": {"idle": [...], "pet": [...], "hover": [...], "throw": [...], "climb": [...],
                    "feed": [...], "full": [...], "drop": [...], "angry": [...], "greet": {...}, ...}, "en": {...}}
    def rows(pet) -> list[str]        # hình 16 x 10 quay mặt sang phải, theo pet.act / pet.step / pet.t
    def habit(pet)                    # (tùy chọn) thói quen riêng mỗi nhịp logic
    def move(pet) -> bool             # (tùy chọn) tự lo di chuyển (chim bay); True = lõi không di chuyển nữa
"""
import importlib

ORDER = ("cat", "dog", "rabbit", "bird", "hamster")
_cache = {}


def get(key):
    key = key if key in ORDER else "cat"
    if key not in _cache:
        _cache[key] = importlib.import_module(f"{__name__}.{key}")
    return _cache[key]


def all_species():
    return [get(k) for k in ORDER]


def default_name(key, lang="vi", used=()):
    """Tên mặc định chưa ai dùng của loài key (theo ngôn ngữ); hết tên thì thêm số."""
    sp = get(key)
    names = getattr(sp, "PET_NAMES", {}).get(lang) or getattr(sp, "PET_NAMES", {}).get("vi") or [sp.NAME["vi"]]
    used = {u.casefold() for u in used}
    for n in names:
        if n.casefold() not in used:
            return n
    i = 2
    while f"{names[0]} {i}".casefold() in used:
        i += 1
    return f"{names[0]} {i}"


def is_species_word(name):
    """Tên chỉ là tên loài (Chó, Dog…): coi như chưa đặt tên."""
    return any(name.strip().casefold() in {v.casefold() for v in get(k).NAME.values()} for k in ORDER)


def put(rows, r, c, text):
    rows[r] = rows[r][:c] + text + rows[r][c + len(text):]


def paste(rows, block, r0, c0):
    """Dán một khối hình nhỏ vào rows (ô '.' trong khối giữ nguyên nền)."""
    for i, line in enumerate(block):
        row = list(rows[r0 + i])
        for j, ch in enumerate(line):
            if ch != ".":
                row[c0 + j] = ch
        rows[r0 + i] = "".join(row)


def line(pet, key, default=None):
    """Một câu ngẫu nhiên của loài theo ngôn ngữ đang chọn."""
    import random
    sp = pet.sp
    lang = getattr(pet, "lang", "vi")
    pool = sp.LINES.get(lang, sp.LINES["vi"]).get(key) or sp.LINES["vi"].get(key)
    if not pool:
        return default
    return random.choice(pool)
