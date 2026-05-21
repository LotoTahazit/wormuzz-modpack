/**
 * Parameters of the Players Panels ("ears").
 * Параметры панелей игроков ("ушей").
 */
{
"def": {
    // Text fields shadow definition.
    // Шаблон тени текстовых полей.
    "textFieldShadow": { "color": "0x000000", "alpha": 0.75, "blur": 2, "strength": 1, "distance": 0, "angle": 0 },

    // Squad icon definition.
    // Шаблон иконки взвода.
    "squad": { "alpha": "{{alive?100|50}}", "src": "cfg://demon2597/img/{{squad?own_}}{{squad-num?squad}}.png" },
    "squadNumLeft": { "x": 12, "align": "center", "alpha": "{{alive?100|50}}",
			"format": "<font face='$FieldFont' size='13' color='#FFFFFF'>{{squad-num}}</font>",
			"shadow": {}
		},
    "squadNumRight": { "x": 13, "align": "center", "alpha": "{{alive?100|50}}",
			"format": "<font face='$FieldFont' size='13' color='#FFFFFF'>{{squad-num}}</font>",
			"shadow": {}
		},
    // Enemy spotted status marker definition (except "none" panels").
    // Шаблон маркера статуса засвета противника (кроме "none" ушей").
    "enemySpottedMarker": { "x": -6, "y": 2, "w": 5, "h": 22, "bgColor": "{{c:spotted}}", "borderColor": "0x000000", "alpha": "{{a:spotted}}", "bindToIcon": true },

    // "none" panels text fields definition.
    // Шаблон текстовых полей "none" ушей.
    "noneEnemySpottedMarker": { "x": 230, "y": 2, "w": 5, "h": 22, "bgColor": "{{c:spotted}}", "borderColor": "0x000000", "alpha": "{{a:spotted}}" },
    "noneBgLeft": { "w": 190, "alpha": 40, "src": "{{alive?cfg://demon2597/img/noneBgAliveLeft.png|cfg://demon2597/img/noneBgDeadLeft.png}}" },
    "noneBgRight": { "w": 190, "alpha": 40, "src": "{{alive?cfg://demon2597/img/noneBgAliveRight.png|cfg://demon2597/img/noneBgDeadRight.png}}" },
    "noneSelected": { "w": 190, "src": "cfg://demon2597/img/{{selected}}.png" },
    "noneHpScaleBgDimmerLeft": { "x": 26, "y": 20, "w": 100, "h": 3, "bgColor": "0x000000", "alpha": "{{alive?{{hp?20|0}}|0}}" },
    "noneHpScaleBgDimmerRight": { "x": 26, "y": 20, "w": 100, "h": 3, "bgColor": "0x000000", "alpha": "{{alive?{{hp?10|0}}|0}}" },
    "noneHpScaleBg": { "x": 25, "y": 19, "w": 102, "h": 5, "bgColor": "{{player?{{alive?#FFCC66|#BF891D}}|{{c:system}}}}", "alpha": "{{alive?{{hp?30|0}}|30}}", "borderColor": "0x000000" },
    "noneHpScale": { "x": 26, "y": 20, "w": "{{hp-ratio:100}}", "h": 3, "bgColor": "{{player?#FFCC66|{{c:system}}}}", "alpha": "{{hp?70|0}}" },
    "noneHpKnown": { "x": 76, "y": 2, "align": "center", "alpha": "{{alive?{{hp?100|0}}|0}}",
			"format": "<font face='$FieldFont' size='13' color='{{c:hp-ratio}}' alpha='{{ready?#FF|#80}}'><font face='ZurichCondMono'>{{hp%4d}}</font> <font face='ZurichCondMono'>({{hp-ratio%3d}}</font>% / <font face='ZurichCondMono'>{{hp-max%4d}})</font></font>",
			"shadow": {}
		},
    "noneHpUnknown": { "x": 76, "y": -14, "valign": "center", "align": "center", "alpha": "{{alive?{{hp?0|100}}|0}}",
			"format": "<font face='XVMSymbol' size='24' color='#9284C3' alpha='{{ready?#FF|#80}}'>{{l10n:No data}}</font>",
			"shadow": {}
		},
    "noneHpDead": { "x": 76, "y": -1, "align": "center", "alpha": "{{alive?0|100}}",
			"format": "<font face='XVMSymbol' size='24' color='#FFFFFF' alpha='#80'>&#x2B;</font>",
			"shadow": {}
		},
    "noneFrags": { "x": 139, "$ref": { "path": "def.largeFrags" } },
	"noneIconLeft": { "x": "{{xvm-stat?171|151}}", "y": 1, "alpha": "{{tk?100|{{alive?100|50}}}}", "highlight": "{{tk?true|false}}", "src": "img://gui/maps/icons/vehicle/contour/{{vehiclename}}.png" },
	"noneIconRight": { "x": "{{xvm-stat?171|151}}", "y": 1, "alpha": "{{alive?100|50}}", "src": "img://gui/maps/icons/vehicle/contour/{{vehiclename|unknown}}.png" },

    // "short" panels text fields definition.
    // Шаблон текстовых полей "short" ушей.
    "shortHpLeft": { "x": 23, "w": "{{xvm-stat?35|18}}", "$ref": { "path": "def.largeHpLeft" } },
    "shortHpRight": { "x": 23, "w": "{{xvm-stat?35|18}}", "$ref": { "path": "def.largeHpRight" } },
    "shortFrags": { "x": 30, "$ref": { "path": "def.largeFrags" } },
    "shortRatingLeft": { "x": 40, "$ref": { "path": "def.largeRatingLeft" } },
    "shortRatingRight": { "x": 40, "$ref": { "path": "def.largeRatingRight" } },

    // "medium" panels text fields definition.
    // Шаблон текстовых полей "medium" ушей.
    "mediumHpLeft": { "x": "{{xvm-stat?46|23}}", "$ref": { "path": "def.largeHpLeft" } },
    "mediumHpRight": { "x": "{{xvm-stat?46|23}}", "$ref": { "path": "def.largeHpRight" } },
    "mediumBattles": { "x": 23, "y": 2, "alpha": "{{xvm-stat?100|0}}",
			"format": "<font face='ZurichCondMono' size='13' alpha='{{alive?#FF|#80}}'><font color='{{c:kb|#FFFFFF}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font></font>",
			"shadow": {}
		},
    "mediumNameLeft": { "x": "{{xvm-stat?46|23}}", "$ref": { "path": "def.largeNameLeft" } },
    "mediumNameRight": { "x": "{{xvm-stat?46|23}}", "$ref": { "path": "def.largeNameRight" } },
    "mediumFrags": { "x": "{{xvm-stat?185|162}}", "$ref": { "path": "def.largeFrags" } },
    "mediumRating": { "x": 195, "y": 2, "alpha": "{{xvm-stat?100|0}}",
			"format": "<font face='ZurichCondMono' size='13' alpha='{{alive?#FF|#80}}'><font color='{{c:r|#FFFFFF}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font></font>",
			"shadow": {}
		},

    // "medium2" panels text fields definition.
    // Шаблон текстовых полей "medium2" ушей.
    "medium2Battles": { "x": 23, "y": 2, "alpha": "{{xvm-stat?100|0}}",
			"format": "<font face='ZurichCondMono' size='13' alpha='{{alive?#FF|#80}}'><font color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font></font>",
			"shadow": {}
		},
    "medium2Rating": { "x": 195, "y": 2, "alpha": "{{xvm-stat?100|0}}",
			"format": "<font face='ZurichCondMono' size='13' alpha='{{alive?#FF|#80}}'><font color='{{c:xte}}'>{{xte%s|--}}</font></font>",
			"shadow": {}
		},

    // "large" and "medium" panels text fields definition.
    // Шаблон текстовых полей "large" и "medium" ушей.
    "largeHpLeft": { "x": "{{xvm-stat?71|23}}", "y": 1, "alpha": "{{alive?40|0}}", "src": "cfg://demon2597/img/{{c:hp-ratio}}_left.png" },
    "largeHpRight": { "x": "{{xvm-stat?71|23}}", "y": 1, "alpha": "{{alive?40|0}}", "src": "cfg://demon2597/img/{{c:hp-ratio}}_right.png" },
    "largeBattlesLeft": { "x": 23, "y": 2, "alpha": "{{xvm-stat?100|0}}",
			"format": "<font face='ZurichCondMono' size='13' alpha='{{alive?#FF|#80}}'><font color='{{c:kb|#FFFFFF}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font> <font color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font></font>",
			"shadow": {}
		},
    "largeBattlesRight": { "x": 23, "y": 2, "alpha": "{{xvm-stat?100|0}}",
			"format": "<font face='ZurichCondMono' size='13' alpha='{{alive?#FF|#80}}'><font color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font> <font color='{{c:kb|#FFFFFF}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font></font>",
			"shadow": {}
		},
    "largeNameLeft": { "x": "{{xvm-stat?71|23}}", "y": 2,
			"format": "<font face='$FieldFont' color='#FFFFFF' alpha='{{alive?{{ready?#FF|#80}}|#80}}'><font size='13' color='{{player?#FFCC66|{{squad?#FF914C|{{tk?#00EAFF}}}}}}'>{{name=demon2597?<font face='XVMSymbol' size='15'>&#x74;</font>|{{name=EXPROMT_MAX?<font face='EMFont' size='17'>!</font>|{{name%.13s~..}}}}}} </font><font size='12' color='{{topclan?#FFCC66|#E5D39A}}'>{{clannb}}</font></font>",
			"shadow": {}
		},
    "largeNameRight": { "x": "{{xvm-stat?71|23}}", "y": 2,
			"format": "<font face='$FieldFont' color='#FFFFFF' alpha='{{alive?{{ready?#FF|#80}}|#80}}'><font size='12' color='{{topclan?#FFCC66|#E5D39A}}'>{{clannb}}</font><font size='13'> {{name=demon2597?<font face='XVMSymbol' size='15'>&#x74;</font>|{{name=EXPROMT_MAX?<font face='EMFont' size='17'>!</font>|{{name%.13s~..}}}}}}</font></font>",
			"shadow": {}
		},
    "largeFrags": { "x": "{{xvm-stat?210|162}}", "align": "center", "y": 2,
			"format": "<font face='ZurichCondMono' size='13' color='#FFFFFF' alpha='{{alive?#FF|#80}}'>{{frags}}</font>",
			"shadow": {}
		},
    "largeRatingLeft": { "x": 220, "y": 2, "alpha": "{{xvm-stat?100|0}}",
			"format": "<font face='ZurichCondMono' size='13' alpha='{{alive?#FF|#80}}'><font color='{{c:r|#FFFFFF}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font><font face='$FieldFont'>   </font><font color='{{c:xte}}'>{{xte%s|--}}</font></font>",
			"shadow": {}
		},
    "largeRatingRight": { "x": 220, "y": 2, "alpha": "{{xvm-stat?100|0}}",
			"format": "<font face='ZurichCondMono' size='13' alpha='{{alive?#FF|#80}}'><font color='{{c:xte}}'>{{xte%s|--}}</font><font face='$FieldFont'>   </font><font color='{{c:r|#FFFFFF}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font></font>",
			"shadow": {}
		}
  },

  "playersPanel": {
    // Opacity percentage of the panels. 0 - transparent, 100 - opaque.
    // Прозрачность в процентах ушей. 0 - прозрачные, 100 - не прозрачные.
    "alpha": 40,
    // Opacity percentage of icons in the panels. 0 - transparent ... 100 - opaque.
    // Прозрачность в процентах иконок в ушах. 0 - прозрачные, 100 - не прозрачные.
    "iconAlpha": 100,
    // true - Disable Platoon icons.
    // true - убрать отображение иконки взвода.
    "removeSquadIcon": true,
    // true - disable background of the selected player.
    // true - убрать подложку выбранного игрока.
    "removeSelectedBackground": false,
    // true - Remove the Players Panel mode switcher (buttons for changing size).
    // true - убрать переключатель режимов ушей мышкой.
    "removePanelsModeSwitcher": false,
    // Start panels mode. Possible values: "none", "short", "medium", "medium2", "large".
    // Начальный режим ушей. Возможные значения: "none", "short", "medium", "medium2", "large".
    "startMode": "large",
    // Alternative panels mode. Possible values: null, "none", "short", "medium", "medium2", "large".
    // Альтернативный режим ушей. Возможные значения: null, "none", "short", "medium", "medium2", "large".
    "altMode": ${ "_hpInPanels.xc": "panelsAltMode" },
    // Display options for Team/Clan logos.
    // Параметры отображения иконки игрока/клана.
    "clanIcon": {
      // false - Disable Team/Clan logos.
      // false - не отображать иконки игрока/клана.
      "show": false,
      // Position on the X axis, relative to the vehicle icon.
      // Положение по оси X относительно иконки танка.
      "x": 0,
      // Position on the Y axis, relative to the vehicle icon.
      // Положение по оси Y относительно иконки танка.
      "y": 6,
      // Position on the X axis for right side (positive values run to the *inside* of the table).
      // Положение по оси X для правых ушей (положительные значения поместят иконку *внутрь* панели).
      "xr": 0,
      // Position on the Y axis for right side.
      // Положение по оси Y для правых ушей.
      "yr": 6,
      // Width of the Team/Clan logo.
      // Ширина иконки игрока/клана.
      "w": 16,
      // Height of the Team/Clan logo.
      // Высота иконки игрока/клана.
      "h": 16,
      // Transparency of the Team/Clan logo.
      // Прозрачность иконки игрока/клана.
      "alpha": 90
    },
    // Options for the "none" panels - empty panels.
    // Режим ушей "none" - пустые уши.
    "none": {
      // false - disable (отключить)
      "enabled": true,
      // Layout ("vertical" or "horizontal")
      // Размещение ("vertical" - вертикально, или "horizontal" - горизонтально)
      "layout": "vertical", 
      // Extra fields.
      // Дополнительные поля.
      "extraFields": {
        "leftPanel": {
          "x": 0, // from left side of screen
          "y": 65,
          "width": 350,
          "height": 25,
          // Set of formats for left panel
          // Набор форматов для левой панели
          // example:
          // "format": [
          //   // simple format (just a text)
          //   "{{nick}}",
          //   "<img src='xvm://res/img/panel-bg-l-{{alive|dead}}.png' width='318' height='28'>",
          //   // extended format
          //   { "x": 20, "y": 10, "borderColor": "0xFFFFFF", "format": "{{nick}}" },
          //   { "x": 200, "src": "xvm://res/contour/{{vehiclename}}.png" }
          //   Из клиента в AS2 (бой):
          //   { "x": 200, "src": "img://../gui/maps/icons/vehicle/{{vehiclename}}.png" }
          //   Из клиента в AS3 (ангар):
          //   { "x": 200, "src": "img://gui/maps/icons/vehicle/{{vehiclename}}.png" }
          // ]
          //
          // types of formats available for extended format:
          //   - MovieClip (for loading image)
          //   - TextField (for writing text and creating rectangles)
          // if "src" field is present, MovieClip format will be used
          // if "src" field is absent, TextField format will be used
          //
          // fields available for extended format:
          //   "src" - resource path ("xvm://res/contour/{{vehiclename}}.png")
          //   "format" - text format (macros allowed)
          //
          // fields available for both MovieClip and TextField formats:
          //   "enabled" - enable/disable field creation (global macros allowed)
          //   "x" - x position (macros allowed)
          //   "y" - y position (macros allowed)
          //   "w" - width (macros allowed)
          //   "h" - height (macros allowed)
          //   "bindToIcon" - if enabled, x position is binded to vehicle icon (default false)
          //   "alpha" - transparency in percents (0..100) (macros allowed)
          //   "rotation" - rotation in degrees (0..360) (macros allowed)
          //   "align" - horizontal alignment ("left", "center", "right")
          //      for left panel default value is "left"
          //      for right panel default value is "right"
          //   "scaleX", "scaleY" - scaling (use negative values for mirroring)
          //   Зеркалирование надо: scaleX = -1
          //
          // fields available for TextField format only:
          //   "valign" - vertical alignment ("top", "center", "bottom")
          //      default value is "top"
          //   "borderColor" - if set, draw border with specified color (macros allowed)
          //   "bgColor" - if set, draw background with specified color (macros allowed)
          //   "antiAliasType" - anti aliasing mode ("advanced" or "normal")
          //   "shadow": {
          //     "distance" (in pixels)
          //     "angle"    (0.0 .. 360.0)
          //     "color"    "0xXXXXXX"
          //     "alpha"    (0.0 .. 1.0)
          //     "blur"     (0.0 .. 255.0)
          //     "strength" (0.0 .. 255.0)
          //    }
          //
          // fields available for MovieClip format only:
          //     "highlight" - highlight icon depending on the player state, default false
          //
          // * all fields are optional
          //
          "formats": ${ "_hpInPanels.xc": "noneLeftFormats" }
        },
        "rightPanel": {
          "x": 0, // from right side of screen
          "y": 65,
          "width": 350,
          "height": 25,
          // Set of formats for right panel (extended format supported, see above)
          // Набор форматов для правой панели (поддерживается расширенный формат, см. выше)
          "formats": ${ "_hpInPanels.xc": "noneRightFormats" }
        }
      }
    },
    // Options for the "short" panels - panels with frags and vehicle icon.
    // Режим ушей "short" - короткие уши (фраги и иконка танка).
    "short": {
      // false - disable (отключить)
      "enabled": true,
      // Width of the column, 0-250. Default is 0.
      // Ширина поля, 0-250. По умолчанию: 0.
      "width": "{{xvm-stat?{{r_size=2?55|67}}|16}}",
      // Display format for frags (macros allowed, see macros.txt).
      // Формат отображения фрагов (допускаются макроподстановки, см. macros.txt).
      "fragsFormatLeft": "",
      "fragsFormatRight": "",
      // Extra fields. Each field have size 350x25. Fields are placed one above the other.
      // Дополнительные поля. Каждое поле имеет размер 350x25. Поля располагаются друг над другом.
      // Set of formats for left panel (extended format supported, see above)
      // Набор форматов для левой панели (поддерживается расширенный формат, см. выше)
      "extraFieldsLeft": [
		${ "_hpInPanels.xc": "shortHpLeft" },
		${ "def.squad" },
		${ "def.squadNumLeft" },
		${ "def.shortFrags" },
		${ "def.shortRatingLeft" }
	],
      // Set of formats for right panel (extended format supported, see above)
      // Набор форматов для правой панели (поддерживается расширенный формат, см. выше)
      "extraFieldsRight": [
		${ "_hpInPanels.xc": "shortHpRight" },
		${ "def.squad" },
		${ "def.squadNumRight" },
		${ "def.shortFrags" },
		${ "def.shortRatingRight" },
		${ "def.enemySpottedMarker" }
	]
    },
    // Options for the "medium" panels - the first of the medium panels.
    // Режим ушей "medium" - первые средние уши в игре.
    "medium": {
      // false - disable (отключить)
      "enabled": true,
      // Minimum width of the player's name column, 0-250. Default is 46.
      // Минимальная ширина поля имени игрока, 0-250. По умолчанию: 46.
      "width": "{{xvm-stat?{{r_size=2?192|204}}|152}}",
      // Display format for the left panel (macros allowed, see macros.txt).
      // Формат отображения для левой панели (допускаются макроподстановки, см. macros.txt).
      "formatLeft": "",
      // Display format for the right panel (macros allowed, see macros.txt).
      // Формат отображения для правой панели (допускаются макроподстановки, см. macros.txt).
      "formatRight": "",
      // Display format for frags (macros allowed, see macros.txt).
      // Формат отображения фрагов (допускаются макроподстановки, см. macros.txt).
      "fragsFormatLeft": "",
      "fragsFormatRight": "",
      // Extra fields. Each field have size 350x25. Fields are placed one above the other.
      // Дополнительные поля. Каждое поле имеет размер 350x25. Поля располагаются друг над другом.
      // Set of formats for left panel (extended format supported, see above)
      // Набор форматов для левой панели (поддерживается расширенный формат, см. выше)
      "extraFieldsLeft": [
		${ "_hpInPanels.xc": "mediumHpLeft" },
		${ "def.squad" },
		${ "def.squadNumLeft" },
		${ "def.mediumBattles" },
		${ "def.mediumNameLeft" },
		${ "def.mediumFrags" },
		${ "def.mediumRating" }
	],
      // Set of formats for right panel (extended format supported, see above)
      // Набор форматов для правой панели (поддерживается расширенный формат, см. выше)
      "extraFieldsRight": [
		${ "_hpInPanels.xc": "mediumHpRight" },
		${ "def.squad" },
		${ "def.squadNumRight" },
		${ "def.mediumNameRight" },
		${ "def.mediumBattles" },
		${ "def.mediumFrags" },
		${ "def.mediumRating" },
		${ "def.enemySpottedMarker" }
	]
    },
    // Options for the "medium2" panels - the second of the medium panels.
    // Режим ушей "medium2" - вторые средние уши в игре.
    "medium2": {
      // false - disable (отключить)
      "enabled": true,
      // Maximum width of the vehicle name column, 0-250. Default is 65.
      // Максимальная ширина поля названия танка, 0-250. По умолчанию: 65.
      "width": "{{xvm-stat?183|143}}",
      // Display format for the left panel (macros allowed, see macros.txt).
      // Формат отображения для левой панели (допускаются макроподстановки, см. macros.txt).
      "formatLeft": "",
      // Display format for the right panel (macros allowed, see macros.txt).
      // Формат отображения для правой панели (допускаются макроподстановки, см. macros.txt).
      "formatRight": "",
      // Display format for frags (macros allowed, see macros.txt).
      // Формат отображения фрагов (допускаются макроподстановки, см. macros.txt).
      "fragsFormatLeft": "",
      "fragsFormatRight": "",
      // Extra fields. Each field have size 350x25. Fields are placed one above the other.
      // Дополнительные поля. Каждое поле имеет размер 350x25. Поля располагаются друг над другом.
      // Set of formats for left panel (extended format supported, see above)
      // Набор форматов для левой панели (поддерживается расширенный формат, см. выше)
      "extraFieldsLeft": [
		${ "_hpInPanels.xc": "mediumHpLeft" },
		${ "def.squad" },
		${ "def.squadNumLeft" },
		${ "def.medium2Battles" },
		${ "def.mediumNameLeft" },
		${ "def.mediumFrags" },
		${ "def.medium2Rating" }
	],
      // Set of formats for right panel (extended format supported, see above)
      // Набор форматов для правой панели (поддерживается расширенный формат, см. выше)
      "extraFieldsRight": [
		${ "_hpInPanels.xc": "mediumHpRight" },
		${ "def.squad" },
		${ "def.squadNumRight" },
		${ "def.mediumNameRight" },
		${ "def.medium2Battles" },
		${ "def.mediumFrags" },
		${ "def.medium2Rating" },
		${ "def.enemySpottedMarker" }
	]
    },
    // Options for the "large" panels - the widest panels.
    // Режим ушей "large" - широкие уши в игре.
    "large": {
      // false - disable (отключить)
      "enabled": true,
      // Minimum width of the player's name column, 0-250. Default is 170.
      // Минимальная ширина поля имени игрока, 0-250. По умолчанию: 170.
      "width": "{{xvm-stat?{{r_size=2?227|239}}|140}}",
      // Display format for player nickname (macros allowed, see macros.txt).
      // Формат отображения имени игрока (допускаются макроподстановки, см. macros.txt).
      "nickFormatLeft": "",
      "nickFormatRight": "",
      // Display format for vehicle name (macros allowed, see macros.txt).
      // Формат отображения названия танка (допускаются макроподстановки, см. macros.txt).
      "vehicleFormatLeft": "",
      "vehicleFormatRight": "",
      // Display format for frags (macros allowed, see macros.txt).
      // Формат отображения фрагов (допускаются макроподстановки, см. macros.txt).
      "fragsFormatLeft": "",
      "fragsFormatRight": "",
      // Extra fields. Each field have size 350x25. Fields are placed one above the other.
      // Дополнительные поля. Каждое поле имеет размер 350x25. Поля располагаются друг над другом.
      // Set of formats for left panel (extended format supported, see above)
      // Набор форматов для левой панели (поддерживается расширенный формат, см. выше)
      "extraFieldsLeft": [
		${ "_hpInPanels.xc": "largeHpLeft" },
		${ "def.squad" },
		${ "def.squadNumLeft" },
		${ "def.largeBattlesLeft" },
		${ "def.largeNameLeft" },
		${ "def.largeFrags" },
		${ "def.largeRatingLeft" }
	],
      // Set of formats for right panel (extended format supported, see above)
      // Набор форматов для правой панели (поддерживается расширенный формат, см. выше)
      "extraFieldsRight": [
		${ "_hpInPanels.xc": "largeHpRight" },
		${ "def.squad" },
		${ "def.squadNumRight" },
		${ "def.largeBattlesRight" },
		${ "def.largeNameRight" },
		${ "def.largeFrags" },
		${ "def.largeRatingRight" },
		${ "def.enemySpottedMarker" }
	]
    }
  }
}