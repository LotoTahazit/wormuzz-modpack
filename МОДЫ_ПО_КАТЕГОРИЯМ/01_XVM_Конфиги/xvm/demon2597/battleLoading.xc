/**
 * Parameters of the Battle Loading screen.
 * Параметры экрана загрузки боя.
 */
{
  "battleLoading": {
    // Format of clock on the Battle Loading Screen.
    // Формат часов на экране загрузки боя.
    // http://php.net/date
    "clockFormat": "H:i:s",
    // true - Enable display of battle tier.
    // true - включить отображение уровня боя.
    "showBattleTier": true,
    // true - Disable Platoon icons. This blank space can house, for example, clan logos.
    // true - убрать отображение иконки взвода. На пустое поле можно вывести, например, иконку клана.
    "removeSquadIcon": false,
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
    // false - disable highlight of icons during battle start depends on ready state.
    // false - отключить затемнение иконки не загрузившегося игрока.
    "darkenNotReadyIcon": false,
    // Display format for the left panel (macros allowed, see macros.txt).
    // Формат отображения для левой панели (допускаются макроподстановки, см. macros.txt).
    "formatLeftNick": ${ "statisticForm.xc": "statisticForm.formatLeftNick" },
    // Display format for the right panel (macros allowed, see macros.txt).
    // Формат отображения для правой панели (допускаются макроподстановки, см. macros.txt).
    "formatRightNick": ${ "statisticForm.xc": "statisticForm.formatRightNick" },
    // Display format for the left panel (macros allowed, see macros.txt).
    // Формат отображения для левой панели (допускаются макроподстановки, см. macros.txt).
    "formatLeftVehicle": "<font size='{{xvm-stat?13|0}}' color='#F2F2F2' alpha='{{alive?#FF|#80}}'><font face='ZurichCondMono' color='{{c:winrate}}'>{{winrate%2d~%|--%}}</font>   <font face='ZurichCondMono' color='{{c:kb}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font>   <font face='ZurichCondMono' color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font>   <font face='ZurichCondMono' color='{{c:r}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font>   <font face='ZurichCondMono' color='{{c:xte}}'>{{xte%s|--}}</font>  <font face='XVMSymbol' size='21' color='{{player?#FFCC66|{{squad?#FF914C|{{tk?#00EAFF}}}}}}' alpha='{{alive?#E0|#70}}'>{{vtype}}</font></font>",
    // Display format for the right panel (macros allowed, see macros.txt).
    // Формат отображения для правой панели (допускаются макроподстановки, см. macros.txt).
    "formatRightVehicle": "<font size='{{xvm-stat?13|0}}' color='#F2F2F2' alpha='{{alive?#FF|#80}}'><font face='XVMSymbol' size='21' alpha='{{alive?#E0|#70}}'>{{vtype}}</font>  <font face='ZurichCondMono' color='{{c:xte}}'>{{xte%s|--}}</font>   <font face='ZurichCondMono' color='{{c:r}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font>   <font face='ZurichCondMono' color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font>   <font face='ZurichCondMono' color='{{c:kb}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font>   <font face='ZurichCondMono' color='{{c:winrate}}'>{{winrate%2d~%|--%}}</font></font>"
  }
}