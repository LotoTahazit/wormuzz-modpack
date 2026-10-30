/**
 * Extra sounds settings.
 * Настройки дополнительных звуков.
 */
{
  "sounds": {
    // Sound id for sixth sense sound (from gui_sounds.xml). Format: /file/group/sound
    // Id звука для шестого чувства (из gui_sounds.xml). Формат: /файл/группа/звук
    "sixthSense": "/xvm/xvm/sixthsense",
    // wormuZZ: звук захвата базы. Выбор — мод wormuzz.capture_sound («Настройка модификаций»):
    // он подставляет игре эти имена вместо сирены base_capture_*. Звуки лежат в банке XVM на месте
    // выключенных xvm_battleEnd_5_sec / _30_sec / _1_min / _2_min / _3_min (installer\_build_capture_chimes.py).
    "soundMapping": {
      // Таймер: «тук» раз в секунду, пока идёт захват.
      "wormuzz_capture_timer": "xvm_battleEnd_5_sec",
      // Сердцебиение: «тум-тум».
      "wormuzz_capture_heartbeat": "xvm_battleEnd_30_sec",
      // Без звука.
      "wormuzz_capture_off": "",
      // Последние 10 секунд захвата — то же вдвое чаще (мод переключает сам).
      "wormuzz_capture_timer_fast": "xvm_battleEnd_1_min",
      "wormuzz_capture_heartbeat_fast": "xvm_battleEnd_2_min",
      // Нашу базу захватили — «банкрот».
      "wormuzz_capture_bankrupt": "xvm_battleEnd_3_min"
    }
  }
}
