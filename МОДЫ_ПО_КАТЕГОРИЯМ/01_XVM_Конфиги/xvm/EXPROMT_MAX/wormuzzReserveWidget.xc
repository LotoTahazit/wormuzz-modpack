/**
 * Кнопка «Резерв» над каруселью: показать только танки в резерве / вернуться к основным.
 * Появляется, только если стоит мод wormuzz.reserve_filter и в резерве есть хотя бы один танк.
 */
{
  "wormuzzReserve": {
    "enabled": true,
    "layer": "top",
    "type": "extrafield",
    "formats": [
      {
        "updateEvent": "PY(ON_WORMUZZ_RESERVE)",
        "x": "{{py:wormuzz_reserve.x}}",
        "y": "{{py:wormuzz_reserve.y}}",
        "width": "{{py:wormuzz_reserve.w}}",
        "height": 26,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "align": "center",
        "valign": "center",
        "alpha": "{{py:wormuzz_reserve.alpha}}",
        "bgColor": "0x000000",
        "borderColor": "0x666666",
        "mouseEnabled": true,
        "selectable": false,
        "shadow": { "alpha": 90, "color": "0x000000", "angle": 45, "distance": 1, "size": 4, "strength": 200 },
        "format": "{{py:wormuzz_reserve.text}}",
        "mouseEvents": {
          "click": "wormuzz_reserve_click"
        }
      }
    ]
  }
}
