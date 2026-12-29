; Installs PawDeck for the current user, without administrator rights.
[Setup]
AppId={{5E0C9D2B-6C0B-4B8D-9A3F-7C2D1E8A4F60}
AppName=PawDeck
AppVersion={#Version}
AppPublisher=PawDeck
AppPublisherURL=https://github.com/milktimo6/PawDeck
DefaultDirName={autopf}\PawDeck
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
AppMutex=PawDeck
UninstallDisplayIcon={app}\PawDeck.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
OutputDir=..\outputs
OutputBaseFilename=PawDeck-Setup

[InstallDelete]
; Files of the previous version that the new one does not have.
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\outputs\app\PawDeck\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Tasks]
Name: signin; Description: "Start PawDeck when I sign in"; Flags: unchecked

[Icons]
Name: "{autoprograms}\PawDeck - Pair a tablet"; Filename: "{app}\PawDeck.exe"; Parameters: "--pair"
Name: "{autoprograms}\PawDeck"; Filename: "{app}\PawDeck.exe"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "PawDeck"; ValueData: """{app}\PawDeck.exe"""; Tasks: signin
; The icon near the clock can add this value later, so remove it with the app in any case.
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "PawDeck"; Flags: dontcreatekey uninsdeletevalue

[Run]
Filename: "{app}\PawDeck.exe"; Description: "Start PawDeck"; Flags: nowait postinstall skipifsilent

[Code]
{ Close the copy that is running, as Quit in its menu does. }
procedure CloseApp;
var
  Window: HWND;
  Tries: Integer;
begin
  Window := FindWindowByClassName('PawDeck');
  if Window <> 0 then
  begin
    PostMessage(Window, 16, 0, 0);
    Tries := 0;
    while CheckForMutexes('PawDeck') and (Tries < 50) do
    begin
      Sleep(100);
      Tries := Tries + 1;
    end;
  end;
end;

function InitializeSetup: Boolean;
begin
  CloseApp;
  Result := True;
end;

function InitializeUninstall: Boolean;
begin
  CloseApp;
  Result := True;
end;
