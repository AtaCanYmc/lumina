; Installer for Lumina Studio, built with Inno Setup. See build_installer.ps1.

[Setup]
AppId={{6E0B3C0B-6F0E-4C55-9B52-7C1E4C2B9A71}
AppName=Lumina Studio
AppVersion={#AppVersion}
AppPublisher=AtaCanYmc
AppPublisherURL=https://atacanymc.com.tr/lumina/
AppSupportURL=https://github.com/AtaCanYmc/lumina/issues
; Installs for the current user, so it needs no administrator password.
PrivilegesRequired=lowest
DefaultDirName={autopf}\Lumina Studio
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
SetupIconFile=..\..\assets\icons\lumina.ico
UninstallDisplayIcon={app}\Lumina.exe
LicenseFile=..\..\LICENSE
OutputDir=..\..\dist
OutputBaseFilename=Lumina-windows-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: desktopicon; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[InstallDelete]
; Files of an older version that the new one no longer has.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\..\dist\Lumina\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Lumina Studio"; Filename: "{app}\Lumina.exe"
Name: "{autodesktop}\Lumina Studio"; Filename: "{app}\Lumina.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Lumina.exe"; Description: "{cm:LaunchProgram,Lumina Studio}"; Flags: nowait postinstall skipifsilent
