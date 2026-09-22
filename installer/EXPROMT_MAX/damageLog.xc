/**
 * Log of the received damage.
 * For additional settings see battleLabelsTemplates.xc
 * Лог полученного урона.
 * Дополнительные настройки см. в battleLabelsTemplates.xc
 *
 * https://kr.cm/f/t/35169/

  Macros used in damageLog:
  Макросы используемые в damageLog:

    {{number}}         - line number / номер строки.
    {{dmg}}            - received damage / полученный урон.
    {{dmg-kind}}       - kind of the received damage (attack, fire, ramming, ...) / тип полученного урона (атака, пожар, таран, ...).
    {{c:dmg-kind}}     - color by damage kind / цвет по типу урона.
    {{hit-effects}}    - hit kind (with damage, ricochet, not penetrated, no damage) / тип попадания (с уроном, рикошет, не пробито, без урона).
    {{c:hit-effects}}  - color by hit kind / цвет по типу попадания.
    {{type-shell}}     - shell kind / тип снаряда.
    {{c:type-shell}}   - color by shell kind / цвет по типу снаряда.
    {{vtype}}          - vehicle type / тип техники.
    {{c:vtype}}        - color by vehicle type / цвет по типу техники.
    {{team-dmg}}       - team attachment of the attacker (ally , enemy, self damage) / командная принадлежность атакующего (союзник, противник, урон по себе).
    {{c:team-dmg}}     - color by team attachment of the attacker (ally , enemy, self damage) / цвет по командной принадлежности атакующего (союзник, противник, урон по себе).
    {{costShell}}      - shell currency (gold, credits) / валюта снаряда (золото, кредиты).
    {{c:costShell}}    - color by shell currency / цвет по валюте снаряда.
    {{vehicle}}        - attacker vehicle name (vehicleNames.xc)/ название техники атакующего (vehicleNames.xc).
    {{vehicle-short}}  - attacker shortened vehicle name (vehicleNames.xc) / укороченное название техники атакующего (vehicleNames.xc).
    {{name}}           - attacker nickname / никнейм атакующего.
    {{critical-hit}}   - critical hit / критическое попадание.
    {{comp-name}}      - vehicle part that was hit (turret, hull, chassis, gun) / часть техники, в которую было попадание (башня, корпус, ходовая, орудие).
    {{clan}}           - clan name with brackets (empty if no clan) / название клана в скобках (пусто, если игрок не в клане).
    {{level}}          - vehicle level / уровень техники.
    {{clannb}}         - clan name without brackets / название клана без скобок.
    {{clanicon}}       - macro with clan emblem image path value / макрос со значением пути эмблемы клана.
    {{squad-num}}      - number of squad (1 ,2, ...), empty if not in squad / номер взвода (1, 2, ...), пусто - если игрок не во взводе.
    {{dmg-ratio}}      - received damage percent / полученный урон в процентах.
    {{splash-hit}}     - text for damage with shell splinters (HE/HESH) / текст при уроне осколками снаряда (ОФ/ХФ).
    {{my-alive}}       - value 'al' for alive own vehicle, empty for dead one / возвращает 'al', для живой собственной техники, пусто для мертвой.
    {{reloadGun}}      - gun reloading time / время перезарядки орудия.
    {{gun-caliber}}    - gun caliber / калибр орудия.
    {{shell-dmg}}      - shell damage / урон снарядом.
    {{wn8}}, {{xwn8}}, {{wtr}}, {{xwtr}}, {{eff}}, {{xeff}}, {{wgr}}, {{xwgr}}, {{xte}}, {{r}}, {{xr}} - statistics macros (see macros.txt) / макросы статистики (смотрите macros_ru.txt).
    {{c:wn8}}, {{c:xwn8}}, {{c:wtr}}, {{c:xwtr}}, {{c:eff}}, {{c:xeff}}, {{c:wgr}}, {{c:xwgr}}, {{c:xte}}, {{c:r}}, {{c:xr}} - color according to the corresponding statistics macro (see macros.txt) / цвет по соответствующему макросу статистики (смотрите macros_ru.txt).
    {{fire-duration}}  - duration of fire ("groupDamagesFromFire" must be enabled to work) / продолжительность пожара (работает только при включенной опции "groupDamagesFromFire").
    {{diff-masses}}    - vehicles weights difference during collision / разность масс техники при столкновении.
    {{nation}}         - vehicle nation / нация техники.
    {{my-blownup}}     - value 'blownup' if own vehicle's ammunition have been blown up, empty otherwise / возвращает 'blownup', если взорван боекомплект собственной техники, иначе пусто.
    {{stun-duration}}  - stun duration / продолжительность оглушения.
    {{crit-device}}    - damaged module or shell-shocked crew member / поврежденный модуль или контуженный член экипажа.
    {{type-shell-key}} - shell kind table key value / название ключа таблицы типа снаряда.
    {{hitTime}}        - time of the received (blocked) damage in "mm:ss" format / время полученного (заблокированного) урона в формате "мм:сс".
    {{vehiclename}}    - vehicle system name (usa-A34_M24_Chaffee) / название техники в системе (usa-A34_M24_Chaffee).
    {{n-crits}}        - number of crits received per hit, 0 - if not received / количество критов полученных за одно попадание, 0 - если не получено.
    {{hp}}             - текущий запас прочности / current health points.
    {{n-from-attacker}} - порядковый урон в бою с этого id атакующего (Python / damageLog.addon).
    {{streak-label}}   - пусто при 1, иначе "×2", "×3", … (серия с одного танка).
*/

{
  "damageLog": {
    // false - disable.
    // false - отключить.
    "enabled": true,
    // true - disable standard detailed damage.
    // true - отключить стандартный детальный урон.
    "disabledDetailStats": true,
    // true - disable standard summarized damage.
    // true - отключить стандартный суммарный урон.
    "disabledSummaryStats": true,
    // Log of the received damage.
    // Лог полученного урона.
    "log": {
      // true - allow to move log in battle and disallow macros for "x" and "y" settings.
      // false - disallow to move log in battle and allow macros for "x" and "y" settings.
      // true - разрешить перемещение лога в бою и запретить макросы в настройках "x" и "y".
      // false - запретить перемещение лога в бою и разрешить макросы в настройках "x" и "y".
      "moveInBattle": false,
      "x": 0,
      "y": 0,
      "lines": 10,
      // true - show hits without damage (рикошеты/непробития по мне).
      "showHitNoDamage": true,
      // true - summarize damages from fire.
      // true - суммировать повреждения от пожара.
      "groupDamagesFromFire": true,
      // true - summarize damages from ramming, crash, falling (if more than one damage per second).
      // true - суммировать повреждения от тарана, столкновения, падения (если больше одного повреждения в секунду).
      "groupDamagesFromRamming_WorldCollision": true,
      // true - summarize damages from shots (if more than one damage per second).
      // true - суммировать повреждения от выстрелов (если больше одного повреждения в секунду).
      "groupDamageFromShots": true,
      // true - summarize damages from artillery strike and airstrike (if more than one damage per second).
      // true - суммировать повреждения от артудара и авионалета (если больше одного повреждения в секунду).
      "groupDamageFromArtAndAirstrike": true,
      // Kind of the received damage (macro {{dmg-kind}}).
      // Тип полученного урона (макрос {{dmg-kind}}).
      "dmg-kind": {
        "shot":            "<font size='1'> </font><font face='xvm' size='12' color='{{c:costShell}}'>&#x50;</font>",
        "fire":            "<font face='xvm' size='12' color='#FF6655'>&#x51;</font>",
        "ramming":         "<font face='xvm' size='12' color='#AA8866'>&#x52;</font>",
        "world_collision": "<font face='xvm' size='12' color='#44AA88'>&#x53;</font>",
        "drowning":        "<font face='xvm' size='10' color='#999999'>&#x119;</font>",
        "overturn":        "<font face='xvm' size='10' color='#999999'>&#x112;</font>",
        "recovery":        "{{l10n:forsaken}}",
        "death_zone":      "DZ",
        "gas_attack":      "GA",
        "art_attack":      "<font face='xvm' size='10' color='#AAAAFF'>&#x110;</font>",
        "air_strike":      "<font face='xvm' size='10' color='#AAAAFF'>&#x111;</font>",
        "minefield":       "<font face='xvm' size='10' color='#AAAAFF'>&#x117;</font>"
      },
      // Color by kind of the received damage (macro {{c:dmg-kind}}).
      // Цвет по типу полученного урона (макрос {{c:dmg-kind}}).
      "c:dmg-kind": {
        "shot":              "#BBBBBB",
        "fire":              ${"colors.xc":"def.logDmgKindFire"},
        "ramming":           ${"colors.xc":"def.logDmgKindRam"},
        "world_collision":   ${"colors.xc":"def.logDmgKindWorld"},
        "drowning":          ${"colors.xc":"def.logDmgKindMuted"},
        "overturn":          ${"colors.xc":"def.logDmgKindMuted"},
        "recovery":          ${"colors.xc":"def.logDmgKindMuted"},
        "death_zone":        ${"colors.xc":"def.logDmgKindMuted"},
        "gas_attack":        ${"colors.xc":"def.logDmgKindMuted"},
        "art_attack":        "#CCCCCC",
        "air_strike":        "#CCCCCC",
        "minefield":         "#CCCCCC"
      },
      // Damage with shell splinters (HE/HESH). (macro {{splash-hit}}).
      // Урон осколками снаряда (ОФ/ХФ). (макрос {{splash-hit}}).
      "splash-hit": {
        "splash": "",
        "no-splash": ""
      },
      // Shell kind (macro {{type-shell}}).
      // Тип снаряда (макрос {{type-shell}}).
      "type-shell": {
        "armor_piercing": "{{l10n:armor_piercing}}",
        "high_explosive": "{{l10n:high_explosive}}",
        "high_explosive_stun": "{{l10n:high_explosive}}",
        "armor_piercing_cr": "{{l10n:armor_piercing_cr}}",
        "armor_piercing_he": "{{l10n:armor_piercing_he}}",
        "hollow_charge": "{{l10n:hollow_charge}}",
        "flame": "{{l10n:flame}}",
        "armor_piercing_fsds": "{{l10n:armor_piercing_fsds}}",
        "not_shell": ""
      },
      // Color by shell kind (macro {{c:type-shell}}).
      // Цвет по типу снаряда (макрос {{c:type-shell}}).
      "c:type-shell": {
        "armor_piercing":      ${"colors.xc":"def.logShellType"},
        "high_explosive":      ${"colors.xc":"def.logShellType"},
        "high_explosive_stun": ${"colors.xc":"def.logShellType"},
        "armor_piercing_cr":   ${"colors.xc":"def.logShellType"},
        "armor_piercing_he":   ${"colors.xc":"def.logShellType"},
        "hollow_charge":       ${"colors.xc":"def.logShellType"},
        "flame":               ${"colors.xc":"def.logShellType"},
        "armor_piercing_fsds": ${"colors.xc":"def.logShellType"},
        "not_shell":           ${"colors.xc":"def.logShellType"}
      },
      // Vehicle type (macro {{vtype}}).
      // Тип техники (макрос {{vtype}}).
      "vtype": {
        "HT": "<font face='xvm' size='11'>&#x3F;</font>",
        "MT": "<font face='xvm' size='11'>&#x3B;</font>",
        "LT": "<font face='xvm' size='11'>&#x3A;</font>",
        "TD": "<font face='xvm' size='11'>&#x2E;</font>",
        "SPG": "<font face='xvm' size='11'>&#x2D;</font>",
        "not_vehicle": "<font face='xvm' size='9' color='#666666'>&#x105;</font>"
      },
      // Color by vehicle type (macro {{c:vtype}}).
      // Цвет по типу техники (макрос {{c:vtype}}).
      "c:vtype": {
        "HT":          ${"colors.xc":"def.dmgVtypeHT"},
        "MT":          ${"colors.xc":"def.dmgVtypeMT"},
        "LT":          ${"colors.xc":"def.dmgVtypeLT"},
        "TD":          ${"colors.xc":"def.dmgVtypeTD"},
        "SPG":         ${"colors.xc":"def.dmgVtypeSPG"},
        "not_vehicle": ${"colors.xc":"def.dmgVtypeNone"}
      },
      // Hit kind (macro {{hit-effects}}).
      // Тип попадания (макрос {{hit-effects}}).
      "hit-effects": {
        "armor_pierced": "{{dmg}}",                                    // penetrated / пробито.
        "intermediate_ricochet": "{{l10n:intermediate_ricochet}}",     // ricochet (intermediate) / рикошет (промежуточный).
        "final_ricochet": "{{l10n:final_ricochet}}",                   // ricochet / рикошет.
        "armor_not_pierced": "{{l10n:armor_not_pierced}}",             // not penetrated / не пробито.
        "armor_pierced_no_damage": "{{l10n:armor_pierced_no_damage}}", // no damage / без урона.
        "armor_not_hit": "{{l10n:armor_pierced_no_damage}}",           // no hit on the hull, turret and gun / нет попадания по корпусу, башне и орудию.
        "unknown": "{{l10n:armor_pierced_no_damage}}"                  // unknown / неизвестно.
      },
      // Color by hit kind (macro {{c:hit-effects}}).
      // Цвет по типу попадания (макрос {{c:hit-effects}}).
      "c:hit-effects": {
        "armor_pierced":           ${"colors.xc":"def.logHitEffectPen"},
        "intermediate_ricochet":   ${"colors.xc":"def.logHitEffectMuted"},
        "final_ricochet":          ${"colors.xc":"def.logHitEffectMuted"},
        "armor_not_pierced":       ${"colors.xc":"def.logHitEffectMuted"},
        "armor_pierced_no_damage": ${"colors.xc":"def.logHitEffectMuted"},
        "armor_not_hit":           ${"colors.xc":"def.logHitEffectMuted"},
        "unknown":                 ${"colors.xc":"def.logHitEffectMuted"}
      },
      // Critical hit (macro {{critical-hit}}).
      // Критическое попадание (макрос {{critical-hit}}).
      "critical-hit": {
        "critical": "*",  // critical hit / попадание с критическим повреждением.
        "no-critical": "" // without critical hit / попадание без критического повреждения.
      },
      // Damaged module or shell-shocked crew member (macro {{crit-device}}).
      // Поврежденный модуль или контуженный член экипажа (макрос {{crit-device}}).
      "crit-device": {
        "engine_crit": "{{l10n:engine}}",
        "ammo_bay_crit": "{{l10n:ammo_bay}}",
        "fuel_tank_crit": "{{l10n:fuel_tank}}",
        "radio_crit": "{{l10n:radio}}",
        "left_track_crit": "{{l10n:left_track}}",
        "right_track_crit": "{{l10n:right_track}}",
        "gun_crit": "{{l10n:gun}}",
        "turret_rotator_crit": "{{l10n:turret_rotator}}",
        "surveying_device_crit": "{{l10n:surveying_device}}",
        "engine_destr": "{{l10n:engine}}",
        "ammo_bay_destr": "{{l10n:ammo_bay}}",
        "fuel_tank_destr": "{{l10n:fuel_tank}}",
        "radio_destr": "{{l10n:radio}}",
        "left_track_destr": "{{l10n:left_track}}",
        "right_track_destr": "{{l10n:right_track}}",
        "gun_destr": "{{l10n:gun}}",
        "turret_rotator_destr": "{{l10n:turret_rotator}}",
        "surveying_device_destr": "{{l10n:surveying_device}}",
        "commander": "{{l10n:commander}}",
        "driver": "{{l10n:driver}}",
        "radioman": "{{l10n:radioman}}",
        "gunner": "{{l10n:gunner}}",
        "loader": "{{l10n:loader}}",
        "no-critical": ""
      },
      // Part of vehicle (macro {{comp-name}}).
      // Часть техники (макрос {{comp-name}}).
      "comp-name": {
        "turret": "{{l10n:turret}}",   // turret / башня.
        "hull": "{{l10n:hull}}",       // body / корпус.
        "chassis": "{{l10n:chassis}}", // suspension / ходовая.
        "wheel": "{{l10n:wheel}}",     // wheel / колесо.
        "gun": "{{l10n:gun}}",         // gun / орудие.
        "unknown": ""                  // unknown / неизвестно.
      },
      // Team attachment of the attacker (macro {{team-dmg}}).
      // Команданя принадлежность атакующего (макрос {{team-dmg}}).
      "team-dmg": {
        "ally-dmg": "",  // ally / союзник.
        "enemy-dmg": "", // enemy / противник.
        "player": "",    // self damage / урон по себе.
        "unknown": ""    // unknown / неизвестно.
      },
      // Color by team attachment of the attacker (macro {{c:team-dmg}}).
      // Цвет по командной принадлежности атакующего (макрос {{c:team-dmg}}).
      "c:team-dmg": {
        "ally-dmg":  ${"colors.xc":"def.logDmgTeamAlly"},
        "enemy-dmg": ${"colors.xc":"def.logDmgTeamEnemy"},
        "player":    ${"colors.xc":"def.logDmgTeamSelf"},
        "unknown":   ${"colors.xc":"def.logDmgTeamUnk"}
      },
      // Shell currency (macro {{costShell}}).
      // Валюта снаряда (макрос {{costShell}}).
      "costShell": {
        "gold-shell": "",   // gold / золото.
        "silver-shell": "", // credits / кредиты.
        "unknown": ""       // unknown / неизвестно.
      },
      // Color by shell currency (macro {{c:costShell}}).
      // Цвет по валюте снаряда (макрос {{c:costShell}}).
      // silver/unknown оставлены пустыми, чтобы fallback в formatHistory красил «обычный» урон #FF6666.
      "c:costShell": {
        "gold-shell":   ${"colors.xc":"def.logGoldShell"},
        "silver-shell": "",
        "unknown":      ""
      },
      // Shadow settings.
      // Настройки тени.
      "shadow": {
        "distance": 1,
        "angle": 90,
        "color": ${"colors.xc":"def.logShadowHex"},
        "alpha": 75,
        "blur": 5,
        "strength": 3,
        "hideObject": false,
        "inner": false,
        "knockout": false,
        "quality": 1
      },
      // Damage log format.
      // Формат лога повреждений.
      // Колонки: иконка типа удара | стрелок | тип снаряда | урон | живой/мёртв.
      // Голда подсвечивается через {{c:costShell}} (gold-shell → #FFCC66) и в названии снаряда, и в цифре урона.
      "formatHistory": "<textformat leading='-2' tabstops='[45, 320, 380, 480, 580]'>{{dmg-kind}}<tab><font color='{{c:vtype}}'>{{vtype}}</font> <font face='Tahoma' size='16' color='#E8CCCC'>{{vehicle-short}}</font> <font size='13' color='#888888'>({{level}})</font> <font size='13' color='{{c:team-dmg}}'>{{name%.12s~..}}</font> <font size='12' color='#7A6A6A'>{{streak-label}}</font><tab><font face='Tahoma' size='13' color='{{c:costShell|#CCCCCC}}'>{{type-shell}}</font><tab>{{dmg=0?<font face='Tahoma' size='13' color='#9AAEC4'>{{hit-effects}}</font>|<font face='Tahoma' size='16' color='{{c:costShell|#FF6666}}'>-{{dmg}}</font>}}<tab><font face='Tahoma' size='14'>{{my-alive? <font color='#999999'>—</font>|<font color='#FFAAAA'>0 HP</font> <font face='xvm' size='16' color='#FFCCCC'>&#x77;</font>}}</font></textformat>"
    },
    // Background of the log of the received damage.
    // Подложка лога полученного урона.
    "logBackground": {
      "$ref": { "path":"damageLog.log" },
      "formatHistory": ""
    },
    // Log of the received damage (alternative mode).
    // Лог полученного урона (альтернативный режим).
    "logAlt": {
      "$ref": { "path":"damageLog.log" },
      "showHitNoDamage": true,
      "formatHistory": "<textformat leading='-2' tabstops='[45, 320, 380, 480, 580]'>{{dmg-kind}}<tab><font color='{{c:vtype}}'>{{vtype}}</font> <font face='Tahoma' size='16' color='#E8CCCC'>{{vehicle-short}}</font> <font size='13' color='#888888'>({{level}})</font> <font size='13' color='{{c:team-dmg}}'>{{name%.12s~..}}</font> <font size='12' color='#7A6A6A'>{{streak-label}}</font><tab><font face='Tahoma' size='13' color='{{c:costShell|#CCCCCC}}'>{{type-shell}}</font><tab>{{dmg=0?<font face='Tahoma' size='13' color='#9AAEC4'>{{hit-effects}}</font>|<font face='Tahoma' size='16' color='{{c:costShell|#FF6666}}'>-{{dmg}}</font>}}<tab><font face='Tahoma' size='14'>{{my-alive? <font color='#999999'>—</font>|<font color='#FFAAAA'>0 HP</font> <font face='xvm' size='16' color='#FFCCCC'>&#x77;</font>}}</font></textformat>"
    },
    // Background of the log of the received damage (alternative mode).
    // Подложка лога полученного урона (альтернативный режим).
    "logAltBackground": {
      "$ref": { "path":"damageLog.logBackground" },
      "formatHistory": ""
    },
    // Last damage (hit).
    // Последний урон (попадание).
    "lastHit": {
      "$ref": { "path":"damageLog.log" },
      // true - allow to move last damage in battle and disallow macros for "x" and "y" settings.
      // false - disallow to move last damage in battle and allow macros for "x" and "y" settings.
      // true - разрешить перемещение последнего урона в бою и запретить макросы в настройках "x" и "y".
      // false - запретить перемещение последнего урона в бою и разрешить макросы в настройках "x" и "y".
      "moveInBattle": false,
      "x": -120,
      "y": 200,
      // true - show hits without damage.
      // true - отображать попадания без урона.
      "showHitNoDamage": true,
      // Display duration (seconds).
      // Продолжительность отображения (секунды).
      "timeDisplayLastHit": 5,
      // Shadow settings.
      // Настройки тени.
      "shadow": {
        "distance": 0,
        "blur": 6,
        "strength": 6,
        "color": "{{dmg=0?#000000|#770000}}"
      },
      // Kind of the received damage (macro {{dmg-kind}}).
      // Тип полученного урона (макрос {{dmg-kind}}).
      "dmg-kind": {
        "shot": "{{hit-effects}}",            // shot / попадание.
        "fire": "{{hit-effects}}",            // fire / пожар.
        "ramming": "{{hit-effects}}",         // ramming / таран.
        "world_collision": "{{hit-effects}}", // world collision / столкновение с объектами, падение.
        "drowning": "{{l10n:drowning}}",      // drowning / утопление.
        "overturn": "{{hit-effects}}",        // overturn / опрокидывание.
        "recovery": "{{l10n:forsaken}}",      // self-destruction / самоуничтожение (in the "Frontline" mode / в режиме "Линия фронта").
        "death_zone": "DZ",                   // death zone / смертельная зона.
        "gas_attack": "GA",                   // gas attack / газовая атака.
        "art_attack": "{{hit-effects}}",      // art attack / артиллерийская поддержка.
        "air_strike": "{{hit-effects}}",      // air strike / поддержка авиации.
        "minefield": "{{hit-effects}}"        // minefield / минное поле.
      },
      // Last damage format.
      // Формат последнего урона.
      "formatLastHit": "<font size='36' color='{{c:dmg-kind}}'>{{dmg-kind}}</font>"
    },
    // Background of the last damage (hit).
    // Подложка последнего урона (попадание).
    "lastHitBackground": {
      "$ref": { "path":"damageLog.lastHit" },
      "enabled": false,
      "formatLastHit": ""
    }
  }
}