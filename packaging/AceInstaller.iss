#ifndef AppVersion
  #error AppVersion is required (use /DAppVersion=...)
#endif

[Setup]
AppId={{859060AD-2A4B-4B2A-9A88-1518CFD93118}
AppName=分刷酱 Ace
AppVersion={#AppVersion}
AppPublisher=praxpur
AppPublisherURL=https://github.com/praxpur/Ace
AppSupportURL=https://github.com/praxpur/Ace/issues
AppUpdatesURL=https://github.com/praxpur/Ace/releases
DefaultDirName={localappdata}\Programs\Ace
DefaultGroupName=分刷酱 Ace
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=Ace-{#AppVersion}-windows-x64-setup
SetupIconFile=assets\app.ico
UninstallDisplayIcon={app}\分刷酱.exe
VersionInfoVersion={#AppVersion}.0
VersionInfoProductName=Ace
VersionInfoCompany=praxpur
LicenseFile=..\LICENSE
WizardStyle=modern
Compression=lzma2/normal
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[InstallDelete]
; Remove only the app-private browser distribution from the preceding release.
Type: filesandordirs; Name: "{app}\_internal\browsers"

[Files]
; Only compiled application files. User-created configuration is never installed or removed.
Source: "..\dist\分刷酱\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: "gui_config.json,cookies.txt,.state\*,.runtime\*,artifacts\*,*.log"
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\TREEHOUSE-LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "使用说明.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\分刷酱 Ace"; Filename: "{app}\分刷酱.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\分刷酱 Ace"; Filename: "{app}\分刷酱.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\分刷酱.exe"; Description: "{cm:LaunchProgram,Ace}"; WorkingDir: "{app}"; Flags: nowait postinstall skipifsilent
