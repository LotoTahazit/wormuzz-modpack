WoT ModPack — сборка Inno Setup
================================

1) Установи Inno Setup 6: https://jrsoftware.org/isdl.php

2) Рядом с installer.iss: wormuzz.random_vehicle.wotmod, wormuzz.random_vehicle.ui.wotmod, boot_xvm.xc, папка xvm\wg\ (mods\2.3.0.0\ — .wotmod XVM/OpenWG; res_mods\ — default, py_macro, shared_resources), Винтик\..., Светофор\..., Отметки на ствол\; в игру .wotmod → mods\<версия из version.xml> (GetModsDir; fallback — #define WotClientVersion).

3) При правках EXPROMT_MAX в МОДЫ_… сначала sync_expromt.cmd, затем build_installer.cmd. EXE: installer\Output\wormuZZ_ModPack_v2.1.11_Installer.exe

   Клиент «Мир танков» (Lesta): build_installer_mirtanks.cmd → installer\Output\wormuZZ_ModPack_MirTanks_v2.1.11_Installer.exe

4) Каталог установки — корень игры (где WorldOfTanks.exe / папки mods, res_mods).

Опционально (оформление мастера)
--------------------------------
- Раскомментируй в [Setup] строки WizardImageFile, WizardSmallImageFile, SetupIconFile
  и положи в installer\images\ файлы: wizard.bmp 164×314, small.bmp 55×55, icon.ico
- Логотип в мастере: раскомментируй в [Files] строку ui\logo.bmp (dontcopy) и верни в
  [Code] блок с TBitmapImage в InitializeWizard / var LogoImage (см. историю проекта).

Конфиг: папка installer\EXPROMT_MAX\ (её пакует ISCC; не ..\Моды, чтобы линк в .exe не ломался). Обновить из исходника: sync_expromt.cmd перед Compile.

Тип установки "Только рандомный танк" — компонент XVM не выбран, EXPROMT в игру не копируется. Нужен конфиг — "Полная" или "Только XVM".

Сборка: перед ISCC автоматически прогоняются sanity_check.py и QA Department (см. build_installer*.cmd).
