; =========================
; Мир танков (Lesta) — отдельный установщик от World of Tanks (WG)
; =========================
; Источник: mir_tanki_mods\ (.mtmod), синхронный EXPROMT_MAX = installer\EXPROMT_MAX (sync_expromt.cmd).
; Все .mtmod копируются в ОДНУ папку {app}\mods\<актуальная_версия_клиента>\,
; иначе клиент часть модов не подхватит (грузит только из своей mods\<version>\).
; Версия читается из game_info.xml / version.xml, либо берётся самая свежая mods\*.
; В дистрибутиве разработчика .mtmod лежат в mods\payload\ (без номера патча в пути).
; Сборка: build_installer_mirtanks.cmd (не трогает wormuZZ_ModPack_v*_Installer.exe для WoT).

#define ModPackVersion "2.1.4"
#define ModpackDownloadPage "https://wormuzz-modpack.org/"
#define RemoteModpackSemverURL "https://api.github.com/repos/LotoTahazit/wormuzz-modpack/releases/latest"

[Setup]
AppId={{E5A3D1C2-6F4B-7E8D-9A0B-1C2D3E4F5A6B}
AppName=wormuZZ's ModPack (Мир танков)
AppVersion={#ModPackVersion}
AppVerName=wormuZZ's ModPack (Мир танков) {#ModPackVersion}
AppPublisher=wormuZZ
AppContact=wormus74@gmail.com
AppSupportURL=mailto:wormus74@gmail.com
DefaultDirName={code:GetMirTanksPath|}
DisableDirPage=no
DirExistsWarning=no
DisableProgramGroupPage=yes
OutputBaseFilename=wormuZZ_ModPack_MirTanks_v{#ModPackVersion}_Installer
OutputDir=Output
Compression=lzma2/ultra64
SolidCompression=yes
PrivilegesRequired=lowest
ArchitecturesInstallIn64BitMode=x64
WizardStyle=modern
WizardSizePercent=150
WizardImageFile=branding\wizard_image.png
WizardSmallImageFile=branding\wizard_small.png
SetupIconFile=branding\modpack.ico
ShowLanguageDialog=no

VersionInfoVersion=2.1.4.0
VersionInfoProductName=wormuZZ's ModPack (Мир танков)
VersionInfoProductVersion=2.1.4.0
UninstallDisplayName=wormuZZ's ModPack (Мир танков) {#ModPackVersion}
UninstallDisplayIcon={app}\Tanki.exe
UninstallFilesDir={app}\modpack_uninstall

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

[Types]
Name: "custom"; Description: "Компоненты"; Flags: iscustom

[Components]
Name: "rvf"; Description: "▶ Игровые моды (.mtmod, Lesta)"; Types: custom
Name: "rvf\core"; Description: "  • F10 — рандомный танк (wormuZZ, Lesta-edition)"; Types: custom
Name: "rvf\wintik"; Description: "  • Винтик / izeberg.repair (быстрый ремонт)"; Types: custom
Name: "rvf\traffic"; Description: "  • Опасный светофор (svetofor)"; Types: custom
Name: "rvf\gunmarks"; Description: "  • Отметки на орудие (LeBwa, tv.lebwa.gunmarks)"; Types: custom
Name: "rvf\spotted"; Description: "  • Светлячок (izeberg.spotted)"; Types: custom
Name: "xvm"; Description: "▶ XVM 13 (под Мир танков)"; Types: custom
Name: "xvm\expromt"; Description: "  • EXPROMT_MAX (основной XVM-конфиг wormuZZ)"; Types: custom
Name: "xvm\tachometer"; Description: "  • Тащометр (макрос wormuZZ, battleLabels)"; Types: custom

[Files]
; ── F10 рандомайзер (wormuZZ, Lesta MT) → mods\<актуальная_версия> ──
Source: "mir_tanki_mods\Рандомный танк\mods\payload\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\core"; Flags: recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist
; ── XVM МТ: полный com.modxvm.xvm_*.mtmod (сборка Lesta) — из payload; в игру → mods\<версия из клиента> ──
Source: "mir_tanki_mods\xvm\lesta\mods\payload\*"; DestDir: "{code:GetModsDir}"; Components: xvm; Flags: recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist
; ── XVM res_mods (конфиги, py_macro, shared_resources, l10n) — только дерево lesta ──
Source: "mir_tanki_mods\xvm\lesta\res_mods\*"; DestDir: "{app}\res_mods"; Excludes: "xvm.xc.sample;__pycache__;*.pyc"; Components: xvm; Flags: recursesubdirs ignoreversion
; Явная копия updater'а (рекурсия может не подхватить файл в .exe при отсутствии на диске у компилятора).
Source: "mir_tanki_mods\xvm\lesta\res_mods\configs\xvm\py_macro\wormuzz_pack_update.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion
Source: "mir_tanki_mods\xvm\lesta\res_mods\configs\xvm\py_macro\wormuzz_reticle_preset.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion
Source: "Прицел Леста\reticle_preset_lesta.xml"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
Source: "modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.ps1"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
Source: "modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.cmd"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
; xvm.xc — из sample, только если у пользователя ещё нет своего
Source: "mir_tanki_mods\xvm\lesta\res_mods\configs\xvm\xvm.xc.sample"; DestDir: "{app}\res_mods\configs\xvm"; DestName: "xvm.xc"; Components: xvm; Flags: onlyifdoesntexist
; ── Винтик: .mtmod Lesta из mir_tanki_mods + тот же smartRepair.json, что у WoT WG (общая папка Wintik\) ──
Source: "Wintik\mods\configs\protanki\*"; DestDir: "{app}\mods\configs\protanki"; Components: "rvf\wintik"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "mir_tanki_mods\Винтик\mods\payload\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\wintik"; Flags: recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist
; ── Опасный светофор (svetofor) → mods\<актуальная_версия> ──
Source: "Светофор\mods\configs\protanki\*"; DestDir: "{app}\mods\configs\protanki"; Components: "rvf\traffic"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "mir_tanki_mods\Светофор\mods\payload\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\traffic"; Flags: recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist
; ── Светлячок (izeberg.spotted + 2 API) → mods\<актуальная_версия> ──
Source: "mir_tanki_mods\Светлячок\*.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\spotted"; Flags: ignoreversion
; ── Отметки на орудие (LeBwa, tv.lebwa.gunmarks) → mods\<актуальная_версия> ──
Source: "mir_tanki_mods\Отметки на орудие\mods\payload\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\gunmarks"; Flags: recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist
; ── EXPROMT_MAX — тот же эталон, что и у WG (installer\EXPROMT_MAX после sync_expromt) ──
Source: "EXPROMT_MAX\*"; DestDir: "{app}\res_mods\configs\xvm\EXPROMT_MAX"; Components: "xvm\expromt"; Flags: recursesubdirs ignoreversion
Source: "boot_xvm.xc"; DestDir: "{app}\res_mods\configs\xvm"; DestName: "xvm.xc"; Components: "xvm\expromt"; Flags: ignoreversion
; ── Тащометр ──
Source: "mir_tanki_mods\Тащометр\wormuzz_tach.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: "xvm\tachometer"; Flags: ignoreversion
Source: "mir_tanki_mods\Тащометр\battleLabels.xc"; DestDir: "{app}\res_mods\configs\xvm\EXPROMT_MAX"; Components: "xvm\tachometer"; Flags: ignoreversion
; Утилита проверки обновления (как у WG — тот же сайт загрузки)
Source: "ModPackUpdateChecker\wormuZZ_check_update.cmd"; DestDir: "{app}\modpack_tools\update_check"; Flags: ignoreversion
Source: "ModPackUpdateChecker\wormuZZ_check_update.ps1"; DestDir: "{app}\modpack_tools\update_check"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\wormuZZ ModPack (Мир танков)\Проверка обновления модпака"; Filename: "{app}\modpack_tools\update_check\wormuZZ_check_update.cmd"; WorkingDir: "{app}\modpack_tools\update_check"; Comment: "Сравнивает semver с Raw GitHub; если новее — открывает wormuzz-modpack.org для скачивания."

[UninstallDelete]
; Все наши .mtmod лежат в одной папке mods\<версия> (из маркера)
Type: files; Name: "{code:GetModsDirForUninstall}\com.modxvm.xvm_*.mtmod"
Type: filesandordirs; Name: "{code:GetModsDirForUninstall}\com.modxvm.xfw"
Type: filesandordirs; Name: "{code:GetModsDirForUninstall}\net.openwg"
Type: files; Name: "{code:GetModsDirForUninstall}\izeberg.repair*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\izeberg.spotted*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\izeberg.modssettingsapi_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\me.poliroid.modslistapi_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\svetofor*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.lebwa.gunmarks_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.random_vehicle*.mtmod"
Type: files; Name: "{app}\mods\configs\protanki\smartRepair.json"
Type: files; Name: "{app}\mods\configs\protanki\enemyAnnouncer.json"
Type: files; Name: "{app}\res_mods\configs\xvm\xvm.xc"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\EXPROMT_MAX"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\default"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\py_macro"
Type: filesandordirs; Name: "{app}\res_mods\mods\shared_resources\xvm"

[Code]
var
  CompDescLabel: TNewStaticText;
  ContactLabel: TNewStaticText;

procedure UpdateComponentDescription(Sender: TObject);
var
  Idx: Integer;
  Txt: String;
begin
  Idx := WizardForm.ComponentsList.ItemIndex;
  Txt := '';
  case Idx of
    0: Txt := 'Группа клиентских модов (.mtmod) в mods\<актуальная_версия>\.';
    1: Txt := 'F10 — переключение на случайный танк из ангара (wormuZZ, переписан под Lesta-MT, Py3).';
    2: Txt := 'Винтик: izeberg.repair (МТ) + два API-мода. Настройка ремонта одной кнопкой такая же, как для World of Tanks: в игру ставится общий файл Wintik\mods\configs\protanki\smartRepair.json (клавиша SPACE, порядок модулей/экипажа совпадает с пресетом WG). Другую ветку Wintik\ в репозитории мы не держим — правки смарт-ремонта только там.';
    3: Txt := 'Опасный светофор (svetofor): прямая видимость врага, индикация на миникарте.';
    4: Txt := 'Отметки на орудие: tv.lebwa.gunmarks (LeBwa) — прогресс к отметкам (% до 1/2/3) в ангаре и в бою.';
    5: Txt := 'Светлячок (izeberg.spotted): засвет и дамаг по засвету.';
    6: Txt := 'XVM: .mtmod в mir_tanki_mods\xvm\lesta\mods\payload\ (Lesta). В игру кладётся в mods\<версия> автоматически. res_mods — lesta\res_mods\.';
    7: Txt := 'EXPROMT_MAX: уши, миникарта, логи, тащометр и остальной конфиг wormuZZ.';
    8: Txt := 'Тащометр: шкала боя (урон, фраги, захват, ассисты, танкование). Py_macro + battleLabels в EXPROMT_MAX.';
  end;
  CompDescLabel.Caption := Txt;
end;

procedure InitializeWizard;
var
  ReservedH, ContactH: Integer;
begin
  WizardForm.Caption := 'v{#ModPackVersion} — ' + WizardForm.Caption;
  WizardSelectComponents('rvf,rvf\core,rvf\wintik,rvf\traffic,rvf\gunmarks,rvf\spotted,xvm,xvm\expromt,xvm\tachometer');

  ReservedH := ScaleY(116);
  ContactH := ScaleY(16);
  WizardForm.ComponentsList.Height := WizardForm.ComponentsList.Height - ReservedH;

  CompDescLabel := TNewStaticText.Create(WizardForm);
  CompDescLabel.Parent := WizardForm.SelectComponentsPage;
  CompDescLabel.Left := WizardForm.ComponentsList.Left;
  CompDescLabel.Top := WizardForm.ComponentsList.Top + WizardForm.ComponentsList.Height + ScaleY(6);
  CompDescLabel.Width := WizardForm.ComponentsList.Width;
  CompDescLabel.Height := ReservedH - ContactH - ScaleY(10);
  CompDescLabel.AutoSize := False;
  CompDescLabel.WordWrap := True;
  CompDescLabel.ShowAccelChar := False;
  CompDescLabel.Caption := 'Кликни компонент в списке выше, чтобы увидеть описание.';

  ContactLabel := TNewStaticText.Create(WizardForm);
  ContactLabel.Parent := WizardForm.SelectComponentsPage;
  ContactLabel.Left := WizardForm.ComponentsList.Left;
  ContactLabel.Top := CompDescLabel.Top + CompDescLabel.Height + ScaleY(2);
  ContactLabel.Width := WizardForm.ComponentsList.Width;
  ContactLabel.Height := ContactH;
  ContactLabel.AutoSize := False;
  ContactLabel.ShowAccelChar := False;
  ContactLabel.Caption := 'Связь с автором: wormus74@gmail.com';
  ContactLabel.Font.Style := [fsItalic];

  WizardForm.ComponentsList.OnClick := @UpdateComponentDescription;
  WizardForm.ComponentsList.OnClickCheck := @UpdateComponentDescription;
end;

function WotClientRunning: Boolean;
var
  Locator, Svc, List: Variant;
  Tmp: String;
  T: AnsiString;
  C: Longint;
begin
  Result := False;
  try
    Locator := CreateOleObject('WBEMScripting.SWBEMLocator');
    Svc := Locator.ConnectServer('', 'root\CIMV2');
    List := Svc.ExecQuery('SELECT Name FROM Win32_Process WHERE Name=''WorldOfTanks.exe''');
    Result := (Integer(List.Count) > 0);
    if not Result then
    begin
      List := Svc.ExecQuery('SELECT Name FROM Win32_Process WHERE Name=''Tanki.exe''');
      Result := (Integer(List.Count) > 0);
    end;
  except
  end;
  if Result then
    Exit;
  Tmp := ExpandConstant('{tmp}\wot_tl.txt');
  if Exec(ExpandConstant('{sys}\cmd.exe'),
    '/c tasklist /FI "IMAGENAME eq WorldOfTanks.exe" /FI "IMAGENAME eq Tanki.exe" /FO LIST > "' + Tmp + '"',
    '', SW_HIDE, ewWaitUntilTerminated, C) and (C = 0) then
  begin
    if LoadStringFromFile(Tmp, T) then
      Result := (Pos('WorldOfTanks.exe', String(T)) > 0) or (Pos('Tanki.exe', String(T)) > 0);
  end;
end;

function TryCloseWotClient: Boolean;
var
  C, N: Longint;
begin
  for N := 1 to 4 do
  begin
    if not WotClientRunning then
    begin
      Result := True;
      Exit;
    end;
    Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM WorldOfTanks.exe /T', '', SW_HIDE, ewWaitUntilTerminated, C);
    Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM Tanki.exe /T', '', SW_HIDE, ewWaitUntilTerminated, C);
    Sleep(800);
  end;
  Result := not WotClientRunning;
end;

{ Нормализует строки реестра: папка, "...\WorldOfTanks.exe,0", "...\Tanki.exe" /args и т.п. }
function NormalizePathCandidate(const Raw: String): String;
var
  S: String;
  P: Integer;
begin
  S := Trim(Raw);
  if S = '' then
  begin
    Result := '';
    Exit;
  end;
  if (Length(S) > 1) and (S[1] = '"') then
  begin
    Delete(S, 1, 1);
    P := Pos('"', S);
    if P > 0 then
      S := Copy(S, 1, P - 1);
  end;
  P := Pos(',', S);
  if P > 0 then
    S := Trim(Copy(S, 1, P - 1));
  if (Length(S) > 4) and (LowerCase(Copy(S, Length(S) - 3, 4)) = '.exe') then
    S := ExtractFileDir(S);
  Result := RemoveBackslashUnlessRoot(Trim(S));
end;

function HasWorldOfTanksExe(const Path: String): Boolean;
var
  B: String;
begin
  if Trim(Path) = '' then
  begin
    Result := False;
    Exit;
  end;
  B := AddBackslash(Trim(Path));
  Result :=
    FileExists(B + 'WorldOfTanks.exe') or
    FileExists(B + 'win64\WorldOfTanks.exe') or
    FileExists(B + 'Tanki.exe') or
    FileExists(B + 'win64\Tanki.exe') or
    FileExists(B + 'game_info.xml');
end;

function PathFromRegValue(const RootKey: Integer; const KeyName, ValueName: String): String;
var
  S, C: String;
begin
  Result := '';
  if RegQueryStringValue(RootKey, KeyName, ValueName, S) then
  begin
    C := NormalizePathCandidate(S);
    if HasWorldOfTanksExe(C) then
      Result := C;
  end;
end;

function IsMirTanksEntry(const Name, Publisher: String): Boolean;
var
  N, P: String;
begin
  N := LowerCase(Name);
  P := LowerCase(Publisher);
  Result :=
    (Pos('мир танков', N) > 0) or
    (Pos('world of tanks ru', N) > 0) or
    (Pos('lesta', N) > 0) or
    (Pos('tanki.su', N) > 0) or
    (Pos('lesta', P) > 0);
end;

function TryFromUninstallRoot(const RootKey: Integer; const UninstallRoot: String): String;
var
  Keys: TArrayOfString;
  I: Integer;
  K, R, Dn, Pub: String;
begin
  Result := '';
  if not RegGetSubkeyNames(RootKey, UninstallRoot, Keys) then
    Exit;
  for I := 0 to GetArrayLength(Keys) - 1 do
  begin
    K := UninstallRoot + '\' + Keys[I];
    Dn := '';
    Pub := '';
    RegQueryStringValue(RootKey, K, 'DisplayName', Dn);
    RegQueryStringValue(RootKey, K, 'Publisher', Pub);
    if not IsMirTanksEntry(Dn, Pub) then
      Continue;
    R := PathFromRegValue(RootKey, K, 'InstallLocation');
    if R <> '' then begin Result := R; Exit; end;
    R := PathFromRegValue(RootKey, K, 'DisplayIcon');
    if R <> '' then begin Result := R; Exit; end;
    R := PathFromRegValue(RootKey, K, 'UninstallString');
    if R <> '' then begin Result := R; Exit; end;
  end;
end;

function TryMirTanksPathFromRegistry: String;
begin
  Result := '';
  Result := PathFromRegValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Uninstall\MT.RU.PRODUCTION', 'InstallLocation');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKCU, 'Software\Lesta\Launcher\Apps\mt', 'InstDir');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKLM64, 'Software\Lesta\Launcher\Apps\mt', 'InstDir');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKLM64, 'SOFTWARE\Lesta\WorldOfTanks', 'InstallLocation');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKLM64, 'SOFTWARE\Lesta\WorldOfTanks', 'InstPath');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKCU, 'SOFTWARE\Lesta\WorldOfTanks', 'InstallLocation');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKCU, 'SOFTWARE\Lesta\WorldOfTanks', 'InstPath');
  if Result <> '' then Exit;

  Result := PathFromRegValue(HKLM64, 'SOFTWARE\WOW6432Node\Wargaming.net\World of Tanks RU', 'InstallLocation');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKLM64, 'SOFTWARE\Wargaming.net\World of Tanks RU', 'InstallLocation');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKLM32, 'SOFTWARE\Wargaming.net\World of Tanks RU', 'InstallLocation');
  if Result <> '' then Exit;
  Result := PathFromRegValue(HKCU, 'SOFTWARE\Wargaming.net\World of Tanks RU', 'InstallLocation');
  if Result <> '' then Exit;

  Result := TryFromUninstallRoot(HKLM64, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall');
  if Result <> '' then Exit;
  Result := TryFromUninstallRoot(HKLM32, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall');
  if Result <> '' then Exit;
  Result := TryFromUninstallRoot(HKCU, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall');
end;

function GetMirTanksPath(Param: String): String;
begin
  Result := TryMirTanksPathFromRegistry;
  if Result <> '' then
    Exit;
  Result := ExpandConstant('{pf}');
end;

{ Ищет содержимое тега <Tag>...</Tag> в произвольном XML-тексте. }
function ExtractTagValue(const Body, Tag: String): String;
var
  Open, Close: String;
  L: String;
  p1, p2: Integer;
begin
  Result := '';
  Open := '<' + LowerCase(Tag) + '>';
  Close := '</' + LowerCase(Tag) + '>';
  L := LowerCase(Body);
  p1 := Pos(Open, L);
  p2 := Pos(Close, L);
  if (p1 > 0) and (p2 > p1) then
    Result := Trim(Copy(Body, p1 + Length(Open), p2 - p1 - Length(Open)));
end;

function GetWoTVersionFromFile(const APath: String): String;
var
  T: AnsiString;
  Body, V: String;
begin
  Result := '';
  if (APath = '') or not FileExists(APath) then
    Exit;
  if not LoadStringFromFile(APath, T) then
    Exit;
  Body := String(T);
  V := ExtractTagValue(Body, 'version');
  if V = '' then V := ExtractTagValue(Body, 'version_full');
  if V = '' then V := ExtractTagValue(Body, 'game_version');
  Result := V;
end;

{ Убирает v. … #build из <version> — имя папки mods\<x.x.x.x>, не mods\v.x.x.x.x #… }
function SanitizeVersionForModsPath(const Raw: String): String;
var
  I, P, L: Integer;
  S, OutS: String;
begin
  OutS := '';
  S := Trim(Raw);
  if S = '' then
  begin
    Result := '';
    Exit;
  end;
  if (Length(S) > 1) and ((S[1] = 'v') or (S[1] = 'V')) and (S[2] = '.') then
    S := Trim(Copy(S, 3, Length(S) - 2));
  P := Pos(' #', S);
  if P > 0 then
    S := Trim(Copy(S, 1, P - 1));
  P := Pos(#9, S);
  if P > 0 then
    S := Trim(Copy(S, 1, P - 1));
  L := Length(S);
  for I := 1 to L do
  begin
    if (((S[I] >= '0') and (S[I] <= '9')) or (S[I] = '.')) then
      OutS := OutS + Copy(S, I, 1);
  end;
  if (Length(OutS) = 0) or (Pos('.', OutS) = 0) then
    Result := ''
  else
    Result := OutS;
end;

function GetWoTVersion: String;
var
  T, U, App: String;
begin
  App := AddBackslash(ExpandConstant('{app}'));
  T := GetWoTVersionFromFile(App + 'version.xml');
  if T = '' then T := GetWoTVersionFromFile(App + 'win64\version.xml');
  if T = '' then T := GetWoTVersionFromFile(App + 'win32\version.xml');
  if T = '' then T := GetWoTVersionFromFile(App + 'game_info.xml');
  U := SanitizeVersionForModsPath(T);
  if U <> '' then Result := U else Result := '';
end;

function IsVersionDirName(const S: String): Boolean;
var
  I: Integer;
begin
  Result := (Length(S) > 0) and (Pos('.', S) > 0);
  if not Result then
    Exit;
  for I := 1 to Length(S) do
    if not (((S[I] >= '0') and (S[I] <= '9')) or (S[I] = '.')) then
    begin
      Result := False;
      Exit;
    end;
end;

function StrSegToInt(const Sub: String): Integer;
var
  J, C: Integer;
begin
  Result := 0;
  if Sub = '' then
    Exit;
  for J := 1 to Length(Sub) do
  begin
    C := Ord(Sub[J]) - Ord('0');
    if (C < 0) or (C > 9) then
    begin
      Result := 0;
      Exit;
    end;
    Result := Result * 10 + C;
  end;
end;

function GetVersionSegment(const Ver: String; const N: Integer): Integer;
var
  I, P, Start: Integer;
  Sub: String;
  Len: Integer;
begin
  Result := 0;
  Start := 1;
  Len := Length(Ver);
  for I := 1 to N - 1 do
  begin
    P := Pos('.', Copy(Ver, Start, Len - Start + 1));
    if P = 0 then
      Exit;
    Start := Start + P;
  end;
  P := Pos('.', Copy(Ver, Start, Len - Start + 1));
  if P > 0 then
    Sub := Copy(Ver, Start, P - 1)
  else
    Sub := Copy(Ver, Start, Len - Start + 1);
  Result := StrSegToInt(Trim(Sub));
end;

function VersionIsGreater(const A, B: String): Boolean;
var
  I, Sa, Sb: Integer;
begin
  Result := False;
  for I := 1 to 8 do
  begin
    Sa := GetVersionSegment(A, I);
    Sb := GetVersionSegment(B, I);
    if Sa > Sb then
    begin
      Result := True;
      Exit;
    end;
    if Sa < Sb then
    begin
      Result := False;
      Exit;
    end;
  end;
end;

function GetLatestModsSubdir: String;
var
  Mods, Pat, Best: String;
  F: TFindRec;
begin
  Result := '';
  Best := '';
  Mods := AddBackslash(ExpandConstant('{app}\mods'));
  if not DirExists(Mods) then
    Exit;
  Pat := Mods + '*';
  if not FindFirst(Pat, F) then
    Exit;
  try
    repeat
      if (F.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
        if (F.Name <> '.') and (F.Name <> '..') then
          if IsVersionDirName(F.Name) then
            if (Best = '') or VersionIsGreater(F.Name, Best) then
              Best := F.Name;
    until not FindNext(F);
  finally
    FindClose(F);
  end;
  Result := Best;
end;

function GetResolvedModsVersion: String;
begin
  Result := GetWoTVersion;
  if Result = '' then
    Result := GetLatestModsSubdir;
  { Если ни version.xml/game_info.xml не читаются, ни mods\* пуста — это не клиент игры. }
  if Result = '' then
    RaiseException('Не удалось определить версию клиента «Мир танков». Выбери корень установленной игры (там, где Tanki.exe / WorldOfTanks.exe или game_info.xml).');
end;

function GetModsDirCore(const AllowCreate: Boolean): String;
var
  Base: String;
begin
  Base := AddBackslash(ExpandConstant('{app}\mods')) + GetResolvedModsVersion;
  if AllowCreate then
    if not ForceDirectories(Base) then
      RaiseException('Не удалось создать: ' + Base);
  Result := Base;
end;

function GetModsDir(Param: String): String;
begin
  Result := GetModsDirCore(True);
end;

procedure SaveModpackUpdateCheckerArtifacts;
var
  Dir, IniTxt: String;
begin
  Dir := AddBackslash(ExpandConstant('{app}')) + 'modpack_tools\update_check';
  if not ForceDirectories(Dir) then
    RaiseException('Не удалось создать каталог утилиты обновления: ' + Dir);
  SaveStringToFile(AddBackslash(Dir) + 'wormuzz_installed_pack_semver.txt',
    Trim(ExpandConstant('{#ModPackVersion}')) + #13#10, False);
  IniTxt :=
    '[URLs]' + #13#10 +
    'RemoteSemverURL=' + Trim(ExpandConstant('{#RemoteModpackSemverURL}')) + #13#10 +
    'DownloadPageURL=' + Trim(ExpandConstant('{#ModpackDownloadPage}')) + #13#10;
  SaveStringToFile(AddBackslash(Dir) + 'wormuzz_update_urls.ini', IniTxt, False);
end;

procedure SaveInstalledModsVersionMarker;
var
  P: String;
begin
  P := AddBackslash(ExpandConstant('{app}\modpack_uninstall'));
  ForceDirectories(P);
  SaveStringToFile(P + 'wormuzz_mods_version.txt', GetResolvedModsVersion + #13#10, False);
end;

function GetModsDirForUninstall(Param: String): String;
var
  Path, Line: String;
  T: AnsiString;
begin
  Result := '';
  Path := AddBackslash(ExpandConstant('{app}\modpack_uninstall')) + 'wormuzz_mods_version.txt';
  if LoadStringFromFile(Path, T) then
  begin
    Line := Trim(String(T));
    if IsVersionDirName(Line) then
      Result := AddBackslash(ExpandConstant('{app}\mods')) + Line;
  end;
  if Result = '' then
    Result := GetModsDirCore(False);
end;

procedure DeleteRel(const RelPath: String);
var
  FullPath: String;
begin
  FullPath := AddBackslash(ExpandConstant('{app}')) + RelPath;
  if FileExists(FullPath) then
    DeleteFile(FullPath)
  else if DirExists(FullPath) then
    DelTree(FullPath, True, True, True);
end;

procedure DeleteMaskInRel(const RelDir, Mask: String);
var
  F: TFindRec;
  Dir, Pat: String;
begin
  Dir := AddBackslash(ExpandConstant('{app}')) + RelDir;
  if not DirExists(Dir) then
    Exit;
  Pat := AddBackslash(Dir) + Mask;
  if FindFirst(Pat, F) then
  try
    repeat
      if (F.Name <> '.') and (F.Name <> '..') then
        DeleteRel(AddBackslash(RelDir) + F.Name);
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

procedure RunSilentUninstaller;
var
  Unins: String;
  C: Longint;
begin
  Unins := AddBackslash(ExpandConstant('{app}\modpack_uninstall')) + 'unins000.exe';
  if not FileExists(Unins) then
    Exit;
  Exec(Unins, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE,
    ewWaitUntilTerminated, C);
end;

procedure CleanupKnownArtifacts;
var
  ModsRel: String;
begin
  ModsRel := 'mods\' + GetResolvedModsVersion;
  DeleteMaskInRel(ModsRel, 'com.modxvm.xvm_*.mtmod');
  DeleteRel(ModsRel + '\com.modxvm.xfw');
  DeleteRel(ModsRel + '\net.openwg');
  DeleteMaskInRel(ModsRel, 'izeberg.repair*.mtmod');
  DeleteMaskInRel(ModsRel, 'izeberg.spotted*.mtmod');
  DeleteMaskInRel(ModsRel, 'izeberg.modssettingsapi_*.mtmod');
  DeleteMaskInRel(ModsRel, 'me.poliroid.modslistapi_*.mtmod');
  DeleteMaskInRel(ModsRel, 'svetofor*.mtmod');
  DeleteMaskInRel(ModsRel, 'tv.lebwa.gunmarks_*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.random_vehicle*.mtmod');
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpSelectDir then
  begin
    if WotClientRunning then
    begin
      case MsgBox('Клиент игры запущен (WorldOfTanks.exe / Tanki.exe). Закрыть его сейчас?'#13#10'(Да — taskkill, Нет — вернуться и закрыть вручную)',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON1) of
        IDYES:
          if not TryCloseWotClient then
          begin
            MsgBox('Не удалось завершить клиент. Закрой игру вручную и нажми «Далее» снова.',
              mbError, MB_OK);
            Result := False;
          end;
        IDNO:
          Result := False;
      end;
    end;
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if WotClientRunning then
  begin
    case MsgBox('Клиент игры запущен. Закрыть его перед копированием файлов?'#13#10'(Да — taskkill, Нет / Отмена — прервать установку)',
      mbConfirmation, MB_YESNOCANCEL or MB_DEFBUTTON1) of
      IDYES:
        if not TryCloseWotClient then
        begin
          Result := 'Не удалось завершить клиент. Закрой игру вручную и повтори установку.';
          Exit;
        end;
      IDNO, IDCANCEL:
        begin
          Result := 'Закрой клиент игры и запусти установщик снова.';
          Exit;
        end;
    end;
  end;
  RunSilentUninstaller;
  CleanupKnownArtifacts;
end;

procedure ApplyReticlePresetIfNaked;
var
  Cmd, Args: String;
  Code: Integer;
begin
  if not IsComponentSelected('xvm') then
    Exit;
  Cmd := ExpandConstant('{app}\modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.cmd');
  if not FileExists(Cmd) then
    Exit;
  Args := 'Lesta Install';
  if Exec(Cmd, Args, ExpandConstant('{app}\modpack_tools\reticle_preset'),
    SW_HIDE, ewWaitUntilTerminated, Code) then
    { ignore exit code — prefs may be missing or already customized }
  else
    { silent }
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    SaveInstalledModsVersionMarker;
    SaveModpackUpdateCheckerArtifacts;
    ApplyReticlePresetIfNaked;
  end;

  if CurStep <> ssInstall then
    Exit;
  if not WotClientRunning then
    Exit;
  case MsgBox('Клиент игры запущен. Закрыть его перед копированием файлов?'#13#10'(Да — taskkill, Нет / Отмена — прервать установку)',
    mbConfirmation, MB_YESNOCANCEL or MB_DEFBUTTON1) of
    IDYES:
      if not TryCloseWotClient then
        RaiseException('Не удалось завершить клиент. Закрой игру вручную и повтори установку.');
    IDNO, IDCANCEL:
      RaiseException('Закрой клиент игры и запусти установщик снова.');
  end;
end;
