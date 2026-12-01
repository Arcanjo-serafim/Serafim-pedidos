
#define MyAppName "Mega Burger"
#define MyAppVersion "1.0.0"
#define MyAppExeName "MegaBurger.exe"

[Setup]
AppId={{A8E9D5A1-7F36-4F9D-9D8A-4C5A2B7E6F31}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Mega Burger
DefaultDirName={autopf}\Mega Burger
DefaultGroupName=Mega Burger
DisableProgramGroupPage=yes
OutputDir=Output
OutputBaseFilename=MegaBurger-Instalador
Compression=lzma
SolidCompression=yes
WizardStyle=classic
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64
MinVersion=6.1sp1
UninstallDisplayIcon={app}\{#MyAppExeName}
CloseApplications=yes

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Area de Trabalho"; GroupDescription: "Atalhos adicionais:"; Flags: unchecked

[Files]
Source: "dist\MegaBurger.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Mega Burger"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\Mega Burger"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Abrir Mega Burger"; Flags: postinstall nowait skipifsilent
