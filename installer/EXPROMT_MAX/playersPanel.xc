{
  "def": {
    "mediumHp": { "y": 14, "format": "<font face='Tahoma' size='18' color='{{c:hp-ratio}}' alpha='{{alive?{{ready?#FF|#80}}|#80}}'>{{hp%4d|----}}</font>", "shadow": {} },
    "mediumHpScaleBg": { "y": 20, "w": 150, "h": 3, "bgColor": ${"colors.xc":"def.uiBlack"}, "alpha": 45 },
    "mediumHpScale": { "y": 20, "w": "{{hp-ratio:150}}", "h": 3, "bgColor": "{{player?0xC8A820|{{c:system}}}}", "alpha": 100 },
    "medium2HpScaleBg": { "w": 61, "$ref": { "path": "def.mediumHpScaleBg" } },
    "medium2HpScale": { "w": "{{hp-ratio:61}}", "$ref": { "path": "def.mediumHpScale" } },
    "shortHpScaleBg": { "x": 2, "y": 1, "bindToIcon": true, "w": "{{xvm-stat?76|26}}", "$ref": { "path": "def.mediumHpScaleBg" } },
    "shortHpScale": { "x": 2, "y": 1, "bindToIcon": true, "w": "{{xvm-stat?{{hp-ratio:76}}|{{hp-ratio:26}}}}", "$ref": { "path": "def.mediumHpScale" } },
    "earsClassTint": {
      "bindToIcon": true,
      "layer": "normal",
      "x": 88,
      "y": 12,
      // Рядом колонка WN8 — плашка чуть уже, иначе наезжает на текст.
      "width": 72,
      "height": 32,
      "align": "center",
      "valign": "center",
      "bgColor": "{{vtype-key=LT?0xAA55FF|{{vtype-key=MT?0x44CC66|{{vtype-key=HT?0x4488FF|{{vtype-key=TD?0xCC7700|{{vtype-key=SPG?0xFF4444|0x777777}}}}}}}}}}",
      "alpha": "{{alive?62|14}}",
      "borderColor": "{{vtype-key=LT?0xAA55FF|{{vtype-key=MT?0x44CC66|{{vtype-key=HT?0x4488FF|{{vtype-key=TD?0xCC7700|{{vtype-key=SPG?0xFF4444|0x777777}}}}}}}}}}"
    },
    "earsClassLabel": {
      "bindToIcon": true,
      "layer": "top",
      "x": 88,
      "y": 12,
      "width": 72,
      "height": 32,
      "align": "center",
      "valign": "center",
      "shadow": { "distance": 1, "angle": 90, "color": "0x000000", "alpha": 92, "blur": 2, "strength": 1.35 },
      "textFormat": { "font": "Tahoma", "size": 13, "color": "0xFFFFFF", "bold": true, "align": "center", "valign": "center" },
      "format": "<font alpha='{{alive?#FF|#30}}'><font face='Tahoma' size='13' color='#FFFFFF'><b>{{vtype-key=LT?ЛТ|{{vtype-key=MT?СТ|{{vtype-key=HT?ТТ|{{vtype-key=TD?ПТ|{{vtype-key=SPG?САУ|?}}}}}}}}}}</b></font></font>"
    },
    // Точка только у врагов (extraFieldsRight): как дефолтный enemySpottedMarker — bindToIcon + полный <font>.
    "earsEnemySpotDot": {
      "enabled": true,
      "bindToIcon": true,
      "x": -6,
      "y": 2,
      "alpha": 100,
      "layer": "top",
      "align": "left",
      "valign": "center",
      "format": "<font face='Arial' size='22' color='{{c:spotted}}'>•</font>"
    }
  },
  "playersPanel": {
    "enabled": true,
    "alpha": 88,
    "iconAlpha": 100,
    "startMode": "large",
    // ALT по-прежнему переключает large/medium; WN8 и класс видны уже в large.
    "altMode": "medium",
    "removePanelsModeSwitcher": true,
    "removeHealthPoints": true,
    "none": { "enabled": false },
    "short": { "enabled": false },
    "medium2": { "enabled": false },
    // По умолчанию: название танка цветом по WN8 и само число WN8. Без ника, без HP%.
    "large": {
      "enabled": true,
      "width": 302,
      "height": 46,
      "gap": 2,
      "expandAreaWidth": 302,
      "standardFields": [ "frags", "nick", "vehicle" ],
      "fragsWidth": 22,
      "fragsOffsetXLeft": 0,
      "fragsOffsetXRight": 0,
      "fragsFormatLeft": "<font face='Tahoma' size='12' color='#5CB85C' alpha='{{alive?#FF|#40}}'>{{frags}}</font>",
      "fragsFormatRight": "<font face='Tahoma' size='12' color='#C07070' alpha='{{alive?#FF|#40}}'>{{frags}}</font>",
      "removeSquadIcon": false,
      "removeSpottedIndicator": true,
      "font": { "name": "Tahoma", "size": 14 },
      "nickMinWidth": 112,
      "nickMaxWidth": 124,
      "nickFormatLeft": "<font alpha='{{alive?{{ready?#FF|#78}}|#38}}'><font size='13' color='{{c:wn8|#C8C4BC}}'>{{vehicle%.15s~..}}</font></font>",
      "nickFormatRight": "<font alpha='{{alive?{{ready?#FF|#78}}|#38}}'><font size='13' color='{{c:wn8|#C8C4BC}}'>{{vehicle%.15s~..}}</font></font>",
      "vehicleWidth": 40,
      "vehicleOffsetXLeft": 0,
      "vehicleOffsetXRight": 0,
      "vehicleFormatLeft": "<font alpha='{{alive?{{ready?#FF|#78}}|#38}}'><font face='mono' size='13' color='{{c:wn8}}'>{{wn8%4d|----}}</font></font>",
      "vehicleFormatRight": "<font alpha='{{alive?{{ready?#FF|#78}}|#38}}'><font face='mono' size='13' color='{{c:wn8}}'>{{wn8%4d|----}}</font></font>",
      "extraFieldsLeft": [ ${"def.earsClassTint"}, ${"def.earsClassLabel"} ],
      "extraFieldsRight": [ ${"def.earsClassTint"}, ${"def.earsClassLabel"}, ${"def.earsEnemySpotDot"} ]
    },
    // Режим на ALT: танк + число WN8. Ближе к центру экрана: левые уши — WN8 справа, правые — WN8 слева.
    "medium": {
      "enabled": true,
      "standardFields": [ "frags", "nick", "vehicle" ],
      "width": 302,
      "height": 46,
      "gap": 2,
      "expandAreaWidth": 302,
      "removeSquadIcon": false,
      "removeSpottedIndicator": true,
      "fragsWidth": 22,
      "fragsOffsetXLeft": 0,
      "fragsOffsetXRight": 0,
      "fragsFormatLeft": "<font face='Tahoma' size='12' color='#5CB85C' alpha='{{alive?#FF|#40}}'>{{frags}}</font>",
      "fragsFormatRight": "<font face='Tahoma' size='12' color='#C07070' alpha='{{alive?#FF|#40}}'>{{frags}}</font>",
      // Название танка — как в игре ({{vehicle}} = короткое имя из клиента, по-русски); шрифт панели (Tahoma),
      // в 'mono' нет кириллицы — были квадратики. {{vehicle-short}} — сокращения XVM («Prog65», «Ob.430U»), не берём.
      "nickMinWidth": 112,
      "nickMaxWidth": 124,
      // Large / medium: левые и правые уши — одинаковые extraFields и (в medium) одинаковый nickFormat.
      "nickFormatLeft": "<font alpha='{{alive?{{ready?#FF|#78}}|#38}}'><font size='13' color='{{c:wn8|#C8C4BC}}'>{{vehicle%.15s~..}}</font></font>",
      // Правая панель — тот же порядок полей и тот же формат ника, что слева (Alt).
      "nickFormatRight": "<font alpha='{{alive?{{ready?#FF|#78}}|#38}}'><font size='13' color='{{c:wn8|#C8C4BC}}'>{{vehicle%.15s~..}}</font></font>",
      // WN8 — своя колонка (стандартное поле "vehicle"): ровно под друг другом, у иконки танка.
      "vehicleWidth": 40,
      "vehicleOffsetXLeft": 0,
      "vehicleOffsetXRight": 0,
      "vehicleFormatLeft": "<font alpha='{{alive?{{ready?#FF|#78}}|#38}}'><font face='mono' size='13' color='{{c:wn8}}'>{{wn8%4d|----}}</font></font>",
      "vehicleFormatRight": "<font alpha='{{alive?{{ready?#FF|#78}}|#38}}'><font face='mono' size='13' color='{{c:wn8}}'>{{wn8%4d|----}}</font></font>",
      "extraFieldsLeft": [ ${"def.earsClassTint"}, ${"def.earsClassLabel"} ],
      "extraFieldsRight": [ ${"def.earsClassTint"}, ${"def.earsClassLabel"}, ${"def.earsEnemySpotDot"} ]
    }
  }
}
