WoT ModPack — сборка Inno Setup
================================

1) Установи Inno Setup 6: https://jrsoftware.org/isdl.php

2) Рядом с installer.iss: mod_random_vehicle_filtered.wotmod, boot_xvm.xc, папка xvm\ (xvm\res_mods\..., xvm\mods\payload\ — бинарники XVM), Wintik\mods\configs\..., Винтик\mods\payload\, Светофор\mods\payload\, Отметки на ствол\mods\payload\, Светлячок\mods\payload\; в игру .wotmod копируются в mods\<версия из version.xml> (см. GetModsDir; запасной вариант в .iss — #define WotClientVersion).

3) При правках EXPROMT_MAX в МОДЫ_… сначала sync_expromt.cmd, затем открой installer.iss → Compile. EXE: installer\Output\wormuZZ_ModPack_v<версия из #define ModPackVersion>_Installer.exe

   Клиент «Мир танков» (Lesta): автопуть только из реестра (InstallLocation/InstPath), принимается если в каталоге есть WorldOfTanks.exe или win64\WorldOfTanks.exe; без списка D:\…/C:\Games\… и без вопроса «папка не похожа на клиент». Иначе стартовое поле — Program Files; точный путь — «Обзор». Сборка: build_installer_mirtanks.cmd → …MirTanks…exe.

4) Каталог установки — корень игры (где WorldOfTanks.exe / папки mods, res_mods).

Опционально (оформление мастера)
--------------------------------
- Раскомментируй в [Setup] строки WizardImageFile, WizardSmallImageFile, SetupIconFile
  и положи в installer\images\ файлы: wizard.bmp 164×314, small.bmp 55×55, icon.ico
- Логотип в мастере: раскомментируй в [Files] строку ui\logo.bmp (dontcopy) и верни в
  [Code] блок с TBitmapImage в InitializeWizard / var LogoImage (см. историю проекта).

Конфиг: папка installer\EXPROMT_MAX\ (её пакует ISCC; не ..\Моды, чтобы линк в .exe не ломался). Обновить из исходника: sync_expromt.cmd перед Compile.

Тип установки "Только рандомный танк" — компонент XVM не выбран, EXPROMT в игру не копируется. Нужен конфиг — "Полная" или "Только XVM".
