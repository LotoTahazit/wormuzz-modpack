wormuzz.dispersion 0.1.2 — уменьшение размера прицела (без липкости)

Что делает:
  Масштабирует круг сведения ×0.5814 (реальный разброс WG вместо «раздутого»).
  Уменьшает минимальный размер круга (aih_constants.GUN_MARKER_MIN_SIZE, 32 px) в той
  же пропорции — иначе сведённый круг упирался в 32 px и выглядел как ванильный.
  Проверка: в game.log раз за бой «battle: main circle N px (vanilla M px), min 18.6 px».

Чего НЕ делает:
  Не вызывает COLLIDE_DYNAMIC_AND_STATIC, не ускоряет тик VGR → не липнет к земле.
  Не добавляет focused/hybrid/server оверлеи Pruszko.

Заменяет в модпаке: pruszko.dispersion_reticle_*.wotmod (компонент rvf\dispersion).
