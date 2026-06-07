/**
 * Parameters for tank carousel.
 * Параметры карусели танков.
 * XVM 12+: extraFields только в normal/small (carouselNormal.xc / carouselSmall.xc).
 */
{
  "carousel": {
    "enabled": true,
    "cellType": "default",
    "normal": ${"carouselNormal.xc":"normal"},
    "small": ${"carouselSmall.xc":"small"},
    "rows": 3,
    "backgroundAlpha": 100,
    "slotBackgroundAlpha": 100,
    "slotBorderAlpha": 100,
    "slotSelectedBorderAlpha": 100,
    "edgeFadeAlpha": 100,
    "scrollingSpeed": 1,
    "hideBuyTank": false,
    "hideBuySlot": false,
    "hideRestoreTank": false,
    "showTotalSlots": false,
    "showUsedSlots": true,
    "enableLockBackground": true,
    "filters": {
      "params":   { "enabled": true },
      "bonus":    { "enabled": true },
      "favorite": { "enabled": true },
      "elite":    { "enabled": true },
      "premium":  { "enabled": true },
      "wormuzz_random": { "enabled": false }
    },
    "filtersPadding": {
      "horizontal": 11,
      "vertical": 13
    },
    "nations_order": ["ussr", "germany", "usa", "france", "uk", "china", "japan"],
    "types_order": ["lightTank", "mediumTank", "heavyTank", "AT-SPG", "SPG"],
    "sorting_criteria": ["type", "nation", "level"],
    "suppressCarouselTooltips": false
  }
}
