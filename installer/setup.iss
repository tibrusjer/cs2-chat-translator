; Inno Setup script. Run through build.cmd, which passes the version.
#define Name "CS2 Chat Translator"
#define Model "https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8/resolve/302d78f00e6fdb50a1064059df7c392b735e9d05/"

[Setup]
AppId={{6E0B5A0D-6C1B-4C0E-9D0B-3C52C7A2F0D4}
AppName={#Name}
AppVersion={#Version}
AppPublisher={#Name}
VersionInfoVersion={#Version}
DefaultDirName={localappdata}\Programs\{#Name}
DisableProgramGroupPage=yes
DisableDirPage=no
UsePreviousAppDir=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
OutputDir=..\dist
OutputBaseFilename=CS2-Chat-Translator-Setup-{#Version}
SetupIconFile=..\cs2trans\icon.ico
UninstallDisplayIcon={app}\{#Name}.exe
Compression=lzma2/max
SolidCompression=yes
LZMANumBlockThreads=4
WizardStyle=modern
ShowLanguageDialog=no
UsePreviousLanguage=no
CloseApplications=no
; Only the newest version's list of what to remove counts: up to 1.4 it had the whole "models" folder on it. Every version puts all its files in place again.
UninstallLogMode=overwrite

; The one Windows is shown in, or English.
[Languages]
Name: en; MessagesFile: "compiler:Default.isl"; InfoBeforeFile: "about.txt"
Name: de; MessagesFile: "compiler:Languages\German.isl"; InfoBeforeFile: "about_de.txt"
Name: pl; MessagesFile: "compiler:Languages\Polish.isl"; InfoBeforeFile: "about_pl.txt"
Name: pt; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"; InfoBeforeFile: "about_pt.txt"
Name: ru; MessagesFile: "compiler:Languages\Russian.isl"; InfoBeforeFile: "about_ru.txt"
Name: tr; MessagesFile: "compiler:Languages\Turkish.isl"; InfoBeforeFile: "about_tr.txt"

[CustomMessages]
en.StillRunning={#Name} is still running. Close it (right-click its icon next to the clock, then Quit) and try again.
en.DeleteData=Also delete your settings and the list of unknown phrases?
de.StillRunning={#Name} läuft noch. Schließe das Programm (Rechtsklick auf das Symbol neben der Uhr, dann Beenden) und versuche es noch einmal.
de.DeleteData=Auch deine Einstellungen und die Liste unbekannter Ausdrücke löschen?
pl.StillRunning={#Name} jest nadal uruchomiony. Zamknij go (kliknij prawym przyciskiem ikonę obok zegara i wybierz Zakończ), a potem spróbuj ponownie.
pl.DeleteData=Usunąć także ustawienia i listę nieznanych zwrotów?
pt.StillRunning=O {#Name} ainda está em execução. Feche-o (clique com o botão direito no ícone ao lado do relógio e em Sair) e tente de novo.
pt.DeleteData=Excluir também suas configurações e a lista de frases desconhecidas?
ru.StillRunning={#Name} ещё работает. Закройте его (щёлкните правой кнопкой по значку рядом с часами, затем «Выход») и попробуйте снова.
ru.DeleteData=Удалить также ваши настройки и список непонятных фраз?
tr.StillRunning={#Name} hâlâ çalışıyor. Kapatın (saatin yanındaki simgeye sağ tıklayıp Çıkış'ı seçin) ve tekrar deneyin.
tr.DeleteData=Ayarlarınız ve anlaşılmayan ifadeler listesi de silinsin mi?
en.CannotWrite=Files cannot be saved in this folder:%n%n%1%n%nChoose another one, for example in your user folder or on another drive. Folders such as Program Files need administrator rights, and the app could not update itself there.
de.CannotWrite=In diesem Ordner können keine Dateien gespeichert werden:%n%n%1%n%nWähle einen anderen, zum Beispiel in deinem Benutzerordner oder auf einem anderen Laufwerk. Ordner wie „Programme“ brauchen Administratorrechte, und die App könnte sich dort nicht selbst aktualisieren.
pl.CannotWrite=W tym folderze nie można zapisywać plików:%n%n%1%n%nWybierz inny, na przykład w folderze użytkownika lub na innym dysku. Foldery takie jak Program Files wymagają uprawnień administratora, a aplikacja nie mogłaby się tam sama aktualizować.
pt.CannotWrite=Não é possível salvar arquivos nesta pasta:%n%n%1%n%nEscolha outra, por exemplo na sua pasta de usuário ou em outra unidade. Pastas como Arquivos de Programas exigem direitos de administrador, e o app não conseguiria se atualizar ali.
ru.CannotWrite=В этой папке нельзя сохранять файлы:%n%n%1%n%nВыберите другую, например в папке пользователя или на другом диске. Для таких папок, как Program Files, нужны права администратора, и приложение не сможет там обновляться.
tr.CannotWrite=Bu klasöre dosya kaydedilemiyor:%n%n%1%n%nBaşka bir klasör seçin, örneğin kullanıcı klasörünüzde veya başka bir sürücüde. Program Files gibi klasörler yönetici hakları gerektirir ve uygulama orada kendini güncelleyemez.

[Tasks]
Name: desktop; Description: "{cm:CreateDesktopIcon}"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\{#Name}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs
Source: "..\build\licenses\*"; DestDir: "{app}\licenses"; Flags: ignoreversion recursesubdirs
; The translation model is fetched once, from a fixed version with a fixed checksum. Updates keep it.
Source: "{#Model}model.bin"; DestDir: "{app}\models\nllb"; DestName: "model.bin"; ExternalSize: 622595991; Hash: "ed1beaf75134de7505315a5223162f56acff397eff6b50638a500d3936fe707b"; Flags: external download ignoreversion; Check: Missing('model.bin', 622595991)
Source: "{#Model}sentencepiece.bpe.model"; DestDir: "{app}\models\nllb"; DestName: "sentencepiece.bpe.model"; ExternalSize: 4852054; Hash: "14bb8dfb35c0ffdea7bc01e56cea38b9e3d5efcdcb9c251d6b40538e1aab555a"; Flags: external download ignoreversion; Check: Missing('sentencepiece.bpe.model', 4852054)
Source: "{#Model}shared_vocabulary.txt"; DestDir: "{app}\models\nllb"; DestName: "shared_vocabulary.txt"; ExternalSize: 2568098; Hash: "a132a83330f45514c2476eb81d1d69b3c41762264d16ce0a7ea982e5d6c728e5"; Flags: external download ignoreversion; Check: Missing('shared_vocabulary.txt', 2568098)
Source: "{#Model}config.json"; DestDir: "{app}\models\nllb"; DestName: "config.json"; ExternalSize: 159; Hash: "0c2f6fa2057c7264d052fb4a62ba3476eeae70487acddfa8e779a53a00cbf44c"; Flags: external download ignoreversion; Check: Missing('config.json', 159)

; The language detector, from PyPI. The app unpacks it the first time it starts.
Source: "https://files.pythonhosted.org/packages/5f/c1/2e55c62abc6653383917f9d008090820182d32b8e1f19213af1c06e16411/lingua_language_detector-2.2.0-cp314-cp314-win_amd64.whl"; DestDir: "{app}\models\nllb"; DestName: "lingua-2.2.0.whl"; ExternalSize: 170064682; Hash: "3423749db1861937443141e1871a726b8d70dc6e7fe4f6584c477eef5b87fc38"; Flags: external download ignoreversion; Check: Missing('..\lingua-2.2.0\lingua\lingua.cp314-win_amd64.pyd', 304664064)

[Icons]
Name: "{autoprograms}\{#Name}"; Filename: "{app}\{#Name}.exe"; AppUserModelID: "CS2ChatTranslator"
Name: "{autodesktop}\{#Name}"; Filename: "{app}\{#Name}.exe"; AppUserModelID: "CS2ChatTranslator"; Tasks: desktop

[Run]
; Ends by itself unless "Start automatically with CS2" is on.
Filename: "{app}\{#Name}.exe"; Parameters: "--wait"; Flags: nowait
Filename: "{app}\{#Name}.exe"; Description: "{cm:LaunchProgram,{#Name}}"; Flags: nowait postinstall skipifsilent
Filename: "{app}\{#Name}.exe"; Flags: nowait; Check: Updating

[UninstallRun]
Filename: "{app}\{#Name}.exe"; Parameters: "--stop-autostart"; RunOnceId: "autostart"; Flags: skipifdoesntexist
Filename: "{app}\{#Name}.exe"; Parameters: "--quit"; RunOnceId: "quit"; Flags: skipifdoesntexist

[UninstallDelete]
; Only what the app put there: the user may have chosen a folder that has a "models" folder of its own.
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\licenses"
Type: filesandordirs; Name: "{app}\models\nllb"
Type: filesandordirs; Name: "{app}\models\lingua-*"
Type: filesandordirs; Name: "{app}\models\voice"
Type: dirifempty; Name: "{app}\models"
Type: dirifempty; Name: "{app}"

[Code]
function Missing(Name: String; Size: Integer): Boolean;
var Have: Int64;
begin
  Result := not FileSize64(ExpandConstant('{app}\models\nllb\') + Name, Have) or (Have <> Size);
end;

function Updating: Boolean;  { a silent run started by the app itself }
begin
  Result := WizardSilent and (ExpandConstant('{param:NOSTART|no}') = 'no');
end;

function CanWrite(Folder: String): Boolean;  { tried in the nearest folder that exists, so nothing is left behind }
var Test: String;
begin
  while not DirExists(Folder) and (ExtractFileDir(Folder) <> Folder) do
    Folder := ExtractFileDir(Folder);
  Test := AddBackslash(Folder) + 'cs2trans-test';
  Result := CreateDir(Test);
  if Result then
    RemoveDir(Test);
end;

function NextButtonClick(Page: Integer): Boolean;
begin
  Result := (Page <> wpSelectDir) or WizardSilent or CanWrite(WizardDirValue);
  if not Result then
    MsgBox(FmtMessage(CustomMessage('CannotWrite'), [WizardDirValue]), mbError, MB_OK);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var Code: Integer; Old: String;
begin
  Result := '';
  Old := ExpandConstant('{app}\{#Name}.exe');
  if FileExists(Old) then
    if not Exec(Old, '--quit', '', SW_HIDE, ewWaitUntilTerminated, Code) or (Code <> 0) then
      Result := CustomMessage('StillRunning');
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
var Data: String;
begin
  Data := ExpandConstant('{localappdata}\CS2ChatTranslator');
  if (Step = usPostUninstall) and DirExists(Data) and not UninstallSilent then
    if MsgBox(CustomMessage('DeleteData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(Data, True, True, True);
end;
