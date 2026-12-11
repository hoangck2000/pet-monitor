# Đóng gói Pet Monitor thành dist\PetMonitor\PetMonitor.exe (PyInstaller, onedir, không cửa sổ console).
#   .\build.ps1 -DryRun     chỉ in các bước sẽ làm
#   .\build.ps1             build vào dist\PetMonitor
#   .\build.ps1 -Install    build rồi cài vào %LOCALAPPDATA%\Programs\PetMonitor (bản cũ cất vào backup\, không xóa)
#                           và khởi động lại app.
param([switch]$DryRun, [switch]$Install)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
$py = Join-Path $root ".venv\Scripts\python.exe"
$dest = Join-Path $env:LOCALAPPDATA "Programs\PetMonitor"
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"

$steps = @(
    "1. Kiểm tra $py (cần PyInstaller, pystray, Pillow)",
    "2. Tạo icon: assets\PetMonitor.ico",
    "3. PyInstaller -> $root\dist\PetMonitor (build tạm ở build\)"
)
if ($Install) {
    $steps += "4. Báo app đang chạy thoát (control.json), đợi tối đa 8 giây"
    $steps += "5. Chuyển $dest cũ (nếu có) sang $dest-backup\$stamp"
    $steps += "6. Chép dist\PetMonitor -> $dest, chạy PetMonitor.exe (exe tự sửa shortcut Startup / Start Menu)"
}
if ($DryRun) { $steps | ForEach-Object { Write-Host $_ }; return }

# 1. Môi trường
if (-not (Test-Path $py)) { throw "Chưa có .venv: python -m venv .venv; .venv\Scripts\pip install pyinstaller pystray pillow" }
& $py -c "import PyInstaller, pystray, PIL" ; if ($LASTEXITCODE) { throw "Thiếu thư viện trong .venv" }

# 2. Icon
& $py (Join-Path $root "make_icon.py") ; if ($LASTEXITCODE) { throw "Tạo icon lỗi" }

# 3. Build
# Tính năng (features/*.py) nạp động: khai báo để PyInstaller gom cả thư viện chúng dùng
$featureImports = Get-ChildItem (Join-Path $root "pet_monitor\features") -Filter *.py | Where-Object Name -ne "__init__.py" | ForEach-Object { "--hidden-import"; "features.$($_.BaseName)" }
Push-Location $root
try {
    & $py -m PyInstaller --noconfirm --clean --windowed --onedir --name PetMonitor `
        --icon "$root\assets\PetMonitor.ico" `
        --paths "$root\pet_monitor" `
        --add-data "$root\pet_monitor;pet_monitor" `
        --hidden-import pystray._win32 --hidden-import tkinter.simpledialog --hidden-import dialogs --hidden-import fullscreen --hidden-import applog --hidden-import updates --hidden-import claude_hook --hidden-import quiet --hidden-import PIL._tkinter_finder --hidden-import PIL.ImageTk `
        @featureImports `
        --distpath dist --workpath build --specpath build `
        "$root\PetMonitor.pyw"
    if ($LASTEXITCODE) { throw "PyInstaller lỗi" }
} finally { Pop-Location }
$exe = Join-Path $root "dist\PetMonitor\PetMonitor.exe"
Write-Host "Đã build: $exe"
if (-not $Install) { return }

# 4. Tắt app đang chạy
$control = Join-Path $env:APPDATA "PetMonitor\control.json"
$now = [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds()
New-Item -ItemType Directory -Force (Split-Path $control) | Out-Null
"{""cmd"": ""quit"", ""at"": $now}" | Set-Content -Encoding utf8 $control
for ($i = 0; $i -lt 80; $i++) {
    $m = $null
    if (-not [System.Threading.Mutex]::TryOpenExisting("Local\PetMonitor", [ref]$m)) { break }
    $m.Dispose()
    Start-Sleep -Milliseconds 100
}

# 5-6. Cất bản cũ, chép bản mới, chạy
if (Test-Path $dest) {
    $bk = Join-Path "$dest-backup" $stamp
    New-Item -ItemType Directory -Force (Split-Path $bk) | Out-Null
    Move-Item $dest $bk
    Write-Host "Bản cũ cất ở: $bk"
}
Copy-Item -Recurse (Join-Path $root "dist\PetMonitor") $dest
Start-Process (Join-Path $dest "PetMonitor.exe")
Write-Host "Đã cài và chạy: $dest\PetMonitor.exe"
