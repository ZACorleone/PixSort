#define Title "PixSort"
#include "..\build\version.inc"
#define Stage "..\dist\PixSort"
[Setup]
ShowLanguageDialog=yes
UsePreviousLanguage=no
AppId={{B884E87F-6F00-4AC9-A951-D23767480FA1}
AppName={cm:Product}
AppVersion={#Ver}
AppVerName={cm:Product} {#Ver}
AppPublisher={#Author}
AppCopyright={#CopyrightText}
DefaultDirName={localappdata}\Programs\PixSort
DefaultGroupName={#Title}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
#ifdef LocalEntry
UsePreviousAppDir=no
#else
UsePreviousAppDir=yes
#endif
UsePreviousTasks=no
DisableDirPage=no
AppendDefaultDirName=yes
AllowRootDirectory=no
DisableProgramGroupPage=yes
DisableReadyPage=no
DisableWelcomePage=no
DisableFinishedPage=no
AllowNoIcons=yes
CloseApplications=no
RestartApplications=no
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
SetupIconFile=..\pixsort.ico
UninstallDisplayIcon={app}\{#Title}.exe
UninstallDisplayName={cm:Product}
#ifdef LocalEntry
OutputDir=.
OutputBaseFilename=local-entry
#else
OutputDir=..\release
OutputBaseFilename={#Title}-{#Ver}-Windows-x64
#endif
VersionInfoVersion={#Ver}.0
VersionInfoTextVersion={#Ver}
VersionInfoProductTextVersion={#Ver}
VersionInfoDescription=PixSort Setup
VersionInfoProductName={#Title}
VersionInfoCompany={#Author}
#ifdef LocalEntry
CreateUninstallRegKey=no
#else
CreateUninstallRegKey=not IsPackageTest
#endif

[Languages]
Name: "zh"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\docs\Terms-zh.txt"
Name: "en"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\docs\Terms-en.txt"

[CustomMessages]
zh.Product=择影 PixSort
en.Product=PixSort
zh.LaunchProgram=启动 %1
zh.CreateDesktopIcon=在桌面创建快捷方式
zh.AdditionalIcons=快捷方式
zh.UninstallProgram=卸载 %1
zh.Keep=卸载程序，保留照片和选片记录
en.Keep=Uninstall PixSort and keep photos and selections
zh.ExitFirst=程序正在使用中或无法写入。请先退出择影，再重新卸载。
en.ExitFirst=PixSort is running or cannot be updated. Close the app before uninstalling.
zh.Verify=请选择已验证的择影程序文件夹。
en.Verify=Choose a verified PixSort folder.

#ifdef LocalEntry
; Only register the exact existing runtime files, without recopying an active app.
[UninstallDelete]
#include "local-runtime.inc"
#else
[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Check: not IsPackageTest

[Files]
Source: "zh.txt"; DestDir: "{app}"; DestName: "install-language.txt"; Languages: zh; Flags: ignoreversion
Source: "en.txt"; DestDir: "{app}"; DestName: "install-language.txt"; Languages: en; Flags: ignoreversion
Source: "{#Stage}\PixSort.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Stage}\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "notices\*.txt"; DestDir: "{app}\licenses"; Flags: ignoreversion

#endif

[Icons]
Name: "{app}\{cm:UninstallProgram,{cm:Product}}"; Filename: "{uninstallexe}"; WorkingDir: "{app}"; Comment: "{cm:Keep}"
#ifndef LocalEntry
Name: "{userprograms}\{cm:Product}"; Filename: "{app}\{#Title}.exe"; WorkingDir: "{app}"; Check: not IsPackageTest
Name: "{userdesktop}\{cm:Product}"; Filename: "{app}\{#Title}.exe"; WorkingDir: "{app}"; Tasks: desktopicon; Check: not IsPackageTest

[Run]
Filename: "{app}\{#Title}.exe"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,{cm:Product}}"; Flags: postinstall nowait skipifsilent

#endif

[Code]
#ifndef LocalEntry
// Only remove byte-for-byte matches from the earlier encoder-enabled runtime.
procedure RetireCodec(Relative, Digest: String);
var
  P: String;
begin
  P := ExpandConstant('{app}\') + Relative;
  if FileExists(P) then
    if CompareText(GetSHA256OfFile(P), Digest) = 0 then
      if not DeleteFile(P) then Log('Could not retire previous file ' + Relative);
end;

procedure CurStepChanged(Step: TSetupStep);
begin
  if Step <> ssPostInstall then Exit;
  RetireCodec('_internal\_pillow_heif.cp312-win_amd64.pyd', '2ea6f5451d64623fd334582e9afa86b5e7254dddd88ffd82b872057867edc369');
  RetireCodec('_internal\libde265-0-e5ea0237bf93c75d8d0228449f8b0782.dll', 'abf411b637879382e6b4d0eac94f9c6a1ffeee93d5152da09c024eb67c62d483');
  RetireCodec('_internal\libgcc_s_seh-1-de983350ec3b4d248a1f7a9f96589247.dll', '81a65b52fb0cf249693cdba6d8e2e9f719fb9fa4e137af2af046c469ab482feb');
  RetireCodec('_internal\libheif-4b43c3b67a78628d49f433321cfa382f.dll', 'cef9b5f0296580bee510af069af5e1a259f3f8ab776077937ba49cfb1da0ae58');
  RetireCodec('_internal\libstdc++-6-5a48b730593dccfc96ec866a41503db3.dll', 'f15687ae71caa8fd661b0f71d71f3fa967f9e25dc003f00b46d5a6d0d630cf70');
  RetireCodec('_internal\libwinpthread-1-7db0c711c6dcbaf849b4d2cc41148b98.dll', '7db0c711c6dcbaf849b4d2cc41148b983fe523b58c9831f600e7490f29129a59');
  RetireCodec('_internal\libx265-217-2e0e7b68fcae2b35c80284fe8b149b78.dll', '10aae2c4508b9277e0b3f06696759ce981af35c5ce0bbbc8692d70c78226c1bc');
  RetireCodec('licenses\pillow_heif-1.9.0-LICENSE.txt.txt', '9e2635f155b00af5a46cb2f2c9b052072ec546d59837ee74efc9cba2cbb83f3d');
  RetireCodec('licenses\pillow_heif-1.9.0-LICENSES_bundled.txt.txt', '9f02c84b28a25746433eb8cc92ddcec3fbe31429d457cfb468bd436775b1d9f2');
end;
#endif
#ifdef LocalEntry
function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := CustomMessage('Verify');
  if FileExists(ExpandConstant('{app}\{#Title}.exe')) and
     DirExists(ExpandConstant('{app}\_internal')) and
     (CompareText(GetSHA256OfFile(ExpandConstant('{app}\{#Title}.exe')), '{#GetSHA256OfFile(Stage + "\PixSort.exe")}') = 0) then
    Result := '';
end;
#endif

function InitializeUninstall(): Boolean;
var
  ProgramFile: String;
  Handle: TFileStream;
begin
  Result := True;
  ProgramFile := ExpandConstant('{app}\{#Title}.exe');
  if not FileExists(ProgramFile) then Exit;
  try
    Handle := TFileStream.Create(ProgramFile, fmOpenReadWrite or fmShareDenyNone);
    Handle.Free;
  except
    Result := False;
    SuppressibleMsgBox(CustomMessage('ExitFirst'), mbInformation, MB_OK, IDOK);
  end;
end;

function IsPackageTest(): Boolean;
begin
  Result := ExpandConstant('{param:PACKAGETEST|0}') = '1';
end;


#include "zh.inc"
