; WelvoxDive Windows Installer
; Built using Inno Setup 6

#define AppName "WelvoxDive"
#define AppVersion "0.0.1"
#define AppPublisher "Welvox"
#define AppExeName "WelvoxDive.exe"

[Setup]

AppId={{D9F5A08E-6B12-4E98-A213-64A7D2E5B901}

AppName={#AppName}

AppVersion={#AppVersion}

AppPublisher={#AppPublisher}

DefaultDirName={localappdata}\Programs\WelvoxDive

DefaultGroupName={#AppName}

OutputDir=..\release

OutputBaseFilename=WelvoxDive-0.0.1-Windows-x64

Compression=lzma2

SolidCompression=yes

WizardStyle=modern

PrivilegesRequired=lowest

ArchitecturesAllowed=x64compatible

ArchitecturesInstallIn64BitMode=x64compatible

UninstallDisplayIcon={app}\{#AppExeName}

DisableProgramGroupPage=yes


[Languages]

Name: "english"; MessagesFile: "compiler:Default.isl"


[Tasks]

Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked


[Files]

Source: "..\dist\WelvoxDive\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs


[Icons]

Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExeName}"

Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon


[Run]

Filename: "{app}\{#AppExeName}"; Description: "Launch WelvoxDive"; Flags: nowait postinstall skipifsilent
