/**
 * Log of applied damage (XVM 13, EXPROMT).
 * В бою панель создаётся через battleLabels (def.hitLogBody) в @xvm.xc.
 * PROD: 1-я стр. + trail space; #2 ник 1 sp; leading -4; Tahoma (без квадратов при отсутствии Micramax/Zurich)
 * format в battleLabelsTemplates → hitLogBody: {{py:xvm.hitLog.log}}
 * For additional settings see battleLabelsTemplates.xc
 * Лог нанесенного урона. Дополнительные настройки см. battleLabelsTemplates.xc
 *
 * https://kr.cm/f/t/40466/

  Macros used in hitLog:
  Макросы используемые в hitLog:

    {{number}}             - line number / номер строки.
    {{dmg}}                - last damage / последний нанесенный урон.
    {{dmg-kind}}           - type of damage / тип нанесенного урона (атака, пожар, таран, ...).
    {{c:dmg-kind}}         - color by damage kind / цвет по типу урона.
    {{type-shell}}         - shell kind / тип снаряда.
    {{c:type-shell}}       - color by shell kind / цвет по типу снаряда.
    {{vtype}}              - vehicle type / тип техники.
    {{c:vtype}}            - color by vehicle type / цвет по типу техники.
    {{team-dmg}}           - team attachment of the targets / командная принадлежность цели (союзник, противник, урон по себе).
    {{c:team-dmg}}         - color by team attachment of the targets / цвет по командной принадлежности цели (союзник, противник, урон по себе).
    {{costShell}}          - shell currency (gold, credits) / валюта снаряда (золото, кредиты).
    {{c:costShell}}        - color by shell currency / цвет по валюте снаряда.
    {{vehicle}}            - attacker vehicle name (for firing points, the name is taken from the localization files, the "pillbox" parameter, for vehicles from the file vehicleNames.xc)
                             название техники цели (для огневых точек название берется из файлов локализации, параметр "pillbox", для техники из файла vehicleNames.xc).
    {{vehicle-short}}      - attacker shortened vehicle name (for firing points, the name is taken from the localization files, the "pillbox" parameter, for vehicles from the file vehicleNames.xc)
                             укороченое название техники цели (для огневых точек название берется из файлов локализации, параметр "pillbox", для техники из файла vehicleNames.xc).
    {{name}}               - nickname target / никнейм цели.
    {{comp-name}}          - vehicle part that was hit (turret, hull, chassis, gun) / часть техники, в которую было попадание (башня, корпус, ходовая, орудие).
    {{clan}}               - clan name with brackets (empty if no clan) / название клана в скобках (пусто, если игрок не в клане).
    {{level}}              - vehicle level / уровень техники.
    {{clannb}}             - clan name without brackets / название клана без скобок.
    {{clanicon}}           - macro with clan emblem image path value / макрос со значением пути эмблемы клана.
    {{squad-num}}          - number of squad (1,2,...), empty if not in squad / номер взвода (1,2,...), пусто - если игрок не во взводе.
    {{dmg-ratio}}          - last damage in percent / последний нанесенный урон в процентах.
    {{splash-hit}}         - value 'splash', if damage is caused by shell splinters (HE/HESH), empty if not / возвращает 'splash', если урон нанесен осколками снаряда (ОФ/ХФ), иначе пусто.
    {{critical-hit}}       - value 'crit', if critical damage was done, empty if not / возвращает 'crit', если было нанесено критическое повреждение, иначе пусто.
    {{alive}}              - value 'al', if the vehicle after the attack is not destroyed, empty if destroyed / возвращает 'al', если техника после атаки не разрушена, пусто для разрушенной.
    {{wn8}}, {{xwn8}}, {{wtr}}, {{xwtr}}, {{eff}}, {{xeff}}, {{wgr}}, {{xwgr}}, {{xte}}, {{r}}, {{xr}} - statistics macros (see macros.txt) / макросы статистики (смотрите macros_ru.txt).
    {{c:wn8}}, {{c:xwn8}}, {{c:wtr}}, {{c:xwtr}}, {{c:eff}}, {{c:xeff}}, {{c:wgr}}, {{c:xwgr}}, {{c:xte}}, {{c:r}}, {{c:xr}} - color according to the corresponding statistics macro (see macros.txt) / цвет по соответствующему макросу статистики (смотрите macros_ru.txt).
    {{diff-masses}}        - vehicles weights difference during collision / разность масс техники при столкновении.
    {{nation}}             - vehicle nation / нация техники.
    {{blownup}}            - value 'blownup', if target ammoBay is blown up, '' if not / возвращает 'blownup', если взорван боекомплект цели, иначе ''.
    {{type-shell-key}}     - shell kind table key value / название ключа таблицы типа снаряда.
    {{n-player}}           - number of hits for each player / число повреждений по каждому игроку.
    {{dmg-player}}         - sum of hits for each player / суммарный урон по цели.
    {{dmg-ratio-player}}   - total damage to targets in percent / суммарный урон по цели в процентах.
    {{c:dmg-ratio-player}} - color by total damage to targets (set in colors.xc) / цвет по суммарному урону по цели (задается в colors.xc).
    {{dmg-kind-player}}    - all kinds of damage done to targets (attack, fire, ramming, ...) / все типы нанесенного урона по цели (атака, пожар, таран, ...).
    {{dmg-deviation}}      - TODO / отклонение нанесенного урона от номинального урона снаряда в процентах. Возвращает 0.0, если техника была уничтожена выстрелом, или выстрел был фугасом и отклонение составило больше 25%.
    {{vehiclename}}        - vehicle system name (usa-A34_M24_Chaffee) / название техники в системе (usa-A34_M24_Chaffee).
    {{battletype-key}}     - название ключа таблицы типа текущего боя / current battle type table key value.
    {{shell-dmg}}          - shell damage / урон снарядом.
*/

{
  "hitLog": {
    // false - disable.
    // false - отключить.
    "enabled": true,
    // true - show damage by oneself.
    // true - отображать урон по себе.
    "showSelfDamage": true,
    // true - show damage by allies.
    // true - отображать урон по союзникам.
    "showAllyDamage": true,
    // Log of applied damage.
    // Лог нанесенного урона.
    "log": {
      "enabled": true,
      // true - allow to move log in battle and disallow macros for "x" and "y" settings.
      // false - disallow to move log in battle and allow macros for "x" and "y" settings.
      // true - разрешить перемещение лога в бою и запретить макросы в настройках "x" и "y".
      // false - запретить перемещение лога в бою и разрешить макросы в настройках "x" и "y".
      "moveInBattle": false,
      "x": 0,
      "y": 0,
      // true - allow scrolling of the contents of the log.
      // true - разрешить прокрутку содержимого лога.
      "scrollLog": true,
      // Group hits by players name.
      // Группировать попадания по имени игрока.
      "groupHitsByPlayer": true,
      // Number of lines. It is possible to use the macro {{battle type-key}}.
      // Количество строк. Можно использовать макрос {{battletype-key}}.
      "lines": 12,
      // Insert order: false - insert new values to begin, true - add to end.
      // Сортировка попаданий: false - новые значения добавляются сверху, true - снизу.
      "addToEnd": false,
      // Type of damage (macro {{dmg-kind}}).
      // Тип нанесенного урона (макрос {{dmg-kind}}).
      "dmg-kind": {
        "shot":            "<font size='2'> </font><font color='{{c:type-shell}}' face='Tahoma' size='9'>{{type-shell}}</font>",
        "fire":            "<font size='2'> </font><font face='xvm' size='12' color='#FF6655'>&#x51;</font>",
        "ramming":         "<font size='2'> </font><font face='xvm' size='12' color='#AA8866'>&#x52;</font>",
        "world_collision": "<font size='2'> </font><font face='xvm' size='12' color='#44AA88'>&#x53;</font>",
        "drowning":        "<font face='xvm' size='10' color='#AAAAAA'>&#x119;</font>",
        "overturn":        "<font face='xvm' size='10' color='#AAAAAA'>&#x112;</font>",
        "death_zone":      "DZ",
        "gas_attack":      "GA",
        "art_attack":      "<font face='xvm' size='10' color='#CCAAFF'>&#x110;</font>",
        "air_strike":      "<font face='xvm' size='10' color='#CCAAFF'>&#x111;</font>",
        "minefield":       "<font face='xvm' size='10' color='#CCAAFF'>&#x117;</font>"
      },
      // Color by damage kind (macro {{c:dmg-kind}}).
      // Цвет по типу нанесенного урона (макрос {{c:dmg-kind}}).
      "c:dmg-kind": {
        "shot":            "#FFBB66",
        "fire":            ${"colors.xc":"def.logDmgKindFire"},
        "ramming":         ${"colors.xc":"def.logDmgKindRam"},
        "world_collision": ${"colors.xc":"def.logDmgKindWorld"},
        "drowning":        ${"colors.xc":"def.logDmgKindMuted"},
        "overturn":        ${"colors.xc":"def.logDmgKindMuted"},
        "death_zone":      ${"colors.xc":"def.logDmgKindMuted"},
        "gas_attack":      ${"colors.xc":"def.logDmgKindMuted"},
        "art_attack":      ${"colors.xc":"def.logDmgKindMuted"},
        "air_strike":      ${"colors.xc":"def.logDmgKindMuted"},
        "minefield":       ${"colors.xc":"def.logDmgKindMuted"}
      },
      // Type of damage (macro {{dmg-kind-player}}).
      // Тип нанесенного урона (макрос {{dmg-kind-player}}).
      "dmg-kind-player": {
        "shot":            "<font size='1'> </font><font color='{{c:costShell}}' face='xvm' size='12'>&#x50;</font>",
        "fire":            "<font face='xvm' size='12' color='#FF6655'>&#x51;</font>",
        "ramming":         "<font face='xvm' size='12' color='#AA8866'>&#x52;</font>",
        "world_collision": "<font face='xvm' size='12' color='#44AA88'>&#x53;</font>",
        "drowning":        "<font face='xvm' size='10' color='#888888'>&#x119;</font>",
        "overturn":        "<font face='xvm' size='10' color='#888888'>&#x112;</font>",
        "death_zone":      "DZ",
        "gas_attack":      "GA",
        "art_attack":      "<font face='xvm' size='10' color='#AAAAFF'>&#x110;</font>",
        "air_strike":      "<font face='xvm' size='10' color='#AAAAFF'>&#x111;</font>",
        "minefield":       "<font face='xvm' size='10' color='#AAAAFF'>&#x117;</font>"
      },
      // Shell kind (macro {{type-shell}}).
      // Тип снаряда (макрос {{type-shell}}).
      "type-shell": {
        "armor_piercing":      "{{l10n:armor_piercing}}",
        "high_explosive":      "{{l10n:high_explosive}}",
        "high_explosive_stun": "{{l10n:high_explosive}}",
        "armor_piercing_cr":   "{{l10n:armor_piercing_cr}}",
        "armor_piercing_he":   "{{l10n:armor_piercing_he}}",
        "hollow_charge":       "{{l10n:hollow_charge}}",
        "flame":               "{{l10n:flame}}",
        "armor_piercing_fsds": "{{l10n:armor_piercing_fsds}}",
        "not_shell":           "HE"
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
      "c:vtype": {
        "HT":          ${"colors.xc":"def.dmgVtypeHT"},
        "MT":          ${"colors.xc":"def.dmgVtypeMT"},
        "LT":          ${"colors.xc":"def.dmgVtypeLT"},
        "TD":          ${"colors.xc":"def.dmgVtypeTD"},
        "SPG":         ${"colors.xc":"def.dmgVtypeSPG"},
        "not_vehicle": ${"colors.xc":"def.dmgVtypeNone"}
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
      // Team attachment of the targets (macro {{team-dmg}}).
      // Командная принадлежность цели (макрос {{team-dmg}}).
      "team-dmg": {
        "ally-dmg": "",  // ally / союзник.
        "enemy-dmg": "", // enemy / противник.
        "player": "",    // self damage / урон по себе.
        "unknown": ""    // unknown / неизвестно.
      },
      // Color by team attachment of the targets (macro {{c:team-dmg}}).
      // Цвет по командной принадлежности цели (макрос {{c:team-dmg}}).
      "c:team-dmg": {
        "ally-dmg":  ${"colors.xc":"def.logHitTeamAlly"},
        "enemy-dmg": ${"colors.xc":"def.logHitTeamEnemy"},
        "player":    ${"colors.xc":"def.logHitTeamSelf"},
        "unknown":   ${"colors.xc":"def.logHitTeamUnk"}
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
      "c:costShell": {
        "gold-shell":   ${"colors.xc":"def.logGoldShell"},
        "silver-shell": ${"colors.xc":"def.logSilverShell"},
        "unknown":      ${"colors.xc":"def.logCostUnknown"}
      },
      "formatHistory": "<textformat leading='-3' tabstops='[38, 248, 292, 348, 408]'>{{dmg-kind-player}}<tab><font color='{{c:vtype}}'>{{vtype}}</font> <font face='Tahoma' size='14' color='{{c:wn8}}'><b>{{vehicle-short}}</b></font> <font size='12' color='#999999'>({{level}})</font><tab><font face='Tahoma' size='14' color='#DDDDDD'><b>\u00D7{{n-player}}</b></font><tab><font face='Tahoma' size='15' color='{{c:dmg-ratio-player}}'><b>{{dmg-player}}</b></font><tab><font face='Tahoma' size='13'>{{alive? <font color='#888888'>—</font>|<font color='#FFAAAA'><b>Убит</b></font> <font face='xvm' size='14' color='#FFCCCC'>&#x77;</font>}}</font></textformat>"
    },
    // Log of applied damage (alternative mode).
    // Лог нанесенного урона (альтернативный режим).
    "logAlt": {
      "$ref": { "path":"hitLog.log" },
      "formatHistory": ""
      //"formatHistory": "<textformat leading='-4' tabstops='[20,50,90,205]'><font size='12'>\u00D7{{n-player}}:</font><tab><font color='{{c:dmg-kind}}'>{{dmg-ratio~%}}</font><tab>| {{dmg-ratio-player~%}}<tab>|<font color='{{c:vtype}}'>{{vehicle}}</font> <font face='xvm' size='15' color='#FF0000'>{{alive? |{{blownup?&#x7C;|<font size='19'>&#x77;</font>}}}}</font><tab>|{{name%.15s~..}} <font alpha='#A0'>{{clan}}</font></textformat>"
    },
    // Background of the log of applied damage.
    // Подложка лога нанесенного урона.
    "logBackground": {
      "$ref": { "path":"hitLog.log" },
      "formatHistory": ""
    },
    // Background of the log of applied damage (alternative mode).
    // Подложка лога нанесенного урона (альтернативный режим).
    "logAltBackground": {
      "$ref": { "path":"hitLog.log" },
      "formatHistory": ""
      //"<img height='20' width='310' src='xvm://res/icons/damageLog/{{alive?no_dmg|dmg}}.png'>"
    }
  }
}
