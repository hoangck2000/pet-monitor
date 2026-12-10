"""Mẫu tính năng: chép thành ten_tinh_nang.py (không có "_" đầu tên) rồi sửa."""
KEY = "vi_du"
LABEL = "Ví dụ"
DEFAULT = False


def setup(cat):
    cat.vi_du_dem = 0


def update(cat):
    # Chạy 10 lần/giây khi bật. cat.t là số nhịp, cat.say(...) để nói, cat.emit(...) để thả hạt.
    cat.vi_du_dem += 1
    if cat.vi_du_dem % 600 == 0:
        cat.say("Một phút nữa trôi qua~")


def draw(cat):
    # Chạy 30 lần/giây sau khi vẽ mèo; vẽ lên cat.canvas (toạ độ trong cửa sổ mèo).
    pass
