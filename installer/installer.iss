; =========================
; WoT Mod Installer (FINAL CLEAN)
; =========================
; WG installer: wormuzz.random_vehicle.wotmod, EXPROMT_MAX, xvm\wg\…
; Shared py_macro (WG + Lesta): shared\py_macro\wormuzz_pack_update.py, wormuzz_reticle_preset.py
; 2) ISCC. Обновить конфиг: sync_expromt.cmd
; 3) iscustom: сразу страница чекбоксов компонентов; все галочки отмечены по умолчанию (см. [Code]);
;    под списком — TLabel с подробным описанием выделенного мода (обновляется по клику).

#define ConfigSource "EXPROMT_MAX"
#define WotModFile "wormuzz.random_vehicle.wotmod"
#define RandomUiMod "wormuzz.random_vehicle.ui.wotmod"
#define XpConvertFilterMod "wormuzz.xp_convert_filter.wotmod"
#define ClearShotMod "wormuzz.clear_shot.wotmod"
#define DispersionMod "wormuzz.dispersion.wotmod"
#define ResponsiveMod "wormuzz.responsive_reticle.wotmod"
#define CaptureSoundMod "wormuzz.capture_sound.wotmod"
#define VoiceRetryMod "wormuzz.voice_retry.wotmod"
#define ServerPickMod "wormuzz.server_pick.wotmod"
#define NidinMod "wormuzz.nidin_setup.wotmod"
#define ReserveMod "wormuzz.reserve_filter.wotmod"
; Версия модпака (см. #define ModPackVersion).
; Поднимать только при осознанном релизе / заметных фичах; мелкие исправления конфига — без смены номера.
;   2.0.x — линейка EXPROMT_MAX; 2.1.x, 2.2.0 — без «глобальной» новой линейки.
#define ModPackVersion "2.3.2"
; Только запасное имя для GetModsDir, если нет version.xml и пусто mods\*. Не путь к файлам в дистрибутиве.
#define WotClientVersion "2.4.2.2"
; Клиент WG 2.4.2.2 (staging-папки 2.4.0.1 — пакеты без привязки к версии): XVM 14.0.0.0024, OpenWG 2.9.1, Винтик 8.1.02, Отметки 8.1.32.
; clear_shot в составе (rvf\clearshot). Светофор (ProTanki enemyannouncer) снят из модпака — при установке удаляется.
; Фиксация дистанции (wormuzz.ballistic_reticle) снята из модпака — при установке удаляется.
; Советник по танку (wormuzz.tank_advisor) снят: разбор в ангаре вешал кадр на несколько секунд. При установке файл удаляется.
; Без задирания (wormuzz.no_elevate) снято: подмена точки у стены уводила снаряд на 50–720 м от прицела. При установке файл удаляется.
; В игру — mods\<version.xml>.

; ── Автопроверка сборки модпака (утилита modpack_tools\update_check\) ──
; Страница скачивания (общая для WG и Лесты)
#define ModpackDownloadPage "https://wormuzz-modpack.org/"
; Последний релиз на GitHub (tag_name → semver); страница сборки см. ModpackDownloadPage
#define RemoteModpackSemverURL "https://api.github.com/repos/LotoTahazit/wormuzz-modpack/releases/latest"

[Setup]
AppId={{C4E2B8A1-3F0D-4A6E-9C12-1B2D3E4F5A6B}
AppName=wormuZZ's ModPack
AppVersion={#ModPackVersion}
AppVerName=wormuZZ's ModPack {#ModPackVersion}
AppPublisher=wormuZZ
AppContact=wormus74@gmail.com
AppSupportURL=mailto:wormus74@gmail.com
DefaultDirName={code:GetWoTPath|}
DisableDirPage=no
; По умолчанию DirExistsWarning=yes → лишний вопрос «папка уже существует» (у WoT установка всегда в уже существующий клиент).
DirExistsWarning=no
DisableProgramGroupPage=yes
OutputBaseFilename=wormuZZ_ModPack_v{#ModPackVersion}_Installer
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

; Версия в свойствах setup.exe (четырёхзначная для Windows) и в «Программы и компоненты».
; четырёхзначная строка для PE VERSIONINFO (нельзя оставить «2.0» одной строкой)
VersionInfoVersion={#ModPackVersion}.0
VersionInfoProductName=wormuZZ's ModPack
VersionInfoProductVersion={#ModPackVersion}
UninstallDisplayName=wormuZZ's ModPack {#ModPackVersion}
UninstallDisplayIcon={app}\WorldOfTanks.exe
UninstallFilesDir={app}\modpack_uninstall

[Languages]
Name: "ru"; MessagesFile: "compiler:Languages\Russian.isl"

; При переустановке снятие галки удаляет файлы компонента из mods (см. RemoveUnselectedComponentFiles).
; Переопределяем штатное предупреждение Inno («не удалит их») — оно здесь неверно.
[Messages]
NoUninstallWarningTitle=Снятие компонентов
NoUninstallWarning=Программа установки обнаружила, что следующие компоненты уже установлены:%n%n%1%n%nСнятие галки с этих компонентов УДАЛИТ их файлы из клиента (папка mods).%n%nПродолжить?

; Один тип + iscustom → на шаге компонентов только чекбоксы (без выпадающего списка типов).
; Все компоненты включаются по умолчанию через WizardSelectComponents в [Code].
[Types]
Name: "custom"; Description: "Компоненты"; Flags: iscustom

[Components]
Name: "rvf"; Description: "▶ Игровые моды"; Types: custom
Name: "rvf\core"; Description: "  • F10 «Случайный танк» в ангаре (wormuZZ)"; Types: custom
Name: "rvf\wintik"; Description: "  • Винтик / Wintik (ProTanki / Yusha)"; Types: custom
Name: "rvf\clearshot"; Description: "  • Прострел на миникарте (wormuZZ, WG)"; Types: custom
Name: "rvf\gunmarks"; Description: "  • Отметки на ствол (ProTanki / Yusha)"; Types: custom
Name: "rvf\hits"; Description: "  • Цветные отметки попадания (wormuZZ)"; Types: custom
Name: "rvf\dispersion"; Description: "  • Уменьшение размера прицела (wormuZZ)"; Types: custom
Name: "rvf\responsive"; Description: "  • Быстрый отклик прицела (wormuZZ)"; Types: custom
Name: "rvf\xpfilter"; Description: "  • Фильтр «Курс обмена» (wormuZZ)"; Types: custom
Name: "rvf\nidin"; Description: "  • NIDIN: подсказка ПМ (wormuZZ, WG)"; Types: custom
Name: "rvf\reserve"; Description: "  • Танки в резерве (wormuZZ)"; Types: custom
Name: "rvf\smartcoach"; Description: "  • Позиция на старте боя / Smart Coach (wormuZZ, опционально)"; Flags: dontinheritcheck
Name: "xvm"; Description: "▶ Интерфейс: XVM + EXPROMT_MAX"; Types: custom
Name: "xvm\tachometer"; Description: "  • Тащометр (wormuZZ)"; Types: custom
Name: "xvm\capturesound"; Description: "  • Звуки: захват базы (wormuZZ)"; Types: custom

[Files]
; F10 «Случайный танк» — только клавиатурный core (.wotmod). Работает без XVM и Gameface (проверено: F10_CORE ангар 2/2).
; UI-кнопка ({#RandomUiMod}) регистрирует ресурсы через res/gui/gameface + mods/configs/res_map — зависит от net.openwg.gameface,
; которого нет в стеке XVM 0033. В сборку не входит: экранная кнопка — отдельная задача адаптации под 0033.
Source: "{#WotModFile}"; DestDir: "{code:GetModsDir}"; Components: "rvf\core"; Flags: ignoreversion
Source: "{#XpConvertFilterMod}"; DestDir: "{code:GetModsDir}"; Components: "rvf\xpfilter"; Flags: ignoreversion
Source: "{#ClearShotMod}"; DestDir: "{code:GetModsDir}"; Components: "rvf\clearshot"; Flags: ignoreversion
Source: "{#NidinMod}"; DestDir: "{code:GetModsDir}"; Components: "rvf\nidin"; Flags: ignoreversion skipifsourcedoesntexist
Source: "..\wormuzz_nidin_setup\src\res\configs\wormuzz\nidin_presets.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\nidin"; Flags: ignoreversion skipifsourcedoesntexist
; Танки в резерве (wormuzz.reserve_filter 1.0.0): фильтр карусели + пункт в меню танка; кнопка над каруселью — py_macro XVM
Source: "{#ReserveMod}"; DestDir: "{code:GetModsDir}"; Components: "rvf\reserve"; Flags: ignoreversion
; Smart Coach: по умолчанию выключен (нет в WizardSelectComponents); конфиги внутри .wotmod
Source: "wormuzz.smart_guide.wotmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\smartcoach"; Flags: ignoreversion
; Голубые метки: флаг Smart Coach + вспышка прострела (clear_shot) — SWF сняты с клиента {#WotClientVersion} (_build_coach_marker.py) → только на эту версию.
Source: "wormuzz.coach_marker.wotmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\smartcoach or rvf\clearshot"; Flags: ignoreversion; Check: IsResMapClient
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\tactical_maps.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: ignoreversion
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\tactical_maps_user.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: onlyifdoesntexist
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\hawg_positions.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: ignoreversion
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\cover_map.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: ignoreversion
Source: "..\wormuzz_smart_guide\src\res\configs\wormuzz\tank_traits.json"; DestDir: "{app}\res_mods\configs\wormuzz"; Components: "rvf\smartcoach"; Flags: ignoreversion
; EXPROMT_MAX целиком (вкл. hitLog/damageLog) — иначе @xvm.xc не собирается и XVM падает в default
Source: "{#ConfigSource}\*"; DestDir: "{app}\res_mods\configs\xvm\EXPROMT_MAX"; Components: xvm; Flags: recursesubdirs ignoreversion
; Конфиг XVM 14.0.0.0020 (WG 2.4.2.1): xvm\wg\res_mods\ → default, py_macro, shared_resources; boot_xvm.xc → EXPROMT_MAX
Source: "xvm\wg\res_mods\*"; DestDir: "{app}\res_mods"; Components: xvm; Flags: recursesubdirs ignoreversion; Excludes: "wormuzz_tach.py,__pycache__,*.pyc,\2.*"
; Превью компонентов (страница выбора): генератор branding\previews\_build_previews.py
Source: "branding\previews\*.bmp"; Flags: dontcopy
Source: "shared\py_macro\wormuzz_pack_update.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion
Source: "shared\py_macro\wormuzz_reticle_preset.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion
Source: "xvm\wg\res_mods\configs\xvm\py_macro\wormuzz_random_hangar.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion
Source: "xvm\wg\res_mods\configs\xvm\py_macro\wormuzz_reserve_hangar.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion
Source: "Прицел\reticle_preset_wg.xml"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
Source: "modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.ps1"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
Source: "modpack_tools\reticle_preset\wormuzz_apply_reticle_preset.cmd"; DestDir: "{app}\modpack_tools\reticle_preset"; Components: xvm; Flags: ignoreversion
; XVM 14.0.0.0020 + OpenWG common 2.9.1 + battleresults 1.9.0/1.1.0 (БЕЗ Gameface): staging 2.4.0.1 → mods\<версия из version.xml>
Source: "xvm\wg\mods\2.4.0.1\*"; DestDir: "{code:GetModsDir}"; Components: xvm; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "Тащометр\wormuzz_tach.py"; DestDir: "{app}\res_mods\configs\xvm\py_macro"; Components: xvm; Flags: ignoreversion; Check: WizardIsComponentSelected('xvm\tachometer')
Source: "Тащометр\battleLabels.xc"; DestDir: "{app}\res_mods\configs\xvm\EXPROMT_MAX"; Components: xvm; Flags: ignoreversion; Check: WizardIsComponentSelected('xvm\tachometer')
; Перезапись точки входа (тот же include, без зависимости от пордка копирования)
Source: "boot_xvm.xc"; DestDir: "{app}\res_mods\configs\xvm"; DestName: "xvm.xc"; Components: xvm; Flags: ignoreversion
; Винтик WG 2.4.0: smartequipment 8.1.00 + API + smartRepair.json (канон wormuZZ, пробел); OpenWG/Gameface НЕ ставим — только из XVM
Source: "Винтик\WG\mods\configs\protanki\smartRepair.json"; DestDir: "{app}\mods\configs\protanki"; Components: "rvf\wintik"; Flags: onlyifdoesntexist
Source: "Винтик\WG\mods\2.4.0.1\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\wintik"; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "net.openwg*,tv.protanki.enemyannouncer_*,tv.protanki.gunmarkscalc_*,tv.protanki.damagestickers*,svetofor.wotmod"
; ModsListAPI 1.8.0 (WG) без openwg_gameface делает SystemExit → клиент падает. Ровно одна копия Gameface —
;   со всеми, кто ставит ModsListAPI (Винтик, Отметки, окно настроек ниже).
; WG 2.4.1.x: gameface 1.1.6 не поднимается → нужен 1.2.2 (staging: payload, не 2.4.0.1).
Source: "Светофор\WG\mods\payload\net.openwg\net.openwg.gameface_1.2.2.wotmod"; DestDir: "{code:GetModsDir}\net.openwg"; Components: "rvf\wintik or rvf\gunmarks or rvf\dispersion or rvf\smartcoach or xvm\capturesound"; Flags: ignoreversion
; Карта Gameface 1.1.x (seed без перезапуска). Gameface 1.2.x ведёт res_map нативно — файла под 2.4.1.0 нет, строка пропускается.
Source: "Gameface\res_map_{#WotClientVersion}.json"; DestDir: "{app}\res_mods\{#WotClientVersion}\gui\unbound"; DestName: "res_map.json"; Components: "rvf\wintik or rvf\gunmarks or rvf\dispersion or rvf\smartcoach or xvm\capturesound"; Flags: ignoreversion skipifsourcedoesntexist; Check: IsResMapClient
; Окно «Настройка модификаций» (ModsSettingsAPI 1.7.1 + ModsListAPI 1.8.0) — со всеми компонентами, у которых
;   там настройки: раньше приезжало только внутри Винтика/Отметок — сняли обе галки, и окна настроек нет вовсе.
Source: "Винтик\WG\mods\2.4.0.1\izeberg.modssettingsapi_1.7.1.wotmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\wintik or rvf\gunmarks or rvf\smartcoach or xvm\capturesound"; Flags: ignoreversion
Source: "Винтик\WG\mods\2.4.0.1\me.poliroid.modslistapi_1.8.0.wotmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\wintik or rvf\gunmarks or rvf\smartcoach or xvm\capturesound"; Flags: ignoreversion
; Отметки WG (ProTanki): gunmarkscalc 8.1.32 (сборка 2.4.2.1, кладётся в папку клиента) + gundecals; OpenWG только из XVM
Source: "Отметки на ствол\WG\mods\configs\protanki\gunMarksCalculator.json"; DestDir: "{app}\mods\configs\protanki"; Components: "rvf\gunmarks"; Flags: onlyifdoesntexist
Source: "Отметки на ствол\WG\mods\configs\protanki\gunmarks\gunmarks.json"; DestDir: "{app}\mods\configs\protanki\gunmarks"; Components: "rvf\gunmarks"; Flags: onlyifdoesntexist
Source: "Отметки на ствол\WG\mods\2.4.0.1\*"; DestDir: "{code:GetModsDir}"; Components: "rvf\gunmarks"; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "net.openwg*,tv.protanki.smartequipment_*,tv.protanki.enemyannouncer_*,tv.protanki.damagestickers*"
; Цветные отметки попадания: WG рисует следы префабами (AP/APCR/HE/HEAT в particles.pkg). Генератор: _build_hit_colors_wg.py
; + ProTanki D_*_AM: клиент откатывается на старые стикеры (misc.pkg), когда префаб-эффекты выключены
;   («Улучшенные визуальные эффекты» выкл / стандартный рендер / спецрежимы) — без них следы серые. Файлы не пересекаются.
Source: "Цветные попадания\WG\mods\2.4.0.1\wormuzz.hit_colors.wotmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\hits"; Flags: ignoreversion
Source: "Цветные попадания\WG\mods\2.4.0.1\tv.protanki.damagestickers.wotmod"; DestDir: "{code:GetModsDir}"; Components: "rvf\hits"; Flags: ignoreversion
; Уменьшение размера прицела (wormuZZ.dispersion) — ×0.5814, БЕЗ collide/липкости; Pruszko purge on install
Source: "{#DispersionMod}"; DestDir: "{code:GetModsDir}"; Components: "rvf\dispersion"; Flags: ignoreversion
; Быстрый отклик прицела (wormuZZ.responsive_reticle 0.3.0): тик маркера и размер круга ~каждый кадр; сервер/башня — 10 Гц; Pruszko RR purge on install
Source: "{#ResponsiveMod}"; DestDir: "{code:GetModsDir}"; Components: "rvf\responsive"; Flags: ignoreversion
; Звуки боя (wormuzz.capture_sound 1.4.0): захват базы — таймер / сердцебиение / сирена / тишина, последние 10 с вдвое
;   чаще, «банкрот». Выбор в «Настройка модификаций». Выстрел арты из сборки убран (ARTY_ENABLED = False).
;   Звуки — банк XVM (installer\_build_capture_chimes.py) + EXPROMT sounds.xc, поэтому компонент внутри xvm.
Source: "{#CaptureSoundMod}"; DestDir: "{code:GetModsDir}"; Components: "xvm\capturesound"; Flags: ignoreversion
; Голосовая связь (wormuzz.voice_retry 1.0.0, всегда; отдельной галки нет): клиент при первой неудаче Vivox сразу
;   показывает «сервис временно недоступен» и не повторяет — мод повторяет подключение (3/8/15 с), окно — только если не помогло.
Source: "{#VoiceRetryMod}"; DestDir: "{code:GetModsDir}"; Flags: ignoreversion
; Автовыбор сервера (wormuzz.server_pick 1.0.0, всегда; отдельной галки нет): при автоматическом выборе сервера при входе
;   клиент берёт самый быстрый, часто EU5 — мод оставляет для автовыбора только EU1, EU2, EU3 (если их нет — как у клиента).
Source: "{#ServerPickMod}"; DestDir: "{code:GetModsDir}"; Flags: ignoreversion
; Утилита проверки обновления (всегда; отдельного компонента в мастере нет)
Source: "ModPackUpdateChecker\wormuZZ_check_update.cmd"; DestDir: "{app}\modpack_tools\update_check"; Flags: ignoreversion
Source: "ModPackUpdateChecker\wormuZZ_check_update.ps1"; DestDir: "{app}\modpack_tools\update_check"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\wormuZZ ModPack\Проверка обновления модпака"; Filename: "{app}\modpack_tools\update_check\wormuZZ_check_update.cmd"; WorkingDir: "{app}\modpack_tools\update_check"; Comment: "Сравнивает semver с Raw GitHub; если новее — открывает wormuzz-modpack.org для скачивания."

[UninstallDelete]
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.random_vehicle.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.random_vehicle.ui.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.xp_convert_filter.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.ballistic_reticle.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.no_elevate.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.clear_shot.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.nidin_setup.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.reserve_filter*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.tank_advisor.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.smart_guide.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.coach_marker.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.lebwa.gunmarks_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.gunmarkscalc_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.gundecals*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.damagestickers*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.hit_colors*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\pruszko.dispersion_reticle_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.dispersion*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\pruszko.responsive_reticle_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.responsive_reticle*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.capture_sound*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.voice_retry*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.server_pick*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\izeberg.modssettingsapi_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\me.poliroid.modslistapi_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\net.openwg.gameface_1.1.5.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\com.modxvm.xvm_*.wotmod"
Type: filesandordirs; Name: "{code:GetModsDirForUninstall}\com.modxvm.xfw"
Type: filesandordirs; Name: "{code:GetModsDirForUninstall}\net.openwg"
Type: files; Name: "{app}\mods\configs\protanki\smartRepair.json"
Type: files; Name: "{app}\mods\configs\protanki\enemyAnnouncer.json"
Type: files; Name: "{app}\mods\configs\protanki\gunMarksCalculator.json"
Type: files; Name: "{app}\mods\configs\protanki\gunmarks\gunmarks.json"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.smartequipment_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\tv.protanki.enemyannouncer_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\svetofor.wotmod"
Type: files; Name: "{app}\res_mods\configs\xvm\xvm.xc"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\EXPROMT_MAX"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\default"
Type: filesandordirs; Name: "{app}\res_mods\configs\xvm\py_macro"
Type: filesandordirs; Name: "{app}\res_mods\mods\shared_resources\xvm"
Type: files; Name: "{code:GetModsDirForUninstall}\armor.modsFW_*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\armor.multiLogin.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\wormuzz.loginMemory*.wotmod"
Type: files; Name: "{code:GetModsDirForUninstall}\accounts_manager_*.wotmod"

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
    Keys.CommaText := 'mods,f10,wintik,clearshot,gunmarks,hits,dispersion,responsive,xpfilter,nidin,reserve,smartcoach,xvm,tach,capture';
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
    0: Txt := 'Игровые моды — ставятся в mods\<версия клиента>\ и работают без XVM. Можно включать по одному. Вместе с любыми компонентами всегда ставится wormuzz.voice_retry: если голосовая связь при входе не подключилась с первого раза (сбой сервера голоса), игра тихо пробует ещё раз вместо окна «сервис временно недоступен». Ещё всегда ставится wormuzz.server_pick: при автоматическом выборе сервера при входе берутся только EU1, EU2, EU3 (если их нет — как решит клиент); ручной выбор в списке не меняется.';
    1: Txt := 'Нажми F10 в ангаре, чтобы выбрать случайный доступный танк. С XVM над каруселью есть ещё кнопка «Случайный танк» — её можно перетащить мышью. Без этой галки нет ни F10, ни кнопки.';
    2: Txt := 'Винтик (ProTanki / Yusha): smartequipment 8.1.02 (WG 2.4.1.0) + smartRepair.json — пробел (57), приоритет как в пресете модпака, «экономить на ремонте» включено. OpenWG не дублируется.';
    3: Txt := 'Прострел на миникарте (wormuZZ): враг, до которого из ствола твоего танка прямо сейчас есть линия огня (не через рельеф, дома и камни), подсвечивается на миникарте и мигает голубым. Не путается с «Внимание» и «Поддержите огнём» от союзников. Видно только тебе; после гибели танка не рисуется. Прицел не трогает.';
    4: Txt := 'Отметки на ствол (ProTanki / Yusha): gunmarkscalc 8.1.32 — процент и темп к 1/2/3 отметкам; плюс gundecals. OpenWG не дублируется.';
    5: Txt := 'Цветные отметки попадания (wormuZZ, WG 2.4.1.0): пробитие — красный, непробитие — зелёный, фугас без пробития — белый, рикошет — голубой. Только текстуры + ProTanki D_* для старых наклеек; диагностика пишет в game.log, каким путём рисуется след.';
    6: Txt := 'Уменьшение размера прицела (wormuZZ.dispersion 0.1.2).' + #13#10 + #13#10
      + 'Масштаб круга сведения ×0.5814 — реальный разброс WG (вместо раздутого ванильного). Минимальный размер круга (32 px в игре) уменьшен так же — сведённый круг тоже меньше ванильного.' + #13#10 + #13#10
      + 'Без COLLIDE и без липкости к рельефу. При установке pruszko.dispersion_reticle удаляется';
    7: Txt := 'Быстрый отклик прицела (wormuZZ.responsive_reticle 0.3.0).' + #13#10 + #13#10
      + 'Маркер прицела, ствол и размер круга успевают за мышью: обновление каждый кадр вместо 10 раз в секунду (круг раскрывается и сводится плавно, без ступенек). Позиция маркера — как в игре (на поверхности, куда смотрит пушка).' + #13#10 + #13#10
      + 'Точка на сервер и синхронизация башни — с ванильной частотой; блокировка на выстреле как в игре. Pruszko Responsive Reticle при установке удаляется.';
    8: Txt := 'Фильтр «Курс обмена» (wormuZZ): в окне перевода боевого опыта в свободный остаются только премиумные, наградные и ивентовые танки — опыт с прокачиваемых веток случайно не уйдёт.' + #13#10 + #13#10
      + 'Ctrl+Shift+X в ангаре — выключить / включить фильтр (запоминается). Выключен — в окне снова все танки, переводи опыт с любого.' + #13#10 + #13#10
      + 'Мод не меняет курс, цену и сам обмен — только список в окне.';
    9: Txt := 'NIDIN гид (wormuZZ, WG): подсветка ПМ по nidin.ru.' + #13#10
      + 'Включён автоматически — откройте ПМ, варианты уже подсвечены.' + #13#10
      + 'Ctrl+Shift+N — выключить на этом танке.' + #13#10
      + 'Пресеты с nidin.ru; на WG дерево ПМ у части танков может отличаться.';
    10: Txt := 'Танки в резерве (wormuZZ). Танки, на которых почти не играешь, прячутся из обычной карусели ангара, чтобы не мешали.' + #13#10 + #13#10
      + 'Пометить: правая кнопка по танку в карусели — «В резерв». Показать только резерв: пункт «Показать резерв» в том же меню или кнопка «Резерв» над каруселью (нужен XVM). Снять пометку — «Вернуть из резерва».' + #13#10 + #13#10
      + 'Танк, на котором стоишь сейчас, из карусели не пропадает. Пометки хранятся для каждого аккаунта отдельно. Встроенные пункты резерва XVM («Отметить как резерв») из меню убираются — их заменяет этот мод. Сами танки, фильтры игры и избранное он не меняет.';
    11: Txt := 'Позиция на старте боя / Smart Coach (wormuZZ). По умолчанию выключен.' + #13#10 + #13#10
      + 'В начале боя ставит метку на миникарте (видна только тебе) и даёт 3 строки: куда ехать, какой прострел держать, куда откатиться. Учитывает карту, респаун и роль танка.' + #13#10 + #13#10
      + 'Дальше — короткие советы по ситуации и разбор после боя. Где готовой точки на карте нет — на 25–45-й секунде метка туда, куда едут свои твоего класса.';
    12: Txt := 'XVM + EXPROMT_MAX: уши со статистикой, точка засвета у врагов, миникарта, лог урона. Кнопка «Случайный танк» над каруселью появляется, только если стоит F10. Тащометр — подпункт ниже.';
    13: Txt := 'Тащометр: шкала «насколько ты тащишь» в бою (урон, фраги, захват, ассисты, танкование). Перетаскивается мышью.';
    14: Txt := 'Звуки боя (wormuZZ).' + #13#10 + #13#10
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
  WizardSelectComponents('rvf,rvf\core,rvf\wintik,rvf\clearshot,rvf\gunmarks,rvf\hits,rvf\dispersion,rvf\responsive,rvf\xpfilter,rvf\nidin,rvf\reserve,xvm,xvm\tachometer,xvm\capturesound,!rvf\smartcoach');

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
begin
  Result := TargetClientProcessRunning('WorldOfTanks.exe', InstallRootDir);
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
    Sleep(800);
  end;
  Result := not WotClientRunning;
end;

function IsWoTFolder(const Path: String): Boolean;
var
  Base: String;
begin
  Base := AddBackslash(Path);
  Result :=
    (FileExists(Base + 'WorldOfTanks.exe') or
     FileExists(Base + 'win64\WorldOfTanks.exe'))
    and
    (DirExists(Base + 'res') or
     DirExists(Base + 'res_mods'));
end;

{ Путь из реестра: каталог, "...\WorldOfTanks.exe,0", exe с аргументами. }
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

function PathFromRegValue(const RootKey: Integer; const KeyName, ValueName: String): String;
var
  S, C: String;
begin
  Result := '';
  if RegQueryStringValue(RootKey, KeyName, ValueName, S) then
  begin
    C := NormalizePathCandidate(S);
    if IsWoTFolder(C) then
      Result := C;
  end;
end;

function TryWoTRegKeys(const RootKey: Integer; const KeyName: String): String;
begin
  Result := PathFromRegValue(RootKey, KeyName, 'InstallLocation');
  if Result <> '' then Exit;
  Result := PathFromRegValue(RootKey, KeyName, 'InstPath');
  if Result <> '' then Exit;
  Result := PathFromRegValue(RootKey, KeyName, 'WorkingDirectory');
  if Result <> '' then Exit;
  Result := PathFromRegValue(RootKey, KeyName, 'InstalledPath');
  if Result <> '' then Exit;
  Result := PathFromRegValue(RootKey, KeyName, 'Path');
  if Result <> '' then Exit;
  Result := PathFromRegValue(RootKey, KeyName, 'gamePath');
end;

function TryGameCenterApp(const RootKey: Integer; const AppId: String): String;
begin
  Result := TryWoTRegKeys(RootKey, 'Software\Wargaming.net\GameCenter\Apps\' + AppId);
  if Result = '' then
    Result := TryWoTRegKeys(RootKey, 'SOFTWARE\Wargaming.net\GameCenter\Apps\' + AppId);
end;

function TryWoTRegion(const RootKey: Integer; const Region: String): String;
begin
  Result := TryWoTRegKeys(RootKey, 'SOFTWARE\Wargaming.net\' + Region);
  if Result = '' then
    Result := TryWoTRegKeys(RootKey, 'SOFTWARE\WOW6432Node\Wargaming.net\' + Region);
  if Result = '' then
    Result := TryWoTRegKeys(RootKey, 'Software\Wargaming.net\' + Region);
end;

function IsWgWoTUninstallEntry(const Name, Publisher: String): Boolean;
var
  N, P: String;
begin
  N := LowerCase(Name);
  P := LowerCase(Publisher);
  if (Pos('lesta', N) > 0) or (Pos('lesta', P) > 0) or (Pos('мир танков', N) > 0) then
  begin
    Result := False;
    Exit;
  end;
  Result :=
    (Pos('world of tanks', N) > 0) and
    ((Pos('wargaming', P) > 0) or (P = ''));
end;

function TryWoTFromUninstallRoot(const RootKey: Integer; const UninstallRoot: String): String;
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
    if not IsWgWoTUninstallEntry(Dn, Pub) then
      Continue;
    R := PathFromRegValue(RootKey, K, 'InstallLocation');
    if R <> '' then begin Result := R; Exit; end;
    R := PathFromRegValue(RootKey, K, 'DisplayIcon');
    if R <> '' then begin Result := R; Exit; end;
    R := PathFromRegValue(RootKey, K, 'UninstallString');
    if R <> '' then begin Result := R; Exit; end;
  end;
end;

function TryWoTPathFromRegistry: String;
var
  Apps: array[0..5] of String;
  Regions: array[0..4] of String;
  I: Integer;
begin
  Result := '';
  Apps[0] := 'woteu';
  Apps[1] := 'wot';
  Apps[2] := 'wotna';
  Apps[3] := 'wotas';
  Apps[4] := 'wotru';
  Apps[5] := 'wotcn';
  for I := 0 to 5 do
  begin
    Result := TryGameCenterApp(HKCU, Apps[I]);
    if Result <> '' then Exit;
    Result := TryGameCenterApp(HKLM64, Apps[I]);
    if Result <> '' then Exit;
  end;
  Regions[0] := 'World of Tanks EU';
  Regions[1] := 'World of Tanks NA';
  Regions[2] := 'World of Tanks ASIA';
  Regions[3] := 'World of Tanks';
  Regions[4] := 'World of Tanks RU';
  for I := 0 to 4 do
  begin
    Result := TryWoTRegion(HKCU, Regions[I]);
    if Result <> '' then Exit;
    Result := TryWoTRegion(HKLM64, Regions[I]);
    if Result <> '' then Exit;
    Result := TryWoTRegion(HKLM32, Regions[I]);
    if Result <> '' then Exit;
  end;
  Result := TryWoTFromUninstallRoot(HKLM64, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall');
  if Result <> '' then Exit;
  Result := TryWoTFromUninstallRoot(HKLM32, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall');
  if Result <> '' then Exit;
  Result := TryWoTFromUninstallRoot(HKCU, 'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall');
end;

function GetWoTPath(Param: String): String;
begin
  Result := TryWoTPathFromRegistry;
  if Result <> '' then
    Exit;
  if IsWoTFolder('C:\Games\World_of_Tanks_EU') then
  begin
    Result := 'C:\Games\World_of_Tanks_EU';
    Exit;
  end;
  if IsWoTFolder('C:\Games\World_of_Tanks') then
  begin
    Result := 'C:\Games\World_of_Tanks';
    Exit;
  end;
  Result := ExpandConstant('{pf}');
end;

function GetWoTVersionFromFile(const APath: String): String;
var
  T: AnsiString;
  L: String;
  p1, p2: Integer;
begin
  Result := '';
  if (APath = '') or not FileExists(APath) then
    Exit;
  if not LoadStringFromFile(APath, T) then
    Exit;
  L := LowerCase(String(T));
  p1 := Pos('<version>', L);
  p2 := Pos('</version>', L);
  if (p1 > 0) and (p2 > p1) then
    Result := Trim(Copy(String(T), p1 + 9, p2 - p1 - 9));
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
  T, U: String;
begin
  T := GetWoTVersionFromFile(AddBackslash(ExpandConstant('{app}')) + 'version.xml');
  if T = '' then
    T := GetWoTVersionFromFile(AddBackslash(ExpandConstant('{app}')) + 'win64\version.xml');
  if T = '' then
    T := GetWoTVersionFromFile(AddBackslash(ExpandConstant('{app}')) + 'win32\version.xml');
  U := SanitizeVersionForModsPath(T);
  if U <> '' then
    Result := U
  else
    Result := '';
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
    Result := '{#WotClientVersion}';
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

function GetResModsDir(Param: String): String;
var
  Base: String;
begin
  Base := AddBackslash(ExpandConstant('{app}\res_mods')) + GetResolvedModsVersion;
  if not ForceDirectories(Base) then
    RaiseException('Не удалось создать: ' + Base);
  Result := Base;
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

function GetResModsDirForUninstall(Param: String): String;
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
      Result := AddBackslash(ExpandConstant('{app}\res_mods')) + Line;
  end;
  if Result = '' then
    Result := AddBackslash(ExpandConstant('{app}\res_mods')) + GetResolvedModsVersion;
end;

// ── Тихая очистка от прошлых установок (A + C) ─────────────────────────────
// A — silent run uninstaller прошлой версии модпака.
// C — снос наших артефактов в mods\<v>\ и res_mods\<v>\.
//
// Удалить (DeleteRel) — путь исчезает целиком (файл или каталог со всем деревом).
// Очистить (CleanRelDir) — снять только содержимое; каталог RelPath остаётся (создаётся, если не было).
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

procedure CleanRelDir(const RelPath: String);
var
  FullPath, ChildRel: String;
  F: TFindRec;
begin
  FullPath := AddBackslash(ExpandConstant('{app}')) + RelPath;
  if not DirExists(FullPath) then
  begin
    ForceDirectories(FullPath);
    Exit;
  end;
  if FindFirst(AddBackslash(FullPath) + '*', F) then
  try
    repeat
      if (F.Name <> '.') and (F.Name <> '..') then
      begin
        ChildRel := AddBackslash(RelPath) + F.Name;
        if (F.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
          DeleteRel(ChildRel)
        else
          DeleteFile(AddBackslash(FullPath) + F.Name);
      end;
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

{ Клиент WG требует существование res_mods\<патч>\ (пустая оболочка). Не DeleteRel на <патч>. }
procedure DeleteLegacyXvmResModsGui;
begin
  DeleteRel('res_mods\' + GetResolvedModsVersion + '\gui');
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

{ Чужие .wotmod во всех mods\<патч>\ (остатки старых сборок, не из модпака). }
procedure DeleteMaskInAllModsVersions(const Mask: String);
var
  ModRoot, Pat: String;
  F: TFindRec;
begin
  ModRoot := AddBackslash(ExpandConstant('{app}\mods'));
  if not DirExists(ModRoot) then
    Exit;
  Pat := ModRoot + '*';
  if FindFirst(Pat, F) then
  try
    repeat
      if ((F.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0) and
         (F.Name <> '.') and (F.Name <> '..') and
         IsVersionDirName(F.Name) then
        DeleteMaskInRel('mods\' + F.Name, Mask);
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
  { Inno-аплоадер копирует себя в %TEMP% и фактически отрабатывает асинхронно;
    Wait не покрывает реальный конец удаления — поэтому ниже идёт CleanupKnownArtifacts,
    дублирующий снос на случай, если что-то ещё осталось. }
  Exec(Unins, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE,
    ewWaitUntilTerminated, C);
end;

{ Удаление net.openwg.common_2.0.* без шаблонов FindFirst (надёжнее чем * в маске на части кластеров/путей). }
procedure DeleteLegacyOpenwg20FilesInDir(const AbsDir: String);
var
  F: TFindRec;
  Pat, FullPath: String;
begin
  if not DirExists(AbsDir) then
    Exit;
  Pat := AbsDir + '\*';
  if not FindFirst(Pat, F) then
    Exit;
  try
    repeat
      if (F.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0 then
        Continue;
      if Pos('common_2.0.', F.Name) > 0 then
      begin
        FullPath := AbsDir + '\' + F.Name;
        if FileExists(FullPath) then
          DeleteFile(FullPath);
      end;
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

{ net.openwg.common_2.0.* оставляет дубль с 2.1.x при несовпадении Cleanup по одной версии (version.xml ≠ фактические mods\*). Удалить во всех mods\<патч>\net.openwg\. }
procedure DeleteOpenWgLegacyCommonAllModsVersions;
var
  ModRoot, Pat, RelNw: String;
  AbsNw: String;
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
        RelNw := 'mods\' + F.Name + '\net.openwg';
        AbsNw := AddBackslash(ExpandConstant('{app}')) + RelNw;
        DeleteLegacyOpenwg20FilesInDir(AbsNw);
      end;
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

{ Лишние ProTanki-моды, не входящие в выбранные компоненты; дубль gameface в корне mods. }
{ Удаляет из GetModsDir файлы компонентов, с которых снята галка (в т.ч. clearshot, responsive).
  Вызывается после копирования Files — страховка к CleanupKnownArtifacts в PrepareToInstall. }
procedure RemoveUnselectedComponentFiles;
var
  ModsRel: String;
begin
  ModsRel := 'mods\' + GetResolvedModsVersion;
  DeleteMaskInRel(ModsRel, 'net.openwg.gameface_*.wotmod');

  if not WizardIsComponentSelected('rvf\core') then
  begin
    DeleteMaskInRel(ModsRel, 'mod_random_vehicle*.wotmod');
    DeleteMaskInRel(ModsRel, 'wormuzz.random_vehicle*.wotmod');
  end;
  if not WizardIsComponentSelected('rvf\wintik') then
    DeleteMaskInRel(ModsRel, 'tv.protanki.smartequipment_*.wotmod');
  // Светофор (ProTanki enemyannouncer) снят из модпака — удаляем всегда.
  DeleteMaskInAllModsVersions('tv.protanki.enemyannouncer_*.wotmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.enemyannouncer_*.wotmod');
  DeleteMaskInRel(ModsRel, 'svetofor.wotmod');
  DeleteFile(ExpandConstant('{app}\mods\configs\protanki\enemyAnnouncer.json'));
  if not WizardIsComponentSelected('rvf\clearshot') then
    DeleteMaskInRel(ModsRel, 'wormuzz.clear_shot*.wotmod');
  if not WizardIsComponentSelected('rvf\gunmarks') then
  begin
    DeleteMaskInRel(ModsRel, 'tv.protanki.gunmarkscalc_*.wotmod');
    DeleteMaskInRel(ModsRel, 'tv.protanki.gundecals*.wotmod');
  end;
  if not WizardIsComponentSelected('rvf\hits') then
  begin
    DeleteMaskInRel(ModsRel, 'wormuzz.hit_colors*.wotmod');
    DeleteMaskInRel(ModsRel, 'tv.protanki.damagestickers*.wotmod');
  end;
  // Always purge Pruszko dispersion — replaced by wormuzz.dispersion
  DeleteMaskInAllModsVersions('pruszko.dispersion_reticle_*.wotmod');
  DeleteMaskInRel(ModsRel, 'pruszko.dispersion_reticle_*.wotmod');
  if not WizardIsComponentSelected('rvf\dispersion') then
    DeleteMaskInRel(ModsRel, 'wormuzz.dispersion*.wotmod');
  // Pruszko responsive — всегда (дубль); wormuzz.responsive — только если галка снята.
  DeleteMaskInAllModsVersions('pruszko.responsive_reticle_*.wotmod');
  DeleteMaskInRel(ModsRel, 'pruszko.responsive_reticle_*.wotmod');
  if not WizardIsComponentSelected('rvf\responsive') then
  begin
    DeleteMaskInAllModsVersions('wormuzz.responsive_reticle*.wotmod');
    DeleteMaskInRel(ModsRel, 'wormuzz.responsive_reticle*.wotmod');
  end;
  if not WizardIsComponentSelected('xvm\capturesound') then
    DeleteMaskInRel(ModsRel, 'wormuzz.capture_sound*.wotmod');
  if not WizardIsComponentSelected('rvf\xpfilter') then
    DeleteMaskInRel(ModsRel, 'wormuzz.xp_convert_filter*.wotmod');
  // Фиксация дистанции снята из модпака: удаляем при любой установке.
  DeleteMaskInAllModsVersions('wormuzz.ballistic_reticle*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.ballistic_reticle*.wotmod');
  // Без задирания снято: точка у стены уводила снаряд от прицела.
  DeleteMaskInAllModsVersions('wormuzz.no_elevate*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.no_elevate*.wotmod');
  if not WizardIsComponentSelected('rvf\nidin') then
    DeleteMaskInRel(ModsRel, 'wormuzz.nidin_setup*.wotmod');
  if not WizardIsComponentSelected('rvf\reserve') then
    DeleteMaskInRel(ModsRel, 'wormuzz.reserve_filter*.wotmod');
  // Советник по танку снят — удаляем всегда (и из старых папок mods\<версия>).
  DeleteMaskInAllModsVersions('wormuzz.tank_advisor*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.tank_advisor*.wotmod');
  DeleteFile(ExpandConstant('{app}\res_mods\configs\wormuzz\tank_advisor.json'));
  if not WizardIsComponentSelected('rvf\smartcoach') then
    DeleteMaskInRel(ModsRel, 'wormuzz.smart_guide*.wotmod');
  { coach_marker — и флаг тренера, и голубая вспышка прострела }
  if not WizardIsComponentSelected('rvf\smartcoach') and not WizardIsComponentSelected('rvf\clearshot') then
    DeleteMaskInRel(ModsRel, 'wormuzz.coach_marker*.wotmod');
  if not WizardIsComponentSelected('xvm') then
  begin
    DeleteMaskInRel(ModsRel, 'com.modxvm.xvm_*.wotmod');
    DeleteRel(ModsRel + '\com.modxvm.xfw');
  end;

  DeleteMaskInRel(ModsRel, 'tv.lebwa.gunmarks_*.wotmod');
  { mod_mods_gui - пункт Configure Bait в списке модов (не наш мод). }
  DeleteMaskInAllModsVersions('mod_mods_gui*.wotmod');
end;

{ Совместимость со старым именем вызова. }
procedure PurgeWg23UnsafeModsAfterInstall;
begin
  RemoveUnselectedComponentFiles;
end;


{ Сброс res_map.json — gameface пересоберёт при первом запуске. }
procedure DeleteStaleResMapJsonAllVersions;
var
  Root, Pat: String;
  F: TFindRec;
begin
  Root := AddBackslash(ExpandConstant('{app}\res_mods'));
  if not DirExists(Root) then
    Exit;
  Pat := Root + '*';
  if FindFirst(Pat, F) then
  try
    repeat
      if ((F.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0) and
         (F.Name <> '.') and (F.Name <> '..') and
         IsVersionDirName(F.Name) then
        DeleteRel('res_mods\' + F.Name + '\gui\unbound\res_map.json');
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

procedure DeleteResMapRestartFlagsAllVersions;
var
  Root, Pat: String;
  F: TFindRec;
  Rel: String;
begin
  if FileExists(ExpandConstant('{app}\res_map_restart')) then
    DeleteFile(ExpandConstant('{app}\res_map_restart'));
  Root := AddBackslash(ExpandConstant('{app}\mods'));
  if not DirExists(Root) then
    Exit;
  Pat := Root + '*';
  if FindFirst(Pat, F) then
  try
    repeat
      if ((F.Attributes and FILE_ATTRIBUTE_DIRECTORY) <> 0) and
         (F.Name <> '.') and (F.Name <> '..') and
         IsVersionDirName(F.Name) then
      begin
        Rel := 'mods\' + F.Name;
        DeleteMaskInRel(Rel, 'res_map_restart');
        DeleteMaskInRel(Rel, 'res_map_restart.*');
      end;
    until not FindNext(F);
  finally
    FindClose(F);
  end;
end;

function GameFaceSelected: Boolean;
begin
  Result := WizardIsComponentSelected('rvf\wintik') or
    WizardIsComponentSelected('rvf\gunmarks') or WizardIsComponentSelected('rvf\dispersion') or
    WizardIsComponentSelected('rvf\smartcoach') or WizardIsComponentSelected('xvm\capturesound');
end;

function IsResMapClient: Boolean;
begin
  Result := GetResolvedModsVersion = '{#WotClientVersion}';
end;

{ С Gameface карту не трогаем: удаление = гарантированный перезапуск клиента при первом входе.
  Без Gameface её некому обновлять — стейл после патча ломает WULF, поэтому сносим. }
procedure DeleteStaleResMapAllVersions;
begin
  if not GameFaceSelected then
    DeleteStaleResMapJsonAllVersions;
  DeleteResMapRestartFlagsAllVersions;
end;

procedure CleanupKnownArtifacts;
var
  ModsRel, ResModsRel: String;
begin
  DeleteStaleResMapAllVersions;
  DeleteOpenWgLegacyCommonAllModsVersions;
  ModsRel := 'mods\' + GetResolvedModsVersion;
  DeleteMaskInRel(ModsRel, 'mod_random_vehicle*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.random_vehicle*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.random_vehicle.ui*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.xp_convert_filter.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.ballistic_reticle*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.no_elevate*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.clear_shot*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.nidin_setup*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.reserve_filter*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.tank_advisor*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.smart_guide*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.coach_marker*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.capture_sound*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.voice_retry*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.server_pick*.wotmod');
  DeleteMaskInRel(ModsRel, 'com.modxvm.xvm_*.wotmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.smartequipment_*.wotmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.enemyannouncer_*.wotmod');
  DeleteMaskInRel(ModsRel, 'svetofor.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.hit_colors*.wotmod');
  DeleteMaskInRel(ModsRel, 'pruszko.dispersion_reticle_*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.dispersion*.wotmod');
  DeleteMaskInRel(ModsRel, 'pruszko.responsive_reticle_*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.responsive_reticle*.wotmod');
  DeleteMaskInRel(ModsRel, '*responsive_reticle*.wotmod');
  DeleteMaskInAllModsVersions('pruszko.dispersion_reticle_*.wotmod');
  DeleteMaskInAllModsVersions('pruszko.responsive_reticle_*.wotmod');
  DeleteMaskInAllModsVersions('wormuzz.responsive_reticle*.wotmod');
  DeleteMaskInAllModsVersions('*responsive_reticle*.wotmod');
  DeleteMaskInRel(ModsRel, 'tv.lebwa.gunmarks_*.wotmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.gunmarkscalc_*.wotmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.gundecals*.wotmod');
  DeleteMaskInRel(ModsRel, 'tv.protanki.damagestickers*.wotmod');
  DeleteMaskInRel(ModsRel, 'izeberg.modssettingsapi_*.wotmod');
  DeleteMaskInRel(ModsRel, 'me.poliroid.modslistapi_*.wotmod');
  DeleteLegacyOpenwg20FilesInDir(AddBackslash(ExpandConstant('{app}')) + ModsRel + '\net.openwg');
  DeleteMaskInRel(ModsRel, 'armor.modsFW_*.wotmod');
  DeleteMaskInRel(ModsRel, 'armor.multiLogin*.wotmod');
  DeleteMaskInRel(ModsRel, 'wormuzz.loginMemory*.wotmod');
  DeleteMaskInRel(ModsRel, 'accounts_manager_*.wotmod');
  DeleteRel(ModsRel + '\com.modxvm.xfw');
  DeleteRel(ModsRel + '\net.openwg');
  DeleteRel(ModsRel + '\_wormuzz_quarantine');
  DeleteLegacyXvmResModsGui;
  // Старые default-конфиги тренера (историю/аналитику игрока не трогаем).
  DeleteRel('res_mods\configs\wormuzz\smart_guide.json');
  // Подчистка мёртвого Region Editor 0.9.7-эпохи (если кто-то ставил предыдущую сборку модпака).
  ResModsRel := 'res_mods\' + GetResolvedModsVersion + '\scripts\client\mods';
  DeleteMaskInRel(ResModsRel, 'wotrc.pyc');
  DeleteMaskInRel(ResModsRel, 'wotrc.json');
end;

procedure CurPageChanged(CurPageID: Integer);
var
  V: String;
begin
  if CurPageID = wpReady then
  begin
    V := GetResolvedModsVersion;
    WizardForm.Caption := 'v{#ModPackVersion} · клиент ' + V + ' · XVM 14';
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if CurPageID = wpSelectDir then
  begin
    if not IsWoTFolder(WizardDirValue) then
    begin
      if MsgBox('Папка не похожа на World of Tanks. Продолжить?',
        mbConfirmation, MB_YESNO) = IDNO then
      begin
        Result := False;
        Exit;
      end;
    end;
    { Ранняя проверка: не гонять юзера через компоненты, если клиент запущен. }
    if WotClientRunning then
    begin
      case MsgBox('World of Tanks запущен. Закрыть клиент сейчас?'#13#10'(Да — taskkill WorldOfTanks.exe, Нет — вернуться и закрыть вручную)',
        mbConfirmation, MB_YESNO or MB_DEFBUTTON1) of
        IDYES:
          if not TryCloseWotClient then
          begin
            MsgBox('Не удалось завершить WorldOfTanks.exe. Закройте игру вручную и нажмите «Далее» снова.',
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
    case MsgBox('World of Tanks запущен. Закрыть клиент перед копированием файлов?'#13#10'(Да — taskkill WorldOfTanks.exe, Нет / Отмена — прервать установку)',
      mbConfirmation, MB_YESNOCANCEL or MB_DEFBUTTON1) of
      IDYES:
        if not TryCloseWotClient then
        begin
          Result := 'Не удалось завершить WorldOfTanks.exe. Закройте игру вручную и повторите установку.';
          Exit;
        end;
      IDNO, IDCANCEL:
        begin
          Result := 'Закройте World of Tanks и запустите установщик снова.';
          Exit;
        end;
    end;
  end;
  // A + C — молча: тихий uninstaller прошлой установки, потом прямое удаление
  // наших известных старых файлов по маскам.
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
  Args := 'WG Install';
  if Exec(Cmd, Args, ExpandConstant('{app}\modpack_tools\reticle_preset'),
    SW_HIDE, ewWaitUntilTerminated, Code) then
    { ignore }
  else
    { silent }
end;

procedure EnsureResModsVersionDir;
var
  P: String;
begin
  { Только оболочка каталога — без CleanRelDir (не трогаем уже скопированное в <патч>\). }
  P := AddBackslash(ExpandConstant('{app}\res_mods')) + GetResolvedModsVersion;
  if not ForceDirectories(P) then
    RaiseException('Не удалось создать: ' + P);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    EnsureResModsVersionDir;
    RemoveUnselectedComponentFiles;
    SaveInstalledModsVersionMarker;
    SaveModpackUpdateCheckerArtifacts;
    ApplyReticlePresetIfNaked;
    DeleteOpenWgLegacyCommonAllModsVersions;
  end;

  if CurStep <> ssInstall then
    Exit;
  { Без вопроса никого не убиваем: детект срабатывал не всегда в Prepare; раньше тут был silent taskkill. }
  if not WotClientRunning then
    Exit;
  case MsgBox('World of Tanks запущен. Закрыть клиент перед копированием файлов?'#13#10'(Да — taskkill WorldOfTanks.exe, Нет / Отмена — прервать установку)',
    mbConfirmation, MB_YESNOCANCEL or MB_DEFBUTTON1) of
    IDYES:
      if not TryCloseWotClient then
        RaiseException('Не удалось завершить WorldOfTanks.exe. Закройте игру вручную и повторите установку.');
    IDNO, IDCANCEL:
      RaiseException('Закройте World of Tanks и запустите установщик снова.');
  end;
end;
