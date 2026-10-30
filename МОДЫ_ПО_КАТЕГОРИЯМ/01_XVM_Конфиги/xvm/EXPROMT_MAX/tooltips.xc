/**
 * Tooltips of vehicles in hangar.
 * Всплывающие подсказки танков в ангаре.
 */
{
  "tooltips": {
    // true - Combine icons of equipment and optional devices into one row.
    // true - Объединить значки оборудования и доп.модулей в одну строку.
    "combineIcons": true,
    // true - Hide text at bottom of tooltip showing quantity of used eqipment, optional devices and crew.
    // true - Спрятать текст внизу подсказки показывающий количество используемого оборудования, доп. модулей и экипаж.
    "hideBottomText": true,
    // false - XVM 14.0.0.0004 cannot add missing XP to research into WG 2.4.1 / Lesta 1.46 tooltips (TypeError in python.log).
    // false - XVM 14.0.0.0004 не может дописать недостающий опыт для исследования в подсказку WG 2.4.1 / Мир танков 1.46 (ошибка в python.log).
    "showXpToUnlockVeh": false,

    "lightTank":    [
                    "maxHealth",
                    "turretArmor",
                    "hullArmor",
                    "shootingRadius",
                    "piercingPowerAvgSummary",
                    "damageAvgSummary",
                    "damageAvgPerMinute",
                    "rateOfFire",
                    "reloadTimeSecs",
                    "aimingTime",
                    "shotDispersionAngle",
                    "pitchLimits",
                    "turretRotationSpeed",
                    "chassisRotationSpeed",
                    "enginePowerPerTon",
                    "speedLimits",
                    "circularVisionRadius",
                    "radioRange",
                    "optDevicesIcons",
                    "equipmentIcons",
                    "crewRolesIcons"
                    ],
    "mediumTank":   [
                    "maxHealth",
                    "turretArmor",
                    "hullArmor",
                    "shootingRadius",
                    "piercingPowerAvgSummary",
                    "damageAvgSummary",
                    "damageAvgPerMinute",
                    "rateOfFire",
                    "reloadTimeSecs",
                    "aimingTime",
                    "shotDispersionAngle",
                    "pitchLimits",
                    "turretRotationSpeed",
                    "chassisRotationSpeed",
                    "enginePowerPerTon",
                    "speedLimits",
                    "circularVisionRadius",
                    "radioRange",
                    "optDevicesIcons",
                    "equipmentIcons",
                    "crewRolesIcons"
                    ],
    "heavyTank":    [
                    "maxHealth",
                    "turretArmor",
                    "hullArmor",
                    "shootingRadius",
                    "piercingPowerAvgSummary",
                    "damageAvgSummary",
                    "damageAvgPerMinute",
                    "rateOfFire",
                    "reloadTimeSecs",
                    "aimingTime",
                    "shotDispersionAngle",
                    "pitchLimits",
                    "turretRotationSpeed",
                    "chassisRotationSpeed",
                    "enginePowerPerTon",
                    "speedLimits",
                    "circularVisionRadius",
                    "radioRange",
                    "optDevicesIcons",
                    "equipmentIcons",
                    "crewRolesIcons"
                    ],
    "TD":           [
                    "maxHealth",
                    "turretArmor",
                    "hullArmor",
                    "shootingRadius",
                    "piercingPowerAvgSummary",
                    "damageAvgSummary",
                    "damageAvgPerMinute",
                    "rateOfFire",
                    "reloadTimeSecs",
                    "aimingTime",
                    "shotDispersionAngle",
                    "pitchLimits",
                    "traverseLimits",
                    "turretRotationSpeed",
                    "chassisRotationSpeed",
                    "enginePowerPerTon",
                    "speedLimits",
                    "circularVisionRadius",
                    "radioRange",
                    "optDevicesIcons",
                    "equipmentIcons",
                    "crewRolesIcons"
                    ],
    "SPG":          [
                    "maxHealth",
                    "turretArmor",
                    "hullArmor",
                    "shootingRadius",
                    "shellSpeedSummary",
                    "piercingPowerAvgSummary",
                    "damageAvgSummary",
                    "damageAvgPerMinute",
                    "rateOfFire",
                    "reloadTimeSecs",
                    "aimingTime",
                    "shotDispersionAngle",
                    "explosionRadius",
                    "pitchLimits",
                    "traverseLimits",
                    "turretRotationSpeed",
                    "chassisRotationSpeed",
                    "enginePowerPerTon",
                    "speedLimits",
                    "circularVisionRadius",
                    "radioRange",
                    "optDevicesIcons",
                    "equipmentIcons",
                    "crewRolesIcons"
                    ]
  }
}
/*
List of possible values: (if the parameter is not relevant for some tank, it will be omitted)
Список доступных значений: (если в танке данный параметр отсутствует он не будет отображаться)

"circularVisionRadius",                 - Обзор \ Vision
"piercingPower",                        - Пробитие базовым снарядом (от и до) \ Penetration of basic shell (from - to)
"piercingPowerAvg",                     - Пробитие базовым снарядом (среднее) \ Penetration of basic shell (avg)
"piercingPowerAvgSummary",              - Сводка пробития всеми снарядами \ Summary of penetration of all shells
"damageAvg",                            - Средний урон базовым снарядом \ Average damage of basic shell
"damageAvgSummary",                     - Сводка урона всеми снарядами \ Summary of damages of all shells
"damageAvgPerMinute",                   - Средний ДПМ базовым снарядом\ Average DPM with basic shell
"explosionRadius",                      - Радиус разлета осколков фугаса \ Radius of HE explosion splash
"shotDispersionAngle",                  - Разброс от расстояния \ Accuracy, shell dispersion over distance
"aimingTime",                           - Время сведения \ Aiming time
"reloadTimeSecs",                       - Время перезарядки (для барабанных их специфичное) \ Reload time (for clip guns will be shown their specific)
"enginePower",                          - Мощность мотора \ Engine power
"enginePowerPerTon",                    - Удельная мощность мотора (характеризует разгон) \ Engine power-to-weight ratio (characterises acceleration)
"speedLimits",                          - Предельная скорость вперед и назад \ Speed limit forward and backward
"chassisRotationSpeed",                 - Скорость поворота шасси \ Chassis rotation speed
"turretArmor",                          - Сводка брони башни (спереди, сбоку, сзади) \ Summary of turret armor (frontal, side, back)
"hullArmor",                            - Сводка брони корпуса (спереди, сбоку, сзади) \ Summary of hull armor (frontal, side, back)
"traverseLimits",                       - УГН \ Gun traverse limits
"pitchLimits",                          - УВН \ Elevation arc limits
"pitchLimitsSide",                      - УВН (сбоку) \ Elevation arc limits (side)
"pitchLimitsRear",                      - УВН (сзади) \ Elevation arc limits (rear)
"shootingRadius",                       - Дальность стрельбы арты, пулеметов \ Shooting range of SPG, machine guns
"turretRotationSpeed",                  - Скорость вращения башни (и оружия) \ Rotation speed of turret (and gun)
"terrainResistance",                    - Сводка сопротивлений грунтов \ Summary of terrain resistances
"optDevicesIcons",                      - Значки дополнительного оборудования (будут показаны в конце) \ Icons of optional devices (will be shown at the end)
"equipmentIcons",                       - Значки снаряжения (будут показаны в конце) \ Icons of equipment (will be shown at the end)
"crewRolesIcons",                       - Значки профессий экипажа танка (будут показаны в конце) \ Icons of crew roles of vehicle (will be shown at the end)
"gravity",                              - Гравитация \ Gravity
"shellSpeedSummary",                    - Сводка скоростей снарядов \ Summary of shell speeds
"radioRange",                           - Дальность связи \ Range of radio signal
"rateOfFire",                           - Скорострельность оружия (в барабанах заменяется их специфичными) \ Rate of Fire (for clip guns will be shown their specific)
"battleTiers",                          - Уровни боев танка \ Battle tiers of vehicle
"maxHealth",                            - ХП танка \ HP of vehicle
"TEXT:customtext"                       - Показывать произвольный текст (с поддержкой ActionScript HTML) \ Show custom text (with ActionScript HTML support)
"camo_coeff",                           - Коэффициенты маскировки (неподвижно/в движении/при выстреле) \ Camo coefficients (standing still/moving/shooting)
...



Camo data taken from following source, special thanks to authors!
Показатели маскировки взяты из следущего источника, особая благодарность авторам!
http://forum.worldoftanks.ru/index.php?/topic/1047590-


*/