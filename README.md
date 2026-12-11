# Pet Monitor

**Tiếng Việt** · [English](README.en.md)

Thú cưng pixel đi lại trên màn hình Windows: mèo, chó, thỏ, chim, hamster. Mỗi loài có thói quen, lời thoại
và bong bóng thoại riêng; nhiều con cùng lúc sẽ chơi với nhau.

![Thú cưng đi lại trên màn hình](designs/demo.gif)

![Bong bóng thoại theo loài](designs/bubbles.png)

## Tính năng

- **5 loài, tối đa 4 con:** mèo leo tường và rình vồ; chó đánh hơi, đào đất, tha bóng; thỏ nhảy cóc, gặm cỏ;
  chim bay và đậu trên mép cửa sổ; hamster chạy bánh xe, nhét má. Mỗi con có tên riêng, bộ lông và con non.
- **Chơi với nhau** khi có từ 2 con (chỉnh được): chó đuổi mèo, mèo rình chim, đánh hơi chào hỏi, ngủ chung…
- **Tương tác với bạn:** vuốt ve, cho ăn, kéo thả và ném, đồ chơi (len, bóng, chuột), đuổi con trỏ, gõ phím theo bạn.
  Hiệu ứng hạt, bóng đổ mềm, bong bóng thoại có chữ đổ bóng.
- **Nhắc nhở:** nhắc nghỉ ngơi (số phút tùy chọn), báo pin yếu, hẹn giờ.
- **Thời tiết và mùa:** mũ theo dịp lễ, che ô khi trời mưa (Open-Meteo, tùy chọn).
- **Kết nối Claude Code (tùy chọn):** con chính phản ứng theo việc Claude đang làm khi dùng cùng mod `pet-cat`.
- **Không làm phiền:** tự ẩn khi bạn chơi game, xem video hay trình chiếu toàn màn hình; chỉ tự mở cùng Windows
  khi bạn đồng ý (hỏi một lần lúc mở đầu tiên).
- **Cửa sổ Cài đặt** đầy đủ, đổi là áp dụng ngay; tiếng Việt / English; chạy tới 60 FPS; icon ở khay hệ thống.

![Cửa sổ Cài đặt](designs/settings_vi.png)

## Cài đặt

1. Tải `PetMonitor-<phiên bản>-win64.zip` ở trang [Releases](../../releases).
2. Giải nén, chạy `PetMonitor.exe`.
3. Chuột phải vào con vật hoặc icon ở khay hệ thống → **Cài đặt**.

Dữ liệu (cài đặt, trạng thái) nằm ở `%APPDATA%\PetMonitor`. Nếu có lỗi, xem nhật ký ở
`%APPDATA%\PetMonitor\logs\pet-monitor.log` (hoặc Cài đặt → **Nhật ký lỗi**); khi một tính năng lỗi, con chính
sẽ báo và tính năng đó tự tắt, các phần khác vẫn chạy.

## Chạy từ mã nguồn

Cần Windows và Python 3.12.

```powershell
python -m venv .venv
.venv\Scripts\pip install pillow pystray pyinstaller
.venv\Scripts\pythonw PetMonitor.pyw
```

Kiểm tra môi trường, không mở cửa sổ:

```powershell
.venv\Scripts\python PetMonitor.pyw --check
```

## Đóng gói

```powershell
.\build.ps1 -DryRun     # xem các bước
.\build.ps1             # build vào dist\PetMonitor
.\build.ps1 -Install    # build rồi cài vào %LOCALAPPDATA%\Programs\PetMonitor (bản cũ cất vào backup)
```

## Cấu trúc

| Đường dẫn | Nội dung |
| --- | --- |
| `PetMonitor.pyw` | Điểm vào: một phiên bản duy nhất, lệnh `--check`, `--settings`, `--quit` |
| `pet_monitor/stage.py` | Vòng lặp chung: logic 10 nhịp/giây, vẽ tới 60 FPS |
| `pet_monitor/pet.py`, `core.py`, `draw.py` | Một con vật: di chuyển, vật lý, vẽ |
| `pet_monitor/species/` | Hình, thói quen, lời thoại của từng loài |
| `pet_monitor/interact.py` | Các con chơi với nhau |
| `pet_monitor/bubbles.py` | Bong bóng thoại (Pillow, cửa sổ layered) |
| `pet_monitor/fullscreen.py` | Phát hiện app toàn màn hình để tự ẩn |
| `pet_monitor/applog.py` | Nhật ký lỗi (`logs/pet-monitor.log`) |
| `pet_monitor/features/` | Tính năng thêm: nhắc nghỉ, đồ chơi, thời tiết… |
| `pet_monitor/settings_ui.py` | Cửa sổ Cài đặt |
| `pet_monitor/i18n.py` | Tiếng Việt / English |

## Phát hành bản mới

1. Đổi `APP_VERSION` trong `pet_monitor/store.py`, ví dụ `"1.1.0"`, rồi commit.
2. Tạo tag và push: `git tag -a v1.1.0 -m "Pet Monitor 1.1.0"`, rồi `git push origin v1.1.0`.
3. GitHub Actions (`.github/workflows/release.yml`) build `PetMonitor.exe` trên Windows, kiểm tra tag khớp
   `APP_VERSION`, rồi tạo Release kèm `PetMonitor-1.1.0-win64.zip`.

Chạy tay workflow **Build** ở tab Actions để chỉ build thử; file zip nằm ở mục Artifacts.

## Giấy phép

[MIT](LICENSE)
