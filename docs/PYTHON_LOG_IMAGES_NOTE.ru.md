# python.log и «сломанные» картинки (WoT)

## Что уже видели в типичном логе

- **WARN** по иконкам квестов в `RES_ICONS` («ключ локализации не найден») — это шум интерфейса клиента при отдельных иконках, не файл модпака.
- **ERROR** `rudimentaryPopovers: must not load into login screen!` — ограничение Scaleform клиента при определённых экранах.
- **Traceback** (`TypeError: int() argument … not 'NoneType'`) в `scripts/client/gui/impl/lobby/hangar/presenters/teaser_presenter.py` через `gui/shared/image_helper.py` после кеша промо-баннеров — битые/устаревшие серверные поля счётчиков CDN-тизера, не updater и почти всегда **не EXPROMT_MAX**.

## Что делать пользователю

1. Воспроизвести: полностью закрыть клиент → очистить `python.log` → один вход в игру до появления артефакта → закрыть.
2. Взять **60–120 с** строк **до и после** ошибки и при необходимости приложить запись.
3. **Проверка изоляции:** без сторонних `res_mods` / других модов (или чистый клиент + только этот установщик) — если ошибка та же, это почти точно патч WG/клиента, не EXPROMT_MAX.
4. **Официально:** полная проверка / обновление клиента в лаунчере WG.

Цель модпака в логах по обновлениям — строки **`[WormuzzUpdater]`**. Двойная загрузка `py_macro` даёт два namespace; один ENTRYPOINT держим через **`BigWorld._wormuzz_pack_updater_hook_once`**, второй параллельный запуск блокируют **`CreateMutexW` + `WaitForSingleObject(0)`** с именем `Local\wormuzz_ModPack_unpack_worker_once_v1` **до создания потока** в `_kick_thread`. Запасной путь без `ctypes/kernel32`: **`BigWorld._wormuzz_pack_worker_global_lock`**. В результате возможны два `MODULE IMPORTED`, но один runtime цикл проверки версии.
