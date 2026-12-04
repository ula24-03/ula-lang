[Setup]
AppName=ULA Lang and Studio
AppVersion=1.0.0
AppPublisher=ULA
DefaultDirName={localappdata}\Programs\ULA-Studio
DefaultGroupName=ULA Studio
OutputDir=..\dist
OutputBaseFilename=ULA-Studio-Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
WizardStyle=modern

[Files]
Source: "..\dist\ula.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\ULA-Studio.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\examples\*.ula"; DestDir: "{app}\examples"; Flags: ignoreversion

[Icons]
Name: "{group}\ULA Studio"; Filename: "{app}\ULA-Studio.exe"
Name: "{userdesktop}\ULA Studio"; Filename: "{app}\ULA-Studio.exe"

[Run]
Filename: "{app}\ULA-Studio.exe"; Description: "Launch ULA Studio"; Flags: nowait postinstall skipifsilent
