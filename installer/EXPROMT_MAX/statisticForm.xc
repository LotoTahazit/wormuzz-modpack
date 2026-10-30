/**
 * Parameters of the Battle Statistics form.
 * Параметры окна статистики по клавише Tab.
 */
{
  "statisticForm": {
    // true - Enable display of "chance to win"
    // true - включить отображение шансов на победу
    "showChances": true,
    // true - Show "chance to win" only for live tanks.
    // true - Показывать шансы только для живых танков.
    "showChancesLive": true,
    // true - Enable display of battle tier.
    // true - включить отображение уровня боя.
    "showBattleTier": true,
    // true - Disable Platoon icons.
    // true - убрать отображение иконки взвода.
    "removeSquadIcon": false,
    // Display options for Team/Clan logos (see battleLoading.xc).
    // Параметры отображения иконки игрока/клана.
    "clanIcon": {
      // false - Disable Team/Clan logos in Battle Loading Screen.
      // false - не отображать иконки игрока/клана в окне загрузки боя.
      "show": true,
      // Position on the X axis, relative to the vehicle icon.
      // Положение по оси X оносительно иконки танка.
      "x": 80,
      // Position on the Y axis, relative to the vehicle icon.
      // Положение по оси Y оносительно иконки танка.
      "y": 6,
      // Position on the X axis for right side (positive values run to the *inside* of the table).
      // Положение по оси X для правых ушей (положительные значения поместят иконку *внутрь* панели).
      "xr": 80,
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
    // Display format for the left panel (macros allowed, see readme-en.txt).
    // Формат отображения для левой панели (допускаются макроподстановки, см. readme-ru.txt).
    "formatLeftNick": "<img src='xvm://res/icons/xvm/xvm-user-{{xvm-user|none}}.png'> <font size='{{xvm-stat?13|0}}' alpha='{{alive?{{ready?#FF|#78}}|#36}}'><font face='Tahoma' color='{{c:winrate}}'>{{winrate%d~%|--%}}</font>|<font face='Tahoma' color='{{c:kb}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font>|<font face='Tahoma' color='{{c:r}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font> | <font color='{{c:r}}' size='13'>{{name=demon2597?<font face='Tahoma' size='15'>•</font>|{{name=EXPROMT_MAX?<font face='Tahoma' size='17'>!</font>|{{name%.9s~..}}}}}} </font><font color='{{xvm-stat?#FFFFFF|#FFAA55}}' size='15'>{{clannb}}</font></font>",
    // Display format for the right panel (macros allowed, see readme-en.txt).
    // Формат отображения для правой панели (допускаются макроподстановки, см. readme-ru.txt).
    "formatRightNick": "<font size='{{xvm-stat?13|0}}' alpha='{{alive?{{ready?#FF|#78}}|#36}}'><font color='{{xvm-stat?#FFFFFF|#FFAA55}}' size='15'>{{clannb}}</font><font color='{{c:r}}' size='13'> {{name=demon2597?<font face='Tahoma' size='15'>•</font>|{{name=EXPROMT_MAX?<font face='Tahoma' size='17'>!</font>|{{name%.9s~..}}}}}}</font> | <font face='Tahoma' color='{{c:r}}'>{{r_size=2?{{r%s|--}}|{{r>=10000?XXXX|{{r%4d|----}}}}}}</font>|<font face='Tahoma' color='{{c:kb}}'>{{kb>=99.5?XXk|{{kb%2d~k|--k}}}}</font>|<font face='Tahoma' color='{{c:winrate}}'>{{winrate%d~%|--%}}</font></font> <img src='xvm://res/icons/xvm/xvm-user-{{xvm-user|none}}.png'>",
    // Display format for the left panel (macros allowed, see readme-en.txt).
    // Формат отображения для левой панели (допускаются макроподстановки, см. readme-ru.txt).
    "formatLeftVehicle": "<font size='{{xvm-stat?13|0}}' alpha='{{alive?{{ready?#FF|#78}}|#36}}'><font face='Tahoma' color='{{c:avglvl}}'>{{avglvl%d|-}}</font> | <font face='Tahoma' color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font> | <font face='Tahoma' color='{{c:xte}}'>{{xte%s|--}}</font> | <font size='{{xvm-stat?0|13}}' face='Tahoma'>{{vehicle}} </font><font face='Tahoma' size='12' color='{{c:vtype}}'>{{vtype-l}}</font></font>",
    // Display format for the right panel (macros allowed, see readme-en.txt).
    // Формат отображения для правой панели (допускаются макроподстановки, см. readme-ru.txt).
    "formatRightVehicle": "<font size='{{xvm-stat?13|0}}' alpha='{{alive?{{ready?#FF|#78}}|#36}}'><font face='Tahoma' size='12' color='{{c:vtype}}'>{{vtype-l}}</font><font size='{{xvm-stat?0|13}}' face='Tahoma'> {{vehicle}}</font> | <font face='Tahoma' color='{{c:xte}}'>{{xte%s|--}}</font> | <font face='Tahoma' color='{{c:t-battles}}'>{{t-hb>=99.5?XXh|{{t-hb%2d~h|--h}}}}</font> | <font face='Tahoma' color='{{c:avglvl}}'>{{avglvl%d|-}}</font></font>"
  }
}
