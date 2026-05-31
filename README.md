# wormuZZ ModPack — исходники

EXPROMT_MAX, установщики Inno (WG + «Мир танков»), XVM, утилиты.

| | |
|---|---|
| **Скачать** | [wormuzz-modpack.org](https://wormuzz-modpack.org/) |
| **Releases (exe)** | [LotoTahazit/wormuzz-modpack](https://github.com/LotoTahazit/wormuzz-modpack/releases) |
| **Версия** | `modpack_latest_version.txt` (сейчас совпадает с `#define ModPackVersion` в `installer/*.iss`) |

Сборка: `installer\build_installer.cmd` (WG), `installer\build_installer_mirtanks.cmd` (Lesta).  
Конфиг EXPROMT_MAX: правки в `МОДЫ_ПО_КАТЕГОРИЯМ\01_XVM_Конфиги\xvm\EXPROMT_MAX\`, затем `installer\sync_expromt.cmd`.

Подробнее: `docs/GITHUB_PUBLISH_NOTE.ru.md`, `installer/README_INSTALLER.txt`.
