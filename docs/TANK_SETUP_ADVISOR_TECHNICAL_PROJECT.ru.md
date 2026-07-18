# Технический проект: советник по сетапу танка (wormuZZ)

Статус: **Stage 0A — аудит + diagnostic probe**. UI и рекомендации **не создаются**.

Цель документа — зафиксировать подтверждённую матрицу данных, runtime-ограничения WG/Lesta и архитектуру будущего советника без категоричных выводов на недоказанных источниках.

Диагностический пакет (не в installer): `wormuzz_tank_advisor_probe/` → `diag_output/wormuzz.tank_advisor_probe.wotmod`.

---

## 1. Матрица данных (Stage 0A, WG 2.3.x)

| Источник / поле | Статус | Платформа | Примечание / доказательство |
|---|---|---|---|
| Выбранная машина в ангаре | **AVAILABLE** | WG (+паттерн Lesta) | `CurrentVehicle.g_currentVehicle` + `IItemsCache` fallback (`common.current_vehicle`, NIDIN) |
| Смена выбранной машины | **AVAILABLE** | WG | `g_currentVehicle.onChanged` (Smart Guide `personal_build`); poll fallback у NIDIN |
| `compactDescr` / `intCD` | **AVAILABLE** | WG | `veh.intCD` |
| Internal name | **AVAILABLE** | WG | `veh.type.name` / `vehicles.getVehicleType` |
| Локализованное имя | **AVAILABLE** | WG | `veh.userName` |
| Нация (id) | **PARTIAL** | WG | `vehicles.parseIntCompactDescr` → nation id; display name — RUNTIME |
| Класс (по tags) | **AVAILABLE** | WG | tags light/medium/heavy/AT-SPG/SPG |
| Уровень | **AVAILABLE** | WG | `veh.level` / `VehicleType.level` |
| Premium/special/collectible | **AVAILABLE** (статич.) | WG | `VehicleType` флаги/`tags` (xp_convert_filter) — в probe v0.1 не логируется |
| Gun avg dmg / pen / reload | **PARTIAL** | WG | `typeDescriptor.gun` (+ shot/shots); fitted vs stock — RUNTIME_REQUIRED |
| Clip / magazine | **PARTIAL** | WG | `gun.clip` если есть |
| Aiming / full shell list / modules | **NOT_FOUND** (hangar) | — | в wormuzz hangar-коде нет; battle XVM не использовать |
| Установленное оборудование | **RUNTIME_REQUIRED** | WG | в репо read-path **не подтверждён**; probe пробует `optDevices`/descriptor и пишет status |
| Расходники / БК | **NOT_FOUND** | — | отложено |
| Полевая модернизация (API present) | **PARTIAL** | WG | `veh.postProgression.iterOrderedSteps` (NIDIN); выбор пар игрока — RUNTIME |
| Экипаж / навыки | **NOT_FOUND** | — | отложено |
| Dossier / статистика игрока | **AVAILABLE** (WG API) | WG | `getVehicleDossier` — **не** в probe v0.1 |
| OpenWG / Gameface | **UNSAFE** | — | не использовать для probe |
| XVM зависимость | **не нужна** | — | штатного API достаточно для минимума |

Легенда Stage 0A: `AVAILABLE` / `PARTIAL` / `UNSTABLE` / `NOT_FOUND` / `RUNTIME_REQUIRED` / `UNSAFE`.

---

## 2. Различия WG / Lesta

- Пути модов: `.wotmod` vs `.mtmod`; разные `mods\<version>`.
- Досье: WG сильнее подтверждён; Lesta — отдельный probe.
- **Stage 0A:** только WG; Lesta не трогать.
- Capability-флаги вместо жёстких ifdef.

---

## 3. Архитектура (целевая)

```text
Data collector → Vehicle role profile → Build evaluator → Player profile
→ Recommendation engine → Explanation layer → UI
```

**Probe v0.1:** только Data collector (минимум) → `python.log`. Без UI и рекомендаций.

---

## 4. Прозрачные правила (обязательные)

1. Нет источника → `not_available` / `unknown`, **не** `0`.
2. Пустая статистика ≠ «играете на 0».
3. Запрет категоричных «ставь X» при not found loadout/crew.
4. `pierced/shots` ≠ accuracy.
5. WG ≠ Lesta: отдельный probe.

---

## 5. Что не делать сейчас

- UI рекомендаций, советы по оборудованию/экипажу.
- Smart Guide как runtime-зависимость.
- Добавлять probe в installer / менять ModPackVersion / публиковать.

---

## 6. Следующий этап (после физического теста WG)

1. Разбор `python.log` с `[wormuzz.tank_advisor.probe]`.
2. Зафиксировать фактический статус equipment / gun / PP.
3. Отдельные этапы: экипаж; dossier.
4. Только после confirmed loadout — Build evaluator.

---

## 7. Связь с модпаком

Smart Guide снят с публичной поставки. Этот проект — новый советник по сетапу, не HUD-коуч. Архив Smart Guide не является runtime-зависимостью.
