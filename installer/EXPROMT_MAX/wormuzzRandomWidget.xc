/**
 * F10 — PNG-кнопка; рулетка по центру кнопки (поле 200px, XVM не центрирует в 400).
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
        "width": 136,
        "height": 132,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "align": "center",
        "valign": "top",
        "alpha": "{{py:wormuzz_random.btn_alpha}}",
        "src": "cfg://EXPROMT_MAX/img/wormuzz_random_btn.png"
      },
      {
        "enabled": true,
        "updateEvent": "PY(ON_WORMUZZ_ROULETTE)",
        "x": "{{py:wormuzz_random.label_x}}",
        "y": "{{py:wormuzz_random.label_y}}",
        "width": "{{py:wormuzz_random.label_w}}",
        "height": 32,
        "screenHAlign": "left",
        "screenVAlign": "top",
        "align": "center",
        "valign": "bottom",
        "textFormat": { "align": "center", "valign": "bottom" },
        "selectable": false,
        "format": "{{py:wormuzz_random.roulette_label}}"
      },
      {
        "updateEvent": "PY(ON_WORMUZZ_ROULETTE)",
        "x": "{{py:wormuzz_random.btn_x}}",
        "y": "{{py:wormuzz_random.btn_y}}",
        "width": 136,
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
