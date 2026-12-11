; Bộ cài Pet Monitor (Inno Setup 6). Build: ISCC /DAppVersion=1.2.0 installer\PetMonitor.iss
; - Cài cho riêng người dùng hiện tại (không cần quyền admin) vào %LOCALAPPDATA%\Programs\PetMonitor.
; - Có mục trong Settings > Apps để gỡ. Khi gỡ: tắt app, bỏ shortcut tự chạy, hỏi có xóa cài đặt / dữ liệu không
;   (mặc định giữ lại).
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6B0E3F2A-8C51-4D7E-9A1B-PETMONITOR01}
AppName=Pet Monitor
AppVersion={#AppVersion}
AppVerName=Pet Monitor {#AppVersion}
AppPublisher=Hoang Nguyen
AppPublisherURL=https://github.com/hoangck2000/pet-monitor
AppSupportURL=https://github.com/hoangck2000/pet-monitor/issues
AppUpdatesURL=https://github.com/hoangck2000/pet-monitor/releases
DefaultDirName={localappdata}\Programs\PetMonitor
DisableDirPage=auto
DefaultGroupName=Pet Monitor
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=PetMonitor-{#AppVersion}-setup
SetupIconFile=..\assets\PetMonitor.ico
UninstallDisplayIcon={app}\PetMonitor.exe
UninstallDisplayName=Pet Monitor
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
LicenseFile=..\LICENSE
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
#ifexist "Vietnamese.isl"
; bản dịch tiếng Việt (không chính thức) của Inno Setup; CI tải về từ repo jrsoftware/issrc
Name: "vi"; MessagesFile: "Vietnamese.isl"
#endif

[CustomMessages]
en.DesktopIcon=Create a desktop shortcut
#ifexist "Vietnamese.isl"
vi.DesktopIcon=Tạo shortcut ngoài màn hình nền
#endif
en.LaunchApp=Open Pet Monitor
#ifexist "Vietnamese.isl"
vi.LaunchApp=Mở Pet Monitor
#endif
en.RemoveData=Also delete Pet Monitor settings and pet data?%n%n(%1)%n%nChoose No to keep them for a later reinstall.
#ifexist "Vietnamese.isl"
vi.RemoveData=Xóa luôn cài đặt và dữ liệu thú cưng của Pet Monitor?%n%n(%1)%n%nChọn No để giữ lại, cài lại sau vẫn dùng được.
#endif

[Tasks]
Name: "desktopicon"; Description: "{cm:DesktopIcon}"; Flags: unchecked

[Files]
Source: "..\dist\PetMonitor\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\Pet Monitor"; Filename: "{app}\PetMonitor.exe"; WorkingDir: "{app}"
Name: "{userdesktop}\Pet Monitor"; Filename: "{app}\PetMonitor.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\PetMonitor.exe"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
; tắt app đang chạy, rồi bỏ shortcut tự chạy mà app đã tạo (chuyển vào thư mục sao lưu của app)
Filename: "{app}\PetMonitor.exe"; Parameters: "--quit"; Flags: runhidden waituntilterminated; RunOnceId: "Quit"
Filename: "{app}\PetMonitor.exe"; Parameters: "--uninstall-cleanup"; Flags: runhidden waituntilterminated; RunOnceId: "Cleanup"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Data: String;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    Data := ExpandConstant('{userappdata}\PetMonitor');
    if DirExists(Data) and not UninstallSilent then
      if MsgBox(FmtMessage(CustomMessage('RemoveData'), [Data]), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
        DelTree(Data, True, True, True);
  end;
end;
