/**
 * HP in players panels ON.
 * HP в ушах включено.
 */
{
    // true - enable {{hp*}} macros ability in players panels and minimap. WARNING: performance expensive
    // true - включить возможность {{hp*}} макросов в ушах и на миникарте. ВНИМАНИЕ: может понизить производительность
      "allowHpInPanelsAndMinimap": true,

    // Show enemy HP left in hit log by Alt press
    // Показывать оставшееся HP врагов в хит-логе по нажатию Alt
      "hitLogHpLeftEnabled": false,

    // Alternative panels mode. Possible values: null, "none", "short", "medium", "medium2", "large".
    // Альтернативный режим ушей. Возможные значения: null, "none", "short", "medium", "medium2", "large".
      "panelsAltMode": "none",

    // "none" panels extra fields.
    // Экстра поля "none" ушей.
    // Set of formats for left panel.
    // Набор форматов для левой панели.
      "noneLeftFormats": [
	${ "playersPanel.xc": "def.noneBgLeft" },
	${ "playersPanel.xc": "def.noneSelected" },
	${ "playersPanel.xc": "def.squad" },
	${ "playersPanel.xc": "def.squadNumLeft" },
	${ "playersPanel.xc": "def.noneHpScaleBgDimmerLeft" },
	${ "playersPanel.xc": "def.noneHpScaleBg" },
	${ "playersPanel.xc": "def.noneHpScale" },
	${ "playersPanel.xc": "def.noneHpKnown" },
	${ "playersPanel.xc": "def.noneHpUnknown" },
	${ "playersPanel.xc": "def.noneHpDead" },
	${ "playersPanel.xc": "def.noneFrags" },
	${ "playersPanel.xc": "def.noneIconLeft" }
      ],
    // Set of formats for right panel.
    // Набор форматов для правой панели.
      "noneRightFormats": [
	${ "playersPanel.xc": "def.noneBgRight" },
	${ "playersPanel.xc": "def.squad" },
	${ "playersPanel.xc": "def.squadNumRight" },
	${ "playersPanel.xc": "def.noneHpScaleBgDimmerRight" },
	${ "playersPanel.xc": "def.noneHpScaleBg" },
	${ "playersPanel.xc": "def.noneHpScale" },
	${ "playersPanel.xc": "def.noneHpKnown" },
	${ "playersPanel.xc": "def.noneHpUnknown" },
	${ "playersPanel.xc": "def.noneHpDead" },
	${ "playersPanel.xc": "def.noneFrags" },
	${ "playersPanel.xc": "def.noneIconRight" },
	${ "playersPanel.xc": "def.noneEnemySpottedMarker" }
      ],

    // "short" panels extra fields.
    // Экстра поля "short" ушей.
      "shortHpLeft": ${ "playersPanel.xc": "def.shortHpLeft" },
      "shortHpRight": ${ "playersPanel.xc": "def.shortHpRight" },

    // "medium" and "medium2" panels extra fields.
    // Экстра поля "medium" и "medium2" ушей.
      "mediumHpLeft": ${ "playersPanel.xc": "def.mediumHpLeft" },
      "mediumHpRight": ${ "playersPanel.xc": "def.mediumHpRight" },

    // "large" panels extra fields.
    // Экстра поля "large" ушей.
      "largeHpLeft": ${ "playersPanel.xc": "def.largeHpLeft" },
      "largeHpRight": ${ "playersPanel.xc": "def.largeHpRight" }
}