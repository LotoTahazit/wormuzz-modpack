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
      "hitLogHpLeftEnabled": true,

    // Режим ушей "medium" (width 185; ряд 24; полоска 150x3)
      "mediumWidth": 185,
      "mediumRowHeight": 24,
      "mediumRowGap": 3,
      "mediumNameX": 30,
      "mediumHp": ${ "playersPanel.xc": "def.mediumHp" },
      "mediumHpScaleBg": ${ "playersPanel.xc": "def.mediumHpScaleBg" },
      "mediumHpScale": ${ "playersPanel.xc": "def.mediumHpScale" },

    // Режим ушей "medium2"
      "medium2HpScaleBg": ${ "playersPanel.xc": "def.medium2HpScaleBg" },
      "medium2HpScale": ${ "playersPanel.xc": "def.medium2HpScale" },

    // Режим ушей "short"
      "shortHpScaleBg": ${ "playersPanel.xc": "def.shortHpScaleBg" },
      "shortHpScale": ${ "playersPanel.xc": "def.shortHpScale" }
}