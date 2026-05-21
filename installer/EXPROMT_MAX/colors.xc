/**
 * Color settings. EXPROMT MAX premium: все оттенки логов/легенд — в def.*;
 * hitLog/damageLog/minimap подключают через ${"colors.xc":"def...."}.
 * Minimap .css: классы (ally/enemy/…); в format используйте {{c:wn8}}. Значения # — оттенки def.al / def.en.
 * Настройки цветов.
 */
{
  // Color values for substitutions.
  // Значения цветов для подстановок.
  "def": {
    "al": "0x52B870", // ally — мягкий зелёный
    "sq": "0xE8A86A", // squadman — приглушённо
    "tk": "0x6AB8C0", // teamKiller
    "en": "0xB85C5C", // enemy — мягкий красный
    "pl": "0xFFDD33", // player     / игрок
    // Dynamic color by various statistical parameters (WN8-лестница, топ — фиолетовый).
    // Динамический цвет по различным статистическим показателям.
    "color0": "0xDCDCDC",  // undefined  / неопределенно
    "color1": "0xFE0E00",  // very bad   / очень плохо
    "color2": "0xFE7903",  // bad        / плохо
    "color3": "0xFFEE22",  // normal / средне — яркий жёлтый (средний WN8 и др. шкалы)
    "color4": "0xA6FC22",  // good       / хорошо
    "color5": "0x77D907",  // very good  / очень хорошо
    "color6": "0x9B30FF",  // unique     / уникально (топ, purple)
    // Dynamic color by remaining health points.
    // Динамический цвет по оставшемуся запасу прочности.
    "hpColor1": "0xFF4444",  // 0%–35%: красный
    "hpColor2": "0xFFDD22",  // 35%–75%: жёлтый
    "hpColor3": "0xFFDD22",
    "hpColor4": "0x44E688",  // 75%–100%: зелёный
    // HTML #RRGGBB для hitLog / damageLog (c:team-dmg, типы) — только отсюда
    "logHitTeamAlly": "#FF4C4C",
    "logHitTeamEnemy": "#66FF66",
    "logHitTeamSelf": "#88CCFF",
    "logHitTeamUnk": "#BBBBBB",
    "logDmgTeamAlly": "#FF9933",
    "logDmgTeamEnemy": "#FF4C4C",
    "logDmgTeamSelf": "#99BBFF",
    "logDmgTeamUnk": "#AAAAAA",
    "logDmgKindAccent": "#E8C878",
    "logShellType": "#CCCCCC",
    "logVtypeIcon": "#999999",
    "logGoldShell": "#FFCC66",
    "logSilverShell": "#CCCCCC",
    "logCostUnknown": "#FFFFFF",
    "logShadowHex": "#000000",
    "dealGreenA": "0x55EE99",
    "dealGreenB": "0x44E688",
    "dealGreenC": "0x66FFAA",
    "incomingA": "0xFF5555",
    "incomingB": "0xFF4444",
    "incomingC": "0xFF6666",
    "uiWhite": "0xFFFFFF",
    "htmlVehicleMuted": "#989898",
    "playerHpBarGold": "#FFC800",
    "uiBlack": "0x000000",
    "wn8Hidden": "0x888888",
    "hpBarAlly": "0xFFC800",
    "minimapSquare": "0xFFCC66",
    "alDark": "0x3A8A50",
    "logDmgKindFire": "#FF6655",
    "logDmgKindRam": "#998855",
    "logDmgKindWorld": "#228855",
    "logDmgKindMuted": "#CCCCCC",
    "logHitEffectPen": "#FF4D3C",
    "logHitEffectMuted": "#BBBBBB",
    "dmgVtypeHT": "#FFACAC",
    "dmgVtypeMT": "#FFF198",
    "dmgVtypeLT": "#A2FF9A",
    "dmgVtypeTD": "#A0CFFF",
    "dmgVtypeSPG": "#EFAEFF",
    "dmgVtypeNone": "#CCCCCC",
    "damage": {
      "ally": "0x66FF66",
      "enemy": "0xFF4C4C"
    }
  },
  "colors": {
    // System colors.
    // Системные цвета.
    "system": {
      // Format: object_state
      // Object:      ally, squadman, teamKiller, enemy
      // State:       alive, dead, blowedup
      // ----
      // Формат: объект_состояние
      // Объект:      ally - союзник, squadman - взводный, teamKiller - тимкиллер, enemy - противник
      // Состояние:   alive - живой, dead - мертвый, blowedup - взорвана боеукладка
      "ally_alive":          ${"def.al"},
      "ally_dead":           ${"def.alDark"},
      "ally_blowedup":       "0x007700",
      "squadman_alive":      ${"def.sq"},
      "squadman_dead":       "0xCA7000",
      "squadman_blowedup":   "0xA45A00",
      "teamKiller_alive":    ${"def.tk"},
      "teamKiller_dead":     "0x097783",
      "teamKiller_blowedup": "0x096A75",
      "enemy_alive":         ${"def.en"},
      "enemy_dead":          "0x6A2828",
      "enemy_blowedup":      "0x5A2424"
    },
    // Dynamic color by damage kind.
    // Динамический цвет по типу урона.
    "dmg_kind": {
      "attack": "0x8379FE",          // attack / атака
      "fire": "0xd1cffa",            // fire / пожар
      "ramming": "0x998855",         // ramming / таран
      "world_collision": "0x228855", // world collision / столкновение с объектами, падение
      "other": "0xCCCCCC"            // other / другое
    },
    // Dynamic color by vehicle type.
    // Динамический цвет по типу техники.
    "vtype": {
      "LT":  "0xAA55FF",
      "MT":  "0x44CC66",
      "HT":  "0x4488FF",
      "SPG": "0xFF4444",
      "TD":  "0xFFDD33",
      // Цвет для премиумной техники.
      "premium": "0xFFCC66",
      // Включить/выключить использование премиумного цвета.
      "usePremiumColor": false
    },
    // Dynamic color by spotted status
    // Динамический цвет по статусу засвета
    "spotted": {
      "neverSeen":      "0x888888",
      "lost":           "0xFF0000",
      "revealed":       "0x00FF00",
      "spotted":        "0x00FF00",
      "dead":           "0x303030",
      "neverSeen_arty": "0x888888",
      "lost_arty":      "0xFF0000",
      "revealed_arty":  "0x00FF00",
      "spotted_arty":   "0x00FF00",
      "dead_arty":      "0x303030"
    },
    // Color settings for damage.
    // Настройки цвета для урона.
    "damage": {
      // Format: src_dst_type.
      // Src:  ally, squadman, enemy, unknown, player.
      // Dst:  ally, squadman, allytk, enemytk, enemy.
      // Type: hit, kill, blowup.
      // ----
      // Формат: источник_получатель_тип.
      // Источник:   ally - союзник, squadman - взводный, enemy - противник, unknown - неизвестный (не виден игроку), player - игрок.
      // Получатель: ally, squadman, enemy, allytk - союзник тимкиллер, enemytk - противник тимкиллер.
      // Тип:        hit - попадание, kill - убийство, blowup - боеукладка.
      "ally_ally_hit":              ${"def.tk"},
      "ally_ally_kill":             ${"def.tk"},
      "ally_ally_blowup":           ${"def.tk"},
      "ally_squadman_hit":          ${"def.tk"},
      "ally_squadman_kill":         ${"def.tk"},
      "ally_squadman_blowup":       ${"def.tk"},
      "ally_enemy_hit":             ${"def.en"},
      "ally_enemy_kill":            ${"def.en"},
      "ally_enemy_blowup":          ${"def.en"},
      "ally_allytk_hit":            ${"def.tk"},
      "ally_allytk_kill":           ${"def.tk"},
      "ally_allytk_blowup":         ${"def.tk"},
      "ally_enemytk_hit":           ${"def.en"},
      "ally_enemytk_kill":          ${"def.en"},
      "ally_enemytk_blowup":        ${"def.en"},
      "squadman_ally_hit":          ${"def.tk"},
      "squadman_ally_kill":         ${"def.tk"},
      "squadman_ally_blowup":       ${"def.tk"},
      "squadman_squadman_hit":      ${"def.tk"},
      "squadman_squadman_kill":     ${"def.tk"},
      "squadman_squadman_blowup":   ${"def.tk"},
      "squadman_enemy_hit":         ${"def.uiWhite"},
      "squadman_enemy_kill":        ${"def.uiWhite"},
      "squadman_enemy_blowup":      ${"def.uiWhite"},
      "squadman_allytk_hit":        ${"def.uiWhite"},
      "squadman_allytk_kill":       ${"def.uiWhite"},
      "squadman_allytk_blowup":     ${"def.uiWhite"},
      "squadman_enemytk_hit":       ${"def.uiWhite"},
      "squadman_enemytk_kill":      ${"def.uiWhite"},
      "squadman_enemytk_blowup":    ${"def.uiWhite"},
      "enemy_ally_hit":             ${"def.incomingA"},
      "enemy_ally_kill":            ${"def.incomingB"},
      "enemy_ally_blowup":          ${"def.incomingC"},
      "enemy_squadman_hit":         ${"def.sq"},
      "enemy_squadman_kill":        ${"def.sq"},
      "enemy_squadman_blowup":      ${"def.sq"},
      "enemy_enemy_hit":            ${"def.en"},
      "enemy_enemy_kill":           ${"def.en"},
      "enemy_enemy_blowup":         ${"def.en"},
      "enemy_allytk_hit":           ${"def.al"},
      "enemy_allytk_kill":          ${"def.al"},
      "enemy_allytk_blowup":        ${"def.al"},
      "enemy_enemytk_hit":          ${"def.en"},
      "enemy_enemytk_kill":         ${"def.en"},
      "enemy_enemytk_blowup":       ${"def.en"},
      "unknown_ally_hit":           ${"def.al"},
      "unknown_ally_kill":          ${"def.al"},
      "unknown_ally_blowup":        ${"def.al"},
      "unknown_squadman_hit":       ${"def.sq"},
      "unknown_squadman_kill":      ${"def.sq"},
      "unknown_squadman_blowup":    ${"def.sq"},
      "unknown_enemy_hit":          ${"def.en"},
      "unknown_enemy_kill":         ${"def.en"},
      "unknown_enemy_blowup":       ${"def.en"},
      "unknown_allytk_hit":         ${"def.al"},
      "unknown_allytk_kill":        ${"def.al"},
      "unknown_allytk_blowup":      ${"def.al"},
      "unknown_enemytk_hit":        ${"def.en"},
      "unknown_enemytk_kill":       ${"def.en"},
      "unknown_enemytk_blowup":     ${"def.en"},
      "player_ally_hit":            ${"def.pl"},
      "player_ally_kill":           ${"def.pl"},
      "player_ally_blowup":         ${"def.pl"},
      "player_squadman_hit":        ${"def.pl"},
      "player_squadman_kill":       ${"def.pl"},
      "player_squadman_blowup":     ${"def.pl"},
      "player_enemy_hit":           ${"def.dealGreenA"},
      "player_enemy_kill":          ${"def.dealGreenB"},
      "player_enemy_blowup":        ${"def.dealGreenC"},
      "player_allytk_hit":          ${"def.pl"},
      "player_allytk_kill":         ${"def.pl"},
      "player_allytk_blowup":       ${"def.pl"},
      "player_enemytk_hit":         ${"def.pl"},
      "player_enemytk_kill":        ${"def.pl"},
      "player_enemytk_blowup":      ${"def.pl"}
    },
    // Values ​​below should be from smaller to larger.
    // Значения ниже должны быть от меньшего к большему.
    // ----
    // Dynamic color by remaining absolute health.
    // Динамический цвет по оставшемуся здоровью.
    "hp": [
      { "value": 201,  "color": ${ "def.hpColor1" } },
      { "value": 401,	 "color": ${ "def.hpColor2" } },
      { "value": 1001, "color": ${ "def.hpColor3" } },
      { "value": 9999, "color": ${ "def.hpColor4" } }
    ],
    // Dynamic color by remaining health percent (% от max HP → {{c:hp-ratio}}: полоса маркера, цифра HP …).
    // 0–25% красный, 26–50% оранжевый, 51–75% жёлтый, 76–100% зелёный. Пороги по возрастанию см. readme.
    "hp_ratio": [
      { "value": 26,  "color": "0xDD3333" },
      { "value": 51,  "color": "0xFF8800" },
      { "value": 76,  "color": "0xFFD520" },
      { "value": 101, "color": "0x44BB55" }
    ],
    // Dynamic color for XVM Scale.
    // Динамический цвет по шкале XVM.
    // http://www.koreanrandom.com/forum/topic/2625-/
    "x": [
      { "value": 16.5, "color": ${ "def.color1" } },   //    0 - 16.5 - bad           (20% of players)
      { "value": 33.5, "color": ${ "def.color2" } },   // 16.5 - 33.5 - below average (better then 20% of players)
      { "value": 52.5, "color": ${ "def.color3" } },   // 33.5 - 52.5 - normal        (better then 60% of players)
      { "value": 75.5, "color": ${ "def.color4" } },   // 52.5 - 75.5 - good          (better then 90% of players)
      { "value": 92.5, "color": ${ "def.color5" } },   // 75.5 - 92.5 - very good     (better then 99% of players)
      { "value": 999,  "color": ${ "def.color6" } }    // 92.5 - XX   - skillful      (better then 99.9% of players)
    ],
    // Dynamic color by efficiency.
    // Динамический цвет по эффективности.
    "eff": [
      { "value": 610,  "color": ${ "def.color1" } },
      { "value": 865,  "color": ${ "def.color2" } },
      { "value": 1165, "color": ${ "def.color3" } },
      { "value": 1515, "color": ${ "def.color4" } },
      { "value": 1835, "color": ${ "def.color5" } },
      { "value": 9999, "color": ${ "def.color6" } } 
    ],
    // Dynamic color by WN6 rating
    // Динамический цвет по рейтингу WN6
    "wn6": [
      { "value": 445,  "color": ${ "def.color1" } },
      { "value": 835,  "color": ${ "def.color2" } },
      { "value": 1210, "color": ${ "def.color3" } },
      { "value": 1615, "color": ${ "def.color4" } },
      { "value": 1950, "color": ${ "def.color5" } },
      { "value": 9999, "color": ${ "def.color6" } }
    ],
    // Dynamic color by WN8 rating
    // Динамический цвет по рейтингу WN8
    "wn8": [
      { "value": 360,  "color": ${ "def.color1" } },
      { "value": 825,  "color": ${ "def.color2" } },
      { "value": 1385, "color": ${ "def.color3" } },
      { "value": 2055, "color": ${ "def.color4" } },
      { "value": 2675, "color": ${ "def.color5" } },
      { "value": 9999, "color": ${ "def.color6" } }
    ],
    // Dynamic color by WG rating
    // Динамический цвет по рейтингу WG
    "wgr": [
      { "value": 2405,  "color": ${ "def.color1" } },
      { "value": 4250,  "color": ${ "def.color2" } },
      { "value": 6350,  "color": ${ "def.color3" } },
      { "value": 8550,  "color": ${ "def.color4" } },
      { "value": 9960,  "color": ${ "def.color5" } },
      { "value": 99999, "color": ${ "def.color6" } }
    ],
    // Dynamic color for win chance
    // Динамический цвет для шанса на победу
    "winChance": [
      { "value": 24.5, "color": ${ "def.color1" } },
      { "value": 39.5, "color": ${ "def.color2" } },
      { "value": 59.5, "color": ${ "def.color3" } },
      { "value": 74.5, "color": ${ "def.color4" } },
      { "value": 89.5, "color": ${ "def.color5" } },
      { "value": 101,  "color": ${ "def.color6" } }
    ],
    // Dynamic color by win percent.
    // Динамический цвет по проценту побед.
    "winrate": [
      { "value": 46.5, "color": ${ "def.color1" } },
      { "value": 48.5, "color": ${ "def.color2" } },
      { "value": 51.5, "color": ${ "def.color3" } },
      { "value": 57.5, "color": ${ "def.color4" } },
      { "value": 64.5, "color": ${ "def.color5" } },
      { "value": 101,  "color": ${ "def.color6" } }
    ],
    // Dynamic color by kilo-battles.
    // Динамический цвет по количеству кило-боев.
    "kb": [
      { "value": 1.5,  "color": ${ "def.color1" } },   //    0 - 1.5
      { "value": 4.5,  "color": ${ "def.color2" } },   //  1.5 - 4.5
      { "value": 8.5,  "color": ${ "def.color3" } },   //  4.5 - 8.5
      { "value": 13.5, "color": ${ "def.color4" } },	 //  8.5 - 13.5
      { "value": 19.5, "color": ${ "def.color5" } },	 // 13.5 - 19.5
      { "value": 999,  "color": ${ "def.color6" } }	   // 19.5 - *
    ],
    // Dynamic color by average level of player tanks.
    // Динамический цвет по среднему уровню танков игрока.
    "avglvl": [
      { "value": 4.5, "color": ${ "def.color1" } },
      { "value": 7.5, "color": ${ "def.color0" } },
      { "value": 11,  "color": ${ "def.color6" } }
    ],
    // Dynamic color by battles on current tank.
    // Динамический цвет по количеству боев на текущем танке.
    "t_battles": [
      { "value": 150,   "color": ${ "def.color1" } },  //    0h - 1.5h
      { "value": 350,   "color": ${ "def.color2" } },  //  1.5h - 3.5h
      { "value": 650,   "color": ${ "def.color3" } },  //  3.5h - 6.5h
      { "value": 1050,  "color": ${ "def.color4" } },  //  6.5h - 10.5h
      { "value": 1750,  "color": ${ "def.color5" } },  // 10.5h - 17.5h
      { "value": 99999, "color": ${ "def.color6" } }   // 17.5h - *
    ],
    // Dynamic color by average damage on current tank.
    // Динамический цвет по среднему урону за бой на текущем танке.
    "tdb": [
      { "value": 500,  "color": ${ "def.color1" } },
      { "value": 750,  "color": ${ "def.color2" } },
      { "value": 1000, "color": ${ "def.color3" } },
      { "value": 1800, "color": ${ "def.color4" } },
      { "value": 2500, "color": ${ "def.color5" } },
      { "value": 9999, "color": ${ "def.color6" } }
    ],
    // Dynamic color by average damage efficiency on current tank.
    // Динамический цвет по эффективности урона за бой на текущем танке.
    "tdv": [
      { "value": 0.6, "color": ${ "def.color1" } },
      { "value": 0.8, "color": ${ "def.color2" } },
      { "value": 1.0, "color": ${ "def.color3" } },
      { "value": 1.3, "color": ${ "def.color4" } },
      { "value": 2.0, "color": ${ "def.color5" } },
      { "value": 15,  "color": ${ "def.color6" } }
    ],
    // Dynamic color by average frags per battle on current tank.
    // Динамический цвет по среднему количеству фрагов за бой на текущем танке.
    "tfb": [
      { "value": 0.6, "color": ${ "def.color1" } },
      { "value": 0.8, "color": ${ "def.color2" } },
      { "value": 1.0, "color": ${ "def.color3" } },
      { "value": 1.3, "color": ${ "def.color4" } },
      { "value": 2.0, "color": ${ "def.color5" } },
      { "value": 15,  "color": ${ "def.color6" } }
    ],
    // Dynamic color by number of spotted enemies per battle on current tank.
    // Динамический цвет по среднему количеству засвеченных врагов за бой на текущем танке.
    "tsb": [
      { "value": 0.6, "color": ${ "def.color1" } },
      { "value": 0.8, "color": ${ "def.color2" } },
      { "value": 1.0, "color": ${ "def.color3" } },
      { "value": 1.3, "color": ${ "def.color4" } },
      { "value": 2.0, "color": ${ "def.color5" } },
      { "value": 15,  "color": ${ "def.color6" } }
    ],
    // Dynamic color by WN8 effective damage
    // Динамический цвет по эффективному урону по WN8
    "wn8effd": [
      { "value": 0.6, "color": ${ "def.color1" } },
      { "value": 0.8, "color": ${ "def.color2" } },
      { "value": 1.0, "color": ${ "def.color3" } },
      { "value": 1.3, "color": ${ "def.color4" } },
      { "value": 2.0, "color": ${ "def.color5" } },
      { "value": 15,  "color": ${ "def.color6" } }
    ],
    // Dynamic color by damage rating (percents for marks on gun)
    // Динамический цвет по рейтингу урона (процент для отметок на стволе)
    "damageRating": [
      { "value": 65,  "color": ${ "def.color1" } },
      { "value": 85,  "color": ${ "def.color3" } },
      { "value": 95,  "color": ${ "def.color4" } },
      { "value": 101, "color": ${ "def.color6" } }
    ],
    // Dynamic color by hit ratio (percents of hits)
    // Динамический цвет по проценту попаданий
    "hitsRatio": [
      { "value": 47.5, "color": ${ "def.color1" } },
      { "value": 60.5, "color": ${ "def.color2" } },
      { "value": 68.5, "color": ${ "def.color3" } },
      { "value": 74.5, "color": ${ "def.color4" } },
      { "value": 78.5, "color": ${ "def.color5" } },
      { "value": 101,  "color": ${ "def.color6" } }
    ],
    "dmg_ratio_player": [
      { "value": 16.5, "color": ${ "def.color1" } },
      { "value": 33.5, "color": ${ "def.color2" } },
      { "value": 49.5, "color": ${ "def.color3" } },
      { "value": 66.5, "color": ${ "def.color4" } },
      { "value": 83.5, "color": ${ "def.color5" } },
      { "value": 999,  "color": ${ "def.color6" } }
    ]
  }
}