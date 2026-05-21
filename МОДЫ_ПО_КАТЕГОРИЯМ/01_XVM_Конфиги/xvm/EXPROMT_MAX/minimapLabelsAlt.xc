/**
 * Minimap labels (alternative mode).
 * Только живые враги: точка ● цветом по статусу засвета ({{c:spotted}}). Союзники — поле не создаётся (flags).
 * Без width/height/bgColor/borderColor/shape.
 */
{
  "labelsAlt": {
    "enabled": true,
    "formats": [
      {
        "enabled": true,
        "flags": [ "enemy", "alive" ],
        "x": 0,
        "y": 0,
        "alpha": 100,
        "align": "center",
        "valign": "center",
        "antiAliasType": "advanced",
        "format": "<font face='$FieldFont' size='14' color='{{c:spotted|#888888}}'>●</font>"
      }
    ]
  }
}
