; =========================
; Мир танков (Lesta) — отдельный установщик от World of Tanks (WG)
; =========================
; Staging Lesta (клиент {#LestaClientVersion}): xvm\lesta\, Винтик\Lesta\; EXPROMT_MAX после sync_expromt.cmd.
; .mtmod → {app}\mods\<версия из game_info.xml/version.xml>; fallback — #define LestaClientVersion.
; Остальное: mir_tanki_mods\ (F10, отметки, светлячок, xp-filter, тащометр).
; Сборка: build_installer_mirtanks.cmd

#define ModPackVersion "2.3.0"
#define LestaClientVersion "1.47.0.0"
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

VersionInfoVersion={#ModPackVersion}.0
VersionInfoProductName=wormuZZ's ModPack (Мир танков)
VersionInfoProductVersion={#ModPackVersion}
UninstallDisplayName=wormuZZ's ModPack (Мир танков) {#ModPackVersion}
UninstallDisplayIcon={app}\Tanki.exe
UninstallFilesDir={app}\modpack_uninstall

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

; При переустановке снятие галки удаляет файлы компонента из mods (см. RemoveUnselectedComponentFiles).
; Переопределяем штатное предупреждение Inno («не удалит их») — оно здесь неверно.
[Messages]
NoUninstallWarningTitle=Снятие компонентов
NoUninstallWarning=Программа установки обнаружила, что следующие компоненты уже установлены:%n%n%1%n%nСнятие галки с этих компонентов УДАЛИТ их файлы из клиента (папка mods).%n%nПродолжить?

[Types]
Name: "custom"; Description: "Компоненты"; Flags: iscustom

[Components]
Name: "rvf"; Description: "▶ Игровые моды (.mtmod, Lesta)"; Types: custom
Name: "rvf\core"; Description: "  • F10 + кнопка «Случайный танк» (wormuZZ, Lesta)"; Types: custom
Name: "rvf\wintik"; Description: "  • Винтик / Wintik (ProTanki / Yusha)"; Types: custom
Name: "rvf\clearshot"; Description: "  • Прострел на миникарте (wormuZZ)"; Types: custom
Name: "rvf\gunmarks"; Description: "  • Отметки на орудие (ProTanki / Yusha)"; Types: custom
Name: "rvf\hits"; Description: "  • Цветные отметки попадания (wormuZZ, как на WG)"; Types: custom
Name: "rvf\dispersion"; Description: "  • Уменьшение размера прицела (wormuZZ)"; Types: custom
Name: "rvf\responsive"; Description: "  • Быстрый отклик прицела (wormuZZ)"; Types: custom
Name: "rvf\xpfilter"; Description: "  • Фильтр «Курс обмена» (wormuZZ)"; Types: custom
Name: "rvf\nidin"; Description: "  • NIDIN: подсказка ПМ (wormuZZ, Lesta)"; Types: custom
Name: "rvf\reserve"; Description: "  • Танки в резерве (wormuZZ)"; Types: custom
Name: "rvf\smartcoach"; Description: "  • Позиция на старте боя / Smart Coach (wormuZZ, опционально)"; Flags: dontinheritcheck
Name: "xvm"; Description: "▶ XVM 13 (под Мир танков)"; Types: custom
Name: "xvm\expromt"; Description: "  • EXPROMT_MAX (основной XVM-конфиг wormuZZ)"; Types: custom
Name: "xvm\tachometer"; Description: "  • Тащометр (макрос wormuZZ, battleLabels)"; Types: custom
Name: "xvm\capturesound"; Description: "  • Звуки: захват базы (wormuZZ)"; Types: custom

[Files]
; Превью компонентов (страница выбора): генератор branding\previews\_build_previews.py
Source: "branding\previews\*.bmp"; Flags: dontcopy
; ── F10 рандомайзер (wormuZZ, Lesta MT) → mods\<актуальная_версия> ──
Source: "mir_tanki_mods\Рандомный танк\mods\payload\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\core"; Flags: recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist
Source: "mir_tanki_mods\Рандомный танк ui\mods\payload\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\core"; Flags: recursesubdirs createallsubdirs ignoreversion skipifsourcedoesntexist
; ── XVM Lesta 14.0.0.0004 + OpenWG 2.8.5 (клиент 1.46: XVM 0084 вешал ангар — CounterUI/tooltip SWF) ──
Source: "xvm\lesta\mods\payload\*"; DestDir: "{code:GetModsDir}"; Components: xvm; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "net.openwg\net.openwg.gameface_*.mtmod"
; ── XVM res_mods: default, py_macro, shared_resources ──
Source: "xvm\lesta\res_mods\*"; DestDir: "{app}\res_mods"; Excludes: "xvm.xc.sample,__pycache__,*.pyc,{#LestaClientVersion}"; Components: xvm; Flags: recursesubdirs ignoreversion
Source: "shared\py_macro\wormuzz_pack_update.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion skipifsourcedoesntexist
Source: "shared\py_macro\wormuzz_reticle_preset.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion skipifsourcedoesntexist
Source: "mir_tanki_mods\xvm\lesta\res_mods\configs\xvm\py_macro\wormuzz_random_hangar.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: "xvm\expromt"; Flags: ignoreversion skipifsourcedoesntexist
Source: "mir_tanki_mods\xvm\lesta\res_mods\configs\xvm\py_macro\wormuzz_reserve_hangar.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: "xvm\expromt"; Flags: ignoreversion
Source: "Прицел Леста\reticle_preset_lesta.xml"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
Source: "modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.ps1"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
Source: "modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.cmd"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
; xvm.xc — из sample, только если у пользователя ещё нет своего
Source: "xvm\lesta\res_mods\configs\xvm\xvm.xc.sample"; DestDir: "{app}\res_mods\configs\xvm"; DestName: "xvm.xc"; Components: xvm; Flags: onlyifdoesntexist
; ── Винтик Lesta 1.47: smartequipment 8.1.02; OpenWG только из XVM ──
Source: "Винтик\Lesta\mods\configs\protanki\smartRepair.json"; DestDir: "{app}\mods\configs\protanki"; Components: "rvf\wintik"; Flags: onlyifdoesntexist
Source: "Винтик\Lesta\mods\1.45.0.0\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\wintik"; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "net.openwg*,tv.protanki.enemyannouncer_*,tv.protanki.gunmarkscalc_*,tv.protanki.damagestickers*"
; Окно «Настройка модификаций» (ModsSettingsAPI 1.7.1 + ModsListAPI 1.6.01) — со всеми компонентами, у которых
;   там настройки: раньше приезжало только внутри Винтика/Отметок — сняли обе галки, и окна настроек нет вовсе.
Source: "Винтик\Lesta\mods\1.45.0.0\izeberg.modssettingsapi_1.7.1.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\wintik or rvf\gunmarks or rvf\smartcoach or xvm\capturesound"; Flags: ignoreversion
Source: "Винтик\Lesta\mods\1.45.0.0\me.poliroid.modslistapi_1.6.01.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\wintik or rvf\gunmarks or rvf\smartcoach or xvm\capturesound"; Flags: ignoreversion
; ── Фильтр «Курс обмена» (wormuZZ) → mods\<актуальная_версия> ──
Source: "mir_tanki_mods\xp_convert_filter\mods\payload\wormuzz.xp_convert_filter.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\xpfilter"; Flags: ignoreversion skipifsourcedoesntexist
; Прострел на миникарте (wormuzz.clear_shot 1.5.0): голубая вспышка — из wormuzz.coach_marker.mtmod (ставится и с этим компонентом).
Source: "mir_tanki_mods\clear_shot\mods\payload\wormuzz.clear_shot.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\clearshot"; Flags: ignoreversion
; Звуки боя (wormuzz.capture_sound 1.4.0): захват базы (таймер, 10 с, «банкрот»); выстрел арты из сборки убран;
;   звуки — банк XVM + EXPROMT sounds.xc, поэтому компонент внутри xvm.
Source: "mir_tanki_mods\capture_sound\mods\payload\wormuzz.capture_sound.mtmod"; DestDir: "{code:GetModsDir}"; Components: "xvm\capturesound"; Flags: ignoreversion
; Голосовая связь (wormuzz.voice_retry 1.0.0, всегда; отдельной галки нет): повтор подключения Vivox при разовом
;   сбое (Lesta без мода молча остаётся без голоса до перезахода).
Source: "mir_tanki_mods\voice_retry\mods\payload\wormuzz.voice_retry.mtmod"; DestDir: "{code:GetModsDir}"; Flags: ignoreversion
Source: "mir_tanki_mods\nidin_setup\mods\payload\wormuzz.nidin_setup.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\nidin"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\wormuzz_nidin_setup\src\res\configs\wormuzz\nidin_presets.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\nidin"; Flags: ignoreversion skipifsourcedoesntexist
; Танки в резерве (wormuzz.reserve_filter 1.0.0): фильтр карусели + пункт в меню танка; кнопка над каруселью — py_macro XVM
Source: "mir_tanki_mods\reserve_filter\mods\payload\wormuzz.reserve_filter.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\reserve"; Flags: ignoreversion
; Smart Coach: по умолчанию выключен; окно настроек (ModsSettings/ModsList) — строки выше, без него тренер работает на JSON
Source: "mir_tanki_mods\smart_guide\mods\payload\wormuzz.smart_guide.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\smartcoach"; Flags: ignoreversion
; Голубые метки: флаг Smart Coach + вспышка прострела (clear_shot) — SWF сняты с клиента {#LestaClientVersion} (_build_coach_marker.py) → только на эту версию.
Source: "mir_tanki_mods\smart_guide\mods\payload\wormuzz.coach_marker.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\smartcoach or rvf\clearshot"; Flags: ignoreversion; Check: IsBuiltClient
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\tactical_maps.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: ignoreversion
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\tactical_maps_user.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: onlyifdoesntexist
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\hawg_positions.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: ignoreversion
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\cover_map_lesta.json"; DestDir: "{app}\res_mods\configs\wormuzz"; DestName: "cover_map.json"; Components: "rvf\smartcoach"; Flags: ignoreversion
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\tank_traits.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: ignoreversion
; ── Отметки (ProTanki) Lesta: gunmarkscalc 8.1.32 для клиента 1.47 ──
Source: "Отметки на ствол\Lesta\mods\configs\protanki\gunMarksCalculator.json"; DestDir: "{app}\mods\configs\protanki"; Components: "rvf\gunmarks"; Flags: onlyifdoesntexist
Source: "Отметки на ствол\Lesta\mods\configs\protanki\gunmarks\gunmarks.json"; DestDir: "{app}\mods\configs\protanki\gunmarks"; Components: "rvf\gunmarks"; Flags: onlyifdoesntexist
Source: "Отметки на ствол\Lesta\mods\1.45.0.0\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\gunmarks"; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "net.openwg*,tv.protanki.smartequipment_*,tv.protanki.enemyannouncer_*,tv.protanki.damagestickers*"
; ── Цветные отметки попадания: wormuzz.hit_colors (_build_hit_colors_lesta.py) — схема как на WG.
;    Заменяет tv.protanki.damagestickers (те же текстуры D_*), его удаляем всегда.
Source: "Цветные попадания\Lesta\mods\wormuzz.hit_colors.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\hits"; Flags: ignoreversion
; Круг сведения ×0.5814 и его минимальный размер (wormuzz.dispersion 0.1.3); Pruszko purge on install
Source: "mir_tanki_mods\dispersion\mods\payload\wormuzz.dispersion.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\dispersion"; Flags: ignoreversion
; Быстрый отклик прицела (wormuzz.responsive_reticle 0.3.1): маркер и круг каждый кадр; сервер/башня — 10 Гц
Source: "mir_tanki_mods\responsive_reticle\mods\payload\wormuzz.responsive_reticle.mtmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\responsive"; Flags: ignoreversion
; ── EXPROMT_MAX — тот же эталон, что и у WG (installer\EXPROMT_MAX после sync_expromt) ──
Source: "EXPROMT_MAX\*"; DestDir: "{app}\res_mods\configs\xvm\EXPROMT_MAX"; Components: "xvm\expromt"; Flags: recursesubdirs ignoreversion
Source: "mir_tanki_mods\lesta_expromt\carousel.xc"; DestDir: "{app}\res_mods\configs\xvm\EXPROMT_MAX"; Components: "xvm\expromt"; Flags: ignoreversion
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
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.smartequipment_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.enemyannouncer_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\izeberg.repair*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\izeberg.modssettingsapi_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\me.poliroid.modslistapi_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\svetofor*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.gunmarkscalc_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.damagestickers*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.hit_colors*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.dispersion*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.responsive_reticle*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\pruszko.dispersion_reticle_*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\pruszko.responsive_reticle_*.mtmod"
Type: files; Name: "{app}\mods\configs\protanki\gunMarksCalculator.json"
Type: files; Name: "{app}\mods\configs\protanki\gunmarks\gunmarks.json"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.random_vehicle*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.random_vehicle.ui*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.xp_convert_filter.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.ballistic_reticle.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.no_elevate.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.clear_shot.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.capture_sound*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.voice_retry*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.nidin_setup.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.reserve_filter*.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.smart_guide.mtmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.coach_marker.mtmod"
Type: files; Name: "{app}\mods\configs\protanki\smartRepair.json"
Type: files; Name: "{app}\mods\configs\protanki\enemyAnnouncer.json"
Type: files; Name: "{app}\res_mods\configs\xvm\xvm.xc"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\EXPROMT_MAX"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\default"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\py_macro"
Type: filesandordirs; Name: "{app}\res_mods\mods\shared_resources\xvm"

[Code]
var
  CompDescLabel: TNewMemo;
  ContactLabel: TNewStaticText;
  PreviewImg: TBitmapImage;

{ Ключ превью (branding\previews\<key>.bmp) по строке списка компонентов. }
procedure ShowComponentPreview(Idx: Integer);
var
  Keys: TStringList;
  F: String;
begin
  Keys := TStringList.Create;
  try
    Keys.CommaText := 'mods,f10,wintik,clearshot,gunmarks,hits_lesta,dispersion,responsive,xpfilter,nidin,reserve,smartcoach,xvm,expromt,tach,capture';
    PreviewImg.Visible := (Idx >= 0) and (Idx < Keys.Count);
    if not PreviewImg.Visible then
      Exit;
    F := Keys[Idx] + '.bmp';
    if not FileExists(ExpandConstant('{tmp}\' + F)) then
      ExtractTemporaryFile(F);
    PreviewImg.Bitmap.LoadFromFile(ExpandConstant('{tmp}\' + F));
  finally
    Keys.Free;
  end;
end;

procedure UpdateComponentDescription(Sender: TObject);
var
  Idx: Integer;
  Txt: String;
begin
  Idx := WizardForm.ComponentsList.ItemIndex;
  Txt := '';
  case Idx of
    0: Txt := 'Игровые моды (.mtmod) — ставятся в mods\<версия клиента>\. Можно включать по одному. Вместе с любыми компонентами всегда ставится wormuzz.voice_retry: если голосовая связь при входе не подключилась с первого раза (сбой сервера голоса), игра тихо пробует ещё раз (без мода голос пропадает до перезахода).';
    1: Txt := 'F10 + кнопка «Случайный танк» над каруселью (XVM, нужен xvm\expromt) + иконка в фильтрах карусели. Логика — wormuzz.random_vehicle (.mtmod).';
    2: Txt := 'Винтик (ProTanki / Yusha): smartequipment 8.1.02 (Lesta 1.47) + smartRepair.json — пробел (57), пресет модпака, «экономить на ремонте». OpenWG только из XVM.';
    3: Txt := 'Прострел на миникарте (wormuZZ): враг, до которого из ствола твоего танка прямо сейчас есть линия огня (не через рельеф, дома и камни), подсвечивается на миникарте и мигает голубым. Не путается с «Внимание» и «Поддержите огнём» от союзников. Видно только тебе; после гибели танка не рисуется. Прицел не трогает.';
    4: Txt := 'Отметки на орудие (ProTanki / Yusha): gunmarkscalc 8.1.32 для Мира танков 1.47 — процент и темп к 1/2/3 отметкам в бою.';
    5: Txt := 'Цветные отметки попадания (wormuZZ, как на WG): пробитие — красное, непробитие и рикошет — зелёные, фугас без пробития — белый. Вместо стандартных серых следов.';
    6: Txt := 'Уменьшение размера прицела (wormuZZ.dispersion 0.1.3).' + #13#10 + #13#10
      + 'Круг сведения рисуется в 0.58 от игрового — реальный разброс вместо раздутого. Минимальный размер круга уменьшен так же, поэтому и сведённый круг меньше игрового. Танки с двойной стабилизацией — оба круга; арта — без изменений.' + #13#10 + #13#10
      + 'Без липкости к рельефу. При установке pruszko.dispersion_reticle удаляется.';
    7: Txt := 'Быстрый отклик прицела (wormuZZ.responsive_reticle 0.3.1).' + #13#10 + #13#10
      + 'Маркер прицела, ствол и размер круга успевают за мышью: обновление каждый кадр вместо 10 раз в секунду (круг раскрывается и сводится плавно, сведение не ускоряется). Позиция маркера — как в игре.' + #13#10 + #13#10
      + 'Точка на сервер и синхронизация башни — с ванильной частотой. Pruszko Responsive Reticle при установке удаляется.';
    8: Txt := 'Фильтр «Курс обмена» (wormuZZ): в окне перевода боевого опыта в свободный остаются только премиумные, наградные и ивентовые танки — опыт с прокачиваемых веток случайно не уйдёт.' + #13#10 + #13#10
      + 'Ctrl+Shift+X в ангаре — выключить / включить фильтр (запоминается). Выключен — в окне снова все танки, переводи опыт с любого.' + #13#10 + #13#10
      + 'Мод не меняет курс, цену и сам обмен — только список в окне.';
    9: Txt := 'NIDIN гид (wormuZZ, Lesta): подсветка полевой модернизации по nidin.ru.' + #13#10
      + 'Ctrl+Shift+N — выкл.';
    10: Txt := 'Танки в резерве (wormuZZ). Танки, на которых почти не играешь, прячутся из обычной карусели ангара, чтобы не мешали.' + #13#10 + #13#10
      + 'Пометить: правая кнопка по танку в карусели — «В резерв». Показать только резерв: пункт «Показать резерв» в том же меню или кнопка «Резерв» над каруселью (нужен XVM). Снять пометку — «Вернуть из резерва».' + #13#10 + #13#10
      + 'Танк, на котором стоишь сейчас, из карусели не пропадает. Пометки хранятся для каждого аккаунта отдельно. Встроенные пункты резерва XVM («Отметить как резерв») из меню убираются — их заменяет этот мод. Сами танки, фильтры игры и избранное он не меняет.';
    11: Txt := 'Позиция на старте боя / Smart Coach (wormuZZ). По умолчанию выключен.' + #13#10 + #13#10
      + 'В начале боя ставит метку на миникарте (видна только тебе) и даёт 3 строки: куда ехать, какой прострел держать, куда откатиться. Учитывает карту, респаун и роль танка.' + #13#10 + #13#10
      + 'Дальше — короткие советы по ситуации и разбор после боя. Где готовой точки на карте нет — на 25–45-й секунде метка туда, куда едут свои твоего класса.';
    12: Txt := 'XVM 14 (Lesta): движок интерфейса — статистика в ушах, маркеры, миникарта. Настройки интерфейса — в EXPROMT_MAX ниже.' + #13#10 + #13#10
      + 'Прицел модпака: при первом входе в ангар один раз выставляет чистый прицел (без сетки, с таймером перезарядки), в снайперском режиме — горизонтальную стабилизацию, без затемнения оптики, дополнительные приближения и вход с x2. Потом прицел можно настроить как угодно — модпак его больше не трогает.';
    13: Txt := 'EXPROMT_MAX: уши со статистикой, точка засвета у врагов, миникарта, лог урона и остальной конфиг wormuZZ. Кнопка «Случайный танк» над каруселью появляется, только если стоит F10.';
    14: Txt := 'Тащометр: шкала «насколько ты тащишь» в бою (урон, фраги, захват, ассисты, танкование). Перетаскивается мышью.';
    15: Txt := 'Звуки боя (wormuZZ).' + #13#10 + #13#10
      + 'Захват базы: вместо сирены (похожа на воздушную тревогу) — негромкий «таймер»: «тук» раз в секунду, пока захватывают нашу базу, а последние 10 секунд — вдвое чаще. Базу всё-таки взяли — звук «банкрот». Когда базу захватываем мы — без звука.' + #13#10 + #13#10
      + 'В игре: «Настройка модификаций» → «wormuZZ · Звук захвата базы» — звук для нашей базы и базы врага (таймер, сердцебиение, сирена или без звука) и «банкрот». Окно настроек ставится вместе со звуками.' + #13#10 + #13#10
      + 'Звуки лежат в банке XVM, поэтому нужен XVM с EXPROMT_MAX.';
  end;
  CompDescLabel.Text := Txt;
  ShowComponentPreview(Idx);
end;

procedure InitializeWizard;
var
  ContactH, ColW, Y: Integer;
  L: TNewCheckListBox;
begin
  WizardForm.Caption := 'v{#ModPackVersion} — ' + WizardForm.Caption;
  WizardSelectComponents('rvf,rvf\core,rvf\wintik,rvf\clearshot,rvf\gunmarks,rvf\hits,rvf\dispersion,rvf\responsive,rvf\xpfilter,rvf\nidin,rvf\reserve,xvm,xvm\expromt,xvm\tachometer,xvm\capturesound,!rvf\smartcoach');

  { Слева список, справа превью 288x162 + описание с прокруткой. }
  L := WizardForm.ComponentsList;
  ContactH := ScaleY(16);
  ColW := ScaleX(288);
  L.Height := L.Height - ContactH - ScaleY(4);
  L.Width := L.Width - ColW - ScaleX(8);

  PreviewImg := TBitmapImage.Create(WizardForm);
  PreviewImg.Parent := WizardForm.SelectComponentsPage;
  PreviewImg.SetBounds(L.Left + L.Width + ScaleX(8), L.Top, ColW, ScaleY(162));
  PreviewImg.Stretch := True;
  PreviewImg.Visible := False;

  Y := PreviewImg.Top + PreviewImg.Height + ScaleY(6);
  CompDescLabel := TNewMemo.Create(WizardForm);
  CompDescLabel.Parent := WizardForm.SelectComponentsPage;
  CompDescLabel.SetBounds(PreviewImg.Left, Y, ColW, L.Top + L.Height + ContactH + ScaleY(4) - Y);
  CompDescLabel.ReadOnly := True;
  CompDescLabel.WordWrap := True;
  CompDescLabel.ScrollBars := ssVertical;
  CompDescLabel.Text := 'Кликни компонент в списке слева — здесь появятся картинка и описание.';

  ContactLabel := TNewStaticText.Create(WizardForm);
  ContactLabel.Parent := WizardForm.SelectComponentsPage;
  ContactLabel.Left := L.Left;
  ContactLabel.Top := L.Top + L.Height + ScaleY(4);
  ContactLabel.Width := WizardForm.ComponentsList.Width;
  ContactLabel.Height := ContactH;
  ContactLabel.AutoSize := False;
  ContactLabel.ShowAccelChar := False;
  ContactLabel.Caption := 'Автор: wormuZZ · wormus74@gmail.com';
  ContactLabel.Font.Style := [fsItalic];

  WizardForm.ComponentsList.OnClick := @UpdateComponentDescription;
  WizardForm.ComponentsList.OnClickCheck := @UpdateComponentDescription;
  L.ItemIndex := 0;
  UpdateComponentDescription(nil);
end;

function NormalizeFsPath(const P: String): String;
begin
  Result := Lowercase(AddBackslash(RemoveQuotes(ExpandFileName(P))));
end;

function PathUnderRoot(const ExePath, Root: String): Boolean;
var
  E, R: String;
begin
  Result := False;
  if (ExePath = '') or (Root = '') then
    Exit;
  E := NormalizeFsPath(ExtractFilePath(ExePath));
  R := NormalizeFsPath(Root);
  Result := (Length(E) >= Length(R)) and (CompareText(Copy(E, 1, Length(R)), R) = 0);
end;

function InstallRootDir: String;
begin
  if WizardDirValue <> '' then
    Result := WizardDirValue
  else
    Result := ExpandConstant('{app}');
end;

function WmiAnyProcessUnderRoot(const ProcName, Root: String): Boolean; forward;
function WmiKillProcessesUnderRoot(const ProcName, Root: String): Boolean; forward;

function ProcessBaseName(const ProcName: String): String;
begin
  Result := ChangeFileExt(ProcName, '');
end;

function PsEscapeSingleQuotes(const S: String): String;
var
  I: Integer;
begin
  Result := '';
  for I := 1 to Length(S) do
  begin
    if S[I] = '''' then
      Result := Result + ''''''
    else
      Result := Result + S[I];
  end;
end;

function PsGetProcessPaths(const ProcName: String; var Paths: TArrayOfString): Boolean;
var
  TmpFile, Args: String;
  Code: Integer;
begin
  Result := False;
  SetArrayLength(Paths, 0);
  TmpFile := ExpandConstant('{tmp}\wormuzz_pspaths.txt');
  DeleteFile(TmpFile);
  Args := '-NoProfile -ExecutionPolicy Bypass -Command "Get-Process -Name ' +
    ProcessBaseName(ProcName) +
    ' -ErrorAction SilentlyContinue | ForEach-Object { $_.Path } | Out-File -LiteralPath ''' +
    PsEscapeSingleQuotes(TmpFile) + ''' -Encoding ascii"';
  if not Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    Args, '', SW_HIDE, ewWaitUntilTerminated, Code) then
    Exit;
  if LoadStringsFromFile(TmpFile, Paths) then
    Result := True;
end;

function WmiAnyProcessNamed(const ProcName: String): Boolean;
var
  Locator, Svc, List: Variant;
begin
  Result := False;
  try
    Locator := CreateOleObject('WBEMScripting.SWBEMLocator');
    Svc := Locator.ConnectServer('', 'root\CIMV2');
    List := Svc.ExecQuery(
      'SELECT ProcessId FROM Win32_Process WHERE Name=''' + ProcName + '''');
    Result := Integer(List.Count) > 0;
  except
  end;
end;

function WmiAnyProcessOutsideRoot(const ProcName, Root: String): Boolean;
var
  Locator, Svc, List, Enum, Item: Variant;
  ExePath: String;
begin
  Result := False;
  try
    Locator := CreateOleObject('WBEMScripting.SWBEMLocator');
    Svc := Locator.ConnectServer('', 'root\CIMV2');
    List := Svc.ExecQuery(
      'SELECT ExecutablePath FROM Win32_Process WHERE Name=''' + ProcName + '''');
    Enum := List._NewEnum;
    while not Enum.AtEnd do
    begin
      Item := Enum.Item;
      ExePath := Item.ExecutablePath;
      if (ExePath <> '') and not PathUnderRoot(ExePath, Root) then
      begin
        Result := True;
        Exit;
      end;
      Enum.MoveNext;
    end;
  except
  end;
end;

function PsAnyProcessUnderRoot(const ProcName, Root: String): Boolean;
var
  Paths: TArrayOfString;
  I: Integer;
  Line: String;
begin
  Result := False;
  if not PsGetProcessPaths(ProcName, Paths) then
    Exit;
  for I := 0 to GetArrayLength(Paths) - 1 do
  begin
    Line := Trim(Paths[I]);
    if (Line <> '') and PathUnderRoot(Line, Root) then
    begin
      Result := True;
      Exit;
    end;
  end;
end;

function PsAnyProcessOutsideRoot(const ProcName, Root: String): Boolean;
var
  Paths: TArrayOfString;
  I: Integer;
  Line: String;
begin
  Result := False;
  if not PsGetProcessPaths(ProcName, Paths) then
    Exit;
  for I := 0 to GetArrayLength(Paths) - 1 do
  begin
    Line := Trim(Paths[I]);
    if (Line <> '') and not PathUnderRoot(Line, Root) then
    begin
      Result := True;
      Exit;
    end;
  end;
end;

function AnyProcessUnderRoot(const ProcName, Root: String): Boolean;
begin
  Result :=
    WmiAnyProcessUnderRoot(ProcName, Root) or
    PsAnyProcessUnderRoot(ProcName, Root);
end;

function TargetClientProcessRunning(const ProcName, Root: String): Boolean;
begin
  if AnyProcessUnderRoot(ProcName, Root) then
  begin
    Result := True;
    Exit;
  end;
  Result :=
    WmiAnyProcessNamed(ProcName) and
    not WmiAnyProcessOutsideRoot(ProcName, Root) and
    not PsAnyProcessOutsideRoot(ProcName, Root);
end;

function PsKillProcessesUnderRoot(const ProcName, Root: String): Boolean;
var
  Args, RootNorm: String;
  Code: Integer;
begin
  Result := False;
  RootNorm := PsEscapeSingleQuotes(NormalizeFsPath(Root));
  Args := '-NoProfile -ExecutionPolicy Bypass -Command "$r=''' + RootNorm +
    '''; Get-Process -Name ' + ProcessBaseName(ProcName) +
    ' -ErrorAction SilentlyContinue | Where-Object { $_.Path -and ($_.Path.ToLower() + ''\'' -like ($r + ''*'')) } | Stop-Process -Force -ErrorAction SilentlyContinue"';
  if Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    Args, '', SW_HIDE, ewWaitUntilTerminated, Code) then
    Result := True;
end;

function KillProcessesUnderRoot(const ProcName, Root: String): Boolean;
begin
  Result :=
    WmiKillProcessesUnderRoot(ProcName, Root) or
    PsKillProcessesUnderRoot(ProcName, Root);
end;

function WmiAnyProcessUnderRoot(const ProcName, Root: String): Boolean;
var
  Locator, Svc, List, Enum, Item: Variant;
  ExePath: String;
begin
  Result := False;
  try
    Locator := CreateOleObject('WBEMScripting.SWBEMLocator');
    Svc := Locator.ConnectServer('', 'root\CIMV2');
    List := Svc.ExecQuery(
      'SELECT ExecutablePath FROM Win32_Process WHERE Name=''' + ProcName + '''');
    if Integer(List.Count) = 0 then
      Exit;
    Enum := List._NewEnum;
    while not Enum.AtEnd do
    begin
      Item := Enum.Item;
      ExePath := Item.ExecutablePath;
      if PathUnderRoot(ExePath, Root) then
      begin
        Result := True;
        Exit;
      end;
      Enum.MoveNext;
    end;
  except
  end;
end;

function WmiKillProcessesUnderRoot(const ProcName, Root: String): Boolean;
var
  Locator, Svc, List, Enum, Item: Variant;
  ExePath: String;
  C: Longint;
begin
  Result := False;
  try
    Locator := CreateOleObject('WBEMScripting.SWBEMLocator');
    Svc := Locator.ConnectServer('', 'root\CIMV2');
    List := Svc.ExecQuery(
      'SELECT ProcessId, ExecutablePath FROM Win32_Process WHERE Name=''' + ProcName + '''');
    Enum := List._NewEnum;
    while not Enum.AtEnd do
    begin
      Item := Enum.Item;
      ExePath := Item.ExecutablePath;
      if PathUnderRoot(ExePath, Root) then
      begin
        Exec(ExpandConstant('{sys}\taskkill.exe'),
          '/F /PID ' + IntToStr(Integer(Item.ProcessId)) + ' /T',
          '', SW_HIDE, ewWaitUntilTerminated, C);
        Result := True;
      end;
      Enum.MoveNext;
    end;
  except
  end;
end;

function WotClientRunning: Boolean;
var
  Root: String;
begin
  Root := InstallRootDir;
  Result :=
    TargetClientProcessRunning('WorldOfTanks.exe', Root) or
    TargetClientProcessRunning('Tanki.exe', Root);
end;

function TryCloseWotClient: Boolean;
var
  N: Longint;
  Root: String;
begin
  Root := InstallRootDir;
  for N := 1 to 4 do
  begin
    if not WotClientRunning then
    begin
      Result := True;
      Exit;
    end;
    KillProcessesUnderRoot('WorldOfTanks.exe', Root);
    KillProcessesUnderRoot('Tanki.exe', Root);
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
  if HasWorldOfTanksExe('D:\Igry\Tanki') then
  begin
    Result := 'D:\Igry\Tanki';
    Exit;
  end;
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
  if Result = '' then
    Result := '{#LestaClientVersion}';
end;

function IsBuiltClient: Boolean;
begin
  Result := GetResolvedModsVersion = '{#LestaClientVersion}';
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

{ gameface при первом запуске пишет res_map.json и принудительно перезапускает клиент — не ставим. }
procedure DeleteGamefaceInModsRel(const ModsRel: String);
begin
  DeleteMaskInRel(ModsRel, 'net.openwg.gameface_*.mtmod');
  DeleteMaskInRel(ModsRel + '\net.openwg', 'net.openwg.gameface_*.mtmod');
end;

procedure DeleteGamefaceAllModsVersions;
var
  ModRoot, Pat, Rel: String;
  F: TFindRec;
begin
  ModRoot := AddBackslash(ExpandConstant('{app}\mods'));
  if not DirExists(ModRoot) then
    Exit;
  Pat := ModRoot + '*';
  if not FindFirst(Pat, F) then
    Exit;
  try
    repeat
      if ((F.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0) and
         (F.Name <> '.') and (F.Name <> '..') and
         IsVersionDirName(F.Name) then
      begin
        DeleteGamefaceInModsRel('mods\' + F.Name);
        DeleteMaskInRel('mods\' + F.Name, 'wormuzz.no_elevate*.mtmod');
      end;
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

{ Удаляет из GetModsDir файлы компонентов, с которых снята галка. }
procedure RemoveUnselectedComponentFiles;
var
  ModsRel: String;
begin
  ModsRel := 'mods\' + GetResolvedModsVersion;
  DeleteGamefaceInModsRel(ModsRel);
  DeleteGamefaceAllModsVersions;
  { Только OpenWG из XVM (2.8.5). Старые 2.1.2 / 2.8.0 ломают Scaleform-UI. }
  DeleteMaskInRel(ModsRel + '\net.openwg', 'net.openwg.common_2.1.2.mtmod');
  DeleteMaskInRel(ModsRel + '\net.openwg', 'net.openwg.common_2.8.0*.mtmod');

  if not WizardIsComponentSelected('rvf\core') then
  begin
    DeleteMaskInRel(ModsRel, 'wormuzz.random_vehicle*.mtmod');
    DeleteMaskInRel(ModsRel, 'wormuzz.random_vehicle.ui*.mtmod');
  end;
  if not WizardIsComponentSelected('rvf\wintik') then
  begin
    DeleteMaskInRel(ModsRel, 'tv.protanki.smartequipment_*.mtmod');
    DeleteMaskInRel(ModsRel, 'izeberg.repair*.mtmod');
  end;
  // Светофор (ProTanki enemyannouncer) снят из модпака — удаляем всегда.
  DeleteMaskInRel(ModsRel, 'tv.protanki.enemyannouncer_*.mtmod');
  DeleteMaskInRel(ModsRel, 'svetofor*.mtmod');
  DeleteFile(ExpandConstant('{app}\mods\configs\protanki\enemyAnnouncer.json'));
  if not WizardIsComponentSelected('rvf\gunmarks') then
    DeleteMaskInRel(ModsRel, 'tv.protanki.gunmarkscalc_*.mtmod');
  // ProTanki damagestickers заменён wormuzz.hit_colors (те же текстуры D_*) — удаляем всегда.
  DeleteMaskInRel(ModsRel, 'tv.protanki.damagestickers*.mtmod');
  if not WizardIsComponentSelected('rvf\hits') then
    DeleteMaskInRel(ModsRel, 'wormuzz.hit_colors*.mtmod');
  // Pruszko dispersion/responsive — всегда (дубли наших модов).
  DeleteMaskInRel(ModsRel, 'pruszko.dispersion_reticle_*.mtmod');
  DeleteMaskInRel(ModsRel, 'pruszko.responsive_reticle_*.mtmod');
  if not WizardIsComponentSelected('rvf\dispersion') then
    DeleteMaskInRel(ModsRel, 'wormuzz.dispersion*.mtmod');
  if not WizardIsComponentSelected('rvf\responsive') then
    DeleteMaskInRel(ModsRel, 'wormuzz.responsive_reticle*.mtmod');
  if not WizardIsComponentSelected('rvf\xpfilter') then
    DeleteMaskInRel(ModsRel, 'wormuzz.xp_convert_filter*.mtmod');
  // Фиксация дистанции снята из модпака: удаляем при любой установке.
  DeleteMaskInRel(ModsRel, 'wormuzz.ballistic_reticle*.mtmod');
  // Без задирания снято: точка у стены уводила снаряд от прицела.
  DeleteMaskInRel(ModsRel, 'wormuzz.no_elevate*.mtmod');
  if not WizardIsComponentSelected('rvf\clearshot') then
    DeleteMaskInRel(ModsRel, 'wormuzz.clear_shot*.mtmod');
  if not WizardIsComponentSelected('xvm\capturesound') then
    DeleteMaskInRel(ModsRel, 'wormuzz.capture_sound*.mtmod');
  if not WizardIsComponentSelected('rvf\nidin') then
    DeleteMaskInRel(ModsRel, 'wormuzz.nidin_setup*.mtmod');
  if not WizardIsComponentSelected('rvf\reserve') then
    DeleteMaskInRel(ModsRel, 'wormuzz.reserve_filter*.mtmod');
  if not WizardIsComponentSelected('rvf\smartcoach') then
    DeleteMaskInRel(ModsRel, 'wormuzz.smart_guide*.mtmod');
  { coach_marker — и флаг тренера, и голубая вспышка прострела }
  if not WizardIsComponentSelected('rvf\smartcoach') and not WizardIsComponentSelected('rvf\clearshot') then
    DeleteMaskInRel(ModsRel, 'wormuzz.coach_marker*.mtmod');
  if not WizardIsComponentSelected('xvm') then
  begin
    DeleteMaskInRel(ModsRel, 'com.modxvm.xvm_*.mtmod');
    DeleteRel(ModsRel + '\com.modxvm.xfw');
  end;

  DeleteMaskInRel(ModsRel, 'tv.lebwa.gunmarks_*.mtmod');
end;

procedure PurgeLestaUnsafeModsAfterInstall;
begin
  RemoveUnselectedComponentFiles;
end;


procedure CleanupKnownArtifacts;
var
  ModsRel: String;
begin
  DeleteGamefaceAllModsVersions;
  ModsRel := 'mods\' + GetResolvedModsVersion;
  DeleteMaskInRel(ModsRel, 'com.modxvm.xvm_*.mtmod');
  DeleteRel(ModsRel + '\com.modxvm.xfw');
  DeleteRel(ModsRel + '\net.openwg');
  DeleteMaskInRel(ModsRel, 'tv.protanki.smartequipment_*.mtmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.enemyannouncer_*.mtmod');
  DeleteMaskInRel(ModsRel, 'izeberg.repair*.mtmod');
  DeleteMaskInRel(ModsRel, 'izeberg.modssettingsapi_*.mtmod');
  DeleteMaskInRel(ModsRel, 'me.poliroid.modslistapi_*.mtmod');
  DeleteMaskInRel(ModsRel, 'svetofor*.mtmod');
  DeleteMaskInRel(ModsRel, 'tv.lebwa.gunmarks_*.mtmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.gunmarkscalc_*.mtmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.damagestickers*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.hit_colors*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.dispersion*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.responsive_reticle*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.random_vehicle*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.random_vehicle.ui*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.xp_convert_filter*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.ballistic_reticle*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.no_elevate*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.clear_shot*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.nidin_setup*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.reserve_filter*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.smart_guide*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.coach_marker*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.capture_sound*.mtmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.voice_retry*.mtmod');
  // Старые default-конфиги тренера (историю/аналитику игрока не трогаем).
  DeleteRel('res_mods\configs\wormuzz\smart_guide.json');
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
  Args := 'Lesta';
  if Exec(Cmd, Args, ExpandConstant('{app}\modpack_tools\reticle_preset'),
    SW_HIDE, ewWaitUntilTerminated, Code) then
    { ignore exit code — prefs may be missing or already customized }
  else
    { silent }
end;

procedure EnsureResModsVersionDir;
var
  P: String;
begin
  P := AddBackslash(ExpandConstant('{app}\res_mods')) + GetResolvedModsVersion;
  if not ForceDirectories(P) then
    RaiseException('Не удалось создать: ' + P);
end;

procedure DeleteLegacyXvmResModsGui;
begin
  DeleteRel('res_mods\' + GetResolvedModsVersion + '\gui');
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    EnsureResModsVersionDir;
    DeleteLegacyXvmResModsGui;
    RemoveUnselectedComponentFiles;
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
