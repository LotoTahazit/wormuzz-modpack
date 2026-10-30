# Быстрый отклик и уменьшение прицела (wormuZZ)

## wormuzz.responsive_reticle 0.3.0 (компонент `rvf\responsive`, WG)
0.3.0: размер круга тоже каждый кадр (клиент считает разброс по времени — BigWorld.time + exp, сведение не
ускоряется), скорость башни — средняя за 0.1 с. В 0.2.0 круг менялся 10 раз в секунду без сглаживания —
отклик «не чувствовался». В game.log раз за бой «battle: fast reticle ON - marker N/s».

Тик VehicleGunRotator ~1 мс (каждый кадр) только для клиентского маркера/ствола: позиция маркера ванильная (с коллизиями). Отправка точки на сервер, синхронизация башни, расчёт разброса и полный апдейт маркера с записью в реплей — 10 Гц как в ванили; вызов разброса «после выстрела» — сразу. Блокировку на выстреле не снимает. Реплей/серверный прицел — ваниль. QA: `qa_reticle_mods.py` (`_check_responsive`).
0.1.x убран: маркер без коллизий «висел» перед целью и ломал синхронизацию снайпер/аркада. «Липкость к рельефу» была от no_elevate 0.1.3, не от отклика.
Pruszko Responsive Reticle при установке удаляется (дубль).

## wormuzz.dispersion 0.1.0 (замена Pruszko dispersion_reticle)
Масштаб круга сведения ×0.5814. НЕ трогает VGR/collide — липкости не добавляет.
Компонент: `rvf\dispersion`. При установке `pruszko.dispersion_reticle_*.wotmod` всегда purge.

## wormuzz.no_elevate 0.1.4 — причина липкости к рельефу в 0.1.3
0.1.3 впервые подключился к реальному клиентскому пути (`updateRotationAndGunMarker`), но «дуло» брал из
`__gunPosition` (локальный офсет, обычно None) → падал на координаты корпуса у земли. Любая точка в 80 м
выше гусениц на 0.25 м заменялась горизонталью → прицел лип к земле (в game.log `suppress via=urgm`).
0.1.4: мировое дуло (`getCurShotPosition`), рельеф (heightmap, `wg_collideSegment(...,128,8)`) не трогаем —
только дома/стены/камни ближе 40 м. Нет дула / зонд рельефа не прошёл самопроверку → ваниль.
`setShotPosition` больше не патчится (там shotPos = дуло, не точка прицела).

## Точка наводки: только `gunRotator.shotPointSourceFunctor` (no_elevate 0.1.5, ballistic 0.14.0)
`VehicleGunRotator.__onTick`: `shotPoint = functor()` → `__updateShotPointOnServer(shotPoint)` → `updateRotationAndGunMarker(shotPoint)`.
Хук `updateRotationAndGunMarker` (no_elevate 0.1.4 / ballistic 0.13.0) шёл ПОСЛЕ отправки на сервер: менялись
только клиентская модель пушки и прицел, а снаряд летел в старую точку — прицел врал. Теперь оба мода оборачивают
instance-свойство `shotPointSourceFunctor` (каждый бой; его зовёт только VehicleGunRotator). Цепочка: у каждой
обёртки метка + `_wormuzz_inner`; ставим, только если своей метки нет → порядок не важен, цепочка не растёт.
Баллистика 0.14.0: авто-фиксация только после потери врага под прицелом в снайпере и пока прицел там же (≤3°).
QA: `tools/qa/qa_reticle_mods.py` (раздел «Reticle mods QA»; сервер и прицел должны получить одну точку).

## wormuzz.dispersion 0.1.2
Клиент зажимает круг снизу: aih_constants.GUN_MARKER_MIN_SIZE = 32 px × масштаб интерфейса (gun_marker_ctrl._setupGunMarkerSizeLimits → dataProvider.sizeConstraint). Уменьшенный сведённый круг упирался в 32 px и выглядел как ванильный — предел ×0.5814 (≈18.6 px). В game.log раз за бой размер круга с модом и без.

## wormuzz.dispersion 0.1.1
Второй круг танков с двойной стабилизацией (`_DualAccMarkerController._getMarkerSize`) тоже ×0.5814;
патчим только классы со своим `_getMarkerSize` (наследник не умножается дважды). Арта — ваниль.

## clear_shot 1.3.6
1.3.5 брал `typeDescriptor.activeGunShotPosition` как мировую точку — это локальный офсет башни, лучи шли
из района (0,0,0) карты → «прострел» у случайных врагов (в логе `aim=438` при реальных 153 м).
1.3.6: начало луча = мировое дуло своего танка (`gunRotator.getShotParams(враг)` / `getCurShotPosition`,
дальше 15 м от танка — отбраковка); после смерти (камера на союзнике) метки не рисуются;
`Vehicle.isAlive` — метод (раньше читался как поле → мёртвые не отсекались).
LOS: muzzle → hull/center + turret(+cupola fallback) + gun; keep wg_collideSegment static block + first dynamic hit == enemy (air_miss over rocks = not clear).
Debug в game.log: `[clear_shot] los Name#id clear=yes/no why=...` (`aim` ≈ `d` — проверка правильного дула).
3D-силуэт танка — не этот мод (ваниль/XVM outline); мы только ATTENTION на миникарте.

