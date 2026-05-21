/**
 * Hit log (my hits calculator).
 * Лог попаданий (счетчик своих попаданий).
 */
{
  "hitLog": {
    // false - Disable.
    // false - отключить.
    "visible": true,
	
    // Show enemy HP left by Alt press
    // Destroyed enemies and enemies HP gets updated only when it markers become visible.
    // Markers are visible only inside 1000m side square.
    // Square with 1000 meters side is game engine restriction. Maximum marker show distance.
    // Particular enemy data will not be updated while you cant see this enemy marker or its wreck.
    
    // Показывать оставшееся HP врагов по нажатию Alt
    // Уничтоженные враги и вражеское HP обновляется только, когда маркеры становятся видимыми.
    // Маркеры видимы только в квадрате со стороной в 1000м.
    // Квадрат в 1000 метров это ограничение игрового движка. Максимальная дистанция отрисовки маркеров.
    // Данные по конкретному врагу не могут быть обновлены пока не видно его маркер или обломки.
    "hpLeft": {
        // false - Disable.
        // false - отключить.
        "enabled": ${ "_hpInPanels.xc": "hitLogHpLeftEnabled" },
        // Header, macros ARE NOT allowed.
        // Заголовок, макросы НЕ разрешены.
        "header": "<tab><font face='The Blood Shack' color='#faeedd'>\u0055</font>  <font face='Micramaxnorm' size='12' color='#00ffff'>ХР осталось</font>  <font face='The Blood Shack' color='#faeedd'>\u0055</font>\n<img src='img://../res_mods/icons/other/line.png' width='510' height='3' align='baseline' vspace='0'>",
        // Row in HP list (macros allowed, see readme-en.txt).
        // Строка в списке попаданий (допускаются макроподстановки, см. readme-ru.txt)
        "format": "<textformat leading='-2' tabstops='[120,210,275]'><tab><font face='Micramaxnorm' size='12' color='{{c:vtype}}'>{{name}}</font><tab><font face='Micramaxnorm' size='10' color='{{c:hp}}'>{{vehicle}}</font><tab><font face='Micramaxnorm' size='12' color='{{c:hp}}'>{{level}}</font>  <font face='Micramaxnorm' size='10' color='#ffcc00'>ур</font>  <img src='img://../res_mods/icons/type/{{vtype}}.png' width='15' height='15' align='baseline' vspace='-5'><tab><font color='#00ffff' face='Webdings'><b>~</b></font><font face='Micramaxnorm' size='16' color='{{c:hp-ratio}}'><b><i>{{hp}}</i></b></font><tab><font color='#00ffff' face='Webdings'><b>~</b></font></textformat>"    
    },
    
    // X position (negative values - bind to right side of screen).
    // Позиция X (отрицательные значения - привязать к правой стороне экрана).
    "x": "{{xvm-stat?{{r_size=2?352|364}}|265}}",
    // Y position (negative values - bind to bottom side of screen).
    // Позиция Y (отрицательные значения - привязать к нижней стороне экрана).
    "y": 50,
    // Width.
    // Ширина.
    "w": 550,
    // Height.
    // Высота.
    "h": 1000,
    // Number of lines with hits. Old lines will be pushed out.
    // Количество строк с попаданиями. Устаревшие данные выталкиваются.
    "lines": 10,
    // Log direction: up - lines will be added from up to down, down - from down to up.
    // Направление лога: up - строки добавляются сверху, down - снизу.
    "direction": "down",
    // Group hits by players name.
    // Группировать попадания по имени игрока.
    "groupHitsByPlayer": true,
    // Insert order: begin - insert new values to begin, end - add to end.
    // Сортировка попаданий: begin - новые значения добавляются сверху, end - снизу.
	"insertOrder": "begin",
    // Substitution for {{dead}} macro when tank is dead.
    // Подстановка для макроса {{dead}}, когда танк умирает.
    "deadMarker": "\u0029",
    "blowupMarker": "\u0028",
    // Default header format (before first hit). Macros IS NOT allowed.
    // Формат заголовка по умолчанию (до первого попадания). Макросы НЕ допускаются.
    "defaultHeader":  "<font  face='Micramaxnorm' size='11'>EM Mod Pack -New Death-</font>",
    // Hits header format, including last hit (macros allowed, see readme-en.txt).
    // Формат заголовка (допускаются макроподстановки, см. readme-ru.txt).
    "formatHeader": "<textformat leading='3'><tab><font face='Micramaxnorm' size='10' color='#00ffff'>Атак:</font>  <i>x</i><font face='Micramaxnorm' size='14' color='#faeedd'><i>{{n}}</i></font>  <font face='Micramaxnorm' size='10' color='#00ffff'>Нанёс урона:</font>  <font face='Micramaxnorm' size='14' color='#00FF00'><b><i>{{dmg-total}}</i></b></font>  <font face='Micramaxnorm' size='10' color='#00ffff'>Крайний отгрёб:</font>  <font face='Micramaxnorm' size='14' color='{{c:dmg-kind}}'><b><i>{{dmg}}</i></b></font>  <font face='Micramaxnorm' size='10' color='{{c:vtype}}'>{{vehicle}}</font>  <font face='The Blood Shack' color='#faeedd{{dead}}'>\u0055</font>\n<img src='img://../res_mods/icons/other/line.png' width='550' height='3' align='baseline' vspace='0'></textformat>",
    // List of hits format (macros allowed, see readme-en.txt).
    // Формат лога попаданий (допускаются макроподстановки, см. readme-ru.txt)
    "formatHistory": "<textformat leading='-4' tabstops='[25,60,115,263]'><tab><font size='12' color='#00ffff'>\u00D7<b><i>{{n-player}}:</i></b></font>  <font face='Micramaxnorm' size='10' color='{{c:dmg-kind}}'>{{dmg-kind}}</font>  <font face='Webdings' color='#00FFFF' ><b>~</b></font><tab><font face='Micramaxnorm' size='14' color='{{c:dmg-kind}}'><b><i>{{dmg-player}}</i></b></font><tab><font face='Webdings' color='#00FFFF' ><b>~</b></font>  <font face='Micramaxnorm' size='10' color='{{c:dmg-kind}}'><font color='#ff0033{{dead}}'><font size='0{{dead}}'>захуячен!</font><font size='0'><font size='10{{dead}}'>выжил, гад</font></font></font><tab><font face='XVMSymbol' size='20' color='{{c:vtype}}'>{{vtype}}</font>  <font face='Micramaxnorm' size='10' color='{{c:vtype}}'>{{vehicle}}</font></font></font></textformat>",
    // Shadow options.
    // Параметры тени.
    "shadow": {
      // Opacity.
      // Прозрачность.
      "alpha": 100,
      // Цвет.
      "color": "0x000033",
      // Offset angle.
      // Угол смещения.
      "angle": 45,
      // Offset distance.
      // Дистанция смещения.
      "distance": 0,
      // Размер.
      "size": 4,
      // Intensity.
      // Интенсивность.
      "strength": 100
    }
  }
}
