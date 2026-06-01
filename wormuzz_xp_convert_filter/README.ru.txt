wormuZZ — фильтр «Курс обмена» (отдельный мод, не в модпаке)
================================================================

Что делает
----------
В окне «Курс обмена» (боевой опыт → свободный за золото) в списке остаются только:
  • премиум;
  • наградная (Special);
  • коллекционная;
  • ивентовая / аукционная (по тегам дескриптора).

Обычная элита из дерева исследований (Conqueror GC, FV4005 и т.п.) скрывается.

Клиент: World of Tanks (Wargaming). «Мир танков» (Lesta) — не тестировался.

Сборка
------
  build.cmd
  → output\wormuzz.xp_convert_filter.wotmod

Установка
---------
  Скопировать .wotmod в:
    <клиент WoT>\mods\<папка из version.xml>\

  Перезапустить клиент.

Проверка
--------
  python.log (в папке игры или %APPDATA%\Wargaming.net\WorldOfTanks\):
    [wormuzz.xp_convert_filter] init v1.0.0
    [wormuzz.xp_convert_filter] hooked ...
    [wormuzz.xp_convert_filter] v1.0.0: скрыто элитных из ветки: N

  Открыть «Курс обмена» — в списке только фарм-техника.

Если не работает после патча
---------------------------
  WG меняет классы окна. Обнови mod_wormuzz_xp_convert_filter.py
  (блок _MODULE_CANDIDATES) или напиши wormus74@gmail.com с версией клиента.

Удаление
--------
  Удалить wormuzz.xp_convert_filter.wotmod из mods\<версия>\
