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
- **Kết nối Claude Code (tùy chọn):** con chính phản ứng theo việc Claude đang làm: nghĩ khi bạn hỏi, gõ khi Claude
  sửa file, mừng khi test qua, lo khi build hỏng. Xem [Nối với Claude Code](#nối-với-claude-code).
- **Nhiều màn hình:** con vật sống trên màn hình nó đang đứng, thỉnh thoảng đi sang màn hình bên cạnh.
- **Mỗi con một tính:** đổi thứ tự, chọn con chính, bật / tắt riêng từng con việc leo cửa sổ, đuổi con trỏ, gõ phím…
- **Không làm phiền:** tự ẩn ở màn hình đang có game, video hay trình chiếu toàn màn hình; im lặng khi bạn đang
  gõ; theo chế độ Không làm phiền của Windows và giờ yên lặng bạn đặt (im lặng hoặc ẩn hẳn); chỉ tự mở cùng
  Windows khi bạn đồng ý (hỏi một lần lúc mở đầu tiên).
- **Cửa sổ Cài đặt** đầy đủ, đổi là áp dụng ngay, dùng được bằng bàn phím; tiếng Việt / English; chạy tới 60 FPS;
  icon ở khay hệ thống; báo khi có bản mới.

![Cửa sổ Cài đặt](designs/settings_vi.png)

## Cài đặt

1. Tải `PetMonitor-<phiên bản>-setup.exe` ở trang [Releases](../../releases) rồi chạy. Không cần quyền admin;
   gỡ ở **Settings > Apps > Pet Monitor**. Thích bản chạy ngay không cần cài thì tải file `-win64.zip`, giải nén,
   chạy `PetMonitor.exe`.
2. Chuột phải vào con vật hoặc icon ở khay hệ thống → **Cài đặt**.

**Windows báo "Windows protected your PC"?** File chưa được ký số (chứng chỉ ký số tốn phí hằng năm), nên
SmartScreen cảnh báo với mọi app mới chưa nhiều người tải. Bấm **More info → Run anyway**. Muốn chắc file đúng là
bản trên GitHub, so mã SHA-256 với file `SHA256SUMS.txt` trong Release:

```powershell
Get-FileHash .\PetMonitor-<phiên bản>-setup.exe -Algorithm SHA256
```

Dữ liệu (cài đặt, trạng thái) nằm ở `%APPDATA%\PetMonitor`. Nếu có lỗi, xem nhật ký ở
`%APPDATA%\PetMonitor\logs\pet-monitor.log` (hoặc Cài đặt → **Nhật ký lỗi**); khi một tính năng lỗi, con chính
sẽ báo và tính năng đó tự tắt, các phần khác vẫn chạy.

## Nối với Claude Code

Cài đặt → **Claude và thời tiết** → **Cài hook** (hoặc chạy `PetMonitor.exe --setup-claude-hook`), rồi mở lại
Claude Code. Pet Monitor thêm vài hook vào `~/.claude/settings.json` (bản cũ được chép thành
`settings.json.bak-<giờ>` trước). Gỡ: bấm **Gỡ hook**, hoặc `PetMonitor.exe --setup-claude-hook --remove`.
Xem trước mà không sửa gì: thêm `--dry-run`.

Hook chạy sau mỗi việc Claude làm xong, ghi trạng thái vào `%APPDATA%\PetMonitor\desktop-state.json` để con chính
phản ứng. Đã dùng mod `pet-cat` thì không cần cài hook.

## Riêng tư

Pet Monitor chỉ ra mạng khi bạn bật: thời tiết (Open-Meteo, gửi tên thành phố) và báo bản mới (mỗi ngày hỏi
`api.github.com` một lần, không gửi gì về bạn; tắt ở Cài đặt → Chung).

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

Chạy test (mở vài cửa sổ trong lúc chạy, dữ liệu để ở thư mục tạm):

```powershell
.venv\Scripts\python tests\run_all.py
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
| `pet_monitor/quiet.py` | Không làm phiền: khi gõ, theo Windows, theo giờ |
| `pet_monitor/applog.py` | Nhật ký lỗi (`logs/pet-monitor.log`) |
| `pet_monitor/claude_hook.py` | Hook Claude Code (ghi trạng thái, cài / gỡ trong settings.json) |
| `pet_monitor/updates.py` | Báo bản mới (GitHub Releases) |
| `pet_monitor/dialogs.py` | Hộp thoại theo tông Cài đặt |
| `installer/PetMonitor.iss` | Bộ cài Inno Setup |
| `tests/` | Bộ test (`run_all.py`) |
| `pet_monitor/features/` | Tính năng thêm: nhắc nghỉ, đồ chơi, thời tiết… |
| `pet_monitor/settings_ui.py` | Cửa sổ Cài đặt |
| `pet_monitor/i18n.py` | Tiếng Việt / English |

## Phát hành bản mới

1. Đổi `APP_VERSION` trong `pet_monitor/store.py`, ví dụ `"1.2.0"`, rồi commit.
2. Tạo tag và push: `git tag -a v1.2.0 -m "Pet Monitor 1.2.0"`, rồi `git push origin v1.2.0`.
3. GitHub Actions (`.github/workflows/release.yml`) build `PetMonitor.exe` trên Windows, kiểm tra tag khớp
   `APP_VERSION`, rồi tạo Release kèm bộ cài `-setup.exe`, file `-win64.zip` và `SHA256SUMS.txt`.

Chạy tay workflow **Build** ở tab Actions để chỉ build thử; các file nằm ở mục Artifacts. Mỗi lần build đều chạy
test (`tests/run_all.py`) và cài thử / gỡ thử bộ cài trước. Ghi thay đổi vào [CHANGELOG.md](CHANGELOG.md).

## Giấy phép

[MIT](LICENSE)
