"""Tính năng thêm của mèo desktop: mỗi tính năng một file trong thư mục này.

Mỗi file khai báo:
    KEY = "ten_khoa"          # khóa bật/tắt trong settings.json
    LABEL = "Chữ trong menu"   # hiện ở menu chuột phải > Cài đặt
    DEFAULT = True             # giá trị mặc định
    def setup(cat): ...        # (tùy chọn) chạy một lần lúc mở
    def update(cat): ...       # (tùy chọn) mỗi nhịp logic (10 lần/giây), chỉ khi đang bật
    def draw(cat): ...         # (tùy chọn) mỗi khung vẽ (30 lần/giây), chỉ khi đang bật
    def off(cat): ...          # (tùy chọn) mỗi nhịp logic khi đang TẮT (để ẩn / dọn đồ của mình)
File bắt đầu bằng "_" (như _template.py) bị bỏ qua. Tính năng lỗi thì bị tắt riêng, mèo vẫn chạy.
"""
import importlib
import pkgutil
import sys


def load():
    feats = []
    for info in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        if info.name.startswith("_"):
            continue
        try:
            mod = importlib.import_module(f"{__name__}.{info.name}")
        except Exception as e:  # một tính năng hỏng không được làm sập cả mèo
            print(f"[pet-cat] bỏ qua tính năng {info.name}: {e!r}", file=sys.stderr)
            continue
        if not isinstance(getattr(mod, "KEY", None), str):
            print(f"[pet-cat] bỏ qua {info.name}: thiếu KEY", file=sys.stderr)
            continue
        feats.append(mod)
    return feats
