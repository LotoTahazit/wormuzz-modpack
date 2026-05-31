# wormuZZ ModPack на GitHub

**Исходники:** [LotoTahazit/wormuzz-mod](https://github.com/LotoTahazit/wormuzz-mod)  
**Releases (exe, updater API):** [LotoTahazit/wormuzz-modpack](https://github.com/LotoTahazit/wormuzz-modpack/releases)

## Bootstrap: репозиторий без первого коммита

1. Создать **отдельную ветку** (например `docs/modpack-github-…` или `bootstrap/main`) и переключиться на неё — первый коммит делается **в ней**, не в пустой `main` локально без истории по желанию.
2. В корень репозитория добавить **`modpack_latest_version.txt`** — одна строка semver (совпадает с `#define ModPackVersion` в `installer.iss`). Тогда короткий Raw‑URL: `…/main/modpack_latest_version.txt` без вложенных каталогов.
3. Положить **`.gitignore`** (артефакты сборки Inno, кеш, локальный мусор — см. файл в корне).
4. Зафиксировать этот файл (`docs/GITHUB_PUBLISH_NOTE.ru.md`) рядом с остальным деревом модпака и выполнить `git commit`; затем привязать `origin` и `git push -u origin <эта ветка>` или смержить в `main` на GitHub.

Краткая выжимка **что сделано**, откуда тянуть **контрольную версию** для проверки обновления и как не забыть синхронизировать релиз.

## Основное в коде за этот блок работ

| Тема | Суть |
|------|------|
| Маркеры XVM | Градация полоски/HP по % (`colors.hp_ratio`, `{{c:hp-ratio}}`), в normal — полный inline `healthBar` у союз/враг (без «убитого» `$ref`). |
| Подписи | Союз `#52B870`, враг `#E85858`; цифры HP с градацией как у полоски. |
| Свой HUD | `battleLabels.attachHpStripe` выключён — дубль над своей машиной убран, остаются обычные маркеры. |
| Обновление | В **WG** и **«Мир танков»**: **`modpack_tools\update_check\`** (+ ярлык «Пуск») и автоматический запуск через **XVM** `wormuzz_pack_update.py` при **первом** заходе в ангар за сессию (диалог только если есть новее или ошибка сети). Контрольная строка — **`modpack_latest_version.txt`** (Raw). Сайт скачивания — **https://wormuzz-modpack.org/**. |

## Короткая ссылка Raw (видно пользователю и короче)

После создания репозитория на GitHub версия должна быть доступна как:

```
https://raw.githubusercontent.com/<USER>/<REPO>/main/modpack_latest_version.txt
```

В Inno это `#define RemoteModpackSemverURL` в **`installer.iss`** и **`installer_mirtanks.iss`**; `#define ModpackDownloadPage` — **https://wormuzz-modpack.org/** (общая точка входа для скачивания новой сборки).

**Вариант с GitHub Releases:** в качестве `RemoteModpackSemverURL` можно указать API последнего релиза — `https://api.github.com/repos/<USER>/<REPO>/releases/latest` (стабильный JSON; версия берётся из поля **`tag_name`**, префикс `v` снимается). Страницу скачивания по-прежнему задаёт **`ModpackDownloadPage`** (`wormuzz-modpack.org` или прямая ссылка на ассет). Тэг релиза на GitHub должен быть semver вида **`2.0.19`** или **`v2.0.19`**.

**При каждом релизе:** одинаково поднимите **`#define ModPackVersion`** и содержимое **`modpack_latest_version.txt`** (в корне), затем push — и проверка у пользователей увидит «новее».

## Первое заливание на GitHub (есло репы ещё нет)

1. Создать пустой репозиторий на github.com (`main`).
2. Указать свой URL в **`RemoteModpackSemverURL`** (см. выше).
3. Локально: `git remote add origin <ssh или https>`.
4. `git push -u origin <ваша рабочая ветка>` — при пустой удалённой репе достаточно одной ветки с историей.

**Коммиты на этой машине:** первый коммит истории — в именованной рабочей ветке; дальнейший `main` на GitHub можно выровнять merge/rebase‑ом по необходимости.
## Не смешиваем понятия

| Файл / место | Что это |
|--------------|---------|
| `modpack_latest_version.txt` (корень Git) | То, что **скачивает** утилита обновления; показывает «есть ли новее в сети». |
| `installer.iss → ModPackVersion` | Номер **в этом инсталляторе**, пишется в `wormuzz_installed_pack_semver.txt` при установке. |
| `installer/released_online/` | Перенаправление: см. там README — актуальный путь теперь **корневой** `modpack_latest_version.txt`. |

Идея «взять запись конфигурации оттуда для установки» уже реализована так: установщик **не качает** конфиг с Git во время Inno (риск офлайна/блокировок); зато **версионная метка** для «есть апдейт» — одна простая текстовая строка из Git Raw. Полный конфиг по-прежнему в сборке Inno / `EXPROMT_MAX`.
