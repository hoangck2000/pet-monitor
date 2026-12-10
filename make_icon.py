# Tạo assets/PetMonitor.ico (nhiều cỡ) từ hình mèo pixel, cho build.ps1 dùng làm icon .exe.
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "pet_monitor"))
from tray import pet_icon  # noqa: E402

out = HERE / "assets" / "PetMonitor.ico"
out.parent.mkdir(exist_ok=True)
pet_icon(256).save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(out)
