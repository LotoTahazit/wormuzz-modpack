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
    // выключенных xvm_battleEnd_5_sec / xvm_battleEnd_30_sec (installer\_build_capture_chimes.py).
    "soundMapping": {
      // Таймер: «тук» раз в секунду, пока идёт захват.
      "wormuzz_capture_timer": "xvm_battleEnd_5_sec",
      // Сердцебиение: «тум-тум».
      "wormuzz_capture_heartbeat": "xvm_battleEnd_30_sec",
      // Без звука.
      "wormuzz_capture_off": ""
    }
  }
}
