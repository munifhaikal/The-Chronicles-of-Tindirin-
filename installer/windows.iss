#ifndef AppVersion
  #define AppVersion "1.0.0"
#endif

[Setup]
AppName=Chronicles of Tindirin
AppVersion={#AppVersion}
AppPublisher=Chronicles of Tindirin
DefaultDirName={localappdata}\ChroniclesOfTindirin
DefaultGroupName=Chronicles of Tindirin
AllowNoIcons=yes
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=Output
OutputBaseFilename=ChroniclesOfTindirin-Setup-{#AppVersion}
WizardStyle=modern
DisableProgramGroupPage=yes

[Files]
Source: "..\dist\ChroniclesOfTindirin\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Chronicles of Tindirin"; Filename: "{app}\ChroniclesOfTindirin.exe"
Name: "{group}\Uninstall Chronicles of Tindirin"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Chronicles of Tindirin"; Filename: "{app}\ChroniclesOfTindirin.exe"

[Run]
Filename: "{app}\ChroniclesOfTindirin.exe"; Description: "Launch Chronicles of Tindirin"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: string;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{userappdata}\ChroniclesOfTindirin');
    if DirExists(DataDir) then
    begin
      if SuppressibleMsgBox(
        'Also remove your saved account database and settings in ' + DataDir + '?',
        mbConfirmation,
        MB_YESNO or MB_DEFBUTTON2,
        IDNO
      ) = IDYES then
      begin
        DelTree(DataDir, True, True, True);
      end;
    end;
  end;
end;
