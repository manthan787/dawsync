[Setup]
AppId=io.manthan.DAWSync
AppName=DAWSync
AppVersion={#AppVersion}
AppPublisher=Manthan Thakar
AppPublisherURL=https://manthan.io/dawsync/
DefaultDirName={localappdata}\Programs\DAWSync
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
OutputDir=..\release
OutputBaseFilename=DAWSync-{#AppVersion}-Windows-x64-Setup
SetupIconFile=..\build\DAWSync.ico
UninstallDisplayIcon={app}\DAWSync.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "..\dist\DAWSync\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\DAWSync"; Filename: "{app}\DAWSync.exe"

[Run]
Filename: "{app}\DAWSync.exe"; Description: "Launch DAWSync"; Flags: nowait postinstall skipifsilent
