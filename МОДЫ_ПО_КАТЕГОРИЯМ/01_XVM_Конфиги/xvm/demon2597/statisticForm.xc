/**
 * Parameters of the Battle Statistics form.
 * Параметры окна статистики по клавише Tab.
 */
{
  "statisticForm": {
    // true - Enable display of battle tier.
    // true - включить отображение уровня боя.
    "showBattleTier": true,
    // true - Disable Platoon icons.
    // true - убрать отображение иконки взвода.
    "removeSquadIcon": false,
    // Display options for Team/Clan logos.
    // Параметры отображения иконки игрока/клана.
    "clanIcon": {
      // false - Disable Team/Clan logos.
      // false - не отображать иконки игрока/клана.
      "show": false,
      // Position on the X axis, relative to the vehicle icon.
      // Положение по оси X оносительно иконки танка.
      "x": 0,
      // Position on the Y axis, relative to the vehicle icon.
      // Положение по оси Y оносительно иконки танка.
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
    // Display format for the left panel (macros allowed, see macros.txt).
    // Формат отображения для левой панели (допускаются макроподстановки, см. macros.txt).
    "formatLeftNick": "<font face='XVMSymbol' size='12' color='{{xvm-user}}'>{{xvm-user?&#x71;|   }}</font> <font face='$FieldFont' color='#F2F2F2' alpha='{{alive?{{ready?#FF|#80}}|#80}}'><font size='13' color='{{player?#FFCC66|{{squad?#FF914C|{{tk?#00EAFF}}}}}}'>{{name=demon2597?<font face='XVMSymbol' size='15'>&#x74;</font>|{{name=EXPROMT_MAX?<font face='EMFont' size='17'>!</font>|{{name%.13s~..}}}}}} </font><font size='12' color='{{topclan?#FFCC66|#E5D39A}}'>{{clannb}}</font></font>",
    // Display format for the right panel (macros allowed, see macros.txt).
    // Формат отображения для правой панели (допускаются макроподстановки, см. macros.txt).
    "formatRightNick": "<font face='$FieldFont' color='#F2F2F2' alpha='{{alive?{{ready?#FF|#80}}|#80}}'><font size='12' color='{{topclan?#FFCC66|#E5D39A}}'>{{clannb}}</font><font size='13'> {{name=demon2597?<font face='XVMSymbol' size='15'>&#x74;</font>|{{name=EXPROMT_MAX?<font face='EMFont' size='17'>!</font>|{{name%.13s~..}}}}}}</font></font> <font face='XVMSymbol' size='12' color='{{xvm-user}}'>{{xvm-user?&#x71;|   <font size='0'>.</font>}}</font>",
    // Display format for the left panel (macros allowed, see macros.txt).
    // Формат отображения для левой панели (допускаются макроподстановки, см. macros.txt).
    "formatLeftVehicle": "<font size='{{xvm-stat?13|0}}' color='#F2F2F2' alpha='{{alive?#FF|#80}}'><font face='ZurichCondMono' color='{{c:winrate}}'>{{winrate%2d~%|--%}}</font>   <font face='ZurichCondMono' color='{{c:kb}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font>   <font face='ZurichCondMono' color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font>   <font face='ZurichCondMono' color='{{c:r}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font>   <font face='ZurichCondMono' color='{{c:xte}}'>{{xte%s|--}}</font>  <font face='XVMSymbol' size='20' color='{{player?#FFCC66|{{squad?#FF914C|{{tk?#00EAFF}}}}}}' alpha='{{alive?#E0|#70}}'>{{vtype}}</font></font>",
    // Display format for the right panel (macros allowed, see macros.txt).
    // Формат отображения для правой панели (допускаются макроподстановки, см. macros.txt).
    "formatRightVehicle": "<font size='{{xvm-stat?13|0}}' color='#F2F2F2' alpha='{{alive?#FF|#80}}'><font face='XVMSymbol' size='20' alpha='{{alive?#E0|#70}}'>{{vtype}}</font>  <font face='ZurichCondMono' color='{{c:xte}}'>{{xte%s|--}}</font>   <font face='ZurichCondMono' color='{{c:r}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font>   <font face='ZurichCondMono' color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font>   <font face='ZurichCondMono' color='{{c:kb}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font>   <font face='ZurichCondMono' color='{{c:winrate}}'>{{winrate%2d~%|--%}}</font></font>"
  }
}