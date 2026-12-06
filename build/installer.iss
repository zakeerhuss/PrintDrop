; Inno Setup Script to package PrintDrop.exe + SumatraPDF.exe + cloudflared.exe into a 1-Click Windows Installer
[Setup]
AppName=PrintDrop
AppVersion=1.2.1
DefaultDirName={autopf}\PrintDrop
DefaultGroupName=PrintDrop
OutputBaseFilename=PrintDrop-Setup
Compression=lzma2
SolidCompression=yes

[Files]
Source: "..\dist\PrintDrop.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "bin\*"; DestDir: "{app}\bin"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\PrintDrop"; Filename: "{app}\PrintDrop.exe"
Name: "{autodesktop}\PrintDrop"; Filename: "{app}\PrintDrop.exe"

[Run]
Filename: "{app}\PrintDrop.exe"; Description: "Launch PrintDrop"; Flags: nowait postinstall skipifsilent
