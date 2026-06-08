/**
 * F10 — справа над каруселью (эталон 2026-06, wormuZZ). Перетаскивание мышью — py_macro wormuzz_random_hangar.
 */
{
  "wormuzzRandom": {
    "enabled": true,
    "layer": "top",
    "type": "extrafield",
    "formats": [
      {
        "updateEvent": "PY(ON_WORMUZZ_ROULETTE)",
        "x": "{{py:wormuzz_random.btn_x}}",
        "y": "{{py:wormuzz_random.btn_y}}",
        "width": 120,
        "height": 132,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "align": "center",
        "valign": "top",
        "bgColor": "0x1A1408",
        "borderColor": "0xFFD966",
        "alpha": "{{py:wormuzz_random.btn_alpha}}",
        "shadow": { "alpha": 95, "blur": 6, "strength": 4, "color": "0x000000" },
        "format": " "
      },
      {
        "enabled": true,
        "updateEvent": "PY(ON_WORMUZZ_ROULETTE)",
        "x": "{{py:wormuzz_random.label_x}}",
        "y": "{{py:wormuzz_random.label_y}}",
        "width": 400,
        "height": 32,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "align": "center",
        "valign": "bottom",
        "textFormat": { "align": "center", "valign": "bottom" },
        "format": "{{py:wormuzz_random.roulette_label}}"
      },
      {
        "updateEvent": "PY(ON_WORMUZZ_ROULETTE)",
        "x": "{{py:wormuzz_random.btn_x}}",
        "y": "{{py:wormuzz_random.btn_text1_y}}",
        "width": 120,
        "height": 32,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "align": "center",
        "valign": "top",
        "textFormat": { "align": "center", "valign": "top" },
        "format": "<textformat align='center' leading='0' indent='0' leftmargin='0' rightmargin='0' width='120'><font face='Tahoma' size='22' color='{{py:wormuzz_random.text_color}}'><b>F10</b></font></textformat>"
      },
      {
        "updateEvent": "PY(ON_WORMUZZ_ROULETTE)",
        "x": "{{py:wormuzz_random.btn_x}}",
        "y": "{{py:wormuzz_random.btn_line2_y}}",
        "width": 120,
        "height": 18,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "align": "center",
        "valign": "top",
        "textFormat": { "align": "center", "valign": "top" },
        "format": "<textformat align='center' indent='0' leftmargin='2' rightmargin='2' width='116'><font face='Tahoma' size='12' color='{{py:wormuzz_random.text_color}}'><b>Случайный</b></font></textformat>"
      },
      {
        "updateEvent": "PY(ON_WORMUZZ_ROULETTE)",
        "x": "{{py:wormuzz_random.btn_x}}",
        "y": "{{py:wormuzz_random.btn_line3_y}}",
        "width": 120,
        "height": 22,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "align": "center",
        "valign": "top",
        "textFormat": { "align": "center", "valign": "top" },
        "format": "<textformat align='center' indent='0' leftmargin='2' rightmargin='2' width='116'><font face='Tahoma' size='16' color='{{py:wormuzz_random.text_color}}'><b>танк</b></font></textformat>"
      },
      {
        "updateEvent": "PY(ON_WORMUZZ_ROULETTE)",
        "x": "{{py:wormuzz_random.btn_x}}",
        "y": "{{py:wormuzz_random.btn_y}}",
        "width": 120,
        "height": 132,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "mouseEnabled": true,
        "selectable": false,
        "format": " ",
        "mouseEvents": {
          "click": "wormuzz_random_click",
          "mouseDown": "wormuzz_random_down",
          "mouseUp": "wormuzz_random_up",
          "mouseMove": "wormuzz_random_move"
        }
      }
    ]
  }
}
